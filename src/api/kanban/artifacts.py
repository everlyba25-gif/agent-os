from __future__ import annotations
import os
import json
import logging
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Body, UploadFile, File, Form, Query
from pydantic import BaseModel

logger = logging.getLogger(__name__)

artifacts_router = APIRouter()

def _get_db():
    import src.memory.db as db_module
    return db_module.memory_db

WORKSPACE_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


class CreateFilePayload(BaseModel):
    file_name: str
    content: str
    target: Optional[str] = "output"


@artifacts_router.get("/read-file")
async def read_agent_file(path: str, task_id: Optional[int] = None):
    """Read a file written by an agent. Only allows files within the workspace."""
    filename = os.path.basename(path)
    abs_path = None
    
    # 1. Try to resolve using task_id if provided
    if task_id:
        # A. Query checkpoints first for exact registered path
        try:
            conn = _get_db().get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT file_path FROM session_checkpoints WHERE session_id = ? AND file_path LIKE ?",
                    (f"kanban_{task_id}", f"%{filename}")
                )
                row = cursor.fetchone()
                if row and row[0]:
                    test_path = os.path.abspath(os.path.join(WORKSPACE_ROOT, row[0]))
                    if os.path.isfile(test_path):
                        abs_path = test_path
            finally:
                conn.close()
        except Exception as _exc:
            logger.debug(f"Suppressed exception in artifacts.py: {_exc}")
            
        # B. Fallback to standard kanban & kanbancorp naming conventions
        if not abs_path:
            try:
                conn = _get_db().get_connection()
                try:
                    cursor = conn.cursor()
                    cursor.execute(
                        "SELECT project_id, feature_id FROM kanban_tasks WHERE id = ?",
                        (task_id,)
                    )
                    trow = cursor.fetchone()
                    if trow:
                        project_id, feature_id = trow[0], trow[1]
                        test_paths = []
                        if feature_id:
                            test_paths.append(os.path.join(WORKSPACE_ROOT, "temp", "kanbancorp", str(project_id), f"feature_{feature_id}", filename))
                            test_paths.append(os.path.join(WORKSPACE_ROOT, "temp", "kanbancorp", str(project_id), f"feature_{feature_id}", "inputs", filename))
                        test_paths.append(os.path.join(WORKSPACE_ROOT, "temp", "kanban", str(project_id), f"task_{task_id}", filename))
                        test_paths.append(os.path.join(WORKSPACE_ROOT, "temp", "kanban", str(project_id), f"task_{task_id}", "inputs", filename))
                        
                        for tp in test_paths:
                            if os.path.isfile(tp):
                                abs_path = os.path.abspath(tp)
                                break
                finally:
                    conn.close()
            except Exception as _exc:
                logger.debug(f"Suppressed exception in artifacts.py: {_exc}")
                
    # 2. General fallback resolution (Targeted search only within relevant directories, avoiding full disk tree walk)
    if not abs_path:
        if not os.path.isabs(path):
            test_path = os.path.join(WORKSPACE_ROOT, path)
            if os.path.isfile(test_path):
                abs_path = test_path
        else:
            abs_path = os.path.abspath(path)
            
    if not abs_path or not abs_path.startswith(WORKSPACE_ROOT):
        raise HTTPException(status_code=403, detail="Access denied")
    if not os.path.isfile(abs_path):
        raise HTTPException(status_code=404, detail=f"File not found: {path}")
    try:
        with open(abs_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        return {"content": content, "path": path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@artifacts_router.post("/save-file")
async def save_agent_file(body: dict = Body(...)):
    """Save content back to an agent file in the workspace."""
    path = body.get("path", "").strip()
    content = body.get("content", "")

    if not path:
        raise HTTPException(status_code=400, detail="path is required")

    abs_path = os.path.abspath(os.path.join(WORKSPACE_ROOT, path)) if not os.path.isabs(path) else os.path.abspath(path)

    if not abs_path.startswith(WORKSPACE_ROOT):
        raise HTTPException(status_code=403, detail="Access denied: outside workspace")

    try:
        os.makedirs(os.path.dirname(abs_path), exist_ok=True)
        with open(abs_path, "w", encoding="utf-8") as f:
            f.write(content)
        return {
            "status": "success",
            "path": path,
            "size_bytes": len(content.encode("utf-8"))
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@artifacts_router.get("/tasks/{task_id}/artifacts")
async def get_task_artifacts_api(task_id: int):
    """Retrieve files and deliverables created specifically by or inherited for THIS task."""
    task = _get_db().get_task_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    project_id = task.get("project_id")
    is_human = bool(task.get("is_human_task") or task.get("assignee_id") == "emp_human")
    feature_id = task.get("feature_id")

    files_found = []
    seen_paths = set()

    def add_file_if_exists(rel_or_abs_path: str, inherited: bool = False):
        if not rel_or_abs_path:
            return
        if os.path.isabs(rel_or_abs_path):
            abs_p = rel_or_abs_path
            rel_p = os.path.relpath(abs_p, WORKSPACE_ROOT)
        else:
            abs_p = os.path.join(WORKSPACE_ROOT, rel_or_abs_path)
            rel_p = rel_or_abs_path

        # If not found directly, try resolving in feature directory or task directory
        if not os.path.isfile(abs_p):
            if feature_id and project_id:
                feat_dir = os.path.join(WORKSPACE_ROOT, "temp", "kanbancorp", str(project_id), f"feature_{feature_id}")
                alt_abs = os.path.join(feat_dir, os.path.basename(rel_p))
                if os.path.isfile(alt_abs):
                    abs_p = alt_abs
                    rel_p = os.path.relpath(abs_p, WORKSPACE_ROOT)
            if not os.path.isfile(abs_p) and project_id:
                task_dir = os.path.join(WORKSPACE_ROOT, "temp", "kanban", str(project_id), f"task_{task_id}")
                alt_abs = os.path.join(task_dir, os.path.basename(rel_p))
                if os.path.isfile(alt_abs):
                    abs_p = alt_abs
                    rel_p = os.path.relpath(abs_p, WORKSPACE_ROOT)

        if os.path.isfile(abs_p) and rel_p not in seen_paths:
            seen_paths.add(rel_p)
            fname = os.path.basename(abs_p)
            ext = os.path.splitext(fname)[1].lower().lstrip(".")
            size_b = os.path.getsize(abs_p)
            files_found.append({
                "name": fname,
                "path": rel_p,
                "size_bytes": size_b,
                "type": ext if ext in ["md", "py", "html", "json", "txt", "js", "ts", "csv", "png", "jpg", "pdf", "docx"] else "file",
                "inherited": inherited
            })

    # 1. Output artifact explicitly registered in task
    out_path = task.get("output_artifact_path")
    if out_path:
        add_file_if_exists(out_path)

    # 2. Files created during session checkpoints for this specific task
    try:
        conn = _get_db().get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT file_path FROM session_checkpoints WHERE session_id = ?",
                (f"kanban_{task_id}",)
            )
            for row in cursor.fetchall():
                if row and row[0]:
                    add_file_if_exists(row[0])
        finally:
            conn.close()
    except Exception as _exc:
        logger.debug(f"Suppressed exception in artifacts.py: {_exc}")

    # 3. Look inside the task or feature directory if explicit artifacts are not enough
    if project_id and len(files_found) == 0:
        # Check task-specific directory if any
        task_specific_dir = os.path.join(WORKSPACE_ROOT, "temp", "kanban", str(project_id), f"task_{task_id}")
        if os.path.isdir(task_specific_dir):
            for root, _, filenames in os.walk(task_specific_dir):
                for fname in sorted(filenames):
                    if not fname.startswith("."):
                        add_file_if_exists(os.path.join(root, fname))

        # Check feature directory: temp/kanbancorp/{project_id}/feature_{feature_id}/
        if feature_id and out_path:
            target_feat_path = os.path.join(WORKSPACE_ROOT, out_path)
            if os.path.isdir(target_feat_path):
                for root, _, filenames in os.walk(target_feat_path):
                    for fname in sorted(filenames):
                        if not fname.startswith("."):
                            add_file_if_exists(os.path.join(root, fname))

    # 4. Auto-inherit from input artifacts if output is empty or for Human Tasks
    if len(files_found) == 0:
        input_paths_raw = task.get("input_artifact_paths") or task.get("input_artifact_path")
        if input_paths_raw:
            try:
                if isinstance(input_paths_raw, str):
                    try:
                        parsed = json.loads(input_paths_raw)
                    except Exception:
                        parsed = [input_paths_raw]
                elif isinstance(input_paths_raw, list):
                    parsed = input_paths_raw
                else:
                    parsed = []

                for item in parsed:
                    p = item if isinstance(item, str) else (item.get("resolved_path") or item.get("path") or "")
                    if p:
                        add_file_if_exists(p, inherited=True)
            except Exception as e:
                logger.warning(f"Failed to parse input_artifact_paths for task {task_id}: {e}")

    text_deliverable = task.get("result") or task.get("description") or ""

    return {
        "task_id": task_id,
        "has_files": len(files_found) > 0,
        "files": files_found,
        "text_deliverable": text_deliverable,
        "is_human_task": is_human,
        "node_type": task.get("node_type", "WORKER")
    }


@artifacts_router.post("/tasks/{task_id}/upload_artifact")
async def upload_task_artifact_api(
    task_id: int,
    file: UploadFile = File(...),
    target: str = Form("output")
):
    """Upload a file directly into the task's input or output directory."""
    task = _get_db().get_task_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    project_id = task.get("project_id") or 0
    feature_id = task.get("feature_id")

    if feature_id:
        dest_dir = os.path.join(WORKSPACE_ROOT, "temp", "kanbancorp", str(project_id), f"feature_{feature_id}", "inputs" if target == "input" else "")
    else:
        dest_dir = os.path.join(WORKSPACE_ROOT, "temp", "kanban", str(project_id), f"task_{task_id}", "inputs" if target == "input" else "")

    os.makedirs(dest_dir, exist_ok=True)
    filename = os.path.basename(file.filename or "uploaded_file")
    dest_path = os.path.join(dest_dir, filename)

    contents = await file.read()
    with open(dest_path, "wb") as f:
        f.write(contents)

    rel_p = os.path.relpath(dest_path, WORKSPACE_ROOT)

    if target == "input":
        conn = _get_db().get_connection()
        try:
            cursor = conn.cursor()
            raw_in = task.get("input_artifact_paths") or "[]"
            try:
                curr_in = json.loads(raw_in) if isinstance(raw_in, str) else raw_in
                if not isinstance(curr_in, list):
                    curr_in = []
            except Exception:
                curr_in = []

            exists = any((item if isinstance(item, str) else item.get("path")) == rel_p for item in curr_in)
            if not exists:
                curr_in.append({"path": rel_p, "name": filename, "type": "input", "size_bytes": len(contents)})
                cursor.execute("UPDATE kanban_tasks SET input_artifact_paths = ? WHERE id = ?", (json.dumps(curr_in), task_id))
                conn.commit()
        finally:
            conn.close()

    return {
        "status": "success",
        "file": {
            "name": filename,
            "path": rel_p,
            "size_bytes": len(contents),
            "type": target
        }
    }


@artifacts_router.post("/tasks/{task_id}/create_file")
async def create_task_file_api(task_id: int, payload: CreateFilePayload):
    """Create a new text/markdown file in the task's input or output directory."""
    task = _get_db().get_task_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    project_id = task.get("project_id") or 0
    feature_id = task.get("feature_id")
    target = payload.target or "output"
    filename = os.path.basename(payload.file_name.strip())
    if not filename:
        raise HTTPException(status_code=400, detail="file_name is required")

    if feature_id:
        dest_dir = os.path.join(WORKSPACE_ROOT, "temp", "kanbancorp", str(project_id), f"feature_{feature_id}", "inputs" if target == "input" else "")
    else:
        dest_dir = os.path.join(WORKSPACE_ROOT, "temp", "kanban", str(project_id), f"task_{task_id}", "inputs" if target == "input" else "")

    os.makedirs(dest_dir, exist_ok=True)
    dest_path = os.path.join(dest_dir, filename)

    with open(dest_path, "w", encoding="utf-8") as f:
        f.write(payload.content)

    rel_p = os.path.relpath(dest_path, WORKSPACE_ROOT)

    if target == "input":
        conn = _get_db().get_connection()
        try:
            cursor = conn.cursor()
            raw_in = task.get("input_artifact_paths") or "[]"
            try:
                curr_in = json.loads(raw_in) if isinstance(raw_in, str) else raw_in
                if not isinstance(curr_in, list):
                    curr_in = []
            except Exception:
                curr_in = []

            exists = any((item if isinstance(item, str) else item.get("path")) == rel_p for item in curr_in)
            if not exists:
                curr_in.append({"path": rel_p, "name": filename, "type": "input", "size_bytes": len(payload.content.encode('utf-8'))})
                cursor.execute("UPDATE kanban_tasks SET input_artifact_paths = ? WHERE id = ?", (json.dumps(curr_in), task_id))
                conn.commit()
        finally:
            conn.close()

    return {
        "status": "success",
        "file": {
            "name": filename,
            "path": rel_p,
            "size_bytes": len(payload.content.encode('utf-8')),
            "type": target
        }
    }


@artifacts_router.post("/tasks/{task_id}/reset_outputs_from_inputs")
async def reset_outputs_from_inputs_api(task_id: int):
    """Method B safety net: Reset/Copy all input files back to the task's output directory."""
    task = _get_db().get_task_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    project_id = task.get("project_id") or 0
    feature_id = task.get("feature_id")

    if feature_id:
        out_dir = os.path.join(WORKSPACE_ROOT, "temp", "kanbancorp", str(project_id), f"feature_{feature_id}")
    else:
        out_dir = os.path.join(WORKSPACE_ROOT, "temp", "kanban", str(project_id), f"task_{task_id}")

    os.makedirs(out_dir, exist_ok=True)

    input_paths_raw = task.get("input_artifact_paths") or task.get("input_artifact_path")
    copied_files = []
    if input_paths_raw:
        try:
            if isinstance(input_paths_raw, str):
                try:
                    parsed = json.loads(input_paths_raw)
                except Exception:
                    parsed = [input_paths_raw]
            elif isinstance(input_paths_raw, list):
                parsed = input_paths_raw
            else:
                parsed = []

            import shutil
            for item in parsed:
                src_rel = item if isinstance(item, str) else (item.get("resolved_path") or item.get("path") or "")
                if src_rel:
                    src_abs = src_rel if os.path.isabs(src_rel) else os.path.join(WORKSPACE_ROOT, src_rel)
                    if os.path.isfile(src_abs):
                        fname = os.path.basename(src_abs)
                        dst_abs = os.path.join(out_dir, fname)
                        shutil.copy2(src_abs, dst_abs)
                        copied_files.append(fname)
        except Exception as e:
            logger.error(f"Failed to reset outputs from inputs for task {task_id}: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    return {
        "status": "success",
        "message": f"Đã khôi phục {len(copied_files)} file từ đầu vào sang đầu ra.",
        "copied_files": copied_files
    }


@artifacts_router.delete("/tasks/{task_id}/artifacts")
async def delete_task_artifact_api(task_id: int, file_path: str = Query(...), target: str = Query("output")):
    """Delete an artifact file from task input or output."""
    task = _get_db().get_task_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    clean_p = file_path.strip().lstrip("/")
    abs_p = os.path.join(WORKSPACE_ROOT, clean_p) if not os.path.isabs(clean_p) else clean_p

    if os.path.isfile(abs_p):
        try:
            os.remove(abs_p)
        except Exception as e:
            logger.warning(f"Could not remove file {abs_p}: {e}")

    if target == "input":
        conn = _get_db().get_connection()
        try:
            cursor = conn.cursor()
            raw_in = task.get("input_artifact_paths") or "[]"
            try:
                curr_in = json.loads(raw_in) if isinstance(raw_in, str) else raw_in
                if isinstance(curr_in, list):
                    new_in = [item for item in curr_in if (item if isinstance(item, str) else item.get("path")) != clean_p]
                    cursor.execute("UPDATE kanban_tasks SET input_artifact_paths = ? WHERE id = ?", (json.dumps(new_in), task_id))
                    conn.commit()
            except Exception as _exc:
                logger.debug(f"Suppressed exception in artifacts.py: {_exc}")
        finally:
            conn.close()

    return {"status": "success", "deleted": file_path}
