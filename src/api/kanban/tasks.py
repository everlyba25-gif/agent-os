from __future__ import annotations
import json
import logging
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Body

from src.agents.queue import task_event_queue, TaskEvent, TaskEventType
from .helpers import save_task_checklist, unblock_downstream_tasks

logger = logging.getLogger(__name__)

tasks_router = APIRouter()


def _get_db():
    import src.memory.db as db_module
    return db_module.memory_db


@tasks_router.get("/tasks")
async def get_kanban_tasks(
    projectId: Optional[int] = None,
    category: Optional[str] = None,
    phaseId: Optional[int] = None,
    featureId: Optional[int] = None
):
    if projectId is not None or phaseId is not None or featureId is not None:
        tasks = _get_db().get_tasks_by_status(project_id=projectId, phase_id=phaseId, feature_id=featureId)
        return {"tasks": tasks}

    if category:
        conn = _get_db().get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM kanban_projects WHERE category = ?", (category,))
            pids = [r[0] for r in cursor.fetchall()]
        finally:
            conn.close()

        if not pids:
            return {"tasks": []}
        all_tasks = []
        for pid in pids:
            all_tasks.extend(_get_db().get_tasks_by_status(project_id=pid))
        return {"tasks": all_tasks}

    tasks = _get_db().get_tasks_by_status(project_id=projectId)
    return {"tasks": tasks}


@tasks_router.post("/tasks")
async def create_kanban_task_api(body: dict):
    title = body.get("title")
    description = body.get("description", "")
    project_id = body.get("project_id")
    phase_id = body.get("phase_id")
    feature_id = body.get("feature_id")
    assignee_id = body.get("assignee_id", "emp_lead_pm")
    is_human = 1 if (body.get("is_human_task") or assignee_id == "emp_human") else 0
    blocked_by = json.dumps(body.get("blocked_by_task_ids", []))
    input_artifact = body.get("input_artifact_path")
    output_artifact = body.get("output_artifact_path")

    if not title:
        raise HTTPException(status_code=400, detail="title is required")

    conn = _get_db().get_connection()
    try:
        cursor = conn.cursor()

        # Enforce requirement: Tasks in AI Company must belong to a feature
        if project_id:
            cursor.execute("SELECT category FROM kanban_projects WHERE id = ?", (project_id,))
            prow = cursor.fetchone()
            if prow and prow[0] == 'company' and not feature_id:
                # Look for existing feature in project
                cursor.execute("SELECT id, phase_id FROM project_features WHERE project_id = ? ORDER BY id ASC LIMIT 1", (project_id,))
                frow = cursor.fetchone()
                if frow:
                    feature_id = frow[0]
                    if not phase_id:
                        phase_id = frow[1]
                else:
                    # Get or create phase for project
                    if not phase_id:
                        cursor.execute("SELECT id FROM project_phases WHERE project_id = ? ORDER BY order_index ASC LIMIT 1", (project_id,))
                        ph_row = cursor.fetchone()
                        if ph_row:
                            phase_id = ph_row[0]
                        else:
                            cursor.execute(
                                "INSERT INTO project_phases (project_id, name, description, order_index) VALUES (?, 'Giai đoạn 1', 'Giai đoạn mặc định', 1)",
                                (project_id,)
                            )
                            phase_id = cursor.lastrowid

                    cursor.execute(
                        "INSERT INTO project_features (project_id, phase_id, name, description) VALUES (?, ?, 'Chức năng chung', 'Default feature')",
                        (project_id, phase_id)
                    )
                    feature_id = cursor.lastrowid

        cursor.execute('''
            INSERT INTO kanban_tasks (
                title, description, project_id, phase_id, feature_id, assigned_agent,
                assignee_id, is_human_task, blocked_by_task_ids, input_artifact_path,
                output_artifact_path, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'todo')
        ''', (
            title, description, project_id, phase_id, feature_id, assignee_id,
            assignee_id, is_human, blocked_by, input_artifact, output_artifact
        ))
        task_id = cursor.lastrowid
        conn.commit()
    finally:
        conn.close()

    task_event_queue.publish(TaskEvent(
        event_type=TaskEventType.TASK_READY,
        task_id=task_id,
        project_id=project_id,
        feature_id=feature_id,
        payload={"title": title, "status": "todo", "assignee_id": assignee_id}
    ))

    return {
        "id": task_id,
        "title": title,
        "status": "todo",
        "project_id": project_id,
        "phase_id": phase_id,
        "feature_id": feature_id,
        "assignee_id": assignee_id,
        "is_human_task": bool(is_human)
    }


