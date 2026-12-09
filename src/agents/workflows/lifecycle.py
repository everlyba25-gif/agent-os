"""Workflow DAG lifecycle controls, resumption, and HITL approval handling."""

from __future__ import annotations
import json
import sys
import threading
import time
import uuid
from typing import Any, Dict, List, Optional

from src.agents.cancellation import active_workflow_cancels
from src.api.workflow_sse import workflow_broadcaster
from src.memory.db import memory_db
from src.utils.logging import get_logger

logger = get_logger(__name__)


def _engine_attr(name: str, fallback: Any) -> Any:
    """Resolve attribute via engine facade so test monkeypatches on engine.* apply."""
    eng = sys.modules.get("src.agents.workflows.engine")
    if eng is not None and hasattr(eng, name):
        return getattr(eng, name)
    return fallback


def stop_workflow_execution(crew_id: str) -> bool:
    """Forcibly cancels a running DAG workflow, setting abort flags and updating DB status."""
    logger.info(f"[Harness] Stop workflow requested for crew_id='{crew_id}'")

    cancel_evt = active_workflow_cancels.get(crew_id)
    if cancel_evt:
        cancel_evt.set()

    try:
        with memory_db.connection_scope() as conn:
            c = conn.cursor()
            c.execute(
                "UPDATE workflow_node_results SET status = 'aborted', result = 'Workflow stopped by user', updated_at = ? "
                "WHERE crew_id = ? AND status IN ('running', 'in_progress', 'pending', 'idle')",
                (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), crew_id),
            )
    except Exception as e:
        logger.error(f"Failed to update workflow_node_results DB during stop: {e}")

    return True


def dispatch_workflow_layer(
    crew_id: str,
    tasks: List[Dict],
    edges: List[Dict],
    kanban_task_id: Optional[int] = None,
    run_id: Optional[str] = None,
    is_resume: bool = False,
):
    """Dispatches a DAG workflow to execute asynchronously in a background thread."""
    from src.agents.workflows.dag_scheduler import _execute_dag_workflow

    cancel_evt = threading.Event()
    active_workflow_cancels[crew_id] = cancel_evt

    thread = threading.Thread(
        target=_execute_dag_workflow,
        args=(crew_id, tasks, edges, cancel_evt, kanban_task_id, run_id, is_resume),
    )
    thread.daemon = True
    thread.start()


def resume_from_node(
    crew_id: str,
    run_id: str,
    target_node_id: str,
    override_prompt: Optional[str] = None,
) -> bool:
    """
    Resumes/retries execution of a workflow from target_node_id without re-running earlier completed nodes.
    Resets target_node_id and all of its descendants to 'idle', optionally overrides prompt, and dispatches.
    """
    wf = memory_db.get_workflow(crew_id)
    if not wf:
        return False
    tasks = json.loads(wf["tasks"]) if isinstance(wf["tasks"], str) else wf["tasks"]
    edges = json.loads(wf["edges"]) if isinstance(wf["edges"], str) else wf["edges"]

    if not any(t.get("id") == target_node_id for t in tasks):
        logger.warning(f"[Harness] Target node '{target_node_id}' not found in workflow '{crew_id}'")
        return False

    adj_out = {t["id"]: [] for t in tasks}
    for e in edges:
        f = e.get("from_node", e.get("from"))
        t = e.get("to_node", e.get("to"))
        if f in adj_out:
            adj_out[f].append(t)

    to_reset = {target_node_id}
    queue = [target_node_id]
    while queue:
        curr = queue.pop(0)
        for child in adj_out.get(curr, []):
            if child not in to_reset:
                to_reset.add(child)
                queue.append(child)

    with memory_db.connection_scope() as conn:
        c = conn.cursor()
        for nid in to_reset:
            c.execute(
                "UPDATE workflow_node_results SET status = 'idle', result = NULL WHERE crew_id = ? AND run_id = ? AND node_id = ?",
                (crew_id, run_id, nid),
            )

    if override_prompt:
        for t in tasks:
            if t["id"] == target_node_id:
                t["prompt"] = override_prompt

    _engine_attr("dispatch_workflow_layer", dispatch_workflow_layer)(
        crew_id, tasks, edges, run_id=run_id, is_resume=True
    )
    return True


