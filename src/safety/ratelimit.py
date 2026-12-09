"""
Rate Limiting Middleware for Agent OS.
Implements Sliding Window rate limiting per Client IP / Auth Token hash using Pure ASGI.
"""

import time
import hashlib
import logging
import threading
from collections import deque
from typing import Deque, Dict, Optional, Tuple
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from src.safety.telemetry import telemetry_manager

logger = logging.getLogger(__name__)


class SlidingWindowRateLimiter:
    """Thread-safe sliding window request rate tracker with bounded memory eviction."""

    def __init__(
        self,
        default_limit: int = 120,
        window_seconds: int = 60,
        max_tracked_keys: int = 10_000,
        cleanup_interval: int = 60,
    ):
        self.default_limit = default_limit
        self.window_seconds = window_seconds
        self.max_tracked_keys = max_tracked_keys
        self.cleanup_interval = cleanup_interval
        self._history: Dict[str, Deque[float]] = {}
        self._lock = threading.Lock()
        self._last_cleanup = time.time()

    def _cleanup_expired_locked(self, now: float, cutoff: float) -> None:
        expired_keys = [
            k for k, dq in self._history.items() if not dq or dq[-1] <= cutoff
        ]
        for k in expired_keys:
            self._history.pop(k, None)

        # Hard cap to prevent unbounded memory growth under DDoS
        if len(self._history) > self.max_tracked_keys:
            overflow = len(self._history) - self.max_tracked_keys
            for k in list(self._history.keys())[:overflow]:
                self._history.pop(k, None)

        self._last_cleanup = now

    def is_allowed(self, key: str, limit: Optional[int] = None) -> Tuple[bool, int, int]:
        """
        Evaluates whether a request from `key` is allowed under current rate limits.
        Returns: (is_allowed, remaining_requests, reset_seconds)
        """
        now = time.time()
        max_limit = limit or self.default_limit
        cutoff = now - self.window_seconds

        with self._lock:
            if now - self._last_cleanup >= self.cleanup_interval or len(self._history) > self.max_tracked_keys:
                self._cleanup_expired_locked(now, cutoff)

            dq = self._history.get(key)
            if dq is None:
                if len(self._history) >= self.max_tracked_keys:
                    oldest_key = next(iter(self._history))
                    self._history.pop(oldest_key, None)
                dq = deque()
                self._history[key] = dq

            while dq and dq[0] <= cutoff:
                dq.popleft()

            remaining = max(0, max_limit - len(dq) - 1)
            oldest = dq[0] if dq else now
            reset_seconds = max(1, int(self.window_seconds - (now - oldest)))

            if len(dq) >= max_limit:
                return False, 0, reset_seconds

            dq.append(now)
            return True, remaining, reset_seconds

    def reset(self, key: Optional[str] = None):
        with self._lock:
            if key:
                self._history.pop(key, None)
            else:
                self._history.clear()


rate_limiter = SlidingWindowRateLimiter()


class RateLimitMiddleware:
    """Pure ASGI middleware intercepting HTTP requests and enforcing rate limits without buffering streams."""

    EXEMPT_PATHS = {
        "/health",
        "/docs",
        "/openapi.json",
        "/redoc",
        "/favicon.ico",
        "/kanban/events",
        "/api/v1/kanban/events",
        "/telemetry/metrics/prometheus",
        "/api/v1/telemetry/metrics/prometheus"
    }

    def __init__(self, app: ASGIApp, requests_per_minute: int = 120):
        self.app = app
        self.requests_per_minute = requests_per_minute

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        if path in self.EXEMPT_PATHS:
            await self.app(scope, receive, send)
            return

        headers_dict = {
            k.decode("latin-1").lower(): v.decode("latin-1")
            for k, v in scope.get("headers", [])
        }
        auth_header = headers_dict.get("authorization", "")
        client = scope.get("client")
        client_ip = client[0] if client else "unknown"

        if auth_header.startswith("Bearer "):
            token_val = auth_header[7:].strip()
            token_hash = hashlib.sha256(token_val.encode("utf-8")).hexdigest()[:24]
            client_key = f"auth:{token_hash}"
        else:
            client_key = f"ip:{client_ip}"

        allowed, remaining, reset_time = rate_limiter.is_allowed(
            client_key, limit=self.requests_per_minute
        )

        if not allowed:
            telemetry_manager.increment_counter("rate_limit_hits_total")
            resp = JSONResponse(
                status_code=429,
                content={
                    "error": {
                        "code": "RATE_LIMIT_EXCEEDED",
                        "message": f"Rate limit exceeded. Maximum {self.requests_per_minute} requests per minute.",
                        "retry_after_seconds": reset_time
                    }
                },
                headers={
                    "Retry-After": str(reset_time),
                    "X-RateLimit-Limit": str(self.requests_per_minute),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(reset_time)
                }
            )
            await resp(scope, receive, send)
            return

        async def send_with_rate_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                raw_headers = list(message.get("headers", []))
                raw_headers.extend([
                    (b"x-ratelimit-limit", str(self.requests_per_minute).encode("latin-1")),
                    (b"x-ratelimit-remaining", str(remaining).encode("latin-1")),
                    (b"x-ratelimit-reset", str(reset_time).encode("latin-1")),
                ])
                message["headers"] = raw_headers
            await send(message)

        await self.app(scope, receive, send_with_rate_headers)
