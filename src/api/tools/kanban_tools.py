"""Kanban, cron, and sandbox execution tools for the Agent OS agent."""

import logging
from langchain.tools import tool

from src.memory.db import memory_db
from src.safety.sandbox import sandbox_execute_python
from src.safety.checkpoint import create_checkpoint

logger = logging.getLogger(__name__)


def parse_cron(cron_expr: str) -> dict:
    """Parse a 5-part cron expression into APScheduler kwargs."""
    parts = cron_expr.split()
    if len(parts) != 5:
        raise ValueError("Invalid cron expression")
    return {
        "minute": parts[0],
        "hour": parts[1],
        "day": parts[2],
        "month": parts[3],
        "day_of_week": parts[4],
    }


@tool
def create_kanban_task(title: str, description: str = "") -> str:
    """Creates a new task in the Kanban board for a sub-agent to execute."""
    try:
        task_id = memory_db.add_kanban_task(title=title, description=description)
        from src.agents.orchestrator import trigger_orchestrator
        from src.api.llm import get_llm

        trigger_orchestrator(get_llm)
        return f"Successfully created Kanban task #{task_id}. The Orchestrator has been triggered."
    except Exception as e:
        return f"Failed to create Kanban task: {str(e)}"


@tool
def sandbox_execute(code: str, force_run: bool = False) -> str:
    """Executes Python code in an isolated local sandbox."""
    create_checkpoint("Pre-execution checkpoint")
    return sandbox_execute_python(code, force_run)


@tool
def create_cron_task(cron_expression: str, title: str, description: str = "") -> str:
    """Creates a new recurring cron task (5-part cron string)."""
    try:
        from src.agents.scheduler import get_scheduler

        task_id = memory_db.add_cron_task(cron_expression, title, description)
        scheduler = get_scheduler()
        if scheduler:

            def kanban_job():
                memory_db.add_kanban_task(title=f"[CRON] {title}", description=description)
                from src.agents.orchestrator import trigger_orchestrator
                from src.api.llm import get_llm

                trigger_orchestrator(get_llm)

            scheduler.add_job(kanban_job, "cron", **parse_cron(cron_expression))

        return f"Successfully created Cron task '{title}' with schedule '{cron_expression}'."
    except Exception as e:
        return f"Failed to create Cron task: {str(e)}"


@tool
def request_clarification(task_id: int, question: str, target_agent: str = "emp_lead_pm") -> str:
    """
    Submits a clarification question to a lead PM or human product owner.
    Logs the question to task activity and pauses the task until clarification is provided.
    """
    try:
        from src.memory.db import memory_db
        memory_db.add_task_activity(
            task_id=task_id,
            author_id="ai_agent",
            author_name="AI Worker",
            activity_type="CLARIFICATION",
            content=f"❓ @{target_agent}: {question}",
            metadata={"target_agent": target_agent, "question": question}
        )
        memory_db.update_task_status(task_id, "blocked", result=f"Needs clarification from @{target_agent}: {question}")
        return f"Clarification request recorded for Task #{task_id}. Task set to 'blocked' awaiting answer."
    except Exception as e:
        return f"Failed to request clarification: {str(e)}"
