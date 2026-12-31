import asyncio
import os
import re
import time
from typing import Any, Dict, List, Optional, Tuple

from src.agents.harness import HarnessConfig, create_harnessed_executor, execution_subfolder
from src.agents.profiles.book_writer_strategy import (  # noqa: F401
    build_book_resumption_prompt,
    get_session_workspace_files,
)
from src.agents.strategy import get_strategy_for_profile
from src.memory.db import memory_db
from src.utils.logging import get_logger
from src.utils.text_utils import has_incomplete_scratchpad

logger = get_logger(__name__)

_CODE_EXTENSIONS = (
    ".py", ".ts", ".js", ".tsx", ".jsx", ".go", ".rs", ".java",
    ".cpp", ".c", ".h", ".html", ".css", ".json", ".sql", ".sh",
    ".yaml", ".yml", ".toml", ".xml",
)
_CONTINUATION_WORDS = ("tiếp tục", "tiep tuc", "continue", "go on", "chạy tiếp")
_NON_CHAT_PROFILES = ("cron", "workflow", "kanban", "kanbancorp", "default")
_WRITE_TOOLS = ("write_file", "save_file", "sandboxed_write_file")


def build_resumption_context_prompt(session_id: str, base_message: str, profile_name: str = "book-writer") -> str:
    return get_strategy_for_profile(profile_name).build_resumption_prompt(session_id, base_message)


def generate_max_iterations_summary_helper(llm, chat_history: list, steps: list, session_id: str = None) -> str:
    """Hermes-Style Grace Summary Call when max_iterations is reached without auto-resume."""
    steps_count = len(steps)
    last_tool = steps[-1][0].tool if steps else "none"
    try:
        summary_user_msg = (
            f"[SYSTEM DIRECTIVE: ITERATION BUDGET EXHAUSTED ({steps_count} steps executed, last tool: '{last_tool}')]\n"
            "Tools are disabled for this turn. Write a concise, 100% accurate summary of:\n"
            "1. What progress was completed and saved in this session.\n"
            "2. Key files written or updated.\n"
            "3. What remains to be done when execution continues."
        )
        summary_messages = (chat_history or []) + [("human", summary_user_msg)]

        if hasattr(llm, "invoke"):
            res = llm.invoke(summary_messages)
            summary_text = res.content if hasattr(res, "content") else str(res)
            if summary_text and summary_text.strip():
                return f"⚠️ **[Đạt giới hạn lượt xử lý - {steps_count} bước]**\n\n{summary_text.strip()}"
    except Exception as e:
        logger.warning(f"[Runner] Grace summary call failed: {e}")

    if steps:
        action, obs = steps[-1]
        obs_str = str(obs).strip()
        if len(obs_str) > 1000:
            obs_str = obs_str[:1000] + "..."
        return f"✅ **Đã xử lý đợt tạm thời ({steps_count} bước):** Công cụ gần nhất `{action.tool}`:\n\n```\n{obs_str}\n```"
    return "⚠️ **[Thông báo]** Mô hình đã tạm dừng đợt xử lý."


