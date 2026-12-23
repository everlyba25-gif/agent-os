"""
Chatbot Execution Module
==========================
Orchestrates primary and fallback model execution with circuit breaker,
dynamic skill summaries, model-specific prompt construction, thinking extraction,
and background chat execution.
"""

import re
import time
import json
import asyncio
import logging
from typing import Optional, List, Dict, Any

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate

from src.api.llm import (
    FALLBACK_CONFIGS,
    get_llm,
    is_provider_cooling_down,
    mark_provider_failed,
    get_active_profile_llm_config,
    clear_provider_cooldowns,
)
from src.agents.harness import (
    cleanup_temp_files_decorator,
    PROFILE_CHAT,
    HarnessConfig,
    _ENV_MAX_ITERATIONS,
    get_profile_tools,
)
from src.agents.strategy import get_strategy_for_profile
from src.agents.runner import (
    execute_harnessed_agent_runner_async,
    execute_harnessed_agent_runner_sync,
)
from src.api.chat.prompt_cache import get_cached_system_prompt
from src.api.chat.callbacks import StatusUpdateCallbackHandler
from src.api.chat.state_manager import agent_status, current_session_id
from src.skills.manager import skill_manager
from src.safety.file_safety import global_read_tracker

logger = logging.getLogger(__name__)


def _get_db():
    import src.memory.db as db_mod
    return db_mod.memory_db


# Re-export shared thinking utilities for 100% backward compatibility
from src.utils.text_utils import clean_thinking, format_thinking_content


def build_bounded_chat_history(
    raw_history: list,
    current_message: Optional[str] = None,
    max_messages: int = 12,
    max_total_chars: int = 14000,
    per_message_max_chars: int = 2500
) -> list:
    """
    Constructs a token-efficient chat history for LLM invocations.
    - Excludes immediate duplicate of current_message at the end of history.
    - Limits to the most recent `max_messages` turns.
    - Truncates oversized messages (e.g. huge chapter drafts or dumps) by preserving
      the head and tail while inserting a concise truncation marker.
    - Keeps total character length within `max_total_chars` to prevent context explosion
      and avoid multi-minute LLM reasoning delays.
    """
    if not raw_history:
        return []

    # Exclude the last message if it's the current user message that was just added
    history_to_use = raw_history[:-1] if raw_history and raw_history[-1][1] == "user" and raw_history[-1][2] == current_message else raw_history

    # Take at most max_messages from the end
    recent_entries = history_to_use[-max_messages:] if len(history_to_use) > max_messages else history_to_use

    # Process from newest to oldest to prioritize keeping recent context within char budget
    reversed_items = []
    accumulated_chars = 0

    for msg_id, role, content in reversed(recent_entries):
        text = str(content or "").strip()
        if len(text) > per_message_max_chars:
            head = text[:1200]
            tail = text[-600:]
            text = f"{head}\n\n... [Nội dung dài ({len(content):,} ký tự) đã được rút gọn để tối ưu tốc độ phản hồi] ...\n\n{tail}"

        # If adding this message would breach budget, stop unless we don't even have 2 messages
        if accumulated_chars + len(text) > max_total_chars and len(reversed_items) >= 2:
            break

        accumulated_chars += len(text)
        reversed_items.append((role, text))

    bounded_history = []
    for role, text in reversed(reversed_items):
        if role == "user":
            bounded_history.append(HumanMessage(content=text))
        else:
            bounded_history.append(AIMessage(content=text))

    return bounded_history


