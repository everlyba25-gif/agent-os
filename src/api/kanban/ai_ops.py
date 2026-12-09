from __future__ import annotations

import json
import logging
import os
from typing import Any, Dict, List

from fastapi import APIRouter, Body, HTTPException

from src.utils.text_utils import parse_llm_json
from .helpers import get_task_checklist, save_task_checklist, unblock_downstream_tasks

logger = logging.getLogger(__name__)

ai_ops_router = APIRouter()

WORKSPACE_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def _get_db():
    import src.memory.db as db_module

    return db_module.memory_db


async def _generate_ai_text(prompt: str) -> str:
    """Helper to generate text from LLM with fallback from Poledoc to main LLM client with full fallback chain."""
    try:
        from poledoc.services.llm import llm_service

        return await llm_service.generate_text(prompt)
    except Exception as e:
        logger.info(f"Poledoc LLM unavailable or error: {e}. Falling back to main runner fallback chain.")
        from src.agents.runner import generate_text_with_fallbacks

        return generate_text_with_fallbacks(prompt)


async def _decompose_and_insert_subtasks(db: Any, task_id: int, title: str, description: str) -> List[Dict[str, Any]]:
    dec_prompt = f"""
    Decompose the following task into 3-5 logical, actionable subtasks:
    Title: {title}
    Description: {description}

    Output format: Valid JSON array ONLY, no markdown, no prose:
    [
        {{"title": "Subtask title", "description": "Detailed explanation"}}
    ]
    """
    dec_res = await _generate_ai_text(dec_prompt)
    subtasks = parse_llm_json(dec_res, default=[])
    if not isinstance(subtasks, list):
        raise ValueError("Failed to parse subtasks from AI response")

    created_subtasks: List[Dict[str, Any]] = []
    conn = db.get_connection()
    try:
        cursor = conn.cursor()
        for st in subtasks:
            cursor.execute(
                "INSERT INTO kanban_tasks (parent_id, title, description, status) VALUES (?, ?, ?, 'todo')",
                (task_id, st.get("title"), st.get("description", "")),
            )
            created_subtasks.append({
                "id": cursor.lastrowid,
                "title": st.get("title"),
                "description": st.get("description", ""),
            })
        conn.commit()
    finally:
        conn.close()
    return created_subtasks


@ai_ops_router.post("/tasks/command")
async def handle_kanban_command_api(body: dict):
    command = body.get("command")
    project_id = body.get("project_id")
    phase_id = body.get("phase_id")
    feature_id = body.get("feature_id")
    if not command:
        raise HTTPException(status_code=400, detail="command is required")

    prompt = f"""
    Analyze the following Vietnamese or English command for a Kanban task management board:
    Command: "{command}"

    Convert it into a JSON object with the following structure depending on the action:
    For moving a task: {{"action": "MOVE", "task_id": <int>, "status": "todo" | "ready" | "running" | "blocked" | "done"}}
    For creating a task: {{"action": "CREATE", "title": "<title>", "description": "<description>"}}
    For decomposing a task: {{"action": "DECOMPOSE", "task_id": <int>}}
    For adding a checklist item: {{"action": "CHECKLIST_ADD", "task_id": <int>, "item_text": "<text>"}}
    For toggling a checklist item: {{"action": "CHECKLIST_TOGGLE", "task_id": <int>, "item_index": <int>}}

    Return ONLY valid raw JSON. Do NOT wrap in markdown code blocks.
    """

    response_text = await _generate_ai_text(prompt)
    parsed = parse_llm_json(response_text)
    if not isinstance(parsed, dict):
        raise HTTPException(status_code=500, detail=f"Failed to parse AI response as JSON: {response_text}")

    db = _get_db()
    action = parsed.get("action")

    if action == "CREATE":
        conn = db.get_connection()
        try:
            cursor = conn.cursor()
            if project_id and not feature_id:
                cursor.execute("SELECT category FROM kanban_projects WHERE id = ?", (project_id,))
                prow = cursor.fetchone()
                if prow and prow[0] == "company":
                    if phase_id:
                        cursor.execute(
                            "SELECT id FROM project_features WHERE project_id = ? AND phase_id = ? ORDER BY id ASC LIMIT 1",
                            (project_id, phase_id),
                        )
                    else:
                        cursor.execute(
                            "SELECT id, phase_id FROM project_features WHERE project_id = ? ORDER BY id ASC LIMIT 1",
                            (project_id,),
                        )
                    if frow := cursor.fetchone():
                        feature_id = frow[0]
                        if not phase_id and len(frow) > 1:
                            phase_id = frow[1]

            cursor.execute(
                "INSERT INTO kanban_tasks (title, description, project_id, phase_id, feature_id, status) VALUES (?, ?, ?, ?, ?, 'todo')",
                (parsed.get("title"), parsed.get("description", ""), project_id, phase_id, feature_id),
            )
            parsed["task_id"] = cursor.lastrowid
            conn.commit()
        finally:
            conn.close()

    elif action == "MOVE":
        db.update_task_status(parsed.get("task_id"), parsed.get("status"))

    elif action == "DECOMPOSE":
        task_id = parsed.get("task_id")
        conn = db.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT title, description FROM kanban_tasks WHERE id = ?", (task_id,))
            row = cursor.fetchone()
        finally:
            conn.close()

        if row:
            try:
                created = await _decompose_and_insert_subtasks(db, task_id, row[0], row[1])
                parsed["created_subtasks"] = [st["id"] for st in created]
            except Exception as ex:
                logger.error(f"Failed parsing decomposition in command: {ex}")

    elif action == "CHECKLIST_ADD":
        task_id, item_text = parsed.get("task_id"), parsed.get("item_text")
        if task_id and item_text:
            cl = get_task_checklist(task_id)
            cl.append({"text": item_text, "done": False})
            save_task_checklist(task_id, cl)

    elif action == "CHECKLIST_TOGGLE":
        task_id, item_index = parsed.get("task_id"), parsed.get("item_index")
        if task_id is not None and item_index is not None:
            cl = get_task_checklist(task_id)
            if 0 <= item_index < len(cl):
                cl[item_index]["done"] = not cl[item_index].get("done", False)
                save_task_checklist(task_id, cl)

    return {"status": "ok", "result": parsed}


