# Agent-OS Stability Implementation Plan

**Created**: 2026-08-30  
**Status**: Planning Phase — No Code Changes Yet  
**Author**: Root Cause Analysis completed

---

## 📋 Executive Summary

This plan addresses **5 root cause categories** identified from comprehensive codebase analysis of 9 core files. The goal: eliminate instability (hangs, leaks, data corruption, cascade failures) without changing external behavior.

**Estimated Effort**: ~24 hours across 3 priority waves  
**Risk Level**: Low (all changes are internal hardening, no API/contract changes)  
**Rollback Strategy**: Each wave independently revertible; DB migrations have backup step

---

## 🎯 Wave 1: Critical Fixes (Days 1-2, ~8 hours)

*Goal: Stop the bleeding — fix crashes, hangs, and data loss risks immediately.*

### 1.1 SQLite Busy Timeout & Connection Management
**File**: `src/memory/db.py`  
**Lines**: ~150-180 (connection init), ~2000+ (all methods)  
**Issue**: Default `busy_timeout=0` causes immediate "database is locked" under concurrent access  
**Fix**:
```python
# In MemoryDB.__init__ after PRAGMA journal_mode=WAL
self.conn.execute("PRAGMA busy_timeout=30000")  # 30 second wait
self.conn.execute("PRAGMA synchronous=NORMAL")  # Better throughput
```
**Validation**: Run 10 concurrent cron jobs + chat session → zero "database is locked" errors  
**Rollback**: Remove PRAGMA lines

---

### 1.2 ContextVar Auto-Cleanup (Critical Leak Fix)
**Files**: 
- `src/agents/runner.py` (lines 265-320)
- `src/agents/orchestrator.py` (lines 1450-1480)
- `src/agents/harness.py` (lines 16-23, 37-55)

**Issue**: `execution_subfolder` and `active_temp_files` ContextVars leak across tasks when exceptions occur mid-execution

**Fix Pattern** (apply to ALL ContextVar sets):
```python
# BEFORE (runner.py:283)
token = execution_subfolder.set(subfolder)
try:
    result = await agent_executor.ainvoke(...)
finally:
    execution_subfolder.reset(token)

# AFTER — add BaseException catch
token = execution_subfolder.set(subfolder)
temp_token = active_temp_files.set([])
try:
    result = await agent_executor.ainvoke(...)
except BaseException as e:
    # Cleanup temp files even on KeyboardInterrupt/SystemExit
    _cleanup_temp_files(active_temp_files.get())
    raise
finally:
    execution_subfolder.reset(token)
    active_temp_files.reset(temp_token)
```

**Validation**: Inject exception mid-agent-run → verify temp dir clean, next task gets fresh context  
**Rollback**: Revert to original try/finally

---

### 1.3 CLI HTTP Client Timeout
**File**: `src/ui/cli.py` line 107  
**Issue**: `httpx.AsyncClient()` no timeout → CLI hangs forever if API down  
**Fix**:
```python
# Line 107
self.client = httpx.AsyncClient(
    timeout=httpx.Timeout(connect=5.0, read=60.0, write=10.0, pool=5.0),
    limits=httpx.Limits(max_connections=10, max_keepalive_connections=5)
)
```
**Validation**: Kill API server → CLI shows error within 5s, not hang  
**Rollback**: Remove timeout/limits params

---

### 1.4 Circuit Breaker Exponential Backoff
**File**: `src/api/llm.py` lines 280-320 (`_try_providers` method)  
**Issue**: Immediate fallback retry → thundering herd when provider down  
**Fix**:
```python
# Add at top of _try_providers
import asyncio
BACKOFF_BASE = 1.0  # seconds
MAX_BACKOFF = 30.0

for i, provider_config in enumerate(self.provider_configs):
    try:
        return await provider.ainvoke(messages, **kwargs)
    except Exception as e:
        logger.warning(f"Provider {provider_config.name} failed: {e}")
        if i < len(self.provider_configs) - 1:  # Not last provider
            backoff = min(BACKOFF_BASE * (2 ** i), MAX_BACKOFF)
            await asyncio.sleep(backoff + random.uniform(0, 0.5))  # Jitter
```
**Validation**: Simulate provider down → verify 1s, 2s, 4s delays between fallbacks  
**Rollback**: Remove sleep, keep warning log

---

