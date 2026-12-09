from __future__ import annotations
import logging
import uuid
import json
import threading
import concurrent.futures
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List

import sys
from src.memory.db import memory_db

def _get_db():
    mod = sys.modules.get("src.agents.orchestrator")
    if mod and hasattr(mod, "memory_db"):
        return mod.memory_db
    import src.memory.db as db_module
    return db_module.memory_db

# Re-export workflow DAG execution functions from src.agents.workflows (backward compatibility)
from src.agents.workflows import (
    parse_tool_arguments_with_llm,
    call_fast_router_llm,
    evaluate_router_branches,
    _execute_dag_workflow,
    dispatch_workflow_layer,
    stop_workflow_execution,
    active_workflow_cancels,
    resume_from_node,
    restart_workflow_from_node,
    get_tools_for_role,
    get_role_prompt,
    get_system_prompt_for_type,
    build_upstream_context,
    trim_context_text,
    validate_workflow_dag,
    WorkflowStateContainer,
    execute_for_each_fanout,
)

logger = logging.getLogger(__name__)

# ─── Kanban Orchestrator Concurrency Control ──────────────────────────────────
_orchestrator_lock = threading.Lock()
_orchestrator_running = False
_orchestrator_pending = False


def _parse_datetime_safe(dt_str: Optional[str]) -> Optional[datetime]:
    """Safely parse datetime from various standard and ISO formats into UTC datetime."""
    if not dt_str:
        return None
    try:
        ts = float(dt_str)
        return datetime.fromtimestamp(ts, tz=timezone.utc)
    except (ValueError, TypeError):
        pass
    for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%dT%H:%M:%S.%fZ', '%Y-%m-%d %H:%M:%S.%f'):
        try:
            return datetime.strptime(dt_str, fmt).replace(tzinfo=timezone.utc)
        except Exception as _exc:
            logger.debug(f"Suppressed exception in orchestrator.py: {_exc}")
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def recover_stale_running_tasks(force_all: bool = False, timeout_seconds: int = 300, timeout_minutes: Optional[int] = None) -> int:
    """
    Recovers orphaned running tasks (e.g. from server restarts or dead processes).
    If force_all is True (e.g. on server startup), all 'running' tasks are reset to 'ready'.
    Otherwise, only tasks locked for more than timeout_seconds (default 300s) are reset.
    """
    if timeout_minutes is not None:
        timeout_seconds = timeout_minutes * 60
    try:
        conn = _get_db().get_connection()
        try:
            cursor = conn.cursor()
            if force_all:
                cursor.execute(
                    "UPDATE kanban_tasks SET status = 'ready', execution_id = NULL, locked_at = NULL WHERE status = 'running'"
                )
                recovered = cursor.rowcount
            else:
                cursor.execute("SELECT id, locked_at FROM kanban_tasks WHERE status = 'running'")
                rows = cursor.fetchall()
                now = datetime.now(timezone.utc)
                stale_ids = []
                for task_id, locked_at_str in rows:
                    if not locked_at_str:
                        stale_ids.append(task_id)
                        continue
                    dt = _parse_datetime_safe(locked_at_str)
                    if not dt or (now - dt).total_seconds() > timeout_seconds:
                        stale_ids.append(task_id)

                recovered = 0
                if stale_ids:
                    placeholders = ','.join('?' for _ in stale_ids)
                    cursor.execute(
                        f"UPDATE kanban_tasks SET status = 'ready', execution_id = NULL, locked_at = NULL WHERE id IN ({placeholders})",
                        stale_ids
                    )
                    recovered = cursor.rowcount

            conn.commit()
            if recovered > 0:
                logger.info(f"Recovered {recovered} stale running tasks to 'ready'.")
            return recovered
        finally:
            conn.close()
    except Exception as e:
        logger.warning(f"Failed to recover stale running tasks: {e}")
        return 0