@cleanup_temp_files_decorator
async def execute_legacy_agent(
    session_id: str,
    message: str,
    chat_history: list,
    is_background: bool = False,
    profile_override: Optional[str] = None,
    tools_override: Optional[List[Any]] = None
) -> dict:
    """
    Robust Execution Wrapper that handles primary execution, falls back to alternative models on errors,
    runs dynamic skills injection, state checkpointing into memory.db, incomplete scratchpad auto-retry,
    and Hermes-style max_iterations grace summaries.
    Ensures non-default agents are 100% untouched.
    """
    last_error = None
    memory_db = _get_db()
    global_read_tracker.reset_consecutive_reads()

    active_indices = [i for i, c in enumerate(FALLBACK_CONFIGS) if not (i > 0 and c["api_key"] == "dummy")]
    if all(is_provider_cooling_down(i) for i in active_indices):
        logger.warning("All configured LLM providers are currently in cooldown. Clearing circuit breaker to retry.")
        clear_provider_cooldowns()

    for idx, cfg in enumerate(FALLBACK_CONFIGS):
        if idx == 0:
            active_cfg = get_active_profile_llm_config(profile_override)
            cfg = {
                "provider": active_cfg["provider"],
                "base_url": active_cfg["base_url"],
                "api_key": active_cfg["api_key"],
                "model": active_cfg["model"]
            }

        if idx > 0 and cfg["api_key"] == "dummy":
            continue

        if is_provider_cooling_down(idx):
            logger.info(f"Skipping LLM Config {idx} ({cfg['provider']}) due to recent failures (Circuit Breaker active).")
            continue

        try:
            logger.info(f"Attempting execution with LLM Config {idx} ({cfg['provider']}) using model {cfg['model']}...")
            if profile_override:
                active_prof = memory_db.get_profile_by_name(profile_override)
            else:
                active_prof = memory_db.get_active_profile()
            active_prof_name = active_prof.get("name", "default") if active_prof else "default"
            target_profile_name = profile_override or active_prof_name

            llm = get_llm(idx, profile_name=target_profile_name)

            platform = "telegram" if session_id.startswith("tg_") else "cli"
            sys_prompt = get_cached_system_prompt(session_id, platform=platform, model=cfg["model"], profile_override=profile_override)

            if idx > 0:
                sys_prompt += f"\n\n[System Warning: Primary LLM connection failed. Running on fallback model {cfg['model']} from {cfg['provider']}. Please resume operations seamlessly.]"
            if is_background:
                sys_prompt += "\n[THIS IS A BACKGROUND TASK]"

            level_0_skills = skill_manager.get_level_0_summary(message)
            if level_0_skills:
                sys_prompt += f"\n\n# Available Skills for this request\n{level_0_skills}"

            prompt = ChatPromptTemplate.from_messages([
                SystemMessage(content=sys_prompt),
                ("placeholder", "{chat_history}"),
                ("human", "{input}"),
                ("placeholder", "{agent_scratchpad}"),
            ])

            input_message = message

            clean_msg = message.strip().lower()
            if clean_msg in ["tiếp tục", "tiep tuc", "continue", "go on", "chạy tiếp"]:
                strategy = get_strategy_for_profile(target_profile_name)
                input_message = strategy.build_resumption_prompt(session_id, input_message)

            callbacks_list = [StatusUpdateCallbackHandler(session_id, user_message=input_message, profile_name=target_profile_name)]
            if tools_override:
                exec_config = HarnessConfig(
                    surface="kanban",
                    tools=tools_override,
                    max_iterations=_ENV_MAX_ITERATIONS,
                    max_execution_time=300
                )
            else:
                from src.agents.tool_scoper import scope_agent_tools
                scope_res = scope_agent_tools(
                    profile_name=target_profile_name,
                    surface="chat",
                    user_prompt=message,
                    session_id=session_id
                )
                logger.info(f"[Execution] Scoped {len(scope_res.tools)} tools for domain '{scope_res.domain}' (saved ~{scope_res.estimated_token_savings} tokens)")
                exec_config = HarnessConfig(
                    surface="chat",
                    tools=scope_res.tools,
                    max_iterations=PROFILE_CHAT.max_iterations,
                    max_execution_time=PROFILE_CHAT.max_execution_time
                )

            if is_background:
                final_result = execute_harnessed_agent_runner_sync(
                    llm=llm,
                    prompt=prompt,
                    config=exec_config,
                    input_text=input_message,
                    chat_history=chat_history,
                    callbacks=callbacks_list,
                    session_id=session_id,
                    profile_name=profile_override or active_prof_name
                )
            else:
                final_result = await execute_harnessed_agent_runner_async(
                    llm=llm,
                    prompt=prompt,
                    config=exec_config,
                    input_text=input_message,
                    chat_history=chat_history,
                    callbacks=callbacks_list,
                    session_id=session_id,
                    profile_name=profile_override or active_prof_name
                )

            return final_result

        except Exception as e:
            if "CANCELLED_BY_USER" in str(e):
                raise e

            logger.error(f"LLM Config {idx} failed execution: {e}")
            mark_provider_failed(idx, e)
            last_error = e

    raise last_error if last_error else Exception("All LLM configurations failed to execute.")


