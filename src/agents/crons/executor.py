from __future__ import annotations
import logging
import os
import sys
import re
import threading
import time
import subprocess
import uuid
import glob
import concurrent.futures
from typing import Optional, Dict, Any, List

from src.memory.db import memory_db as _default_memory_db
from .delivery import _deliver_cron_result
from .service import (
    active_cron_cancels,
    _cron_semaphore,
    _running_job_ids,
    _running_lock,
    _default_execution_timeout,
    get_scheduler,
    _get_db,
)

logger = logging.getLogger(__name__)


def _execute_cron_job(
    task_id: int, 
    title: str, 
    description: str, 
    script_path: str = None, 
    skills: str = None, 
    deliver_to: str = "Local", 
    agent_profile: str = None,
    no_agent: bool = False
):
    """
    Main executor for cron tasks.
    Enforces in-process concurrency limits, dedup lock, timeout monitoring,
    no_agent script mode with proper python interpreter, and auto-disable upon max_runs completion.
    """
    # 1. In-process dedup check
    with _running_lock:
        if task_id in _running_job_ids:
            logger.warning(f"Cron Task {task_id} ('{title}') is already executing in this process. Skipping duplicate run.")
            return
        _running_job_ids.add(task_id)

    # 2. Acquire concurrency semaphore
    _cron_semaphore.acquire()

    # 3. Register in-memory cancel event
    cancel_evt = threading.Event()
    active_cron_cancels[task_id] = cancel_evt

    from src.agents.harness import execution_subfolder
    cron_subfolder = f"crons/cron_{task_id}"
    token = execution_subfolder.set(cron_subfolder)
    
    db = _get_db()
    run_id = f"run_{uuid.uuid4().hex[:8]}"
    db.add_cron_run(run_id, task_id, "running")
    db.append_cron_run_log(run_id, f"[INFO] Starting Cron Job: {title} (Mode: {'Script-only' if no_agent else 'AI Agent'})")
    
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    temp_root = os.path.join(project_root, "temp")
    subfolder_dir = os.path.join(temp_root, cron_subfolder)
    os.makedirs(subfolder_dir, exist_ok=True)
    
    run_start_timestamp = time.time()
    _scheduler_instance = get_scheduler()

    try:
        # Check cancellation before starting
        if cancel_evt.is_set():
            raise InterruptedError("Run cancelled before execution started.")

        # =========================================================================
        # CASE A: no_agent = True (Pure Script Mode — No LLM invocation)
        # =========================================================================
        if no_agent:
            if not script_path or not os.path.exists(script_path):
                err = f"[ERROR] no_agent=True requires a valid script_path, but '{script_path}' was not found."
                logger.error(err)
                db.append_cron_run_log(run_id, err)
                db.update_cron_run_status(run_id, "error")
                return

            db.append_cron_run_log(run_id, f"[INFO] Executing script: {script_path}")
            cmd = [sys.executable, script_path] if script_path.endswith(".py") else ["bash", script_path]
            
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120, cwd=project_root)
            stdout = proc.stdout.strip()
            stderr = proc.stderr.strip()

            if stdout.startswith("[SILENT]"):
                db.append_cron_run_log(run_id, f"[INFO] Execution suppressed by [SILENT]")
                db.update_cron_run_status(run_id, "success")
                return

            if proc.returncode != 0:
                err_msg = f"[ERROR] Script exited with code {proc.returncode}:\n{stderr or stdout}"
                db.append_cron_run_log(run_id, err_msg)
                db.update_cron_run_status(run_id, "error")
                return

            # Script succeeded
            db.append_cron_run_log(run_id, f"[SCRIPT SUCCESS] Script executed successfully.\nOutput:\n{stdout}")
            out_file = os.path.join(subfolder_dir, f"script_result_{int(time.time())}.md")
            with open(out_file, "w", encoding="utf-8") as f:
                f.write(f"# {title}\n\n{stdout}")

            _deliver_cron_result(task_id, title, run_id, stdout, out_file, deliver_to)
            db.update_cron_run_status(run_id, "success")
            return

        # =========================================================================
        # CASE B: no_agent = False (AI Agent Execution Mode with LLM)
        # =========================================================================
        final_description = description

        # 1. Run pre-processing script if configured
        if script_path and os.path.exists(script_path):
            db.append_cron_run_log(run_id, f"[INFO] Executing pre-processing script: {script_path}")
            try:
                cmd = [sys.executable, script_path] if script_path.endswith(".py") else ["bash", script_path]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=60, cwd=project_root)
                stdout = result.stdout.strip()
                stderr = result.stderr.strip()

                if stdout.startswith("[SILENT]"):
                    db.append_cron_run_log(run_id, f"[INFO] Workflow execution suppressed by [SILENT]")
                    db.update_cron_run_status(run_id, "success")
                    return
                    
                if stdout:
                    final_description += f"\n\n=== Script Pre-processing Output ===\n{stdout}"
                    db.append_cron_run_log(run_id, f"[SCRIPT OUT] {stdout}")
                if stderr:
                    db.append_cron_run_log(run_id, f"[SCRIPT ERR] {stderr}")
            except Exception as e:
                error_msg = f"[ERROR] Pre-processing script failed: {e}"
                logger.error(error_msg)
                db.append_cron_run_log(run_id, error_msg)
                final_description += f"\n\n{error_msg}"

        db.append_cron_run_log(run_id, f"[INFO] Invoking AI Agent for task...")

        last_activity = [time.time()]

        # Inner runner function to execute with timeout monitoring
        def _run_ai_pipeline():
            sub_token = execution_subfolder.set(cron_subfolder)
            try:
                from src.api.llm import get_llm, FALLBACK_CONFIGS, is_provider_cooling_down, mark_provider_failed
                from langchain_core.prompts import ChatPromptTemplate
                from langchain.callbacks.base import BaseCallbackHandler
                from src.api.prompt_builder import build_system_prompt

                class CronAgentCallback(BaseCallbackHandler):
                    def check_abort(self):
                        if cancel_evt.is_set():
                            raise InterruptedError("Run aborted by user.")
                        active_db = _get_db()
                        run = active_db.get_cron_run_by_id(run_id)
                        if run and (run.get("status") in ("aborted", "stopped")):
                            cancel_evt.set()
                            raise InterruptedError("Run aborted by user.")

                    def on_llm_start(self, *args, **kwargs):
                        last_activity[0] = time.time()
                        self.check_abort()

                    def on_llm_new_token(self, *args, **kwargs):
                        last_activity[0] = time.time()

                    def on_agent_action(self, action, **kwargs):
                        last_activity[0] = time.time()
                        self.check_abort()
                        tool_name = action.tool
                        tool_input = str(action.tool_input)
                        if len(tool_input) > 50:
                            tool_input = tool_input[:50].replace('\n', ' ') + "..."
                        _get_db().append_cron_run_log(run_id, f"[INFO] 🔧 Gọi: `{tool_name}` (Tham số: {tool_input})")

                    def on_tool_end(self, output, **kwargs):
                        last_activity[0] = time.time()
                        self.check_abort()
                        out_str = str(output)
                        _get_db().append_cron_run_log(run_id, f"[INFO] ✅ Xong (nhận {len(out_str)} ký tự)")

                from src.skills.manager import load_preloaded_skills
                preloaded_skills_content = load_preloaded_skills(skills)

                base_prompt = build_system_prompt(f"cron_{task_id}", platform="cron", model=None)
                cron_subfolder_instruction = (
                    f"\n\nCRITICAL SUBDIRECTORY & FILE VARIABLE RULE: Cron Task ID is '{cron_subfolder}'.\n"
                    f"All temporary files generated by this cron job MUST be saved inside 'temp/{cron_subfolder}/<filename>'.\n"
                    f"To avoid overwriting existing files, you MUST append a random string or timestamp to any temporary filenames you create (unless a specific name was explicitly requested by the user).\n"
                    f"CRITICAL OUTPUT RULE: You MUST write your FINAL REPORT or result text directly into your final response message. Do NOT assume it is saved automatically or delivered via file. The system will deliver your final message text to the user."
                )
                sys_prompt = base_prompt + cron_subfolder_instruction + preloaded_skills_content
                from langchain_core.messages import SystemMessage

                prompt = ChatPromptTemplate.from_messages([
                    SystemMessage(content=sys_prompt + f"\n\nTask: {title}\nDescription: {final_description}"),
                    ("placeholder", "{chat_history}"),
                    ("human", "{input}"),
                    ("placeholder", "{agent_scratchpad}"),
                ])

                from src.agents.harness import PROFILE_CRON
                from src.agents.runner import execute_runner_with_fallbacks

                prof_name = agent_profile if agent_profile else "cron"

                def _on_fallback(idx: int, err: Optional[Exception]):
                    if err is None:
                        _get_db().append_cron_run_log(run_id, f"[WARNING] Chuyển sang LLM dự phòng (fallback {idx})")
                    else:
                        _get_db().append_cron_run_log(run_id, f"[ERROR] Lỗi thực thi Agent (config {idx}): {str(err)}")

                result = execute_runner_with_fallbacks(
                    prompt=prompt,
                    config=PROFILE_CRON,
                    input_text=f"Execute this scheduled task: {title}. {final_description}",
                    chat_history=[],
                    callbacks=[CronAgentCallback()],
                    session_id=f"cron_{task_id}_{run_id[:8]}",
                    profile_name=prof_name,
                    is_async=False,
                    on_fallback=_on_fallback
                )
                return result["output"]
            finally:
                execution_subfolder.reset(sub_token)

        # Execute AI pipeline with dynamic heartbeat watchdog via global executor
        import contextvars
        from src.utils.executor import get_executor
        ctx = contextvars.copy_context()
        future = get_executor().submit(ctx.run, _run_ai_pipeline)
        
        start_time = time.time()
        inactivity_timeout = float(os.getenv("CRON_INACTIVITY_TIMEOUT", "180"))  # 3 mins without any progress
        max_total_timeout = _default_execution_timeout * 2  # 20 mins absolute ceiling
        ai_message = None

        while True:
            if cancel_evt.is_set():
                raise InterruptedError("Run aborted by user.")

            try:
                ai_message = future.result(timeout=2.0)
                break
            except concurrent.futures.TimeoutError:
                now = time.time()
                elapsed = now - start_time
                inactive_elapsed = now - last_activity[0]

                # Inactivity watchdog (no tool calls, no progress)
                if inactive_elapsed > inactivity_timeout and elapsed > _default_execution_timeout:
                    err_msg = f"[ERROR] Inactivity timeout: task was inactive for {inactive_elapsed:.0f}s (total elapsed {elapsed:.0f}s, limit {_default_execution_timeout:.0f}s)."
                    logger.error(f"Cron Task {task_id}: {err_msg}")
                    db.append_cron_run_log(run_id, err_msg)
                    db.update_cron_run_status(run_id, "error")
                    is_dis = db.increment_cron_failure(task_id, err_msg)
                    if is_dis and _scheduler_instance and _scheduler_instance.get_job(f"cron_{task_id}"):
                        _scheduler_instance.remove_job(f"cron_{task_id}")
                    return

                # Hard upper bound protection
                if elapsed > max_total_timeout:
                    err_msg = f"[ERROR] Absolute execution timeout: task exceeded {max_total_timeout:.0f}s limit."
                    logger.error(f"Cron Task {task_id}: {err_msg}")
                    db.append_cron_run_log(run_id, err_msg)
                    db.update_cron_run_status(run_id, "error")
                    is_dis = db.increment_cron_failure(task_id, err_msg)
                    if is_dis and _scheduler_instance and _scheduler_instance.get_job(f"cron_{task_id}"):
                        _scheduler_instance.remove_job(f"cron_{task_id}")
                    return
            except InterruptedError as abort_err:
                raise abort_err
            except Exception as loop_err:
                err_msg = f"[ERROR] Execution error: {loop_err}"
                logger.error(f"Cron Task {task_id}: {err_msg}")
                db.append_cron_run_log(run_id, err_msg)
                db.update_cron_run_status(run_id, "error")
                is_dis = db.increment_cron_failure(task_id, err_msg)
                if is_dis and _scheduler_instance and _scheduler_instance.get_job(f"cron_{task_id}"):
                    _scheduler_instance.remove_job(f"cron_{task_id}")
                return

        # Succeeded: reset failure counter
        db.reset_cron_failure(task_id)

        # Log AI response
        db.append_cron_run_log(run_id, f"[AGENT SUCCESS] Agent completed execution.\nResult:\n{ai_message}")

        # Delivery file resolution
        def _read_file_safe(fpath: str) -> str:
            try:
                with open(fpath, "r", encoding="utf-8") as fc:
                    return fc.read().strip()
            except Exception:
                return ""

        all_temp_files = (
            glob.glob(os.path.join(subfolder_dir, "**", "*.md"), recursive=True) +
            glob.glob(os.path.join(subfolder_dir, "**", "*.txt"), recursive=True)
        )
        new_files = sorted(
            [f for f in all_temp_files if os.path.getmtime(f) >= run_start_timestamp - 5],
            key=lambda f: os.path.getmtime(f),
            reverse=True
        )

        mentioned_paths = re.findall(r'temp/[a-zA-Z0-9_\-\./]+\.(?:md|txt|html|json)', ai_message or "")
        mentioned_files = []
        for rel in mentioned_paths:
            abs_path = os.path.join(project_root, rel)
            if os.path.isfile(abs_path) and abs_path not in new_files:
                mentioned_files.append(abs_path)

        candidate_files = new_files + mentioned_files
        delivery_content = ""
        filename = None

        if candidate_files:
            # Prioritize the most recent candidate markdown or txt file as primary report
            primary_file = candidate_files[0]
            content = _read_file_safe(primary_file)
            if content:
                delivery_content = content
                filename = primary_file
                db.append_cron_run_log(
                    run_id,
                    f"[INFO] Resolved primary delivery report: {filename} ({len(content)} chars)"
                )

        if not delivery_content:
            # Check if ai_message contains valid final output text (not raw unparsed tool JSON or empty)
            is_raw_tool_json = bool(re.search(r'\{\s*"(?:name|tool|function)"\s*:\s*"[a-zA-Z0-9_-]+"', ai_message or "")) or "json for a function" in (ai_message or "").lower()
            if ai_message and not is_raw_tool_json and ai_message.strip():
                filename = os.path.join(subfolder_dir, f"cron_{task_id}_{int(time.time())}.md")
                try:
                    with open(filename, "w", encoding="utf-8") as f:
                        f.write(f"# {title}\n\n{ai_message}")
                except Exception as _fe:
                    logger.warning(f"Could not save direct message to file: {_fe}")
                delivery_content = ai_message
                db.append_cron_run_log(run_id, f"[INFO] Saved direct AI message output: {filename}")
            else:
                # Do NOT silently send stale files from previous runs!
                db.append_cron_run_log(run_id, f"[WARNING] Không có file mới hoặc nội dung báo cáo hợp lệ nào được tạo trong lượt chạy này. Hủy gửi file cũ để tránh thông tin sai lệch.")
                db.update_cron_run_status(run_id, "error")
                return

        _deliver_cron_result(task_id, title, run_id, delivery_content, filename, deliver_to)
        db.update_cron_run_status(run_id, "success")

    except InterruptedError as e:
        logger.info(f"Cron Task {task_id} aborted: {str(e)}")
        db.append_cron_run_log(run_id, f"[WARNING] Execution aborted: {str(e)}")
        db.update_cron_run_status(run_id, "stopped")
    except Exception as e:
        logger.error(f"Cron Task {task_id} failed: {str(e)}")
        db.append_cron_run_log(run_id, f"[ERROR] Execution failed: {str(e)}")
        db.update_cron_run_status(run_id, "error")
        is_dis = db.increment_cron_failure(task_id, str(e))
        if is_dis and _scheduler_instance and _scheduler_instance.get_job(f"cron_{task_id}"):
            _scheduler_instance.remove_job(f"cron_{task_id}")
    finally:
        # Reset ContextVar to prevent sandbox leaking across worker threads
        execution_subfolder.reset(token)

        # Auto-disable if max_runs reached or once schedule completed
        try:
            updated_task = db.increment_cron_task_runs(task_id)
            if updated_task and updated_task.get('status') == 'disabled':
                logger.info(f"Cron Task {task_id} completed its run limit. Auto-disabled.")
                if _scheduler_instance:
                    job_id = f"cron_{task_id}"
                    if _scheduler_instance.get_job(job_id):
                        _scheduler_instance.remove_job(job_id)
        except Exception as ex:
            logger.warning(f"Failed to increment run count for task {task_id}: {ex}")

        # Clean up cancellation registry, concurrency semaphore, and running set
        active_cron_cancels.pop(task_id, None)
        _cron_semaphore.release()
        with _running_lock:
            _running_job_ids.discard(task_id)