def _execute_single_task(task: dict, get_llm_func) -> bool:
    """Executes a single claimed Kanban task (Workflow crew or AI Employee)."""
    assigned_agent = task.get('assigned_agent', '')

    # Handle workflow assignment
    if assigned_agent and assigned_agent.startswith('workflow:'):
        crew_id = assigned_agent.replace('workflow:', '')
        wf = _get_db().get_workflow(crew_id)
        if not wf:
            raise ValueError(f"Workflow {crew_id} not found")

        wf_tasks = json.loads(wf["tasks"])
        wf_edges = json.loads(wf["edges"])

        inputs = {}
        wf_inputs_str = task.get("workflow_inputs")
        if wf_inputs_str:
            try:
                inputs = json.loads(wf_inputs_str)
            except Exception as _exc:
                logger.debug(f"Suppressed exception in orchestrator.py: {_exc}")

        from src.api.tools.workflow_tools import resolve_workflow_vars
        for t in wf_tasks:
            if 'prompt' in t and isinstance(t['prompt'], str):
                t['prompt'] = resolve_workflow_vars(t['prompt'], inputs)
            if 'condition' in t and isinstance(t['condition'], str):
                t['condition'] = resolve_workflow_vars(t['condition'], inputs)

        # Trigger the workflow asynchronously with kanban tracking
        dispatch_workflow_layer(crew_id, wf_tasks, wf_edges, kanban_task_id=task['id'])
        logger.info(f"Task {task['id']} dispatched to workflow {crew_id}.")
        return True

    # Use KanbanTaskExecutor for standard task execution
    from src.agents.kanban import KanbanTaskExecutor

    executor = KanbanTaskExecutor(task)
    llm = get_llm_func()

    try:
        result = executor.execute(llm)

        if result.get("success"):
            # Automated Quality Gatekeeper check
            from src.safety.gatekeeper import run_quality_gate
            gate_res = run_quality_gate(task)

            if gate_res.passed:
                logger.info(f"Task {task['id']} passed Quality Gate.")
                _get_db().update_task_status(task['id'], "done", result=result.get("output", ""))
                
                from src.api.kanban_router import unblock_downstream_tasks
                unblock_downstream_tasks(task['id'], task.get('project_id'))
            else:
                # Quality Gate Failed: Auto-retry if within loop limit
                curr_retry = int(task.get("retry_count") or 0)
                max_retries = int(task.get("max_retry_loops") or 3)
                logger.warning(f"Task {task['id']} failed Quality Gate ({gate_res.error_type}): {gate_res.details}")
                
                _get_db().add_task_activity(
                    task_id=task['id'],
                    author_id="system_gatekeeper",
                    author_name="Automated Gatekeeper",
                    activity_type="GATE_REJECT",
                    content=f"⚠️ Automated Quality Gate Rejected:\n{gate_res.details}\n💡 Suggested Fix: {gate_res.suggested_fix}",
                    metadata={"error_type": gate_res.error_type, "details": gate_res.details}
                )

                if curr_retry < max_retries:
                    new_retry = curr_retry + 1
                    conn = _get_db().get_connection()
                    try:
                        cursor = conn.cursor()
                        cursor.execute(
                            "UPDATE kanban_tasks SET retry_count = ?, status = 'ready', execution_id = NULL, locked_at = NULL WHERE id = ?",
                            (new_retry, task['id'])
                        )
                        conn.commit()
                    finally:
                        conn.close()
                    logger.info(f"Task {task['id']} rescheduled for retry {new_retry}/{max_retries}.")
                else:
                    _get_db().update_task_status(task['id'], "blocked", result=f"Gatekeeper Failed: {gate_res.details}")

        else:
            logger.error(f"Task {task['id']} failed: {result.get('error', 'Unknown error')}")
            _get_db().update_task_status(task['id'], "blocked", result=result.get("error", "Unknown error"))

    except Exception as e:
        logger.error(f"Task {task['id']} failed with exception: {str(e)}")
        _get_db().update_task_status(task['id'], "blocked", result=str(e))

    return True


