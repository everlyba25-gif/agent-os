from __future__ import annotations
import os
import json
import asyncio
import logging
from typing import Optional, Dict, List, Any

from langchain_core.messages import HumanMessage, AIMessage
from src.agents.harness import execution_subfolder
from src.i18n import _
from src.utils.logging import get_logger
from .subfolders import (
    get_kanban_session_id,
    get_kanban_execution_subfolder,
    build_kanban_subfolder_instruction,
)
from .tools import get_kanban_tools

logger = get_logger(__name__)


def _get_db():
    import src.memory.db as db_module
    return db_module.memory_db


class KanbanTaskExecutor:
    """
    Executes Kanban tasks with proper isolation and path enforcement.
    """

    def __init__(self, task: Dict[str, Any]):
        self.task = task
        self.task_id = task['id']
        self.title = task.get('title', f"Task #{self.task_id}")
        self.description = task.get('description', '')
        self.assigned_agent = task.get('assigned_agent')
        self.project_id = task.get('project_id') or "project"
        self.feature_id = task.get('feature_id')

        # Check if project is company category
        self.is_company = False
        if self.feature_id:
            self.is_company = True
        elif self.project_id and self.project_id != "project":
            try:
                conn = _get_db().get_connection()
                try:
                    cursor = conn.cursor()
                    cursor.execute("SELECT category FROM kanban_projects WHERE id = ?", (self.project_id,))
                    row = cursor.fetchone()
                    if row and row[0] == 'company':
                        self.is_company = True
                finally:
                    conn.close()
            except Exception as _exc:
                logger.debug(f"Suppressed exception in executor.py: {_exc}")

        self.project_name = str(self.project_id)
        self.subfolder = get_kanban_execution_subfolder(self.task_id, self.project_id, self.feature_id, self.is_company)
        self.session_id = get_kanban_session_id(self.task_id)

    def _get_kanban_subfolder(self) -> str:
        return self.subfolder

    def _build_subfolder_instruction(self) -> str:
        return build_kanban_subfolder_instruction(
            self.task_id,
            self.project_id,
            self.feature_id,
            self.is_company
        )

    def _get_tools(self) -> List[Any]:
        return get_kanban_tools()

    def _get_profile_name(self, assigned_agent: str) -> str:
        """Determine the profile name based on assigned agent type."""
        if not assigned_agent:
            return "default"
        try:
            profiles = _get_db().get_profiles()
            matched = next((p for p in profiles if str(p.get('name', '')).lower() == assigned_agent.lower() or str(p.get('id', '')).lower() == assigned_agent.lower()), None)
            if matched:
                return matched.get('name') or assigned_agent
        except Exception as _exc:
            logger.debug(f"Suppressed exception in executor.py: {_exc}")

        if assigned_agent.lower() == "researcher":
            return "Researcher"
        elif assigned_agent.lower() == "coder":
            return "coder"
        return assigned_agent

    def _build_input_prompt(self, preloaded_skills: str = "") -> str:
        """Build the input prompt with subfolder instructions and upstream artifacts context."""
        base_prompt = f"{_('Please complete the following task:')} {self.task['title']}. {self.task['description']}"
        subfolder_instruction = self._build_subfolder_instruction()

        # Inject upstream input artifacts if available
        upstream_artifacts_prompt = ""
        input_paths_str = self.task.get('input_artifact_paths')
        if input_paths_str:
            try:
                inputs_list = json.loads(input_paths_str)
                if isinstance(inputs_list, list) and len(inputs_list) > 0:
                    artifact_lines = []
                    for inp in inputs_list:
                        r_path = inp.get('resolved_path') or inp.get('path')
                        if r_path:
                            artifact_lines.append(f"- {r_path} (Type: {inp.get('type', 'file')})")
                    if artifact_lines:
                        upstream_artifacts_prompt = "\n\n📦 UPSTREAM INPUT ARTIFACTS (Files created by previous steps in this feature):\n" + "\n".join(artifact_lines) + "\nYou can use 'read_file' tool to inspect their contents."
            except Exception as _exc:
                logger.debug(f"Suppressed exception in executor.py: {_exc}")

        output_path = self.task.get('output_artifact_path')
        output_instruction = ""
        if output_path:
            output_instruction = f"\n\n🎯 OUTPUT DELIVERABLE REQUIREMENT:\nYou MUST save your primary output / deliverable document to: `{output_path}` using the write_file tool."

        full_prompt = subfolder_instruction + upstream_artifacts_prompt + output_instruction + "\n\n" + base_prompt
        if preloaded_skills:
            full_prompt += f"\n\n{preloaded_skills}"

        return full_prompt

    def _load_preloaded_skills(self) -> str:
        """Load skills specified in the task for preloading."""
        from src.skills.manager import load_preloaded_skills
        return load_preloaded_skills(self.task.get('skills'))

    def execute(self, llm_func) -> Dict[str, Any]:
        """
        Execute the Kanban task.
        """
        from src.api.main import execute_agent_with_fallbacks

        # Set execution subfolder context
        token = execution_subfolder.set(self.subfolder)

        from src.agents.cancellation import register_cancellation_event, unregister_cancellation_event
        cancel_evt = register_cancellation_event("kanban", self.task_id)

        try:
            # Load skills
            preloaded_skills = self._load_preloaded_skills()

            # Get or classify agent
            assigned_agent = self.task.get('assigned_agent')
            if not assigned_agent:
                assigned_agent = self._auto_classify_agent()

            # Resolve AI Employee and their allowed tools from UI
            from src.agents.employee_manager import EmployeeManager
            assignee_id = self.task.get('assignee_id') or assigned_agent
            emp = EmployeeManager.get_employee(assignee_id)
            if not emp and assigned_agent:
                employees = EmployeeManager.get_all_employees()
                emp = next((e for e in employees if str(e.get('name', '')).lower() == str(assigned_agent).lower() or str(e.get('id', '')).lower() == str(assigned_agent).lower()), None)

            if emp:
                task_tools = EmployeeManager.resolve_tools_for_employee(emp, subfolder_context=self.subfolder)
            else:
                task_tools = self._get_tools()

            # Ensure essential skill & memory tools are always present
            from src.api.tools import read_skill, run_skill, memory, update_memory, read_file
            tool_names = [getattr(t, 'name', '') for t in task_tools]
            if 'read_skill' not in tool_names:
                task_tools.append(read_skill)
            if 'run_skill' not in tool_names:
                task_tools.append(run_skill)
            if 'read_file' not in tool_names:
                task_tools.append(read_file)
            if 'memory' not in tool_names:
                task_tools.append(memory)
            if 'update_memory' not in tool_names:
                task_tools.append(update_memory)

            # Determine profile
            profile_name = self._get_profile_name(assigned_agent)

            # Build input prompt
            input_prompt = self._build_input_prompt(preloaded_skills)

            # Clear old history for this session
            _get_db().delete_session(self.session_id)

            # Save the user request to database
            _get_db().add_message(self.session_id, "user", input_prompt)

            # Fetch recent history
            raw_history = _get_db().get_session_history(self.session_id)
            chat_history = []
            for msg_id, role, content in raw_history:
                if role == "user":
                    chat_history.append(HumanMessage(content=content))
                else:
                    chat_history.append(AIMessage(content=content))

            # Execute with fallbacks and dynamic tools
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                result = loop.run_until_complete(
                    execute_agent_with_fallbacks(
                        session_id=self.session_id,
                        message=input_prompt,
                        chat_history=chat_history,
                        is_background=True,
                        profile_override=profile_name,
                        tools_override=task_tools
                    )
                )
            finally:
                try:
                    loop.close()
                except Exception as _exc:
                    logger.debug(f"Suppressed exception in executor.py: {_exc}")

            # Save results
            ai_message = result.get("output", "")
            _get_db().add_message(self.session_id, "assistant", ai_message)
            _get_db().add_message("kanban_sys", "assistant",
                               f"Task {self.task_id} completed:\n{ai_message}")

            # Verify Definition of Done (DoD) via Laya condition gate
            dod_verified = True
            dod_condition = self.task.get('definition_of_done') or self.task.get('dod')
            if dod_condition:
                try:
                    from src.agents.laya_engine import get_laya_engine
                    engine = get_laya_engine()
                    if engine.is_available():
                        dod_res = engine.evaluate_condition(
                            context=f"Task: {self.title}\nOutcome Output:\n{ai_message}",
                            condition=str(dod_condition)
                        )
                        if dod_res.get("decision") == "NO" and not dod_res.get("low_confidence"):
                            dod_verified = False
                            logger.warning(f"[KanbanExecutor] Task {self.task_id} DoD verification: condition not satisfied.")
                except Exception as dod_err:
                    logger.debug(f"[KanbanExecutor] DoD verification skipped: {dod_err}")

            return {
                "output": ai_message,
                "steps": result.get("intermediate_steps", []),
                "success": True,
                "dod_verified": dod_verified
            }

        except Exception as e:
            logger.error(f"Task {self.task_id} failed: {e}")
            _get_db().update_task_status(self.task_id, "blocked")
            return {
                "output": str(e),
                "steps": [],
                "success": False,
                "error": str(e)
            }
        finally:
            unregister_cancellation_event("kanban", self.task_id)
            execution_subfolder.reset(token)

    def _auto_classify_agent(self) -> str:
        """Auto-classify agent type based on task content using Laya System 1 fast path."""
        try:
            from src.agents.laya_engine import get_laya_engine
            engine = get_laya_engine()
            if engine.is_available():
                task_text = f"Title: {self.task.get('title', '')}. Description: {self.task.get('description', '')}"
                candidates = {
                    "coder": "Programming, writing scripts, fixing bugs, building software, python, javascript, backend, frontend, database, coding",
                    "researcher": "Researching, gathering information, reading, writing reports, web search, analyzing data, market analysis",
                    "default": "General tasks, chit-chat, simple question, or ambiguous task not clearly coder or researcher"
                }
                res = engine.classify_intent(
                    text=task_text,
                    candidates=candidates,
                    question_instruction="Which agent role should handle this task?",
                    min_confidence=0.60
                )
                choice = res.get("choice", "default")
                if choice in ["coder", "researcher"]:
                    return choice
        except Exception as e:
            logger.debug(f"[KanbanExecutor] Laya fast agent classification fallback: {e}")

        from src.api.llm import get_llm
        from langchain_core.prompts import ChatPromptTemplate

        classifier_prompt = ChatPromptTemplate.from_messages([
            ("system", "You are a task routing agent. Classify the following task into one of three categories: 'researcher', 'coder', or 'default'.\n- 'researcher': For tasks involving researching, gathering information, reading, writing reports, or analyzing data.\n- 'coder': For tasks involving programming, writing scripts, fixing bugs, or building software.\n- 'default': If the task doesn't clearly fit into researcher or coder.\nRespond with EXACTLY the word 'researcher', 'coder', or 'default' and nothing else."),
            ("human", f"Task Title: {self.task['title']}\nTask Description: {self.task['description']}\n\nCategory:")
        ])

        classifier_chain = classifier_prompt | get_llm()
        classification = classifier_chain.invoke({}).content.strip().lower()

        if "researcher" in classification:
            return "researcher"
        elif "coder" in classification:
            return "coder"
        return "default"


def execute_kanban_task(task_id: int, task_data: Dict, llm_func) -> Dict[str, Any]:
    """Execute a Kanban task by ID with full path enforcement."""
    executor = KanbanTaskExecutor(task_data)
    return executor.execute(llm_func)