async def execute_default_orchestrator(
    session_id: str,
    message: str,
    chat_history: list,
    is_background: bool = False,
    profile_override: Optional[str] = None,
    tools_override: Optional[List[Any]] = None
) -> dict:
    """
    Default Meta-Orchestrator Execution Dispatcher.
    Uses fast intent classification to dynamically inject tools:
    - LIVING_SPACE_MUTATION: Living Space tools (create, review, search).
    - EXECUTE_WORKFLOW: Dynamic Workflow-as-a-Tool (WaaT) definitions.
    - CONVERSATIONAL / KNOWLEDGE_QUERY: Standard and knowledge retrieval tools.
    Invokes the agent runner with the dynamically scoped toolset.
    """
    from src.agents.intent_router import classify_intent, IntentCategory
    from src.agents.tool_scoper import scope_agent_tools

    # 1. Classify intent (< 5ms)
    intent_result = await classify_intent(message)
    category = intent_result.category
    logger.info(f"[DefaultOrchestrator] Intent classified as '{category.value}' (confidence={intent_result.confidence})")

    # Fast-Path: Direct Delegation only for high-confidence / explicit Team Goals (>= 0.80)
    # Lower-confidence DELEGATE_TEAM falls through to the LLM with delegate_goal_to_team injected as a tool.
    if category == IntentCategory.DELEGATE_TEAM and intent_result.confidence >= 0.80:
        target_crew = intent_result.target_entity or "crew_default"
        logger.info(f"[DefaultOrchestrator] Direct dispatching team goal to '{target_crew}' (confidence={intent_result.confidence})")
        from src.agents.collaboration.goal_delegator import delegate_team_goal
        receipt = await delegate_team_goal(
            objective=message,
            crew_id=target_crew
        )
        receipt_json = json.dumps(receipt, ensure_ascii=False, indent=2)
        out_msg = f"{receipt.get('message', '')}\n\n```team-receipt\n{receipt_json}\n```"

        class DelegatedAction:
            tool = "delegate_goal_to_team"
            tool_input = {"objective": message, "crew_id": target_crew}
            log = f"Directly delegated goal to {receipt.get('crew_name')}"

        return {
            "output": out_msg,
            "intermediate_steps": [(DelegatedAction(), receipt)],
            "agent_scratchpad": f"Directly delegated goal to {receipt.get('crew_name')}"
        }

    # 2. Resolve base/standard tools
    if tools_override is not None:
        base_tools = list(tools_override)
    else:
        scope_res = scope_agent_tools(
            profile_name="default",
            surface="chat",
            user_prompt=message,
            session_id=session_id
        )
        base_tools = list(scope_res.tools)

    # 3. Dynamic Tool Injection based on Intent
    dynamic_tools = []
    if category == IntentCategory.LIVING_SPACE_MUTATION:
        from src.spaces.tool_adapter import get_living_space_tools
        dynamic_tools = get_living_space_tools()
        logger.info(f"[DefaultOrchestrator] Injected {len(dynamic_tools)} Living Space tools")
    elif category == IntentCategory.EXECUTE_WORKFLOW:
        from src.agents.workflows.tool_adapter import generate_workflow_tools
        dynamic_tools = generate_workflow_tools()
        logger.info(f"[DefaultOrchestrator] Injected {len(dynamic_tools)} Workflow tools")
    elif category == IntentCategory.DELEGATE_TEAM:
        from src.agents.collaboration.goal_delegator import get_team_delegation_tools
        dynamic_tools = get_team_delegation_tools()
        logger.info(f"[DefaultOrchestrator] Injected {len(dynamic_tools)} Team Delegation tools")
    elif category in (IntentCategory.CONVERSATIONAL, IntentCategory.KNOWLEDGE_QUERY):
        dynamic_tools = []
    else:
        dynamic_tools = []

    # 4. Deduplicate and merge tools
    seen_names = set()
    scoped_tools = []
    for t in base_tools + dynamic_tools:
        t_name = getattr(t, "name", str(t))
        if t_name not in seen_names:
            seen_names.add(t_name)
            scoped_tools.append(t)

    # 5. Invoke the agent with the scoped toolset
    return await execute_legacy_agent(
        session_id=session_id,
        message=message,
        chat_history=chat_history,
        is_background=is_background,
        profile_override=profile_override or "default",
        tools_override=scoped_tools
    )


