"""
Concurrency & Rate Limiting Control for Workflow Nodes.

Provides:
- TokenBucket: Dual RPM + TPM rate limiting for LLM APIs
- AdaptiveConcurrencyController: Auto-scales concurrency based on success rate, latency, system pressure
- SystemResourceMonitor: Yields CPU/Memory to other processes
- LLMCallTracker: Tracks tokens per call for accurate TPM accounting
"""

from __future__ import annotations

import asyncio
import os
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, TypeVar
from contextlib import asynccontextmanager

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False

T = TypeVar('T')
R = TypeVar('R')

@dataclass
class RateLimitConfig:
    """Rate limit configuration for an LLM provider."""
    requests_per_minute: int = 60          # RPM limit from provider
    tokens_per_minute: int = 100_000       # TPM limit from provider
    max_concurrent: int = 10               # Hard ceiling (user's concurrency_limit)
    min_concurrent: int = 1                # Floor when heavily throttled
    backoff_base: float = 1.0              # Exponential backoff base (seconds)
    backoff_max: float = 60.0              # Max backoff
    adaptation_interval: float = 30.0      # How often to re-evaluate concurrency
    target_success_rate: float = 0.95      # Target success rate for scaling up
    target_latency_p95: float = 30.0       # Target P95 latency (seconds) for scaling up


@dataclass
class CallMetrics:
    """Metrics for a single LLM call."""
    success: bool
    latency: float
    tokens_used: int = 0
    timestamp: float = field(default_factory=time.monotonic)
    error_type: Optional[str] = None


class TokenBucket:
    """
    Dual token bucket for RPM + TPM rate limiting.
    
    Thread-safe. Blocks until tokens are available.
    """
    
    def __init__(self, rpm: int, tpm: int):
        self.rpm = rpm
        self.tpm = tpm
        self.request_tokens = float(rpm)
        self.token_tokens = float(tpm)
        self.last_refill = time.monotonic()
        self._lock = threading.Lock()
    
    def take(self, est_tokens: int = 1000, cancel_event: Optional[threading.Event] = None) -> bool:
        """
        Take tokens for one request.
        
        Args:
            est_tokens: Estimated tokens for this request (for TPM bucket)
            cancel_event: Optional threading.Event to abort waiting cleanly
            
        Returns:
            True if tokens acquired, False if aborted via cancel_event
        """
        while True:
            if cancel_event is not None and cancel_event.is_set():
                return False
            with self._lock:
                now = time.monotonic()
                elapsed = now - self.last_refill
                
                # Refill tokens based on elapsed time
                self.request_tokens = min(self.rpm, self.request_tokens + elapsed * self.rpm / 60.0)
                self.token_tokens = min(self.tpm, self.token_tokens + elapsed * self.tpm / 60.0)
                self.last_refill = now
                
                # Check if we have enough tokens
                if self.request_tokens >= 1.0 and self.token_tokens >= est_tokens:
                    # Consume tokens and return immediately
                    self.request_tokens -= 1.0
                    self.token_tokens -= est_tokens
                    return True
                
                # Calculate wait time
                wait_time = 0.0
                if self.request_tokens < 1.0:
                    wait_time = max(wait_time, (1.0 - self.request_tokens) * 60.0 / self.rpm)
                if self.token_tokens < est_tokens:
                    wait_time = max(wait_time, (est_tokens - self.token_tokens) * 60.0 / self.tpm)
            
            # Sleep outside lock in bounded increments so cancel_event wakes promptly
            if cancel_event is not None:
                if cancel_event.wait(timeout=min(max(wait_time, 0.001), 0.5)):
                    return False
            elif wait_time > 0:
                time.sleep(wait_time)
            else:
                # Should not happen, but avoid busy loop
                time.sleep(0.001)
    
    async def take_async(self, est_tokens: int = 1000) -> float:
        """Async version of take()."""
        self.take(est_tokens)
        return 0.0


