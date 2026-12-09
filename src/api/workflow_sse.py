import json
import asyncio
import threading
import logging
from typing import Dict, Set, Optional, Any

logger = logging.getLogger(__name__)


class WorkflowEventBroadcaster:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.subscribers = {}
            cls._instance._lock = threading.Lock()
        return cls._instance

    def subscribe(self, run_id: str) -> asyncio.Queue:
        with self._lock:
            if run_id not in self.subscribers:
                self.subscribers[run_id] = set()
            q = asyncio.Queue()
            self.subscribers[run_id].add(q)
            return q

    def unsubscribe(self, run_id: str, q: asyncio.Queue):
        with self._lock:
            if run_id in self.subscribers:
                self.subscribers[run_id].discard(q)
                if not self.subscribers[run_id]:
                    del self.subscribers[run_id]

    async def publish(self, run_id: str, event_type: str, data: dict):
        if not run_id:
            return
        with self._lock:
            if run_id not in self.subscribers:
                return
            queues = list(self.subscribers[run_id])
        payload = {"event": event_type, "data": data}
        for q in queues:
            await q.put(payload)

    def publish_sync(self, run_id: str, event_type: str, data: dict):
        """Thread-safe synchronous publisher for background threads."""
        if not run_id:
            return
        with self._lock:
            if run_id not in self.subscribers:
                return
            queues = list(self.subscribers[run_id])
        payload = {"event": event_type, "data": data}
        for q in queues:
            loop = getattr(q, "_loop", None)
            if loop and loop.is_running():
                try:
                    loop.call_soon_threadsafe(q.put_nowait, payload)
                except Exception as e:
                    logger.debug(f"[WorkflowEventBroadcaster] call_soon_threadsafe failed: {e}")
            else:
                try:
                    q.put_nowait(payload)
                except Exception as e:
                    logger.debug(f"[WorkflowEventBroadcaster] put_nowait failed: {e}")

    # Convenient alias
    emit = publish_sync


workflow_broadcaster = WorkflowEventBroadcaster()
