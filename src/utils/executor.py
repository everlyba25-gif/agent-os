"""
Unified ThreadPoolExecutor Singleton Module for Agent-OS.
Manages global worker threads and ensures safe cleanup on process exit.
"""

import os
import atexit
import threading
import logging
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)


class ExecutorManager:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._init()
        return cls._instance

    def _init(self):
        max_workers = int(os.getenv("EXECUTOR_MAX_WORKERS", "8"))
        self._executor = ThreadPoolExecutor(
            max_workers=max_workers,
            thread_name_prefix="agent-os-worker"
        )
        self._shutdown = False
        atexit.register(self.shutdown)
        logger.info(f"[ExecutorManager] Initialized ThreadPoolExecutor with {max_workers} max workers.")

    def submit(self, fn, *args, **kwargs):
        if self._shutdown:
            raise RuntimeError("ExecutorManager has already been shut down.")
        return self._executor.submit(fn, *args, **kwargs)

    def shutdown(self, wait: bool = False):
        if not self._shutdown:
            self._shutdown = True
            logger.info("[ExecutorManager] Shutting down global ThreadPoolExecutor...")
            self._executor.shutdown(wait=wait)


def get_executor() -> ThreadPoolExecutor:
    """Returns the global ThreadPoolExecutor singleton instance."""
    return ExecutorManager()._executor