def process_kanban_tasks(get_llm_func):
    """
    Checks the kanban board for unblocked 'todo' or 'ready' tasks and executes them.
    Implements Pipeline Chaining: loops until all unblocked AI steps are completed.
    """
    logger.info("Orchestrator cycle started. Checking Kanban board...")

    # 1. Recover any stale running tasks (> 5 minutes lock)
    recover_stale_running_tasks(force_all=False)

    # 2. Pipeline Chaining Loop: Keep executing ready tasks as downstream steps become unblocked
    while True:
        # Move ONLY unblocked todo tasks to ready
        try:
            conn = _get_db().get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT id, title, assigned_agent, blocked_by_task_ids FROM kanban_tasks WHERE status = 'todo'")
                todo_rows = cursor.fetchall()
                for t_id, t_title, t_agent, t_blocked in todo_rows:
                    is_unblocked = False
                    if not t_blocked or t_blocked in ('[]', 'null', 'None', ''):
                        is_unblocked = True
                    else:
                        try:
                            dep_ids = json.loads(t_blocked) if isinstance(t_blocked, str) else t_blocked
                            if isinstance(dep_ids, list) and len(dep_ids) == 0:
                                is_unblocked = True
                        except Exception:
                            is_unblocked = False
                    if is_unblocked:
                        logger.info(f"Orchestrating unblocked task {t_id}: {t_title}")
                        cursor.execute("UPDATE kanban_tasks SET status = 'ready' WHERE id = ?", (t_id,))
                conn.commit()
            finally:
                conn.close()
        except Exception as e:
            logger.error(f"Error checking unblocked todo tasks: {e}")

        # Fetch current ready tasks
        ready_tasks = _get_db().get_tasks_by_status("ready")
        actionable_tasks = [
            t for t in ready_tasks
            if not (t.get("is_human_task") or t.get("assignee_id") == "emp_human")
        ]

        if not actionable_tasks:
            logger.info("No more actionable AI tasks in 'ready' state. Orchestration cycle finished.")
            break

        claimed_tasks = []

        for task in actionable_tasks:
            # Atomic Idempotency Lock: Claim task with unique execution_id
            execution_id = str(uuid.uuid4())
            claim_conn = _get_db().get_connection()
            try:
                claim_cursor = claim_conn.cursor()
                claim_cursor.execute(
                    "UPDATE kanban_tasks SET status = 'running', execution_id = ?, locked_at = CURRENT_TIMESTAMP WHERE id = ? AND status = 'ready'",
                    (execution_id, task['id'])
                )
                claim_conn.commit()
                claimed = claim_cursor.rowcount > 0
            finally:
                claim_conn.close()

            if claimed:
                claimed_tasks.append(task)
                logger.info(f"Claimed task {task['id']} (execution_id={execution_id}) with agent {task.get('assigned_agent', 'unassigned')}")

        if not claimed_tasks:
            break

        # Execute claimed tasks (Controlled parallel execution up to 3 tasks or serial)
        if len(claimed_tasks) == 1:
            _execute_single_task(claimed_tasks[0], get_llm_func)
        else:
            with concurrent.futures.ThreadPoolExecutor(max_workers=min(len(claimed_tasks), 3)) as executor:
                futures = [executor.submit(_execute_single_task, t, get_llm_func) for t in claimed_tasks]
                concurrent.futures.wait(futures)


def trigger_orchestrator(get_llm_func):
    """
    Debounced, thread-safe entry point to trigger the Kanban orchestrator.
    If the orchestrator is already active, queues a follow-up cycle instead of spawning redundant threads.
    """
    global _orchestrator_running, _orchestrator_pending
    from src.agents.queue import task_event_queue, TaskEvent, TaskEventType
    task_event_queue.publish(TaskEvent(event_type=TaskEventType.TASK_TRIGGERED))

    with _orchestrator_lock:
        if _orchestrator_running:
            _orchestrator_pending = True
            logger.info("Orchestrator already running. Queued pending cycle.")
            return
        _orchestrator_running = True

    def _orchestrator_runner():
        global _orchestrator_running, _orchestrator_pending
        try:
            while True:
                with _orchestrator_lock:
                    _orchestrator_pending = False
                process_kanban_tasks(get_llm_func)
                with _orchestrator_lock:
                    if not _orchestrator_pending:
                        _orchestrator_running = False
                        break
        except Exception as e:
            logger.error(f"Error in orchestrator background runner: {e}")
            with _orchestrator_lock:
                _orchestrator_running = False

    thread = threading.Thread(target=_orchestrator_runner, daemon=True)
    thread.start()