@cleanup_temp_files_decorator
async def execute_agent_with_fallbacks(
    session_id: str,
    message: str,
    chat_history: list,
    is_background: bool = False,
    profile_override: Optional[str] = None,
    tools_override: Optional[List[Any]] = None
) -> dict:
    """
    Top-level execution dispatcher with strict branch isolation:
    - If target profile is 'default': routes to execute_default_orchestrator
    - Else (legacy agent profiles): routes directly to execute_legacy_agent (100% untouched)
    """
    memory_db = _get_db()
    active_prof = None
    try:
        if profile_override:
            active_prof = memory_db.get_profile_by_name(profile_override)
        else:
            active_prof = memory_db.get_active_profile()
    except Exception:
        active_prof = None

    target_profile_name = (profile_override or (active_prof.get("name", "default") if active_prof else "default")).lower()

    if target_profile_name == "default":
        return await execute_default_orchestrator(
            session_id=session_id,
            message=message,
            chat_history=chat_history,
            is_background=is_background,
            profile_override=profile_override,
            tools_override=tools_override
        )
    else:
        return await execute_legacy_agent(
            session_id=session_id,
            message=message,
            chat_history=chat_history,
            is_background=is_background,
            profile_override=profile_override,
            tools_override=tools_override
        )


def run_agent_in_background(session_id: str, message: str):
    """Executes a chat message asynchronously in a background thread."""
    memory_db = _get_db()
    current_session_id.set(session_id)
    agent_status[session_id] = {
        "status": "thinking",
        "steps": [],
        "partial_response": "",
        "cancelled": False
    }
    try:
        memory_db.add_message(session_id, "user", message)

        raw_history = memory_db.get_session_history(session_id, limit=50)
        chat_history = build_bounded_chat_history(raw_history, current_message=message)

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(
                execute_agent_with_fallbacks(session_id, message, chat_history, is_background=True)
            )
        finally:
            loop.close()

        ai_message = result["output"].replace("\\r\\n", "\n").replace("\\n", "\n")
        if "intermediate_steps" in result and result["intermediate_steps"]:
            steps_log = "\n\n---\n**🔧 Lịch sử thao tác của Agent:**\n"
            for action, observation in result["intermediate_steps"]:
                steps_log += f"- Đã dùng công cụ: `{action.tool}`\n"
                steps_log += f"- Tham số: `{action.tool_input}`\n"
                steps_log += f"- Kết quả:\n```text\n{observation}\n```\n"
            ai_message += steps_log

        memory_db.add_message(session_id, "assistant", f"[Background Result]: {ai_message}")
    except Exception as e:
        if "CANCELLED_BY_USER" in str(e):
            memory_db.add_message(session_id, "assistant", "[Background Task]: *(Đã dừng xử lý theo yêu cầu)*")
        else:
            memory_db.add_message(session_id, "assistant", f"[Background Task Failed]: {str(e)}")
    finally:
        if session_id in agent_status:
            agent_status[session_id]["status"] = "idle"
            agent_status[session_id]["cancelled"] = False
            agent_status[session_id].pop("question", None)
            agent_status[session_id].pop("options", None)
            agent_status[session_id].pop("response", None)
