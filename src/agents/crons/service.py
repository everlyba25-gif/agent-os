from __future__ import annotations
import logging
import os
import sys
import threading
from typing import Optional, Dict, Any

from apscheduler.schedulers.background import BackgroundScheduler
from src.memory.db import memory_db
from .trigger import parse_schedule_trigger

logger = logging.getLogger(__name__)

_scheduler: Optional[BackgroundScheduler] = None
_running_job_ids = set()
_running_lock = threading.Lock()
_max_parallel_jobs = int(os.getenv("CRON_MAX_PARALLEL", "3"))
_cron_semaphore = threading.Semaphore(_max_parallel_jobs)
_default_execution_timeout = float(os.getenv("CRON_EXECUTION_TIMEOUT", "600"))  # 10 minutes default

from src.agents.cancellation import active_cron_cancels, signal_cancellation


def _get_scheduler_mod():
    return sys.modules.get("src.agents.scheduler")


def _get_db():
    mod = _get_scheduler_mod()
    if mod and hasattr(mod, "memory_db"):
        return mod.memory_db
    return memory_db


def _get_scheduler() -> Optional[BackgroundScheduler]:
    mod = _get_scheduler_mod()
    if mod and hasattr(mod, "_scheduler"):
        return mod._scheduler
    return _scheduler


def _set_scheduler(val: Optional[BackgroundScheduler]):
    global _scheduler
    _scheduler = val
    mod = _get_scheduler_mod()
    if mod:
        mod._scheduler = val


def _get_background_scheduler_cls():
    mod = _get_scheduler_mod()
    if mod and hasattr(mod, "BackgroundScheduler"):
        return mod.BackgroundScheduler
    return BackgroundScheduler


def cancel_cron_task(task_id: int) -> bool:
    """Instantly signals an in-flight cron job to cancel without waiting for DB polling."""
    return signal_cancellation("cron", task_id)


def start_scheduler():
    current_sched = _get_scheduler()
    if current_sched is None:
        sched_cls = _get_background_scheduler_cls()
        new_sched = sched_cls()
        new_sched.start()
        _set_scheduler(new_sched)
        logger.info("Cron Scheduler started successfully.")
        
        # Recover any stuck zombie runs from previous crashes/restarts
        db = _get_db()
        try:
            recovered = db.recover_zombie_runs(timeout_seconds=600)
            if recovered > 0:
                logger.info(f"Recovered {recovered} zombie cron runs on scheduler startup.")
        except Exception as e:
            logger.warning(f"Error recovering zombie cron runs on startup: {e}")
        
        # Load existing cron tasks and scheduled workflows from DB
        load_cron_tasks()
        load_workflow_schedules()


def get_scheduler() -> Optional[BackgroundScheduler]:
    return _get_scheduler()


