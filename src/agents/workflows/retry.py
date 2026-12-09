from __future__ import annotations
import time
import random
import logging
from typing import Callable, Any, Optional

logger = logging.getLogger(__name__)

RETRYABLE_PATTERNS = [
    "429", "rate limit", "ratelimit", "timeout", "timed out",
    "connection error", "503", "service unavailable", "overloaded"
]

def is_retryable_exception(exc: Exception) -> bool:
    msg = str(exc).lower()
    return any(p in msg for p in RETRYABLE_PATTERNS)

def execute_with_node_retry(
    func: Callable[[], Any],
    max_retries: int = 3,
    initial_delay: float = 1.5,
    backoff: float = 2.0,
    max_delay: float = 20.0,
    on_retry: Optional[Callable[[int, float, Exception], None]] = None
) -> Any:
    attempt = 0
    while True:
        try:
            return func()
        except Exception as exc:
            attempt += 1
            if attempt > max_retries or not is_retryable_exception(exc):
                raise RuntimeError(
                    f"Node execution failed (exceeded maximum {max_retries} retries or unretryable error): {exc}"
                ) from exc

            delay = min(initial_delay * (backoff ** (attempt - 1)), max_delay)
            jitter = random.uniform(0, 0.5)
            total_delay = delay + jitter

            logger.warning(
                f"[WorkflowRetry] Attempt {attempt}/{max_retries} failed: {exc}. Retrying in {total_delay:.2f}s..."
            )
            if on_retry:
                on_retry(attempt, total_delay, exc)
            time.sleep(total_delay)