class SystemResourceMonitor:
    """
    Monitors system CPU/Memory and notifies when under pressure.
    
    Other components can register callbacks to reduce concurrency.
    """
    
    def __init__(
        self,
        cpu_threshold: float = 75.0,
        memory_threshold: float = 80.0,
        check_interval: float = 5.0,
    ):
        self.cpu_threshold = cpu_threshold
        self.memory_threshold = memory_threshold
        self.check_interval = check_interval
        self._callbacks: List[Callable[[float, float], None]] = []
        self._task: Optional[asyncio.Task] = None
        self._running = False
        self._last_pressure = 0.0
    
    def on_pressure(self, callback: Callable[[float, float], None]) -> None:
        self._callbacks.append(callback)
    
    async def start(self) -> None:
        if not PSUTIL_AVAILABLE:
            return
        self._running = True
        self._task = asyncio.create_task(self._monitor_loop())
    
    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
    
    async def _monitor_loop(self) -> None:
        while self._running:
            try:
                cpu = psutil.cpu_percent(interval=0.5)
                mem = psutil.virtual_memory().percent
                
                under_pressure = cpu > self.cpu_threshold or mem > self.memory_threshold
                
                if under_pressure:
                    now = time.monotonic()
                    if now - self._last_pressure > 10.0:
                        self._last_pressure = now
                        for cb in self._callbacks:
                            try:
                                cb(cpu, mem)
                            except Exception:
                                pass
                
                await asyncio.sleep(self.check_interval)
            except asyncio.CancelledError:
                break
            except Exception:
                await asyncio.sleep(self.check_interval)


class LLMCallTracker:
    """
    Tracks LLM call metrics for adaptive concurrency control.
    
    Maintains a sliding window of recent calls to compute success rate, latency, etc.
    """
    
    def __init__(self, window_seconds: float = 60.0):
        self.window_seconds = window_seconds
        self._calls: List[CallMetrics] = []
        self._lock = threading.Lock()
    
    def record(self, metrics: CallMetrics) -> None:
        with self._lock:
            self._calls.append(metrics)
            self._prune_old()
    
    def _prune_old(self) -> None:
        cutoff = time.monotonic() - self.window_seconds
        self._calls = [c for c in self._calls if c.timestamp > cutoff]
    
    def get_stats(self) -> Dict[str, float]:
        with self._lock:
            self._prune_old()
            if not self._calls:
                return {
                    "total_calls": 0,
                    "success_rate": 1.0,
                    "avg_latency": 0.0,
                    "p95_latency": 0.0,
                    "tokens_per_minute": 0.0,
                }
            
            total = len(self._calls)
            successful = sum(1 for c in self._calls if c.success)
            latencies = sorted(c.latency for c in self._calls)
            tokens = sum(c.tokens_used for c in self._calls)
            
            return {
                "total_calls": total,
                "success_rate": successful / total if total > 0 else 1.0,
                "avg_latency": sum(latencies) / total,
                "p95_latency": latencies[int(total * 0.95)] if total > 0 else 0.0,
                "tokens_per_minute": tokens * 60.0 / self.window_seconds,
            }