@ai_ops_router.post("/tasks/{task_id}/decompose")
async def decompose_task_api(task_id: int):
    db = _get_db()
    conn = db.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT title, description FROM kanban_tasks WHERE id = ?", (task_id,))
        row = cursor.fetchone()
    finally:
        conn.close()

    if not row:
        raise HTTPException(status_code=404, detail="Task not found")

    try:
        return {"subtasks": await _decompose_and_insert_subtasks(db, task_id, row[0], row[1])}
    except ValueError as ve:
        raise HTTPException(status_code=500, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse subtasks: {str(e)}")


@ai_ops_router.get("/tasks/{task_id}/suggested-docs")
async def get_suggested_docs_api(task_id: int):
    kanban_proj_name = None
    conn = _get_db().get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT title, description, project_id FROM kanban_tasks WHERE id = ?", (task_id,))
        row = cursor.fetchone()
        if row and row[2]:
            cursor.execute("SELECT name FROM kanban_projects WHERE id = ?", (row[2],))
            if prow := cursor.fetchone():
                kanban_proj_name = prow[0]
    finally:
        conn.close()

    if not row:
        return {"documents": []}

    title, description, project_id = row[0], row[1] or "", row[2]
    search_query = f"{title} {description}".strip()
    try:
        from poledoc.models import Document, Project
        from poledoc.services.llm import llm_service
        from poledoc.session import SessionLocal

        db = SessionLocal()
        try:
            target_proj_ids = [project_id] if project_id else []
            if kanban_proj_name:
                doc_p = db.query(Project).filter(Project.name == kanban_proj_name).first()
                if doc_p and doc_p.id not in target_proj_ids:
                    target_proj_ids.append(doc_p.id)

            if not target_proj_ids:
                return {"documents": []}

            docs = []
            try:
                if search_query:
                    query_embedding = await llm_service.get_embedding(search_query)
                    docs = (
                        db.query(Document)
                        .filter(Document.project_id.in_(target_proj_ids))
                        .order_by(Document.embedding.cosine_distance(query_embedding))
                        .limit(5)
                        .all()
                    )
            except Exception as vec_err:
                logger.warning(f"Vector search failed: {vec_err}. Falling back to list documents.")

            if not docs:
                docs = db.query(Document).filter(Document.project_id.in_(target_proj_ids)).limit(5).all()

            return {"documents": [{"id": d.id, "filename": d.filename, "topic_id": d.topic_id} for d in docs]}
        finally:
            db.close()
    except Exception as e:
        logger.warning(f"Failed to fetch suggested docs due to error: {e}")
        return {"documents": []}


@ai_ops_router.post("/tasks/{task_id}/hand-off")
async def hand_off_task_api(task_id: int, body: dict):
    """Hands off a completed/refined task and triggers downstream orchestrator."""
    db = _get_db()
    task = db.get_task_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    refined_content = body.get("refined_content")
    notes = body.get("notes", "")

    if refined_content is not None:
        if task.get("feature_id"):
            target_dir = os.path.join(
                WORKSPACE_ROOT, "temp", "kanbancorp", str(task.get("project_id") or "general"), f"feature_{task.get('feature_id')}"
            )
        else:
            target_dir = os.path.join(
                WORKSPACE_ROOT, "temp", "kanban", f"project_{task.get('project_id') or 'general'}", f"task_{task_id}"
            )
        os.makedirs(target_dir, exist_ok=True)
        refined_path = os.path.join(target_dir, "user_approved_output.md")
        with open(refined_path, "w", encoding="utf-8") as f:
            f.write(refined_content)
        db.update_task_refinement(task_id, os.path.relpath(refined_path, WORKSPACE_ROOT), notes=notes)

    db.update_task_status(task_id, "done")
    db.add_task_activity(
        task_id=task_id,
        author_id="emp_human",
        author_name="User / Founder",
        activity_type="HAND_OFF",
        content=f"Task handed off to downstream agents. Notes: {notes}" if notes else "Task approved and handed off.",
    )

    unblocked_ids = unblock_downstream_tasks(task_id, project_id=task.get("project_id"))
    if unblocked_ids:
        try:
            from src.agents.orchestrator import trigger_orchestrator
            from src.api.llm import get_llm

            trigger_orchestrator(get_llm)
            logger.info(f"Orchestrator triggered automatically for unblocked tasks: {unblocked_ids}")
        except Exception as e:
            logger.warning(f"Failed to auto-trigger orchestrator after handoff: {e}")

    return {"status": "success", "task_id": task_id, "new_status": "done", "unblocked_task_ids": unblocked_ids}


def _handle_review_fail(db: Any, task_id: int, task: Dict[str, Any], reviewer_id: str, feedback: str) -> Dict[str, Any]:
    target_task_id = task.get("review_target_task_id")
    target_task = db.get_task_by_id(target_task_id) if target_task_id else None
    current_retry = int(task.get("retry_count") or 0) + 1
    max_retries = int(task.get("max_retry_loops") or 3)
    on_fail = task.get("on_fail_action") or "RETRY_TARGET"

    db.add_task_activity(
        task_id=task_id,
        author_id=reviewer_id,
        author_name="QA / Reviewer",
        activity_type="REVIEW_FAIL",
        content=f"⚠️ Kết quả kiểm thử FAIL (Lần {current_retry}/{max_retries}): {feedback}",
    )

    conn = db.get_connection()
    try:
        cursor = conn.cursor()
        if current_retry <= max_retries and target_task_id and target_task:
            cursor.execute("UPDATE kanban_tasks SET retry_count = ? WHERE id = ?", (current_retry, task_id))
            cursor.execute("UPDATE kanban_tasks SET status = 'ready', loop_count = loop_count + 1 WHERE id = ?", (target_task_id,))
            cursor.execute(
                "UPDATE kanban_tasks SET status = 'blocked', blocked_by_task_ids = ? WHERE id = ?",
                (json.dumps([target_task_id]), task_id),
            )
            conn.commit()
            db.add_task_activity(
                task_id=target_task_id,
                author_id=reviewer_id,
                author_name="QA / Reviewer",
                activity_type="REVIEW_FAIL",
                content=f"🔄 Yêu cầu làm lại (Lần {current_retry}/{max_retries}): {feedback}",
            )
            return {
                "status": "success",
                "review_result": "FAIL",
                "action": "RETRY_TARGET",
                "retry_count": current_retry,
                "max_retries": max_retries,
                "target_task_id": target_task_id,
            }

        if on_fail == "ESCALATE_TO_HUMAN" and target_task_id:
            cursor.execute(
                "UPDATE kanban_tasks SET is_human_task = 1, assignee_id = 'emp_human', status = 'ready', title = '[ESCALATED] ' || title WHERE id = ?",
                (target_task_id,),
            )
            cursor.execute("UPDATE kanban_tasks SET status = 'blocked' WHERE id = ?", (task_id,))
            conn.commit()
            db.add_task_activity(
                task_id=target_task_id,
                author_id=reviewer_id,
                author_name="QA / Reviewer",
                activity_type="ESCALATE",
                content=f"🚨 Đã vượt quá {max_retries} lần thử lại. Đã chuyển giao công việc cho Human can thiệp!",
            )
            return {
                "status": "success",
                "review_result": "FAIL",
                "action": "ESCALATE_TO_HUMAN",
                "retry_count": current_retry,
                "target_task_id": target_task_id,
            }

        cursor.execute("UPDATE kanban_tasks SET status = 'blocked' WHERE id IN (?, ?)", (task_id, target_task_id or task_id))
        conn.commit()
        return {
            "status": "success",
            "review_result": "FAIL",
            "action": "BLOCK_AND_NOTIFY",
            "retry_count": current_retry,
        }
    finally:
        conn.close()


@ai_ops_router.post("/tasks/{task_id}/review")
async def review_kanban_task_api(task_id: int, body: dict):
    """Submits a review result (PASS / FAIL) for a Reviewer task."""
    db = _get_db()
    task = db.get_task_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    result = str(body.get("result", "PASS")).upper()
    feedback = str(body.get("feedback", "")).strip()
    reviewer_id = str(body.get("reviewer_id", task.get("assignee_id") or "emp_qa"))

    if result != "PASS":
        return _handle_review_fail(db, task_id, task, reviewer_id, feedback)

    db.update_task_status(task_id, "done")
    db.add_task_activity(
        task_id=task_id,
        author_id=reviewer_id,
        author_name="QA / Reviewer",
        activity_type="REVIEW_PASS",
        content=f"✅ Kết quả kiểm thử PASS: {feedback}" if feedback else "✅ Kết quả kiểm thử PASS.",
    )
    if target_task_id := task.get("review_target_task_id"):
        db.add_task_activity(
            task_id=target_task_id,
            author_id=reviewer_id,
            author_name="QA / Reviewer",
            activity_type="REVIEW_PASS",
            content=f"✅ Kiểm thử đã được chấp thuận: {feedback}" if feedback else "✅ Kiểm thử PASS.",
        )

    return {
        "status": "success",
        "review_result": "PASS",
        "task_id": task_id,
        "unblocked_task_ids": unblock_downstream_tasks(task_id, task.get("project_id")),
    }


@ai_ops_router.post("/features/{feature_id}/ai-decompose")
async def ai_decompose_feature(feature_id: int):
    """Decomposes a feature into structured staged tasks using Chief of Staff and Bot Templates."""
    conn = _get_db().get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, project_id, phase_id, name, description FROM project_features WHERE id = ?", (feature_id,))
        feat = cursor.fetchone()
        if not feat:
            raise HTTPException(status_code=404, detail=f"Feature {feature_id} not found")
        feat_data = dict(zip([d[0] for d in cursor.description], feat))
    finally:
        conn.close()

    from src.agents.bot_templates.registry import BotTemplateRegistry
    from src.agents.collaboration.chief_of_staff import ChiefOfStaffOrchestrator

    templates = BotTemplateRegistry().get_all_templates() or [
        {"id": "senior_developer", "name": "Senior Developer", "responsibilities": ["backend code", "implementation"], "non_goals": ["audit"]},
        {"id": "qa_security_reviewer", "name": "QA Reviewer", "responsibilities": ["audit", "testing"], "non_goals": ["write code"]},
        {"id": "figma_bro", "name": "Figma Bro", "responsibilities": ["ui", "css"], "non_goals": []},
        {"id": "writing_bot", "name": "Writing Bot", "responsibilities": ["docs"], "non_goals": []},
    ]

    staged_tasks = ChiefOfStaffOrchestrator(crew_id=f"feat_{feature_id}").decompose_goal(
        feat_data.get("name", "New Feature"), templates
    )
    return {"staged_tasks": staged_tasks}


@ai_ops_router.post("/features/{feature_id}/commit-tasks")
async def commit_feature_tasks(feature_id: int, payload: Dict[str, Any] = Body(...)):
    """Commits human-approved/edited staged tasks into kanban_tasks table."""
    tasks = payload.get("tasks", [])
    if not tasks:
        return {"status": "success", "tasks_created_count": 0}

    conn = _get_db().get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, project_id, phase_id FROM project_features WHERE id = ?", (feature_id,))
        feat = cursor.fetchone()
        if not feat:
            raise HTTPException(status_code=404, detail=f"Feature {feature_id} not found")
        project_id, phase_id = feat[1], feat[2]

        for idx, t in enumerate(tasks):
            cursor.execute(
                """
                INSERT INTO kanban_tasks (
                    project_id, phase_id, feature_id, title, description,
                    status, assigned_agent, node_type, input_artifact_paths,
                    output_artifact_path, order_index
                ) VALUES (?, ?, ?, ?, ?, 'todo', ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    phase_id,
                    feature_id,
                    t.get("title", f"Task {idx + 1}"),
                    t.get("description", ""),
                    t.get("assigned_template_id", "senior_developer"),
                    t.get("node_type", "WORKER"),
                    json.dumps(t.get("input_artifacts", [])),
                    t.get("output_artifact_path"),
                    t.get("order", idx + 1),
                ),
            )
        conn.commit()
        return {"status": "success", "tasks_created_count": len(tasks)}
    finally:
        conn.close()