@tasks_router.put("/tasks/{task_id}/status")
async def update_kanban_task_status_api(task_id: int, body: dict):
    status = body.get("status")
    if not status:
        raise HTTPException(status_code=400, detail="status is required")
    _get_db().update_task_status(task_id, status)

    task_event_queue.publish(TaskEvent(
        event_type=TaskEventType.TASK_STATUS_CHANGED,
        task_id=task_id,
        payload={"status": status}
    ))

    # Unblock downstream tasks immediately if marked done
    if status.lower() == "done":
        task = _get_db().get_task_by_id(task_id)
        if task:
            unblock_downstream_tasks(task_id, task.get("project_id"))

    if status.lower() in ["waiting_for_human", "review", "pending_review"]:
        try:
            task = _get_db().get_task_by_id(task_id)
            if task:
                from src.utils.notifications import notify_approval_request
                notify_approval_request(
                    task_id=task_id,
                    project_name=f"Project #{task.get('project_id') or 'General'}",
                    task_title=task.get("title", f"Task #{task_id}"),
                    assignee_name=task.get("assignee_id", "AI Agent"),
                    instruction=task.get("description", ""),
                    artifact_preview=task.get("result", "")
                )
        except Exception as e:
            logger.warning(f"Failed to broadcast approval notification on status update: {e}")

    return {"status": "ok"}


@tasks_router.put("/tasks/{task_id}")
async def update_kanban_task_api(task_id: int, body: dict):
    title = body.get("title", "").strip()
    description = body.get("description", "").strip()
    if not title:
        raise HTTPException(status_code=400, detail="title is required")
    conn = _get_db().get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE kanban_tasks SET title = ?, description = ? WHERE id = ?",
            (title, description, task_id)
        )
        conn.commit()
    finally:
        conn.close()
    return {"status": "ok"}


@tasks_router.put("/tasks/{task_id}/checklist")
async def update_checklist_api(task_id: int, body: dict):
    checklist = body.get("checklist")
    if checklist is None:
        raise HTTPException(status_code=400, detail="checklist is required")
    save_task_checklist(task_id, checklist)
    return {"status": "ok"}


@tasks_router.put("/tasks/{task_id}/autopilot")
async def update_autopilot_api(task_id: int, body: dict):
    autopilot = 1 if body.get("autopilot") else 0
    trigger_now = body.get("trigger_now", True)

    conn = _get_db().get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE kanban_tasks SET autopilot = ? WHERE id = ?",
            (autopilot, task_id)
        )
        conn.commit()
    finally:
        conn.close()

    if autopilot and trigger_now:
        try:
            from src.agents.orchestrator import trigger_orchestrator
            from src.api.llm import get_llm
            trigger_orchestrator(get_llm)
        except Exception as e:
            logger.warning(f"Failed to trigger orchestrator on autopilot: {e}")

    return {"autopilot": autopilot}


@tasks_router.post("/trigger_orchestrator")
async def api_trigger_orchestrator():
    try:
        from src.agents.orchestrator import trigger_orchestrator
        from src.api.llm import get_llm
        trigger_orchestrator(get_llm)
        return {"status": "success"}
    except Exception as e:
        logger.error(f"Failed to trigger orchestrator: {e}")
        return {"status": "error", "message": str(e)}


@tasks_router.post("/tasks/{task_id}/trigger")
async def trigger_single_task_api(task_id: int):
    try:
        conn = _get_db().get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE kanban_tasks SET status = 'ready' WHERE id = ? AND status IN ('todo', 'ready', 'blocked', 'running')",
                (task_id,)
            )
            conn.commit()
        finally:
            conn.close()

        from src.agents.orchestrator import trigger_orchestrator
        from src.api.llm import get_llm
        trigger_orchestrator(get_llm)
        return {"status": "success"}
    except Exception as e:
        logger.error(f"Failed to trigger task {task_id}: {e}")
        return {"status": "error", "message": str(e)}


