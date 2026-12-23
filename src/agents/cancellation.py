"""
Unified Task Cancellation Registry for Agent-OS Subsystems
==========================================================
Coordinates instant cancellation signals across background tasks:
- Cron tasks (active_cron_cancels)
- Workflow DAGs (active_workflow_cancels)
- Kanban tasks (active_kanban_cancels)
- Chat sessions (active_chat_cancels)
"""

from __future__ import annotations
from contextvars import ContextVar
import threading
import logging
from typing import Dict, Any, Optional, Union

logger = logging.getLogger(__name__)

# Active workflow cancellation event propagated into tool executions (e.g. run_skill subprocesses)
active_workflow_cancel_var: ContextVar[Optional[threading.Event]] = ContextVar(
    "active_workflow_cancel_var", default=None
)

# Global thread-safe cancellation registries
active_cron_cancels: Dict[int, threading.Event] = {}
active_workflow_cancels: Dict[str, threading.Event] = {}
active_kanban_cancels: Dict[int, threading.Event] = {}
active_chat_cancels: Dict[str, threading.Event] = {}

_lock = threading.RLock()


def _get_registry(category: str) -> Dict[Any, threading.Event]:
    cat = str(category).lower().strip()
    if cat in ("cron", "crons"):
        return active_cron_cancels
    elif cat in ("workflow", "workflows", "dag"):
        return active_workflow_cancels
    elif cat in ("kanban", "kanbancorp"):
        return active_kanban_cancels
    elif cat in ("chat", "chats", "session"):
        return active_chat_cancels
    return active_cron_cancels


def register_cancellation_event(category: str, task_id: Union[int, str]) -> threading.Event:
    """Registers and returns a new cancellation Event for the given task."""
    with _lock:
        reg = _get_registry(category)
        evt = threading.Event()
        reg[task_id] = evt
        return evt


def unregister_cancellation_event(category: str, task_id: Union[int, str]) -> None:
    """Unregisters the cancellation Event when task execution finishes."""
    with _lock:
        reg = _get_registry(category)
        reg.pop(task_id, None)


def signal_cancellation(category: str, task_id: Union[int, str]) -> bool:
    """Signals cancellation to an active task. Returns True if event was found and set."""
    with _lock:
        reg = _get_registry(category)
        evt = reg.get(task_id)
        if evt:
            evt.set()
            logger.info(f"Cancellation signaled for [{category}] ID: {task_id}")
            return True
        return False


def is_task_cancelled(category: str, task_id: Union[int, str]) -> bool:
    """Checks if a task has received a cancellation signal."""
    with _lock:
        reg = _get_registry(category)
        evt = reg.get(task_id)
        return bool(evt and evt.is_set())


def get_cancellation_event(category: str, task_id: Union[int, str]) -> Optional[threading.Event]:
    """Retrieves existing cancellation event without creating a new one."""
    with _lock:
        reg = _get_registry(category)
        return reg.get(task_id)