def _execute_scheduled_workflow(crew_id: str):
    """Executes a scheduled DAG workflow, records logs in cron_runs and delivers outputs."""
    from src.memory.db import memory_db
    from src.utils.logging import get_logger
    import json
    import uuid
    from datetime import datetime, timezone

    logger = get_logger(__name__)
    logger.info(f"[Scheduled Workflow] Triggering execution for crew_id='{crew_id}'")

    wf = memory_db.get_workflow(crew_id)
    if not wf:
        logger.error(f"[Scheduled Workflow] Workflow '{crew_id}' not found in database.")
        return

    run_id = f"wf_run_{uuid.uuid4().hex[:12]}"
    now_iso = datetime.now(timezone.utc).isoformat()
    if hasattr(memory_db, "automation_repo"):
        memory_db.automation_repo.log_dag_run(run_id=run_id, crew_id=crew_id, start_ts=now_iso, status="running")
        memory_db.automation_repo.update_workflow_next_run(crew_id=crew_id, next_run_at=None, last_run_at=now_iso)

    try:
        tasks = json.loads(wf.get("tasks") or "[]")
        edges = json.loads(wf.get("edges") or "[]")
    except Exception as parse_err:
        logger.error(f"[Scheduled Workflow] Error parsing tasks/edges for '{crew_id}': {parse_err}")
        return

    from src.agents.workflows.engine import dispatch_workflow_layer
    try:
        res = dispatch_workflow_layer(crew_id=crew_id, tasks=tasks, edges=edges, run_id=run_id)
        logger.info(f"[Scheduled Workflow] Workflow '{crew_id}' execution completed with result: {res}")
        if hasattr(memory_db, "automation_repo"):
            memory_db.automation_repo.update_cron_run_status(run_id, "success")

        # Check delivery
        deliver_to = wf.get("deliver_to", "local")
        delivery_target = wf.get("delivery_target")
        if deliver_to and deliver_to != "local":
            from .delivery import _deliver_cron_result
            _deliver_cron_result(
                task_id=0,
                title=f"Workflow: {wf.get('name', crew_id)}",
                run_id=run_id,
                content=str(res),
                filename=None,
                deliver_to=deliver_to
            )
    except Exception as exec_err:
        logger.error(f"[Scheduled Workflow] Execution failed for '{crew_id}': {exec_err}", exc_info=True)
        if hasattr(memory_db, "automation_repo"):
            memory_db.automation_repo.update_cron_run_status(run_id, "error")
            memory_db.automation_repo.append_cron_run_log(run_id, f"[ERROR] {str(exec_err)}")


