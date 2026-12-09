"""
Event-Driven Task Queue & Concurrency Governor Module
Replaces polling with reactive event-driven dispatcher and manages worker concurrency with Token Governor.
"""

import os
import time
import json
import logging
import asyncio
import threading
from typing import Optional, Dict, Any, List, Callable
from enum import Enum
from pydantic import BaseModel, Field

from src.memory.db import memory_db

logger = logging.getLogger(__name__)


class TaskEventType(str, Enum):
    TASK_TRIGGERED = "TASK_TRIGGERED"
    TASK_READY = "TASK_READY"
    TASK_STATUS_CHANGED = "TASK_STATUS_CHANGED"
    WORKFLOW_DISPATCH = "WORKFLOW_DISPATCH"
    GATE_CHECK_REQUESTED = "GATE_CHECK_REQUESTED"


class TaskEvent(BaseModel):
    event_type: TaskEventType
    task_id: Optional[int] = None
    project_id: Optional[int] = None
    feature_id: Optional[int] = None
    crew_id: Optional[str] = None
    payload: Dict[str, Any] = Field(default_factory=dict)
    timestamp: float = Field(default_factory=time.time)


class TaskEventQueue:
    """
    Asynchronous and thread-safe Event Queue for multi-agent task dispatching.
    Includes Semaphore-based concurrency limiting and Token Governor.
    """

    def __init__(self, max_concurrent: Optional[int] = None):
        env_concurrency = int(os.getenv("MAX_CONCURRENT_TASKS", "5"))
        self.max_concurrent_tasks = max_concurrent or env_concurrency
        self._async_queue: Optional[asyncio.Queue] = None
        self._semaphore: Optional[asyncio.Semaphore] = None
        self._handlers: List[Callable[[TaskEvent], Any]] = []
        self._handler_lock = threading.Lock()
        self._is_running = False
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None

    def _ensure_queue(self):
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        if self._async_queue is None:
            self._async_queue = asyncio.Queue()
        if self._semaphore is None:
            self._semaphore = asyncio.Semaphore(self.max_concurrent_tasks)

    def publish(self, event: TaskEvent):
        """Publish an event from any thread into the queue."""
        logger.info(f"[TaskEventQueue] Event published: {event.event_type} (task_id={event.task_id})")
        if self._loop and self._loop.is_running() and self._async_queue:
            asyncio.run_coroutine_threadsafe(self._async_queue.put(event), self._loop)
        else:
            # Fallback for sync execution or tests: immediately invoke registered handlers
            self._ensure_queue()
            with self._handler_lock:
                handlers = list(self._handlers)
            for handler in handlers:
                try:
                    if asyncio.iscoroutinefunction(handler):
                        try:
                            loop = asyncio.get_event_loop()
                            if loop.is_running():
                                asyncio.create_task(handler(event))
                            else:
                                loop.run_until_complete(handler(event))
                        except Exception:
                            asyncio.run(handler(event))
                    else:
                        handler(event)
                except Exception as e:
                    logger.warning(f"[TaskEventQueue] Handler execution error: {e}")

    def register_handler(self, handler: Callable[[TaskEvent], Any]):
        """Register a subscriber callback for task events."""
        with self._handler_lock:
            if handler not in self._handlers:
                self._handlers.append(handler)

    def unregister_handler(self, handler: Callable[[TaskEvent], Any]):
        """Unregister a subscriber callback to prevent memory leaks."""
        with self._handler_lock:
            if handler in self._handlers:
                self._handlers.remove(handler)

    def check_token_budget(self, task_id: int, employee_id: str) -> bool:
        """
        Token Governor: checks if task/employee is within allocated token budget.
        Returns True if allowed to execute, False if budget exceeded.
        """
        try:
            from src.memory.db import memory_db
            conn = memory_db.get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT token_budget_per_task FROM ai_employees WHERE id = ?", (employee_id,))
                row = cursor.fetchone()

                if not row or not row[0] or row[0] <= 0:
                    return True  # Unlimited or unassigned budget

                budget_limit = row[0]

                # Calculate tokens consumed specifically for this task session if task_id provided
                consumed = 0
                if task_id:
                    session_key = f"kanban_{task_id}%"
                    cursor.execute(
                        "SELECT SUM(LENGTH(content)/4) FROM sessions WHERE session_id LIKE ?",
                        (session_key,)
                    )
                    m_row = cursor.fetchone()
                    consumed = m_row[0] or 0 if m_row else 0

                # Also consider recorded system_metrics tokens
                cursor.execute("SELECT COALESCE(SUM(token_count), 0) FROM system_metrics")
                metric_row = cursor.fetchone()
                metric_tokens = metric_row[0] or 0 if metric_row else 0
                consumed = max(consumed, metric_tokens)

                if consumed > budget_limit:
                    logger.warning(f"[TokenGovernor] Task {task_id} (Employee {employee_id}) exceeded token budget ({consumed} > {budget_limit}).")
                    return False
                return True
            finally:
                conn.close()
        except Exception as e:
            logger.error(f"[TokenGovernor] Error checking token budget: {e}")
            return True

    async def _worker_loop(self):
        """Background consumer worker processing events with concurrency control."""
        logger.info(f"[TaskEventQueue] Consumer worker started (Concurrency limit: {self.max_concurrent_tasks}).")

        while self._is_running:
            try:
                event = await self._async_queue.get()
                asyncio.create_task(self._process_event_bounded(event))
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"[TaskEventQueue] Worker loop error: {e}")
                await asyncio.sleep(0.5)

    async def _process_event_bounded(self, event: TaskEvent):
        """Processes a single task event under concurrency semaphore."""
        async with self._semaphore:
            with self._handler_lock:
                handlers = list(self._handlers)
            for handler in handlers:
                try:
                    if asyncio.iscoroutinefunction(handler):
                        await handler(event)
                    else:
                        handler(event)
                except Exception as e:
                    logger.error(f"[TaskEventQueue] Handler error on {event.event_type}: {e}")
            self._async_queue.task_done()

    def start_background_dispatcher(self):
        """Starts the event loop and dispatcher worker in a dedicated background thread."""
        if self._is_running:
            return

        self._is_running = True

        def run():
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
            self._async_queue = asyncio.Queue()
            self._semaphore = asyncio.Semaphore(self.max_concurrent_tasks)
            try:
                self._loop.run_until_complete(self._worker_loop())
            finally:
                self._loop.close()

        self._thread = threading.Thread(target=run, daemon=True)
        self._thread.start()
        logger.info("[TaskEventQueue] Background dispatcher thread launched.")

    def stop(self):
        """Stops the dispatcher."""
        self._is_running = False


# System-wide Task Event Queue Singleton
task_event_queue = TaskEventQueue()
