"""
State Manager Module for Chatbot Agents
=========================================
Provides thread-safe agent status tracking with strict LRU bounds and automatic
TTL eviction of stale sessions to prevent memory leaks. Retains a 100% dict-compatible
interface for backward compatibility.
"""

import time
import threading
import contextvars
from collections import OrderedDict
from typing import Dict, Any, Optional

# Context variable to store the current session ID for the executing request/task
current_session_id: contextvars.ContextVar[str] = contextvars.ContextVar("current_session_id", default="")


class AgentStatusManager(dict):
    """
    Thread-safe, strictly bounded dictionary manager for session status.
    Combines active TTL pruning with Least-Recently-Used (LRU) eviction
    to ensure memory never grows unboundedly.
    """

    def __init__(self, max_idle_seconds: int = 3600, max_entries: int = 1000):
        super().__init__()
        self._lock = threading.RLock()
        self._last_accessed: OrderedDict[str, float] = OrderedDict()
        self._max_idle_seconds = max_idle_seconds
        self._max_entries = max_entries

    def cleanup_stale_sessions(self) -> int:
        """Evicts entries whose idle time exceeds max_idle_seconds. Returns count of evicted entries."""
        with self._lock:
            now = time.time()
            stale_keys = [
                k for k, last_t in list(self._last_accessed.items())
                if (now - last_t) > self._max_idle_seconds
            ]
            for k in stale_keys:
                super().pop(k, None)
                self._last_accessed.pop(k, None)
            return len(stale_keys)

    def _enforce_lru_cap(self):
        """Ensures total items never exceed max_entries by evicting least-recently used items."""
        while len(self) > self._max_entries and self._last_accessed:
            lru_key, _ = self._last_accessed.popitem(last=False)
            super().pop(lru_key, None)

    def __getitem__(self, key: str) -> Dict[str, Any]:
        with self._lock:
            now = time.time()
            self._last_accessed[key] = now
            self._last_accessed.move_to_end(key)
            return super().__getitem__(key)

    def __setitem__(self, key: str, value: Dict[str, Any]):
        with self._lock:
            now = time.time()
            self._last_accessed[key] = now
            self._last_accessed.move_to_end(key)
            super().__setitem__(key, value)
            if len(self) > self._max_entries:
                self.cleanup_stale_sessions()
                self._enforce_lru_cap()

    def __contains__(self, key: object) -> bool:
        with self._lock:
            return super().__contains__(key)

    def get(self, key: str, default=None):
        with self._lock:
            if key in self:
                now = time.time()
                self._last_accessed[key] = now
                self._last_accessed.move_to_end(key)
                return super().get(key, default)
            return default

    def pop(self, key: str, default=None):
        with self._lock:
            self._last_accessed.pop(key, None)
            return super().pop(key, default)

    def clear(self):
        with self._lock:
            self._last_accessed.clear()
            super().clear()


# Global thread-safe singleton
agent_status = AgentStatusManager()