def load_cron_tasks():
    """
    Incremental synchronization of cron tasks into APScheduler.
    Preserves existing jobs to keep their scheduled next_run_time intact,
    while pruning disabled/deleted jobs and registering new ones.
    """
    current_sched = _get_scheduler()
    if current_sched is None:
        return

    # Late import to prevent circular dependency
    from .executor import _execute_cron_job

    db = _get_db()
    tasks = db.get_all_cron_tasks()
    active_tasks: Dict[str, dict] = {}

    for task in tasks:
        job_id = f"cron_{task['id']}"

        # If disabled or max runs already reached, ensure removed from scheduler
        if task.get('status') == 'disabled':
            if current_sched.get_job(job_id):
                current_sched.remove_job(job_id)
                logger.info(f"Removed disabled cron job: {job_id}")
            continue

        if task.get('max_runs') and task.get('run_count', 0) >= task['max_runs']:
            db.update_cron_task_status(task['id'], 'disabled')
            if current_sched.get_job(job_id):
                current_sched.remove_job(job_id)
            continue

        active_tasks[job_id] = task

    # Remove stale or deleted jobs from scheduler
    for job in list(current_sched.get_jobs()):
        if job.id.startswith("cron_") and job.id not in active_tasks:
            try:
                current_sched.remove_job(job.id)
                logger.info(f"Removed deleted cron job: {job.id}")
            except Exception as _exc:
                logger.debug(f"Suppressed exception in service.py: {_exc}")

    # Add or update active tasks
    for job_id, task in active_tasks.items():
        existing_job = current_sched.get_job(job_id)
        task_args = [
            task['id'],
            task['title'],
            task.get('description', ''),
            task.get('script_path', None),
            task.get('skills', None),
            task.get('deliver_to', 'Local'),
            task.get('agent_profile', None),
            bool(task.get('no_agent', 0))
        ]
        try:
            trigger_type, trigger_kwargs = parse_schedule_trigger(task)
            if existing_job:
                # Update existing job configuration safely
                try:
                    current_sched.modify_job(job_id, args=task_args)
                    current_sched.reschedule_job(job_id, trigger=trigger_type, **trigger_kwargs)
                except Exception:
                    # Fallback if scheduler implementation doesn't support modify
                    current_sched.remove_job(job_id)
                    current_sched.add_job(_execute_cron_job, trigger_type, args=task_args, id=job_id, **trigger_kwargs)
            else:
                current_sched.add_job(
                    _execute_cron_job,
                    trigger_type,
                    args=task_args,
                    id=job_id,
                    **trigger_kwargs
                )
                logger.info(f"Loaded cron job {job_id}: {task['title']} ({trigger_type})")
        except Exception as e:
            logger.error(f"Failed to load/update cron job {job_id}: {e}")


def load_workflow_schedules():
    """
    Incremental synchronization of scheduled DAG workflows into APScheduler.
    """
    current_sched = _get_scheduler()
    if current_sched is None:
        return

    from .executor import _execute_scheduled_workflow
    db = _get_db()
    if not hasattr(db, "automation_repo"):
        return

    try:
        scheduled_wfs = db.automation_repo.get_scheduled_workflows()
    except Exception as db_err:
        logger.warning(f"Failed to query scheduled workflows: {db_err}")
        return

    active_wf_jobs: Dict[str, dict] = {}
    for wf in scheduled_wfs:
        cid = wf.get("crew_id") or wf.get("id")
        job_id = f"wf_{cid}"
        active_wf_jobs[job_id] = wf

    # Remove stale or deleted workflow schedule jobs
    for job in list(current_sched.get_jobs()):
        if job.id.startswith("wf_") and job.id not in active_wf_jobs:
            try:
                current_sched.remove_job(job.id)
                logger.info(f"Removed inactive workflow schedule job: {job.id}")
            except Exception as _exc:
                logger.debug(f"Suppressed exception in service.py: {_exc}")

    # Add or update active workflow jobs
    for job_id, wf in active_wf_jobs.items():
        cid = wf.get("crew_id") or wf.get("id")
        existing_job = current_sched.get_job(job_id)
        try:
            trigger_type, trigger_kwargs = parse_schedule_trigger(wf)
            if existing_job:
                try:
                    current_sched.reschedule_job(job_id, trigger=trigger_type, **trigger_kwargs)
                except Exception:
                    current_sched.remove_job(job_id)
                    current_sched.add_job(
                        _execute_scheduled_workflow,
                        trigger_type,
                        args=[cid],
                        id=job_id,
                        **trigger_kwargs
                    )
            else:
                current_sched.add_job(
                    _execute_scheduled_workflow,
                    trigger_type,
                    args=[cid],
                    id=job_id,
                    **trigger_kwargs
                )
                logger.info(f"Loaded scheduled workflow {job_id}: {wf.get('name', cid)} ({trigger_type})")

            # Update next_run_at in DB
            added_job = current_sched.get_job(job_id)
            if added_job and added_job.next_run_time:
                try:
                    db.automation_repo.update_workflow_next_run(
                        crew_id=cid,
                        next_run_at=added_job.next_run_time.isoformat()
                    )
                except Exception as _exc:
                    logger.debug(f"Suppressed exception in service.py: {_exc}")
        except Exception as schedule_err:
            logger.warning(f"Failed to schedule workflow '{cid}': {schedule_err}")