### 1.5 Length Continuation Max Iterations Bound
**File**: `src/api/llm.py` lines 400+ (`_continue_generation` method)  
**Issue**: Infinite loop if model always returns `finish_reason="length"`  
**Fix**:
```python
MAX_CONTINUATION_ROUNDS = 3  # Configurable via env
continuation_count = 0
while finish_reason == "length" and continuation_count < MAX_CONTINUATION_ROUNDS:
    # ... existing logic
    continuation_count += 1
```
**Validation**: Mock provider returning length → stops after 3 rounds  
**Rollback**: Increase constant or remove limit

---

## 🏗️ Wave 2: Architecture Hardening (Days 3-5, ~12 hours)

*Goal: Eliminate structural contention points and add observability.*

### 2.1 Unified ThreadPoolExecutor Singleton
**New File**: `src/utils/executor.py`  
**Consolidates**: 3 separate executors (Scheduler, Runner, MemoryManager)  
**Design**:
```python
# src/utils/executor.py
from concurrent.futures import ThreadPoolExecutor
import atexit
import threading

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
        self._executor = ThreadPoolExecutor(
            max_workers=8,  # Tunable via env
            thread_name_prefix="agent-os-worker"
        )
        self._shutdown = False
        atexit.register(self.shutdown)
    
    def submit(self, fn, *args, **kwargs):
        if self._shutdown:
            raise RuntimeError("Executor shut down")
        return self._executor.submit(fn, *args, **kwargs)
    
    def shutdown(self, wait=True):
        self._shutdown = True
        self._executor.shutdown(wait=wait)

def get_executor() -> ThreadPoolExecutor:
    return ExecutorManager()._executor
```
**Migration**: Update `scheduler.py`, `runner.py`, `memory_manager.py` to use `get_executor()`  
**Validation**: Load test 50 concurrent tasks → thread count stays ≤8, no rejection  
**Rollback**: Restore local executors in each file

---

### 2.2 ContextVar Safety Decorator
**File**: `src/agents/harness.py` (add new utility)  
**Purpose**: Guarantee ContextVar reset even on BaseException  
**Design**:
```python
from contextvars import ContextVar
from typing import Callable, Any, TypeVar
from functools import wraps

T = TypeVar('T')

def with_context(
    subfolder_var: ContextVar[str],
    temp_files_var: ContextVar[list],
    subfolder_value: str = ""
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """Decorator ensuring ContextVar cleanup on ANY exit."""
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args, **kwargs) -> T:
            sub_token = subfolder_var.set(subfolder_value)
            temp_token = temp_files_var.set([])
            try:
                return func(*args, **kwargs)
            except BaseException:
                # Cleanup temp files on ANY exception including KeyboardInterrupt
                files = temp_files_var.get()
                for f in files:
                    try:
                        if os.path.exists(f):
                            os.remove(f) if os.path.isfile(f) else shutil.rmtree(f, ignore_errors=True)
                    except Exception:
                        pass
                raise
            finally:
                subfolder_var.reset(sub_token)
                temp_files_var.reset(temp_token)
        return wrapper
    return decorator
```
**Usage**: Apply to `_execute_cron_job`, `run_agent`, orchestrator task methods  
**Validation**: Chaos test — kill -9 mid-execution → verify no temp leakage on restart  
**Rollback**: Remove decorator, restore manual try/finally

---

### 2.3 Circuit Breaker Persistent State
**File**: `src/api/llm.py` (add to `ResilientChatOpenAI` class)  
**Issue**: In-memory circuit breaker resets on restart → immediate cascade on recovery  
**Fix**: Persist state to SQLite (reuse `memory_db`)  
**Schema Addition**:
```sql
-- In db.py _init_schema or migration
CREATE TABLE IF NOT EXISTS circuit_breaker_state (
    provider_name TEXT PRIMARY KEY,
    failure_count INTEGER DEFAULT 0,
    last_failure_ts REAL,
    state TEXT DEFAULT 'closed',  -- closed, open, half_open
    next_retry_ts REAL
);
```
**Logic**:
- On init: load state from DB
- On failure: increment count, persist
- On success: reset count, persist
- Before trying provider: check `state` and `next_retry_ts`
**Validation**: Restart app during provider outage → circuit stays open, no thundering herd  
**Rollback**: Disable persistence flag, keep in-memory only

---

