from __future__ import annotations
"""
Scheduler Facade
================
Maintains 100% backward compatibility for imports and monkeypatches on `src.agents.scheduler`.
All underlying implementations have been modularized under `src.agents.crons`.
"""

from apscheduler.schedulers.background import BackgroundScheduler
from src.memory.db import memory_db

import src.agents.crons.service as _service
import src.agents.crons.trigger as _trigger
import src.agents.crons.delivery as _delivery
import src.agents.crons.executor as _executor

# Module-level variables (backward compatibility)
_scheduler = _service._scheduler
_running_job_ids = _service._running_job_ids
_running_lock = _service._running_lock
_max_parallel_jobs = _service._max_parallel_jobs
_cron_semaphore = _service._cron_semaphore
_default_execution_timeout = _service._default_execution_timeout
active_cron_cancels = _service.active_cron_cancels

# Public APIs
start_scheduler = _service.start_scheduler
get_scheduler = _service.get_scheduler
load_cron_tasks = _service.load_cron_tasks
load_workflow_schedules = _service.load_workflow_schedules
cancel_cron_task = _service.cancel_cron_task
parse_schedule_trigger = _trigger.parse_schedule_trigger
_deliver_cron_result = _delivery._deliver_cron_result
_execute_cron_job = _executor._execute_cron_job

__all__ = [
    "BackgroundScheduler",
    "memory_db",
    "parse_schedule_trigger",
    "_deliver_cron_result",
    "_execute_cron_job",
    "start_scheduler",
    "get_scheduler",
    "load_cron_tasks",
    "cancel_cron_task",
    "active_cron_cancels",
    "_scheduler",
    "_running_job_ids",
    "_running_lock",
    "_max_parallel_jobs",
    "_cron_semaphore",
    "_default_execution_timeout",
]