@tasks_router.put("/tasks/{task_id}/assign_agent")
async def assign_agent_api(task_id: int, body: dict):
    agent_name = body.get("agent_name")
    assignee_id = body.get("assignee_id")
    is_human_task = body.get("is_human_task")

    conn = _get_db().get_connection()
    try:
        cursor = conn.cursor()
        if assignee_id is not None or is_human_task is not None:
            cursor.execute(
                """UPDATE kanban_tasks 
                   SET assigned_agent = ?,
                       assignee_id = COALESCE(?, assignee_id),
                       is_human_task = COALESCE(?, is_human_task)
                   WHERE id = ?""",
                (agent_name if agent_name else None, assignee_id, 1 if is_human_task else (0 if is_human_task is not None else None), task_id)
            )
        else:
            cursor.execute(
                "UPDATE kanban_tasks SET assigned_agent = ? WHERE id = ?",
                (agent_name if agent_name else None, task_id)
            )
        conn.commit()
    finally:
        conn.close()

    return {"status": "success", "assigned_agent": agent_name, "assignee_id": assignee_id, "is_human_task": is_human_task}


@tasks_router.put("/tasks/{task_id}/assign_workflow")
async def assign_workflow_api(task_id: int, body: dict):
    workflow_id = body.get("workflow_id")
    inputs = body.get("inputs", {})
    if not workflow_id:
        raise HTTPException(status_code=400, detail="workflow_id is required")

    assigned_agent = f"workflow:{workflow_id}"
    workflow_inputs = json.dumps(inputs)

    conn = _get_db().get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE kanban_tasks SET assigned_agent = ?, workflow_inputs = ? WHERE id = ?",
            (assigned_agent, workflow_inputs, task_id)
        )
        conn.commit()
    finally:
        conn.close()

    return {"status": "success", "assigned_agent": assigned_agent, "workflow_inputs": inputs}


@tasks_router.get("/tasks/{task_id}/checkpoints")
async def get_task_checkpoints(task_id: int):
    from src.agents.checkpoint_engine import get_task_checkpoints as get_cps
    session_id = f"kanban_{task_id}"
    session_cps = _get_db().get_session_checkpoints(session_id)
    engine_cps = get_cps(task_id)
    return {"checkpoints": engine_cps or session_cps}


@tasks_router.post("/tasks/{task_id}/checkpoints/{checkpoint_id}/rollback")
async def rollback_task_checkpoint_api(task_id: int, checkpoint_id: int):
    """Rewinds a task to a specific checkpoint state and resets status to ready."""
    from src.agents.checkpoint_engine import rewind_task_to_checkpoint
    try:
        res = rewind_task_to_checkpoint(task_id, checkpoint_id)
        return res
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@tasks_router.get("/tasks/{task_id}/activities")
async def get_task_activities_api(task_id: int):
    """Fetch all activity logs, discussion comments, and feedback on a task."""
    activities = _get_db().get_task_activities(task_id)
    return {"activities": activities}


@tasks_router.post("/tasks/{task_id}/activities")
async def add_task_activity_api(task_id: int, body: dict):
    """Add a new comment, QA critique, or evaluation note on a task."""
    content = body.get("content", "").strip()
    if not content:
        raise HTTPException(status_code=400, detail="Activity content is required")
    activity = _get_db().add_task_activity(
        task_id=task_id,
        author_id=body.get("author_id", "emp_human"),
        author_name=body.get("author_name", "User / Founder"),
        activity_type=body.get("activity_type", "COMMENT"),
        content=content,
        metadata=body.get("metadata", {})
    )
    return {"status": "success", "activity": activity}


@tasks_router.post("/tasks/{task_id}/approve")
async def approve_task_api(task_id: int, body: Optional[dict] = None):
    """Direct 1-click Approval endpoint (usable by Web, Telegram Bot, or API)."""
    payload = body or {}
    notes = payload.get("notes", "Phê duyệt trực tiếp qua kênh thông báo / Web.")
    refined_content = payload.get("refined_content")
    
    from .ai_ops import hand_off_task_api
    return await hand_off_task_api(task_id, {"refined_content": refined_content, "notes": notes})