### 2.4 Cron Jobs Database Index
**File**: `src/memory/db.py` migration method  
**Issue**: `get_due_jobs()` scans full table  
**Fix**:
```sql
-- Add migration
CREATE INDEX IF NOT EXISTS idx_cron_jobs_due 
ON cron_jobs (enabled, next_run_time) 
WHERE enabled = 1;
```
**Validation**: EXPLAIN QUERY PLAN shows index scan, 10k jobs → <10ms query  
**Rollback**: DROP INDEX

---

### 2.5 Refactor Cron Execution to asyncio.to_thread()
**File**: `src/agents/scheduler.py` lines 451-455 (`run_async_in_thread`)  
**Issue**: `asyncio.new_event_loop()` per call → leak on exception  
**Fix**:
```python
# REPLACE run_async_in_thread entirely:
async def run_cron_job_async(coro):
    """Run sync cron job in thread pool with proper cleanup."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(get_executor(), lambda: asyncio.run(coro))

# In _execute_cron_job:
# OLD: future = run_async_in_thread(_run_job())
# NEW: await run_cron_job_async(_run_job())
```
**Validation**: 100 rapid cron triggers → no "Event loop is closed" warnings  
**Rollback**: Restore original function

---

## 📊 Wave 3: Observability & Recovery (Days 6-8, ~4 hours)

*Goal: Production-grade monitoring and self-healing.*

### 3.1 Health Check Endpoint
**File**: `src/api/main.py` (add new route)  
**Endpoint**: `GET /health` (no auth required)  
**Checks**:
```python
@router.get("/health")
async def health_check():
    checks = {
        "database": check_db_health(),           # PRAGMA quick_check, busy_timeout
        "executor": check_executor_health(),     # queue depth, active threads
        "circuit_breakers": check_cb_health(),   # any open breakers
        "temp_disk": check_temp_disk_usage(),    # < 500MB
        "scheduler": check_scheduler_health(),   # running jobs count
    }
    status = "healthy" if all(c["ok"] for c in checks.values()) else "degraded"
    return {"status": status, "checks": checks, "timestamp": time.time()}
```
**Validation**: Hit endpoint → returns JSON with all checks in <100ms  
**Rollback**: Remove route

---

### 3.2 Structured Logging for Resource Lifecycle
**Files**: All executor/ContextVar touch points  
**Standard**: Structured JSON logs with correlation IDs  
**Pattern**:
```python
# In executor.py submit()
logger.info(json.dumps({
    "event": "executor_submit",
    "correlation_id": correlation_id,
    "queue_depth": executor._work_queue.qsize(),
    "active_threads": len(executor._threads)
}))
```
**Validation**: Log aggregation shows clear lifecycle traces  
**Rollback**: Remove json.dumps, keep basic logging

---

### 3.3 Cron Job Dead Letter Queue
**File**: `src/agents/scheduler.py` (extend `CronJob` model + scheduler logic)  
**New Fields in `cron_jobs` table**:
```sql
ALTER TABLE cron_jobs ADD COLUMN consecutive_failures INTEGER DEFAULT 0;
ALTER TABLE cron_jobs ADD COLUMN last_failure_reason TEXT;
ALTER TABLE cron_jobs ADD COLUMN disabled_after_failures INTEGER DEFAULT 5;
```
**Logic**:
- On job failure: increment `consecutive_failures`, store error
- If `consecutive_failures >= disabled_after_failures`: set `enabled=0`, alert
- On success: reset `consecutive_failures=0`
- Admin API to re-enable after fix
**Validation**: Force cron job to fail 5x → auto-disables, admin can re-enable  
**Rollback**: Remove columns, logic

---

### 3.4 Integration Test Matrix
**New Directory**: `tests/stability/`  
**Test Scenarios** (pytest + asyncio):
```python
# tests/stability/test_concurrent_load.py
async def test_concurrent_cron_chat_kanban():
    """5 cron jobs + 3 chat sessions + 2 kanban workflows simultaneously."""
    
async def test_crash_recovery():
    """Kill -9 during agent execution → restart → verify no temp leaks, DB intact."""
    
async def test_provider_outage_cascade():
    """Simulate primary LLM down → verify fallback with backoff, no thundering herd."""
    
async def test_context_isolation():
    """Run two kanban tasks same time → verify separate temp dirs, no cross-contamination."""
```
**Validation**: All tests pass in CI, run nightly  
**Rollback**: Delete test directory

---

## 📦 Migration & Deployment Checklist