def format_written_files_summary(written_files_in_run: list, session_id: Optional[str] = None) -> str:
    """
    Format a comprehensive completion summary for all files written during a run.
    Deduplicates files, includes word counts, and appends context-aware next-step prompts.
    """
    if not written_files_in_run:
        return ""

    from src.api.tools.io_tools import resolve_safe_read_path

    unique_files: List[str] = []
    seen = set()
    for item in written_files_in_run:
        fp = item[0] if isinstance(item, (tuple, list)) else item
        if fp and fp not in seen:
            seen.add(fp)
            unique_files.append(fp)

    if not unique_files:
        return ""

    file_summaries: List[str] = []
    has_outline = False
    has_chapter = False
    last_ch_num = 0

    for fp in unique_files:
        wc_str = ""
        try:
            resolved_path = resolve_safe_read_path(fp)
            if os.path.exists(resolved_path):
                with open(resolved_path, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read()
                if resolved_path.lower().endswith(_CODE_EXTENSIONS):
                    wc_str = f" (~{len(content.splitlines()):,} dòng)"
                else:
                    wc_str = f" (~{len(content.split()):,} từ)"
        except Exception as _exc:
            logger.debug(f"Suppressed exception in runner.py: {_exc}")
        file_summaries.append(f"- `{fp}`{wc_str}")

        fp_lower = fp.lower()
        if "outline" in fp_lower or "dàn ý" in fp_lower or "dan-y" in fp_lower:
            has_outline = True
        m_ch = re.search(r"(?:chapter|ch[uư][oơ]ng)[_\-]?0*(\d+)", fp_lower)
        if m_ch:
            has_chapter = True
            last_ch_num = max(last_ch_num, int(m_ch.group(1)))

    if len(file_summaries) == 1:
        item_text = file_summaries[0][2:] if file_summaries[0].startswith("- ") else file_summaries[0]
        summary_text = f"✅ Đã hoàn thành việc soạn thảo và lưu tệp {item_text} lên đĩa thành công."
    else:
        summary_text = (
            f"✅ Đã hoàn thành việc soạn thảo và lưu {len(file_summaries)} tệp lên đĩa thành công:\n"
            + "\n".join(file_summaries)
        )

    is_dag_mode = bool(session_id and str(session_id).startswith(("dag_", "subdag_", "wf_")))
    if is_dag_mode:
        return summary_text

    if has_outline and not has_chapter:
        summary_text += "\n\n👉 Dàn ý và phong cách đã sẵn sàng! Bạn có muốn bắt đầu viết **Chương 1** không? (Gõ **'tiếp tục'** hoặc chỉ định yêu cầu cụ thể)."
    elif has_chapter:
        summary_text += f"\n\n👉 Bạn có muốn viết tiếp **Chương {last_ch_num + 1}** không? (Gõ **'tiếp tục'** để chạy tiếp)."
    else:
        summary_text += "\n\n👉 Bạn có muốn tiếp tục bước tiếp theo không? (Gõ **'tiếp tục'** hoặc chỉ định yêu cầu tiếp theo)."

    return summary_text


def check_fake_claim_and_missing_files(
    output_text: str,
    current_input: str,
    steps_count: int,
    target_profile: str,
    steps: list = None,
) -> Tuple[bool, str]:
    """
    Check if the agent output is a fake claim / hallucination of completion or raw JSON without tools.
    Delegates deterministically to the Action Execution Guard.
    """
    from src.agents.action_guard import verify_and_guard_agent_action

    report = verify_and_guard_agent_action(
        output_text=output_text,
        user_input=current_input,
        steps=steps or [],
        session_id=target_profile,
    )
    if not report.is_valid:
        return True, report.retry_directive or "You must call the required tool directly in this turn to perform the task."
    return False, ""


_BACKGROUND_WORKFLOW_PREFIXES = ("dag_", "subdag_", "wf_", "cron_")

def execute_harnessed_agent_runner(
    llm,
    prompt,
    config: HarnessConfig,
    input_text: str,
    chat_history: list = None,
    callbacks: list = None,
    session_id: str = None,
    profile_name: str = None,
    is_async: bool = False,
) -> Dict[str, Any]:
    """
    Unified Execution Runner for Chatbot, Cron Scheduler, Kanban, and DAG Workflows.
    Enforces per-profile execution configs, automatic auto-resumption on max_iterations,
    incomplete reasoning scratchpad detection, fake claim re-prompting, and checkpointing.
    """
    if is_async:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        coro = execute_harnessed_agent_runner_async(
            llm, prompt, config, input_text, chat_history, callbacks, session_id, profile_name
        )
        if loop and loop.is_running():
            from src.utils.executor import get_executor

            return get_executor().submit(asyncio.run, coro).result()
        return asyncio.run(coro)

    return execute_harnessed_agent_runner_sync(
        llm, prompt, config, input_text, chat_history, callbacks, session_id, profile_name
    )


def execute_runner_with_fallbacks(
    prompt,
    config: HarnessConfig,
    input_text: str,
    chat_history: list = None,
    callbacks: list = None,
    session_id: str = None,
    profile_name: str = None,
    is_async: bool = False,
    on_fallback: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    Unified fallback coordinator across all submodules (Cron, Workflows, Kanban).
    Executes harnessed agent runner across registered FALLBACK_CONFIGS.
    """
    from src.api.llm import FALLBACK_CONFIGS, get_llm, is_provider_cooling_down, mark_provider_failed

    num_configs = len(FALLBACK_CONFIGS) if FALLBACK_CONFIGS else 1
    last_ex = None

    for fallback_idx in range(num_configs):
        if FALLBACK_CONFIGS and is_provider_cooling_down(fallback_idx):
            continue

        try:
            llm = get_llm(fallback_idx)
            if fallback_idx > 0 and on_fallback:
                try:
                    on_fallback(fallback_idx, None)
                except Exception as _exc:
                    logger.debug(f"Suppressed exception in runner.py: {_exc}")

            return execute_harnessed_agent_runner(
                llm=llm,
                prompt=prompt,
                config=config,
                input_text=input_text,
                chat_history=chat_history or [],
                callbacks=callbacks,
                session_id=session_id,
                profile_name=profile_name,
                is_async=is_async,
            )
        except InterruptedError:
            raise
        except Exception as e:
            last_ex = e
            if FALLBACK_CONFIGS:
                mark_provider_failed(fallback_idx, e)
                if on_fallback:
                    try:
                        on_fallback(fallback_idx, e)
                    except Exception as _exc:
                        logger.debug(f"Suppressed exception in runner.py: {_exc}")
            else:
                break

    if last_ex:
        raise last_ex
    raise RuntimeError("All LLM providers are currently in cooldown or failed.")


def generate_text_with_fallbacks(prompt: str, system_prompt: Optional[str] = None) -> str:
    """Lightweight direct text generation with automatic failover across FALLBACK_CONFIGS."""
    from langchain_core.messages import HumanMessage, SystemMessage
    from src.api.llm import FALLBACK_CONFIGS, get_llm, is_provider_cooling_down, mark_provider_failed

    messages = []
    if system_prompt:
        messages.append(SystemMessage(content=system_prompt))
    messages.append(HumanMessage(content=prompt))

    num_configs = len(FALLBACK_CONFIGS) if FALLBACK_CONFIGS else 1
    last_ex = None

    for fallback_idx in range(num_configs):
        if FALLBACK_CONFIGS and is_provider_cooling_down(fallback_idx):
            continue

        try:
            res = get_llm(fallback_idx).invoke(messages)
            return res.content if hasattr(res, "content") else str(res)
        except Exception as e:
            last_ex = e
            if FALLBACK_CONFIGS:
                mark_provider_failed(fallback_idx, e)
            else:
                break

    if last_ex:
        raise last_ex
    raise RuntimeError("All LLM providers are currently in cooldown.")


def _resolve_runner_setup(config: HarnessConfig, session_id: Optional[str], profile_name: Optional[str]) -> Tuple[str, Dict[str, Any], Any]:
    target_profile = profile_name or getattr(config, "surface", "default")
    exec_cfg = dict(memory_db.resolve_execution_config(target_profile))
    if getattr(config, "surface", "") == "chat" or session_id:
        exec_cfg["max_auto_resumes"] = min(exec_cfg["max_auto_resumes"], 1)

    subfolder_token = None
    if not execution_subfolder.get() and target_profile and target_profile.lower() not in _NON_CHAT_PROFILES:
        subfolder_token = execution_subfolder.set(f"chats/{target_profile.lower().strip()}")
    return target_profile, exec_cfg, subfolder_token


def _record_step_checkpoints(session_id: Optional[str], steps: list) -> None:
    if not session_id:
        return
    for idx_step, (action, obs) in enumerate(steps):
        tool_inp = getattr(action, "tool_input", {})
        file_p = tool_inp["file_path"] if isinstance(tool_inp, dict) and "file_path" in tool_inp else None
        memory_db.record_session_checkpoint(
            session_id=session_id,
            turn_id=session_id,
            step_index=idx_step + 1,
            action_tool=getattr(action, "tool", "unknown"),
            action_input=str(tool_inp),
            observation=str(obs)[:1000],
            file_path=file_p,
        )


def _extract_written_files(steps: list) -> List[Tuple[str, str]]:
    written: List[Tuple[str, str]] = []
    for action, obs in steps:
        if getattr(action, "tool", "") in _WRITE_TOOLS:
            tool_inp = getattr(action, "tool_input", {})
            if isinstance(tool_inp, dict) and "file_path" in tool_inp:
                written.append((tool_inp["file_path"], str(obs)))
    return written


def _build_auto_resume_prompt(
    input_text: str,
    session_id: Optional[str],
    target_profile: str,
    auto_resume_count: int,
    sync_mode: bool,
) -> str:
    clean_user_input = (input_text or "").strip().lower()
    if session_id:
        if clean_user_input in _CONTINUATION_WORDS:
            return build_resumption_context_prompt(session_id, "Tiếp tục", profile_name=target_profile)
        return (
            f"Tiếp tục thực hiện yêu cầu ban đầu của người dùng: '{input_text}'.\n\n"
            "⚠️ CHỈ THỊ THỰC THI: Gọi ngay công cụ thích hợp (`write_file`, `run_skill`, `terminal`) "
            "để hoàn tất yêu cầu trên. KHÔNG chuyển sang chương khác hoặc nhiệm vụ khác!"
        )
    if sync_mode:
        return (
            f"Tiếp tục thực hiện tác vụ cho profile '{target_profile}' (Batch {auto_resume_count + 1}).\n\n"
            "🛡️ [SYSTEM GOAL RE-ALIGNMENT GUARD]:\n"
            "- Tuyệt đối KHÔNG tìm kiếm lặp lại hoặc tạo số lượng mục vượt quá yêu cầu gốc của task.\n"
            "- Nếu đã hoàn thành số lượng mục tiêu, hãy tập trung cô đọng và tổng hợp báo cáo cuối cùng ngay bây giờ!"
        )
    return f"Tiếp tục thực hiện tác vụ cho profile '{target_profile}' (Batch {auto_resume_count + 1}). Chạy công cụ thích hợp ngay bây giờ!"


def _finalize_runner_result(
    accumulated_outputs: List[str],
    output_text: str,
    final_result: Dict[str, Any],
    input_text: str,
    session_id: Optional[str],
    catch_memory_errors: bool = False,
) -> Dict[str, Any]:
    if not accumulated_outputs and output_text:
        accumulated_outputs.append(output_text)
    combined_output = "\n\n".join(accumulated_outputs)
    final_result["output"] = combined_output

    if session_id and not str(session_id).startswith(("dag_", "subdag_", "wf_", "cron_")):
        try:
            from src.memory.memory_manager import memory_manager

            memory_manager.sync_all(input_text, combined_output, session_id=session_id)
        except Exception as mm_err:
            if not catch_memory_errors:
                raise
            logger.warning(f"[Runner Async] Error syncing to memory_manager: {mm_err}")

    return final_result


def execute_harnessed_agent_runner_sync(
    llm,
    prompt,
    config: HarnessConfig,
    input_text: str,
    chat_history: list = None,
    callbacks: list = None,
    session_id: str = None,
    profile_name: str = None,
) -> Dict[str, Any]:
    target_profile, exec_cfg, subfolder_token = _resolve_runner_setup(config, session_id, profile_name)
    profile_max_iterations = exec_cfg["max_iterations"]
    auto_resume_enabled = exec_cfg["auto_resume"]
    max_auto_resumes = exec_cfg["max_auto_resumes"]

    logger.info(
        f"[Runner Sync] Starting agent run for profile '{target_profile}' "
        f"(max_iter={profile_max_iterations}, auto_resume={auto_resume_enabled}, max_auto_resumes={max_auto_resumes})"
    )

    output_text = ""
    final_result: Dict[str, Any] = {}
    accumulated_outputs: List[str] = []

    try:
        agent_executor = create_harnessed_executor(llm, prompt, config, profile_name=target_profile)
        current_input = input_text
        auto_resume_count = scratchpad_retry_count = fake_claim_retry_count = empty_output_retry_count = 0
        chat_hist = chat_history or []
        cb_list = callbacks or []

        while True:
            result = agent_executor.invoke({"input": current_input, "chat_history": chat_hist}, config={"callbacks": cb_list})
            final_result = result
            output_text = result.get("output", "") or ""
            steps = result.get("intermediate_steps", [])
            steps_count = len(steps)

            if steps_count == 0 and not output_text.strip():
                if empty_output_retry_count < 2:
                    empty_output_retry_count += 1
                    logger.warning(f"[Runner Sync] Empty output with 0 steps detected for '{target_profile}' (attempt {empty_output_retry_count}/2). Retrying...")
                    time.sleep(0.5)
                    continue
                raise RuntimeError("LLM returned an empty response with 0 tool executions.")

            _record_step_checkpoints(session_id, steps)

            if has_incomplete_scratchpad(output_text) and scratchpad_retry_count < 2:
                scratchpad_retry_count += 1
                logger.warning(f"[Runner Sync] Incomplete reasoning scratchpad detected for '{target_profile}' (attempt {scratchpad_retry_count}/2). Retrying...")
                current_input += "\n\n[SYSTEM RE-PROMPT: Your previous output was cut off mid-reasoning. Complete your output and execute the required tool NOW!]"
                time.sleep(0.2)
                continue

            written_files_in_run = _extract_written_files(steps)
            if written_files_in_run:
                if not output_text or "Agent stopped due to max" in output_text or not output_text.strip():
                    output_text = format_written_files_summary(written_files_in_run, session_id)
                is_max_iterations = False
            else:
                is_max_iterations = "Agent stopped due to max iterations" in output_text or steps_count >= profile_max_iterations

            is_fake, retry_msg = check_fake_claim_and_missing_files(output_text, current_input, steps_count, target_profile, steps=steps)
            if is_fake:
                if fake_claim_retry_count < 3:
                    fake_claim_retry_count += 1
                    logger.warning(f"[Runner Sync] Fake claim or missing tool execution detected for '{target_profile}' (attempt {fake_claim_retry_count}/3). Retrying with directive...")
                    current_input += f"\n\n[SYSTEM DIRECTIVE: {retry_msg}]"
                    time.sleep(0.2)
                    continue
                logger.error(f"[Runner Sync] Agent '{target_profile}' failed fake claim validation after {fake_claim_retry_count} retries.")

            if is_max_iterations and not (auto_resume_enabled and auto_resume_count < max_auto_resumes):
                output_text = generate_max_iterations_summary_helper(llm, chat_hist, steps, session_id)

            if output_text and output_text.strip() != "Agent stopped due to max iterations.":
                accumulated_outputs.append(output_text)

            if auto_resume_enabled and is_max_iterations and auto_resume_count < max_auto_resumes:
                auto_resume_count += 1
                logger.info(f"[Runner Sync] Auto-resuming execution for agent profile '{target_profile}' (Batch {auto_resume_count + 1}/{max_auto_resumes + 1})...")
                current_input = _build_auto_resume_prompt(input_text, session_id, target_profile, auto_resume_count, sync_mode=True)
                time.sleep(0.5)
                continue
            break
    finally:
        if subfolder_token is not None:
            execution_subfolder.reset(subfolder_token)

    return _finalize_runner_result(accumulated_outputs, output_text, final_result, input_text, session_id, catch_memory_errors=False)


async def execute_harnessed_agent_runner_async(
    llm,
    prompt,
    config: HarnessConfig,
    input_text: str,
    chat_history: list = None,
    callbacks: list = None,
    session_id: str = None,
    profile_name: str = None,
) -> Dict[str, Any]:
    target_profile, exec_cfg, subfolder_token = _resolve_runner_setup(config, session_id, profile_name)
    profile_max_iterations = exec_cfg["max_iterations"]
    auto_resume_enabled = exec_cfg["auto_resume"]
    max_auto_resumes = exec_cfg["max_auto_resumes"]

    logger.info(
        f"[Runner Async] Starting agent run for profile '{target_profile}' "
        f"(max_iter={profile_max_iterations}, auto_resume={auto_resume_enabled}, max_auto_resumes={max_auto_resumes})"
    )

    output_text = ""
    final_result: Dict[str, Any] = {}
    accumulated_outputs: List[str] = []

    try:
        agent_executor = create_harnessed_executor(llm, prompt, config, profile_name=target_profile)
        current_input = input_text
        auto_resume_count = scratchpad_retry_count = fake_claim_retry_count = empty_output_retry_count = 0
        chat_hist = chat_history or []
        cb_list = callbacks or []

        while True:
            result = await agent_executor.ainvoke({"input": current_input, "chat_history": chat_hist}, config={"callbacks": cb_list})
            final_result = result
            output_text = result.get("output", "") or ""
            steps = result.get("intermediate_steps", [])
            steps_count = len(steps)

            if steps_count == 0 and not output_text.strip():
                if empty_output_retry_count < 2:
                    empty_output_retry_count += 1
                    logger.warning(f"[Runner Async] Empty output with 0 steps detected for '{target_profile}' (attempt {empty_output_retry_count}/2). Retrying...")
                    await asyncio.sleep(0.5)
                    continue
                raise RuntimeError("LLM returned an empty response with 0 tool executions.")

            _record_step_checkpoints(session_id, steps)

            if has_incomplete_scratchpad(output_text) and scratchpad_retry_count < 2:
                scratchpad_retry_count += 1
                logger.warning(f"[Runner Async] Incomplete reasoning scratchpad detected for '{target_profile}' (attempt {scratchpad_retry_count}/2). Retrying...")
                current_input += "\n\n[SYSTEM RE-PROMPT: Your previous output was cut off mid-reasoning. Complete your output and execute the required tool NOW!]"
                await asyncio.sleep(0.2)
                continue

            written_files_in_run = _extract_written_files(steps)
            if written_files_in_run:
                if not output_text or "Agent stopped due to max" in output_text or not output_text.strip():
                    output_text = format_written_files_summary(written_files_in_run, session_id)
                is_max_iterations = False
            else:
                is_max_iterations = "Agent stopped due to max iterations" in output_text or steps_count >= profile_max_iterations

            is_fake, retry_msg = check_fake_claim_and_missing_files(output_text, current_input, steps_count, target_profile, steps=steps)
            if is_fake:
                if fake_claim_retry_count < 3:
                    fake_claim_retry_count += 1
                    logger.warning(f"[Runner Async] Fake claim or missing tool execution detected for '{target_profile}' (attempt {fake_claim_retry_count}/3). Retrying with directive...")
                    current_input += f"\n\n[SYSTEM DIRECTIVE: {retry_msg}]"
                    await asyncio.sleep(0.2)
                    continue
                logger.error(f"[Runner Async] Agent '{target_profile}' failed fake claim validation after {fake_claim_retry_count} retries.")

            if is_max_iterations and not (auto_resume_enabled and auto_resume_count < max_auto_resumes):
                output_text = generate_max_iterations_summary_helper(llm, chat_hist, steps, session_id)

            if output_text and output_text.strip() != "Agent stopped due to max iterations.":
                accumulated_outputs.append(output_text)

            if auto_resume_enabled and is_max_iterations and auto_resume_count < max_auto_resumes:
                auto_resume_count += 1
                logger.info(f"[Runner Async] Auto-resuming execution for agent profile '{target_profile}' (Batch {auto_resume_count + 1}/{max_auto_resumes + 1})...")
                current_input = _build_auto_resume_prompt(input_text, session_id, target_profile, auto_resume_count, sync_mode=False)
                await asyncio.sleep(0.5)
                continue
            break
    finally:
        if subfolder_token is not None:
            execution_subfolder.reset(subfolder_token)

    return _finalize_runner_result(accumulated_outputs, output_text, final_result, input_text, session_id, catch_memory_errors=True)