def process_approval_decision(
    crew_id: str,
    run_id: str,
    node_id: str,
    decision: str,
    feedback: Optional[str] = None,
) -> bool:
    """Records a human-in-the-loop approval decision in DB and updates the node result."""
    decision_clean = (decision or "").strip().upper()
    if decision_clean not in ("APPROVED", "REJECTED"):
        logger.warning(f"[Harness] Invalid approval decision '{decision}' for node {node_id}")
        return False

    status_str = "approved" if decision_clean == "APPROVED" else "rejected"
    node_status_str = "done" if decision_clean == "APPROVED" else "rejected"
    result_text = feedback if feedback else decision_clean

    try:
        with memory_db.connection_scope() as conn:
            c = conn.cursor()
            c.execute(
                "SELECT id FROM workflow_approvals WHERE crew_id = ? AND run_id = ? AND node_id = ?",
                (crew_id, run_id, node_id),
            )
            existing = c.fetchone()
            if existing:
                c.execute(
                    "UPDATE workflow_approvals SET status = ?, decision = ?, feedback = ?, resolved_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (status_str, decision_clean, feedback, existing[0]),
                )
            else:
                approval_id = str(uuid.uuid4())
                c.execute(
                    "INSERT INTO workflow_approvals (id, run_id, crew_id, node_id, status, decision, feedback, created_at, resolved_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)",
                    (approval_id, run_id, crew_id, node_id, status_str, decision_clean, feedback),
                )

        memory_db.update_workflow_node_status(
            crew_id,
            node_id,
            node_status_str,
            result_text,
            node_type="approval",
            run_id=run_id,
        )
        return True
    except Exception as e:
        logger.error(f"[Harness] Failed to process approval decision for node {node_id}: {e}")
        return False


def resume_after_approval(
    crew_id: str,
    run_id: str,
    node_id: str,
    decision: str,
    feedback: Optional[str] = None,
) -> bool:
    """
    Handles human-in-the-loop approval decision:
    - If APPROVED: records decision, marks node done, publishes SSE, and resumes workflow execution.
    - If REJECTED: records decision, marks node rejected, aborts downstream nodes in DB, publishes SSE, and marks workflow aborted.
    """
    decision_clean = (decision or "").strip().upper()
    if decision_clean not in ("APPROVED", "REJECTED"):
        return False

    wf = memory_db.get_workflow(crew_id)
    if not wf:
        logger.warning(f"[Harness] Workflow '{crew_id}' not found for resume_after_approval")
        return False

    tasks = json.loads(wf["tasks"]) if isinstance(wf["tasks"], str) else wf["tasks"]
    edges = json.loads(wf["edges"]) if isinstance(wf["edges"], str) else wf["edges"]

    if not any(t.get("id") == node_id for t in tasks):
        logger.warning(f"[Harness] Node '{node_id}' not found in workflow '{crew_id}'")
        return False

    ok = process_approval_decision(crew_id, run_id, node_id, decision_clean, feedback)
    if not ok:
        return False

    adj_out = {t["id"]: [] for t in tasks}
    for e in edges:
        f = e.get("from_node", e.get("from"))
        t = e.get("to_node", e.get("to"))
        if f in adj_out:
            adj_out[f].append(t)

    descendants = set()
    queue = list(adj_out.get(node_id, []))
    while queue:
        curr = queue.pop(0)
        if curr not in descendants:
            descendants.add(curr)
            queue.extend(adj_out.get(curr, []))

    if decision_clean == "APPROVED":
        try:
            workflow_broadcaster.publish_sync(
                run_id,
                "node_status_change",
                {
                    "node_id": node_id,
                    "status": "done",
                    "decision": "APPROVED",
                    "feedback": feedback,
                },
            )
        except Exception as sse_err:
            logger.debug(f"[SSE] Publish node approval error: {sse_err}")

        _engine_attr("dispatch_workflow_layer", dispatch_workflow_layer)(
            crew_id, tasks, edges, run_id=run_id, is_resume=True
        )
        return True

    with memory_db.connection_scope() as conn:
        c = conn.cursor()
        for desc_id in descendants:
            c.execute(
                "INSERT OR REPLACE INTO workflow_node_results "
                "(crew_id, node_id, run_id, status, result, updated_at) "
                "VALUES (?, ?, ?, 'aborted', ?, CURRENT_TIMESTAMP)",
                (crew_id, desc_id, run_id, f"Aborted: upstream approval node '{node_id}' was rejected"),
            )

    try:
        workflow_broadcaster.publish_sync(
            run_id,
            "node_status_change",
            {
                "node_id": node_id,
                "status": "rejected",
                "decision": "REJECTED",
                "feedback": feedback,
            },
        )
        for desc_id in descendants:
            workflow_broadcaster.publish_sync(
                run_id,
                "node_status_change",
                {
                    "node_id": desc_id,
                    "status": "aborted",
                    "reason": f"upstream approval node '{node_id}' was rejected",
                },
            )
        workflow_broadcaster.publish_sync(
            run_id,
            "workflow_finished",
            {"crew_id": crew_id, "run_id": run_id, "status": "aborted"},
        )
    except Exception as sse_err:
        logger.debug(f"[SSE] Publish rejection error: {sse_err}")

    try:
        memory_db.update_cron_run_status(run_id, "aborted")
    except Exception as cron_err:
        logger.debug(f"[Harness] Failed updating cron run status to aborted: {cron_err}")

    return True