### Pre-Deployment
- [ ] Backup `memory.db` → `memory.db.backup.YYYYMMDD`
- [ ] Backup `.env` → `.env.backup.YYYYMMDD`
- [ ] Document current `.env` values: `AGENT_MAX_ITERATIONS`, provider configs
- [ ] Verify test environment mirrors prod (same Python, deps)

### Wave 1 Deployment (Canary)
- [ ] Deploy 1.1 (SQLite PRAGMA) → monitor 1 hour
- [ ] Deploy 1.2 (ContextVar cleanup) → monitor 1 hour  
- [ ] Deploy 1.3 (CLI timeout) → monitor 30 min
- [ ] Deploy 1.4 (Circuit breaker backoff) → monitor 1 hour
- [ ] Deploy 1.5 (Length continuation bound) → monitor 30 min

### Wave 2 Deployment (Staged)
- [ ] Create `executor.py` → deploy → verify thread count
- [ ] Add ContextVar decorator → deploy → chaos test
- [ ] Add circuit breaker persistence → deploy → restart test
- [ ] Add DB index → deploy → verify query plan
- [ ] Refactor cron execution → deploy → load test

### Wave 3 Deployment
- [ ] Add health endpoint → deploy → verify monitoring picks up
- [ ] Add structured logging → deploy → verify log format
- [ ] Add dead letter queue → deploy → simulate failures
- [ ] Add integration tests → run in CI

### Post-Deployment Validation (24h)
- [ ] Zero "database is locked" errors
- [ ] Zero CLI hangs
- [ ] Temp dir size stable < 500MB
- [ ] Circuit breaker state changes < 5/hour
- [ ] Cron job success rate > 99%
- [ ] No context cross-contamination in logs

---

## 🔄 Rollback Procedures

| Wave | Rollback Command | Time |
|------|------------------|------|
| 1.1 | `git checkout HEAD -- src/memory/db.py` | 1 min |
| 1.2 | `git checkout HEAD -- src/agents/runner.py src/agents/orchestrator.py src/agents/harness.py` | 2 min |
| 1.3 | `git checkout HEAD -- src/ui/cli.py` | 1 min |
| 1.4 | `git checkout HEAD -- src/api/llm.py` | 1 min |
| 1.5 | `git checkout HEAD -- src/api/llm.py` | 1 min |
| 2.1 | `rm src/utils/executor.py && git checkout HEAD -- src/agents/scheduler.py src/agents/runner.py src/memory/memory_manager.py` | 3 min |
| 2.2 | `git checkout HEAD -- src/agents/harness.py` | 1 min |
| 2.3 | `git checkout HEAD -- src/api/llm.py src/memory/db.py` | 2 min |
| 2.4 | `sqlite3 memory.db "DROP INDEX idx_cron_jobs_due;"` | 30 sec |
| 2.5 | `git checkout HEAD -- src/agents/scheduler.py` | 1 min |
| 3.x | `git revert <commit>` per feature | 2 min each |

---

## 📈 Success Metrics

| Metric | Baseline (Est.) | Target | Measurement |
|--------|-----------------|--------|-------------|
| DB lock errors/hour | ~50 | 0 | Log grep |
| CLI hang incidents/day | ~5 | 0 | User reports |
| Temp dir growth/day | ~200MB | <50MB | `du -sh temp/` |
| Circuit breaker storms/day | ~3 | 0 | Metrics |
| Cron job failure rate | ~5% | <0.5% | Scheduler logs |
| Context contamination bugs | ~2/week | 0 | Code review |

---

## 📝 Notes for Implementers

1. **Do NOT change public APIs** — all fixes are internal
2. **Test each wave independently** — don't batch deploy
3. **Keep PRs small** — one fix per PR for easier review/rollback
4. **Update `.env.example`** if new config vars added (e.g., `MAX_CONTINUATION_ROUNDS`, `EXECUTOR_MAX_WORKERS`)
5. **Document any new env vars** in `README.md` or `docs/config.md`

---

## 📌 Related Files Reference

| Category | Files |
|----------|-------|
| Core Harness | `src/agents/harness.py`, `src/agents/runner.py`, `src/agents/orchestrator.py` |
| Scheduler | `src/agents/scheduler.py` |
| LLM/Providers | `src/api/llm.py` |
| Database | `src/memory/db.py`, `src/memory/memory_manager.py` |
| API | `src/api/main.py` |
| CLI | `src/ui/cli.py` |
| Tools | `src/api/tools/__init__.py` |

---

**Next Step**: Review this plan, approve priority ordering, then begin Wave 1 implementation.