class AdaptiveConcurrencyController:
    """
    Controls concurrency for a workload based on:
    - Rate limits (RPM/TPM) via TokenBucket
    - Success rate & latency via LLMCallTracker
    - System resource pressure via SystemResourceMonitor
    
    The controller:
    - Starts at configured max_concurrent (capped by rate limits)
    - Scales DOWN on errors, high latency, resource pressure
    - Scales UP (recovery) when healthy, back to configured max
    - Never exceeds user's configured max_concurrent
    """
    
    def __init__(
        self,
        config: RateLimitConfig,
        resource_monitor: Optional[SystemResourceMonitor] = None,
        name: str = "default",
    ):
        self.config = config
        self.name = name
        self.resource_monitor = resource_monitor
        
        rate_limit_max = max(1, config.requests_per_minute // 6)
        self._ceiling = min(config.max_concurrent, rate_limit_max)
        self._current_concurrency = self._ceiling
        self._floor = max(1, config.min_concurrent)
        
        self._semaphore = asyncio.Semaphore(self._current_concurrency)
        self._bucket = TokenBucket(config.requests_per_minute, config.tokens_per_minute)
        self._tracker = LLMCallTracker(window_seconds=config.adaptation_interval * 2)
        
        self._adaptation_task: Optional[asyncio.Task] = None
        self._running = False
        self._consecutive_errors = 0
        self._last_scale_time = 0.0
        self._scale_cooldown = 10.0
        
        if resource_monitor:
            resource_monitor.on_pressure(self._on_resource_pressure)
    
    @property
    def current_concurrency(self) -> int:
        return self._current_concurrency
    
    @property
    def ceiling(self) -> int:
        return self._ceiling
    
    async def start(self) -> None:
        self._running = True
        self._adaptation_task = asyncio.create_task(self._adaptation_loop())
    
    async def stop(self) -> None:
        self._running = False
        if self._adaptation_task:
            self._adaptation_task.cancel()
            try:
                await self._adaptation_task
            except asyncio.CancelledError:
                pass
    
    @asynccontextmanager
    async def acquire(self, est_tokens: int = 1000):
        await self._bucket.take_async(est_tokens)
        await self._semaphore.acquire()
        start_time = time.monotonic()
        success = False
        tokens_used = est_tokens
        error_type = None
        
        try:
            yield
            success = True
        except Exception as e:
            error_type = type(e).__name__
            if self._is_rate_limit_error(e):
                self._consecutive_errors += 1
                await self._handle_rate_limit_error()
            raise
        finally:
            latency = time.monotonic() - start_time
            self._tracker.record(CallMetrics(
                success=success,
                latency=latency,
                tokens_used=tokens_used,
                error_type=error_type,
            ))
            self._semaphore.release()
    
    def _is_rate_limit_error(self, error: Exception) -> bool:
        error_str = str(error).lower()
        rate_limit_indicators = [
            "429", "rate limit", "rate_limit", "quota exceeded",
            "too many requests", "throttle", "tpm", "rpm",
            "capacity exceeded", "overloaded"
        ]
        return any(ind in error_str for ind in rate_limit_indicators)
    
    async def _handle_rate_limit_error(self) -> None:
        await self._scale_down(factor=0.5, reason="rate_limit_error")
    
    def _on_resource_pressure(self, cpu: float, mem: float) -> None:
        self._consecutive_errors += 2
    
    async def _adaptation_loop(self) -> None:
        while self._running:
            try:
                await asyncio.sleep(self.config.adaptation_interval)
                if not self._running:
                    break
                await self._adapt_concurrency()
            except asyncio.CancelledError:
                break
            except Exception:
                pass
    
    async def _adapt_concurrency(self) -> None:
        now = time.monotonic()
        if now - self._last_scale_time < self._scale_cooldown:
            return
        
        stats = self._tracker.get_stats()
        total_calls = stats["total_calls"]
        
        if total_calls < 5:
            return
        
        success_rate = stats["success_rate"]
        p95_latency = stats["p95_latency"]
        
        should_scale_up = (
            success_rate >= self.config.target_success_rate
            and p95_latency <= self.config.target_latency_p95
            and self._consecutive_errors == 0
            and self._current_concurrency < self._ceiling
        )
        
        should_scale_down = (
            success_rate < self.config.target_success_rate * 0.9
            or p95_latency > self.config.target_latency_p95 * 1.5
            or self._consecutive_errors > 0
        )
        
        if should_scale_up:
            await self._scale_up()
        elif should_scale_down:
            await self._scale_down(factor=0.7, reason="metrics")
        
        if self._consecutive_errors > 0:
            self._consecutive_errors = max(0, self._consecutive_errors - 1)
    
    async def _scale_up(self) -> None:
        if self._current_concurrency >= self._ceiling:
            return
        
        new_concurrency = min(self._ceiling, self._current_concurrency + 1)
        if new_concurrency != self._current_concurrency:
            self._current_concurrency = new_concurrency
            self._semaphore = asyncio.Semaphore(new_concurrency)
            self._last_scale_time = time.monotonic()
            print(f"[{self.name}] Scaled UP to {new_concurrency} (ceiling={self._ceiling})")
    
    async def _scale_down(self, factor: float = 0.5, reason: str = "unknown") -> None:
        if self._current_concurrency <= self._floor:
            return
        
        new_concurrency = max(self._floor, int(self._current_concurrency * factor))
        if new_concurrency != self._current_concurrency:
            self._current_concurrency = new_concurrency
            self._semaphore = asyncio.Semaphore(new_concurrency)
            self._last_scale_time = time.monotonic()
            print(f"[{self.name}] Scaled DOWN to {new_concurrency} (reason: {reason})")


# Global resource monitor (singleton)
_global_resource_monitor: Optional[SystemResourceMonitor] = None


def get_global_resource_monitor() -> SystemResourceMonitor:
    """Get or create the global system resource monitor."""
    global _global_resource_monitor
    if _global_resource_monitor is None:
        _global_resource_monitor = SystemResourceMonitor()
    return _global_resource_monitor


async def start_global_resource_monitor() -> None:
    """Start the global resource monitor."""
    monitor = get_global_resource_monitor()
    await monitor.start()


async def stop_global_resource_monitor() -> None:
    """Stop the global resource monitor."""
    global _global_resource_monitor
    if _global_resource_monitor:
        await _global_resource_monitor.stop()
        _global_resource_monitor = None


def create_controller_for_node(
    node_config: Dict[str, Any],
    resource_monitor: Optional[SystemResourceMonitor] = None,
    name: str = "node",
) -> AdaptiveConcurrencyController:
    """
    Create an AdaptiveConcurrencyController from a workflow node configuration.
    
    Node config can contain:
    - concurrency_limit: max concurrent workers (default from env WORKFLOW_DEFAULT_CONCURRENCY or 5)
    - rate_limit_rpm: requests per minute (default from env LLM_RPM or 60)
    - rate_limit_tpm: tokens per minute (default from env LLM_TPM or 100000)
    - min_concurrency: minimum concurrency (default 1)
    """
    if resource_monitor is None:
        resource_monitor = get_global_resource_monitor()
    
    default_concurrency = int(os.getenv("WORKFLOW_DEFAULT_CONCURRENCY", "5"))
    default_rpm = int(os.getenv("LLM_RPM", "60"))
    default_tpm = int(os.getenv("LLM_TPM", "100000"))
    
    concurrency_limit = int(node_config.get("concurrency_limit", default_concurrency))
    rpm = int(node_config.get("rate_limit_rpm", default_rpm))
    tpm = int(node_config.get("rate_limit_tpm", default_tpm))
    min_concurrent = int(node_config.get("min_concurrency", 1))
    
    config = RateLimitConfig(
        requests_per_minute=rpm,
        tokens_per_minute=tpm,
        max_concurrent=concurrency_limit,
        min_concurrent=min_concurrent,
    )
    
    return AdaptiveConcurrencyController(config, resource_monitor, name)


class SyncConcurrencyLimiter:
    """
    Synchronous concurrency limiter with rate limiting for thread-based execution.
    
    Used by execute_for_each_fanout and other sync workers.
    Provides:
    - Dynamic concurrency limit via single Condition + in-flight counter (deadlock-free across scaling)
    - Rate limiting via TokenBucket (sync)
    - Optional adaptive scaling based on error rate
    """
    
    def __init__(
        self,
        max_concurrent: int = 5,
        rpm: int = 60,
        tpm: int = 100_000,
        min_concurrent: int = 1,
        name: str = "sync",
    ):
        self.max_concurrent = max_concurrent
        self.min_concurrent = min_concurrent
        self.current_concurrent = max_concurrent
        self._lock = threading.Lock()
        self._cond = threading.Condition(self._lock)
        self._in_flight = 0
        self._bucket = TokenBucket(rpm, tpm)
        self._name = name
        self._error_count = 0
        self._success_count = 0
        self._last_scale_time = 0.0
        self._scale_cooldown = 10.0
    
    @property
    def current_concurrency(self) -> int:
        return self.current_concurrent
    
    def acquire(self, est_tokens: int = 1000, cancel_event: Optional[threading.Event] = None) -> bool:
        if not self._bucket.take(est_tokens, cancel_event=cancel_event):
            return False
        with self._cond:
            while self._in_flight >= self.current_concurrent:
                if cancel_event is not None and cancel_event.is_set():
                    return False
                self._cond.wait(timeout=0.5)
            if cancel_event is not None and cancel_event.is_set():
                return False
            self._in_flight += 1
            return True
    
    def release(self, success: bool = True, error_type: Optional[str] = None) -> None:
        with self._cond:
            self._in_flight = max(0, self._in_flight - 1)
            if success:
                self._success_count += 1
                self._error_count = max(0, self._error_count - 1)
            else:
                self._error_count += 1

            if not success and self._is_rate_limit_error_type(error_type):
                self._scale_down_sync_locked(factor=0.5, reason="rate_limit_error")
            elif not success:
                self._maybe_adapt_locked()

            self._cond.notify_all()
    
    def _is_rate_limit_error_type(self, error_type: Optional[str]) -> bool:
        if not error_type:
            return False
        error_str = error_type.lower()
        rate_limit_indicators = [
            "429", "rate limit", "rate_limit", "rate-limit", "ratelimit", "ratelimitexception",
            "quota exceeded", "too many requests", "throttle", "tpm", "rpm",
            "capacity exceeded", "overloaded"
        ]
        return any(ind in error_str for ind in rate_limit_indicators)

    def _maybe_adapt(self) -> None:
        with self._cond:
            self._maybe_adapt_locked()

    def _maybe_adapt_locked(self) -> None:
        now = time.monotonic()
        if now - self._last_scale_time < self._scale_cooldown:
            return
        
        total = self._success_count + self._error_count
        if total < 5:  # Lower threshold for faster adaptation in tests
            return
        
        error_rate = self._error_count / total
        
        if error_rate > 0.1 and self.current_concurrent > self.min_concurrent:
            self._scale_down_sync_locked(factor=0.7, reason=f"error_rate_{error_rate:.1%}")
        elif error_rate < 0.02 and self.current_concurrent < self.max_concurrent:
            self._scale_up_sync_locked()
        
        if total > 100:
            self._success_count = 0
            self._error_count = 0

    def _scale_down_sync(self, factor: float = 0.5, reason: str = "unknown") -> None:
        with self._cond:
            self._scale_down_sync_locked(factor=factor, reason=reason)

    def _scale_down_sync_locked(self, factor: float = 0.5, reason: str = "unknown") -> None:
        if self.current_concurrent <= self.min_concurrent:
            return
        
        new_concurrent = max(self.min_concurrent, int(self.current_concurrent * factor))
        if new_concurrent != self.current_concurrent:
            self.current_concurrent = new_concurrent
            self._last_scale_time = time.monotonic()
            import sys
            print(f"[{self._name}] Scaled DOWN to {new_concurrent} (reason: {reason})", file=sys.stderr, flush=True)

    def _scale_up_sync(self) -> None:
        with self._cond:
            self._scale_up_sync_locked()

    def _scale_up_sync_locked(self) -> None:
        if self.current_concurrent >= self.max_concurrent:
            return
        
        new_concurrent = min(self.max_concurrent, self.current_concurrent + 1)
        if new_concurrent != self.current_concurrent:
            self.current_concurrent = new_concurrent
            self._last_scale_time = time.monotonic()
            self._cond.notify_all()
            import sys
            print(f"[{self._name}] Scaled UP to {new_concurrent}", file=sys.stderr, flush=True)
    
    def __enter__(self):
        self.acquire()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.release(success=exc_type is None, error_type=exc_type.__name__ if exc_type else None)
        return False