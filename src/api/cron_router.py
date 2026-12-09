from __future__ import annotations
import os
import json
import logging
from typing import Optional, List
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel

from src.memory.db import memory_db
from src.agents.scheduler import load_cron_tasks, _execute_cron_job, cancel_cron_task
from src.utils.text_utils import parse_llm_json

logger = logging.getLogger(__name__)

cron_router = APIRouter(tags=["Cron"])


class CronCreateRequest(BaseModel):
    cron_expression: Optional[str] = "0 9 * * *"
    title: str
    description: str = ""
    script_path: Optional[str] = None
    skills: Optional[str] = None
    deliver_to: str = "Local"
    agent_profile: Optional[str] = None  # Agent profile to inherit execution config from
    no_agent: bool = False
    max_runs: Optional[int] = None
    schedule_kind: str = "cron"  # 'cron', 'interval', 'once'
    schedule_interval_minutes: Optional[int] = None
    schedule_run_at: Optional[str] = None


class CronToggleRequest(BaseModel):
    status: str


class CronGenerateRequest(BaseModel):
    prompt: str


@cron_router.get("/cron")
async def get_cron_tasks():
    try:
        tasks = memory_db.get_all_cron_tasks()
        return {"tasks": tasks}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@cron_router.post("/cron")
async def create_cron_endpoint(req: CronCreateRequest):
    try:
        task_id = memory_db.add_cron_task(
            cron_expression=req.cron_expression or "0 9 * * *",
            title=req.title,
            description=req.description,
            script_path=req.script_path,
            skills=req.skills,
            deliver_to=req.deliver_to,
            agent_profile=req.agent_profile,
            no_agent=req.no_agent,
            max_runs=req.max_runs,
            schedule_kind=req.schedule_kind,
            schedule_interval_minutes=req.schedule_interval_minutes,
            schedule_run_at=req.schedule_run_at
        )
        
        # Reload scheduler
        load_cron_tasks()
        
        return {"status": "ok", "id": task_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@cron_router.put("/cron/{id}")
async def update_cron_endpoint(id: int, req: CronCreateRequest):
    try:
        success = memory_db.update_cron_task(
            task_id=id,
            cron_expression=req.cron_expression or "0 9 * * *",
            title=req.title,
            description=req.description,
            script_path=req.script_path,
            skills=",".join(req.skills) if isinstance(req.skills, list) else req.skills or "",
            deliver_to=req.deliver_to,
            agent_profile=req.agent_profile,
            no_agent=req.no_agent,
            max_runs=req.max_runs,
            schedule_kind=req.schedule_kind,
            schedule_interval_minutes=req.schedule_interval_minutes,
            schedule_run_at=req.schedule_run_at
        )
        if not success:
            raise HTTPException(status_code=404, detail="Cron task not found")
            
        # Stop currently running jobs & cancel in-memory event
        cancel_cron_task(id)
        memory_db.cancel_running_cron_runs(id)
            
        load_cron_tasks()
        
        return {"status": "ok", "task_id": id}
    except Exception as e:
        logger.error(f"Error updating cron task: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@cron_router.post("/cron/{id}/toggle")
async def toggle_cron_endpoint(id: int, req: CronToggleRequest):
    try:
        memory_db.update_cron_task_status(id, req.status)
        
        if req.status == 'disabled':
            cancel_cron_task(id)
            memory_db.cancel_running_cron_runs(id)
        
        load_cron_tasks()
        
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@cron_router.delete("/cron/{id}")
async def delete_cron_endpoint(id: int):
    try:
        cancel_cron_task(id)
        memory_db.delete_cron_task(id)
        
        load_cron_tasks()
        
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@cron_router.post("/cron/generate")
async def generate_cron_from_prompt(req: CronGenerateRequest):
    """Use LLM to parse a natural-language description and auto-create a cron task."""
    try:
        from src.api.llm import get_llm

        llm = get_llm(0)

        system_prompt = (
            "You are a cron job configuration assistant. "
            "Given a user's natural-language description of a scheduled task, "
            "output ONLY a valid JSON object (no markdown, no prose) with these fields:\n"
            "  title        - short job name (max 60 chars)\n"
            "  cron_expression - standard 5-field cron (e.g. '0 9 * * 1-5' for Mon-Fri 9 AM)\n"
            "  description  - detailed task description the AI agent will follow\n"
            "  deliver_to   - one of: Local, Telegram, Discord, Slack, Zalo OA, Zalo Cá Nhân\n\n"
            "Rules:\n"
            "- In the 'description' field, DO NOT include the schedule time or the delivery method. ONLY describe the core task (e.g. 'Tìm 5 tin tức AI mới nhất' instead of 'Mỗi sáng 8h tìm 5 tin tức AI và gửi Telegram').\n"
            "- If deliver_to is not mentioned, use 'Local'.\n"
            "- Infer a sensible cron schedule from words like 'every day', 'every Monday', 'hourly', etc.\n"
            "- If schedule is ambiguous, default to '0 9 * * *' (daily 9 AM).\n"
            "- Output ONLY the JSON object, nothing else."
        )

        messages = [("system", system_prompt), ("human", req.prompt)]
        response = llm.invoke(messages)
        raw = response.content if hasattr(response, "content") else str(response)
        parsed = parse_llm_json(raw, default={})

        title = str(parsed.get("title", "Auto Job")).strip()[:80]
        cron_expression = str(parsed.get("cron_expression", "0 9 * * *")).strip()
        description = str(parsed.get("description", req.prompt)).strip()
        deliver_to = str(parsed.get("deliver_to", "Local")).strip()

        task_id = memory_db.add_cron_task(
            cron_expression=cron_expression,
            title=title,
            description=description,
            deliver_to=deliver_to,
        )

        load_cron_tasks()

        return {
            "status": "ok",
            "task_id": task_id,
            "title": title,
            "cron_expression": cron_expression,
            "description": description,
            "deliver_to": deliver_to,
        }
    except Exception as e:
        logger.error(f"Error generating cron task from prompt: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@cron_router.post("/cron/{id}/trigger")
async def trigger_cron_endpoint(id: int, background_tasks: BackgroundTasks):
    try:
        # Find the cron task to execute manually
        tasks = memory_db.get_all_cron_tasks()
        task = next((t for t in tasks if t['id'] == id), None)
        if not task:
            raise HTTPException(status_code=404, detail="Cron task not found")

        # Check if there is a TRULY running run (not a stale zombie).
        ZOMBIE_THRESHOLD_SECONDS = 600  # 10 minutes
        runs = memory_db.get_cron_runs(cron_task_id=id, limit=20)
        running_run = next((r for r in runs if r['status'] == 'running'), None)
        if running_run:
            created_at_str = running_run.get('created_at', '')
            is_zombie = False
            created_at = None
            if created_at_str:
                for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%dT%H:%M:%S.%fZ', '%Y-%m-%d %H:%M:%S.%f'):
                    try:
                        created_at = datetime.strptime(created_at_str, fmt).replace(tzinfo=timezone.utc)
                        break
                    except (ValueError, TypeError):
                        pass
                if not created_at:
                    try:
                        dt = datetime.fromisoformat(created_at_str.replace("Z", "+00:00"))
                        created_at = dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
                    except (ValueError, TypeError):
                        pass

            if created_at:
                age_seconds = (datetime.now(timezone.utc) - created_at).total_seconds()
                if age_seconds > ZOMBIE_THRESHOLD_SECONDS:
                    is_zombie = True
                    logger.warning(f"Cron {id}: detected zombie run '{running_run['id']}' aged {age_seconds:.0f}s. Cleaning up.")
            else:
                if not created_at_str:
                    is_zombie = True

            cancel_cron_task(id)
            if is_zombie:
                memory_db.cancel_running_cron_runs(id)
            else:
                memory_db.cancel_running_cron_runs(id)
                logger.info(f"Manual trigger for cron {id}: force-stopping active run '{running_run['id']}'.")
                return {"status": "stopped", "message": "Cron job force stopped"}

        background_tasks.add_task(
            _execute_cron_job,
            task['id'],
            task['title'],
            task.get('description', ''),
            task.get('script_path', None),
            task.get('skills', None),
            task.get('deliver_to', 'Local'),
            task.get('agent_profile', None),
            bool(task.get('no_agent', 0))
        )
        return {"status": "ok", "message": "Cron job triggered manually in background"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@cron_router.get("/cron/runs")
async def get_all_cron_runs_endpoint():
    try:
        runs = memory_db.get_cron_runs(limit=100)
        return {"runs": runs}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@cron_router.get("/cron/{id}/runs")
async def get_cron_runs_by_job_endpoint(id: int):
    try:
        runs = memory_db.get_cron_runs(cron_task_id=id, limit=100)
        return {"runs": runs}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@cron_router.delete("/cron/runs/{id}")
async def delete_cron_run_endpoint(id: str):
    try:
        memory_db.delete_cron_run(id)
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@cron_router.get("/cron/result/file")
async def get_cron_result_file_endpoint(path: str):
    try:
        clean_path = path.replace("file://", "").strip().strip("'\"")
        workspace_dir = os.path.abspath(os.getcwd())

        # Security check: Prevent path traversal
        if ".." in clean_path:
            raise HTTPException(status_code=400, detail="Invalid file path")

        from src.api.tools.io_tools import resolve_safe_read_path
        resolved_path = resolve_safe_read_path(clean_path)
        abs_path = os.path.abspath(resolved_path)

        # Security check: Ensure resolved path is strictly within workspace
        if not abs_path.startswith(workspace_dir):
            raise HTTPException(status_code=400, detail="Invalid file path")

        if not os.path.exists(abs_path) or not os.path.isfile(abs_path):
            raise HTTPException(status_code=404, detail="File not found")

        ext = os.path.splitext(abs_path)[1].lower()

        # Handle binary document types (PDF, DOCX, XLSX, PPTX)
        if ext in [".pdf", ".docx", ".xlsx", ".pptx"]:
            # Try fetching parsed content from Poledoc DB first
            try:
                from poledoc.session import SessionLocal
                from poledoc.models import Document
                db = SessionLocal()
                try:
                    doc = db.query(Document).filter(Document.file_path == abs_path).first()
                    if doc and doc.content and doc.content.strip():
                        return {
                            "content": doc.content,
                            "path": abs_path,
                            "filename": os.path.basename(abs_path),
                        }
                finally:
                    db.close()
            except Exception as db_err:
                logger.debug(f"Document DB lookup failed, falling back to MarkItDown: {db_err}")

            # Fallback MarkItDown conversion
            try:
                from markitdown import MarkItDown
                md = MarkItDown()
                res = md.convert(abs_path)
                return {
                    "content": res.text_content,
                    "path": abs_path,
                    "filename": os.path.basename(abs_path),
                }
            except Exception as parse_err:
                logger.error(f"Failed converting document {abs_path}: {parse_err}")
                return {
                    "content": f"Không thể trích xuất văn bản từ tập tin {os.path.basename(abs_path)}",
                    "path": abs_path,
                    "filename": os.path.basename(abs_path),
                }

        with open(abs_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        return {
            "content": content,
            "path": abs_path,
            "filename": os.path.basename(abs_path),
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
