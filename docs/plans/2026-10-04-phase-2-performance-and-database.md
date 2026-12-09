# Giai đoạn 2: Ổn Định Hiệu Năng & Quản Lý Kết Nối Database Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Giải quyết triệt để rò rỉ File Descriptor và kết nối SQLite (FD Leak), loại bỏ tắc nghẽn database lock bằng SQLite Connection Pool & Context Manager an toàn, tối ưu hóa đọc file log `/monitor/logs` từ $O(\text{filesize})$ xuống $O(1)$ memory, và ngăn chặn rò rỉ bộ nhớ trong `agent_status` bằng cơ chế Bounded LRU + TTL Eviction.

**Architecture:** 
- Xây dựng module `SQLiteConnectionPool` thread-safe quản lý hàng đợi kết nối tái sử dụng với chế độ WAL (`PRAGMA journal_mode=WAL; PRAGMA busy_timeout=30000;`).
- Cung cấp wrapper `PooledConnectionWrapper` và context manager `connection_scope()` tự động commit khi thành công, rollback khi có lỗi và hoàn trả kết nối về pool trong khối `finally` 100% thời gian.
- Thay thế `f.readlines()` trong `/monitor/logs` bằng cơ chế đọc ngược nhị phân theo block (`read_last_lines`) từ cuối file log mà không nạp toàn bộ file vào RAM.
- Củng cố `AgentStatusManager` với giới hạn cứng `max_entries` thông qua thuật toán LRU kết hợp dọn dẹp các session `idle` hết hạn TTL.

**Tech Stack:** Python 3.9+, SQLite3 (WAL mode), FastAPI, Pytest, `queue.Queue`, `threading.RLock`, `collections.OrderedDict`, `os.SEEK_END`.

## Global Constraints
- Duy trì 100% tương thích ngược (Backward Compatibility) với hơn 300 vị trí đang gọi `_get_db().get_connection()` trong toàn bộ codebase.
- Tuyệt đối không để xảy ra rò rỉ File Descriptor khi các truy vấn ném ngoại lệ (Exception safety via `try...finally`).
- Không phá vỡ hợp đồng API của frontend Next.js (port 3000/5020) và CLI.
- Mọi task đều phải tuân thủ nghiêm ngặt quy trình TDD Red-Green-Refactor, có test case độc lập kiểm chứng trước và sau khi viết mã nguồn.

---

### Task 1: Xây Dựng SQLite Connection Pool & Context Manager An Toàn (`PERF-01`)

**Files:**
- Create: `src/memory/connection_pool.py`
- Modify: `src/memory/db.py:21-27, 1282-1450, 1970-2020`
- Test: `tests/test_db_connection_pool.py`

**Interfaces:**
- Produces: 
  - `class SQLiteConnectionPool(db_path: str, max_connections: int = 10, timeout: float = 30.0)`
  - `class PooledConnectionWrapper(raw_conn: sqlite3.Connection, pool: SQLiteConnectionPool)`
  - `MemoryDB.connection_scope() -> ContextManager[sqlite3.Connection]`
  - `MemoryDB.close() -> None`
- Consumes: Standard library `sqlite3`, `queue`, `threading`, `contextlib`.

- [x] **Step 1: Viết failing test cho Connection Pool & FD Leak**

Tạo file `tests/test_db_connection_pool.py`:
```python
import os
import sqlite3
import threading
import pytest
from src.memory.connection_pool import SQLiteConnectionPool, PooledConnectionWrapper
from src.memory.db import MemoryDB


def test_pool_acquire_and_release(tmp_path):
    db_file = str(tmp_path / "test_pool.db")
    pool = SQLiteConnectionPool(db_file, max_connections=3, timeout=5.0)

    # Acquire connection
    conn1 = pool.acquire()
    assert isinstance(conn1, sqlite3.Connection)
    assert pool.active_count == 1

    # Release connection
    pool.release(conn1)
    assert pool.active_count == 0

    # Re-acquire should reuse the same connection
    conn2 = pool.acquire()
    assert conn2 is conn1
    pool.release(conn2)
    pool.close_all()


def test_pooled_connection_wrapper_context_manager(tmp_path):
    db_file = str(tmp_path / "test_wrapper.db")
    pool = SQLiteConnectionPool(db_file, max_connections=2)

    # Using with wrapper must auto-release
    with PooledConnectionWrapper(pool.acquire(), pool) as conn:
        conn.execute("CREATE TABLE test (id INT, val TEXT)")
        conn.execute("INSERT INTO test VALUES (1, 'hello')")

    # Connection should be back in pool
    assert pool.available_count == 1
    assert pool.active_count == 0

    # Data must be committed
    with PooledConnectionWrapper(pool.acquire(), pool) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT val FROM test WHERE id = 1")
        row = cursor.fetchone()
        assert row[0] == "hello"

    pool.close_all()


def test_memory_db_connection_scope_rollback_on_error(tmp_path):
    db_file = str(tmp_path / "test_mem_scope.db")
    os.environ["DB_PATH"] = db_file
    db = MemoryDB()

    # Create table
    with db.connection_scope() as conn:
        conn.execute("CREATE TABLE users_test (id INT PRIMARY KEY, name TEXT)")

    # Test rollback on exception
    with pytest.raises(ValueError):
        with db.connection_scope() as conn:
            conn.execute("INSERT INTO users_test VALUES (1, 'Alice')")
            raise ValueError("Forced error inside transaction")

    # Verify Alice was NOT committed
    with db.connection_scope() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM users_test")
        assert cursor.fetchone()[0] == 0

    db.close()


def test_concurrent_pool_access_no_deadlock(tmp_path):
    db_file = str(tmp_path / "test_concurrent.db")
    os.environ["DB_PATH"] = db_file
    db = MemoryDB()

    with db.connection_scope() as conn:
        conn.execute("CREATE TABLE counter (id INT PRIMARY KEY, count INT)")
        conn.execute("INSERT INTO counter VALUES (1, 0)")

    def worker(worker_id):
        for _ in range(10):
            with db.connection_scope() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT count FROM counter WHERE id = 1")
                val = cursor.fetchone()[0]
                cursor.execute("UPDATE counter SET count = ? WHERE id = 1", (val + 1,))

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    with db.connection_scope() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT count FROM counter WHERE id = 1")
        assert cursor.fetchone()[0] == 50

    db.close()
```

- [x] **Step 2: Chạy test để xác nhận test thất bại (Red)**

Chạy:
```bash
./venv/bin/pytest tests/test_db_connection_pool.py -v
```
Kỳ vọng: Thất bại với `ModuleNotFoundError: No module named 'src.memory.connection_pool'` hoặc `AttributeError`.

- [x] **Step 3: Cài đặt `src/memory/connection_pool.py` và cập nhật `src/memory/db.py`**

Tạo file `src/memory/connection_pool.py`:
```python
"""
SQLite Connection Pool & Context Management
===========================================
Thread-safe, bounded connection pooling for SQLite with WAL mode,
preventing file descriptor leaks and eliminating connection setup overhead.
"""

import os
import queue
import sqlite3
import threading
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class PooledConnectionWrapper:
    """
    Wrapper around sqlite3.Connection that delegates all calls to the underlying connection
    and guarantees that exiting a `with` block or calling `close()` returns the connection
    to the pool safely.
    """

    def __init__(self, raw_conn: sqlite3.Connection, pool: "SQLiteConnectionPool"):
        self._raw_conn = raw_conn
        self._pool = pool
        self._is_released = False

    def __enter__(self):
        return self._raw_conn

    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            if exc_type is not None:
                self._raw_conn.rollback()
            else:
                self._raw_conn.commit()
        finally:
            self.close()

    def close(self):
        """Release the underlying connection back to the pool."""
        if not self._is_released:
            self._is_released = True
            self._pool.release(self._raw_conn)

    def __getattr__(self, name: str):
        return getattr(self._raw_conn, name)

    def __del__(self):
        if not self._is_released:
            try:
                self.close()
            except Exception:
                pass


class SQLiteConnectionPool:
    """
    Thread-safe bounded SQLite connection pool.
    Reuses open connections across requests to minimize open/close syscalls and avoid FD exhaustion.
    """

    def __init__(self, db_path: str, max_connections: int = 10, timeout: float = 30.0):
        self.db_path = db_path
        self.max_connections = max(1, max_connections)
        self.timeout = timeout
        self._pool: queue.Queue[sqlite3.Connection] = queue.Queue(maxsize=self.max_connections)
        self._created_count = 0
        self._lock = threading.Lock()
        self._closed = False

    @property
    def active_count(self) -> int:
        with self._lock:
            return self._created_count - self._pool.qsize()

    @property
    def available_count(self) -> int:
        return self._pool.qsize()

    def _create_connection(self) -> sqlite3.Connection:
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)
            
        conn = sqlite3.connect(self.db_path, timeout=self.timeout, check_same_thread=False)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA busy_timeout=30000;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def acquire(self) -> sqlite3.Connection:
        """Acquires a raw SQLite connection from the pool or creates a new one."""
        if self._closed:
            raise RuntimeError("Cannot acquire connection from a closed SQLiteConnectionPool")

        try:
            return self._pool.get_nowait()
        except queue.Empty:
            with self._lock:
                if self._created_count < self.max_connections:
                    self._created_count += 1
                    try:
                        return self._create_connection()
                    except Exception:
                        self._created_count -= 1
                        raise

            # Pool is saturated, wait for an available connection
            try:
                return self._pool.get(timeout=self.timeout)
            except queue.Empty:
                raise TimeoutError(f"Timed out waiting for available SQLite connection after {self.timeout}s")

    def acquire_managed(self) -> PooledConnectionWrapper:
        """Acquires a connection wrapped in PooledConnectionWrapper for safe context management."""
        raw_conn = self.acquire()
        return PooledConnectionWrapper(raw_conn, self)

    def release(self, conn: sqlite3.Connection):
        """Releases a connection back to the pool after rolling back uncommitted transactions."""
        if self._closed:
            try:
                conn.close()
            except Exception:
                pass
            return

        try:
            # Always rollback any uncommitted state so next caller gets a clean connection
            conn.rollback()
            self._pool.put_nowait(conn)
        except (queue.Full, Exception):
            try:
                conn.close()
            except Exception:
                pass
            with self._lock:
                self._created_count = max(0, self._created_count - 1)

    def close_all(self):
        """Closes all connections in the pool and marks pool as closed."""
        with self._lock:
            self._closed = True
            while not self._pool.empty():
                try:
                    conn = self._pool.get_nowait()
                    conn.close()
                except Exception:
                    pass
            self._created_count = 0
```

Trong `src/memory/db.py`:
- Thêm import:
  ```python
  from contextlib import contextmanager
  from src.memory.connection_pool import SQLiteConnectionPool, PooledConnectionWrapper
  ```
- Khởi tạo pool trong `MemoryDB.__init__`:
  ```python
  self._pool = SQLiteConnectionPool(self.db_path, max_connections=15, timeout=30.0)
  ```
- Cập nhật `get_connection` và bổ sung `connection_scope`:
  ```python
  def get_connection(self):
      """Returns a managed connection wrapper that is 100% backward-compatible and returns to pool on close/__exit__."""
      return self._pool.acquire_managed()

  @contextmanager
  def connection_scope(self):
      """Safe context manager that guarantees commit on success, rollback on error, and connection release in finally."""
      managed = self.get_connection()
      raw_conn = managed._raw_conn
      try:
          yield raw_conn
          raw_conn.commit()
      except Exception:
          try:
              raw_conn.rollback()
          except Exception:
              pass
          raise
      finally:
          managed.close()

  def close(self):
      """Closes all pooled connections."""
      if hasattr(self, "_pool"):
          self._pool.close_all()
  ```
- Thay thế 16 vị trí `with self.get_connection() as conn:` trong `src/memory/db.py` (lines 1282, 1291, 1338, 1372, 1379, 1388, 1397, 1407, 1416, 1425, 1431, 1447, 2023, 2046, 2065, 2079) thành `with self.connection_scope() as conn:`.
- Sửa `ensure_schema()` trong `src/memory/db.py` dùng `with self.connection_scope() as conn:`.

- [x] **Step 4: Chạy test để xác nhận test vượt qua (Green)**

Chạy:
```bash
./venv/bin/pytest tests/test_db_connection_pool.py -v
```
Kỳ vọng: Toàn bộ 4 test cases đều PASS.

- [x] **Step 5: Commit thay đổi Task 1**

```bash
git add src/memory/connection_pool.py src/memory/db.py tests/test_db_connection_pool.py
git commit -m "feat(perf): implement SQLite connection pool and connection_scope context manager"
```

---

### Task 2: Loại Bỏ Import-time Side Effect & Dọn Dẹp Schema Migration (`PERF-04`)

**Files:**
- Modify: `src/memory/db.py:2482-2485`, `src/api/main.py:117-130`, `tests/conftest.py:50-77`
- Test: `tests/test_db_import_performance.py`

**Interfaces:**
- Produces: Fast import of `src.memory.db` (< 0.5s), clean lifecycle management in FastAPI `lifespan` and test fixtures.
- Consumes: `MemoryDB.ensure_schema()`, `MemoryDB.close()`.

- [x] **Step 1: Viết failing test đo lường thời gian import và sự sạch sẽ của side effect**

Tạo file `tests/test_db_import_performance.py`:
```python
import subprocess
import sys


def test_import_db_module_under_threshold():
    """Verify that importing src.memory.db in a clean python process takes less than 0.5s."""
    cmd = [
        sys.executable,
        "-c",
        "import time; t0 = time.time(); import src.memory.db; print(f'{time.time() - t0:.4f}')"
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    duration = float(result.stdout.strip())
    assert duration < 0.5, f"Importing src.memory.db took too long: {duration}s"


def test_memory_db_clean_teardown(tmp_path):
    """Verify that MemoryDB can be cleanly created and closed without hanging."""
    import src.memory.db as db_module
    db = db_module.MemoryDB()
    # Execute a simple query
    with db.connection_scope() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        assert cursor.fetchone()[0] == 1
    db.close()
    assert db._pool.active_count == 0
```

- [x] **Step 2: Chạy test để xác nhận baseline**

Chạy:
```bash
./venv/bin/pytest tests/test_db_import_performance.py -v
```

- [x] **Step 3: Tối ưu hóa import và teardown**

1. Tại cuối file `src/memory/db.py`:
   Xóa bỏ dòng 2484 `memory_db.ensure_schema()` vì nó chạy trùng lặp với `__init__`.
   ```python
   # File: src/memory/db.py
   memory_db = MemoryDB()
   ```

2. Trong `src/api/main.py` trong hàm `lifespan`:
   Đảm bảo `memory_db.ensure_schema()` được gọi an toàn khi ứng dụng khởi động và đóng connection pool khi tắt server:
   ```python
   # File: src/api/main.py
   @asynccontextmanager
   async def lifespan(app):
       logger.info("Starting up Agent OS Backend...")
       from src.memory.db import memory_db
       try:
           memory_db.ensure_schema()
       except Exception as schema_err:
           logger.error(f"Failed to ensure DB schema at startup: {schema_err}")

       # ... (rest of startup tasks)
       yield

       logger.info("Shutting down Agent OS Backend...")
       try:
           memory_db.close()
       except Exception as e:
           logger.warning(f"Error closing memory_db pool: {e}")
   ```

3. Trong `tests/conftest.py`:
   Cập nhật fixture `isolate_db` để đóng pool sau khi mỗi test kết thúc:
   ```python
   # File: tests/conftest.py
   @pytest.fixture(autouse=True)
   def isolate_db(tmp_path, monkeypatch):
       # ...
       fresh = db_module.MemoryDB()
       monkeypatch.setattr(db_module, "memory_db", fresh)
       # ...
       yield fresh
       try:
           fresh.close()
       except Exception:
           pass
       if previous is None:
           os.environ.pop("DB_PATH", None)
       else:
           os.environ["DB_PATH"] = previous
   ```

- [x] **Step 4: Chạy test xác nhận kết quả (Green)**

Chạy:
```bash
./venv/bin/pytest tests/test_db_import_performance.py -v
```
Kỳ vọng: Cả 2 tests đều PASS.

- [x] **Step 5: Commit thay đổi Task 2**

```bash
git add src/memory/db.py src/api/main.py tests/conftest.py tests/test_db_import_performance.py
git commit -m "perf(db): eliminate redundant import-time schema migration and add clean pool teardown"
```

---

### Task 3: Tối Ưu Hóa Endpoint `/monitor/logs` Tránh OOM (`PERF-02`)

**Files:**
- Create: `src/utils/file_tail.py`
- Modify: `src/api/main.py:228-245`
- Test: `tests/test_monitor_logs_memory.py`

**Interfaces:**
- Produces: `read_last_lines(file_path: str, n: int = 100, chunk_size: int = 8192) -> list[str]`
- Consumes: Standard library `os`, `io`.

- [x] **Step 1: Viết failing test cho `read_last_lines` và `/monitor/logs`**

Tạo file `tests/test_monitor_logs_memory.py`:
```python
import os
import pytest
from starlette.testclient import TestClient
from src.utils.file_tail import read_last_lines
from src.api.main import app


def test_read_last_lines_empty_file(tmp_path):
    log_file = tmp_path / "empty.log"
    log_file.write_text("", encoding="utf-8")
    lines = read_last_lines(str(log_file), n=100)
    assert lines == []


def test_read_last_lines_fewer_than_n(tmp_path):
    log_file = tmp_path / "small.log"
    content = "\n".join([f"Line {i}" for i in range(10)]) + "\n"
    log_file.write_text(content, encoding="utf-8")
    lines = read_last_lines(str(log_file), n=100)
    assert len(lines) == 10
    assert lines[0].strip() == "Line 0"
    assert lines[-1].strip() == "Line 9"


def test_read_last_lines_large_file(tmp_path):
    log_file = tmp_path / "large.log"
    # Generate 5,000 lines
    with open(log_file, "w", encoding="utf-8") as f:
        for i in range(5000):
            f.write(f"Log event {i}: Sample output with utf-8 chars: Tiếng Việt có dấu {i}\n")

    lines = read_last_lines(str(log_file), n=100)
    assert len(lines) == 100
    assert "Log event 4999:" in lines[-1]
    assert "Log event 4900:" in lines[0]


def test_monitor_logs_endpoint_returns_last_lines(tmp_path, monkeypatch):
    client = TestClient(app)
    mock_log = tmp_path / "agent-os.log"
    with open(mock_log, "w", encoding="utf-8") as f:
        for i in range(250):
            f.write(f"Server log record {i}\n")

    import src.api.main as main_mod
    monkeypatch.setattr(main_mod, "LOG_FILE", str(mock_log))

    response = client.get("/monitor/logs")
    assert response.status_code == 200
    data = response.json()
    assert "logs" in data
    assert len(data["logs"]) == 100
    assert "Server log record 249" in data["logs"][-1]
```

- [x] **Step 2: Chạy test để xác nhận thất bại (Red)**

Chạy:
```bash
./venv/bin/pytest tests/test_monitor_logs_memory.py -v
```
Kỳ vọng: Thất bại vì `src.utils.file_tail` chưa tồn tại.

- [x] **Step 3: Cài đặt `src/utils/file_tail.py` và cập nhật `src/api/main.py`**

Tạo file `src/utils/file_tail.py`:
```python
"""
File Tail Utility
=================
High-performance, memory-efficient reverse-block file reader for streaming/tailing logs.
Reads from the end of file in reverse chunks without loading the entire file into memory.
"""

import os
from typing import List


def read_last_lines(file_path: str, n: int = 100, chunk_size: int = 8192) -> List[str]:
    """
    Reads the last `n` lines from `file_path` in reverse order using chunks.
    Guarantees O(n * line_length) memory consumption regardless of file size.
    """
    if n <= 0 or not os.path.exists(file_path):
        return []

    file_size = os.path.getsize(file_path)
    if file_size == 0:
        return []

    buffer = bytearray()

    with open(file_path, "rb") as f:
        remaining_bytes = file_size
        f.seek(0, os.SEEK_END)

        while remaining_bytes > 0:
            read_size = min(remaining_bytes, chunk_size)
            remaining_bytes -= read_size
            f.seek(remaining_bytes, os.SEEK_SET)
            chunk = f.read(read_size)

            buffer = bytearray(chunk) + buffer
            # Count newline occurrences
            newline_count = buffer.count(b"\n")
            if newline_count >= n + 1:
                break

        # Decode buffer to string
        text = buffer.decode("utf-8", errors="replace")
        split_lines = text.splitlines(keepends=True)
        return split_lines[-n:]
```

Cập nhật endpoint `/monitor/logs` trong `src/api/main.py:228-245`:
```python
# File: src/api/main.py
from src.utils.file_tail import read_last_lines

@app.get("/monitor/logs")
async def get_logs():
    """
    Returns the last 100 lines of the agent-os.log file using memory-efficient reverse tailing.
    """
    try:
        if not os.path.exists(LOG_FILE):
            return {"logs": []}
            
        lines = read_last_lines(LOG_FILE, n=100)
        return {"logs": lines}
    except Exception as e:
        logger.error(f"Error reading logs: {e}")
        return {"logs": [f"Error reading logs: {e}"]}
```

- [x] **Step 4: Chạy test để xác nhận test vượt qua (Green)**

Chạy:
```bash
./venv/bin/pytest tests/test_monitor_logs_memory.py -v
```
Kỳ vọng: Toàn bộ 4 test cases đều PASS.

- [x] **Step 5: Commit thay đổi Task 3**

```bash
git add src/utils/file_tail.py src/api/main.py tests/test_monitor_logs_memory.py
git commit -m "perf(api): replace f.readlines() with memory-bounded reverse tail reader for /monitor/logs"
```

---

### Task 4: Quản Lý Vòng Đời `agent_status` & Bounded LRU + TTL Eviction (`PERF-03`)

**Files:**
- Modify: `src/api/chat/state_manager.py`
- Test: `tests/test_agent_status_ttl.py`

**Interfaces:**
- Produces:
  - `AgentStatusManager(max_idle_seconds: int = 3600, max_entries: int = 1000)`
  - Methods: `cleanup_stale_sessions() -> int`, `__getitem__`, `__setitem__`, `get`, `pop`, `clear`.
- Consumes: Standard library `time`, `threading`, `collections.OrderedDict`.

- [x] **Step 1: Viết failing test cho LRU bounds và active TTL eviction**

Tạo file `tests/test_agent_status_ttl.py`:
```python
import time
import threading
from src.api.chat.state_manager import AgentStatusManager


def test_agent_status_strict_lru_cap():
    """Ensure that the manager NEVER exceeds max_entries even when all items are newly created."""
    manager = AgentStatusManager(max_idle_seconds=3600, max_entries=5)

    # Insert 15 items rapidly
    for i in range(15):
        manager[f"session_{i}"] = {"status": "thinking", "steps": []}

    # Size must strictly be <= 5
    assert len(manager) <= 5
    # The oldest keys (session_0 to session_9) must have been evicted by LRU
    assert "session_0" not in manager
    assert "session_1" not in manager
    # The most recent key must be retained
    assert "session_14" in manager


def test_agent_status_ttl_expiration():
    """Ensure that items idle longer than max_idle_seconds are evicted."""
    manager = AgentStatusManager(max_idle_seconds=0.1, max_entries=100)

    manager["sess_old"] = {"status": "idle", "steps": []}
    time.sleep(0.15)
    manager["sess_new"] = {"status": "thinking", "steps": []}

    # Explicit cleanup or trigger on access
    evicted = manager.cleanup_stale_sessions()
    assert evicted >= 1
    assert "sess_old" not in manager
    assert "sess_new" in manager


def test_agent_status_concurrency_stress():
    """Verify thread-safety when multiple threads concurrently set, get and mutate status."""
    manager = AgentStatusManager(max_idle_seconds=10, max_entries=20)
    errors = []

    def worker(worker_id):
        try:
            for i in range(50):
                key = f"worker_{worker_id}_sess_{i}"
                manager[key] = {"status": "thinking", "steps": [f"step_{i}"]}
                _ = manager.get(key)
                if key in manager:
                    manager[key]["status"] = "idle"
        except Exception as e:
            errors.append(e)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(errors) == 0
    assert len(manager) <= 20
```

- [x] **Step 2: Chạy test để xác nhận hành vi hiện tại không thỏa mãn strict LRU (Red)**

Chạy:
```bash
./venv/bin/pytest tests/test_agent_status_ttl.py -v
```
Kỳ vọng: `test_agent_status_strict_lru_cap` thất bại vì logic hiện tại chỉ prune khi items > `max_idle_seconds`.

- [x] **Step 3: Cập nhật `src/api/chat/state_manager.py` với Bounded LRU + TTL**

Cập nhật `src/api/chat/state_manager.py`:
```python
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
            # First prune any expired items, then enforce hard cap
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
```

- [x] **Step 4: Chạy test để xác nhận test vượt qua (Green)**

Chạy:
```bash
./venv/bin/pytest tests/test_agent_status_ttl.py tests/test_chatbot_agents_comprehensive.py -v
```
Kỳ vọng: Cả test mới và test hiện có của `AgentStatusManager` đều PASS 100%.

- [x] **Step 5: Commit thay đổi Task 4**

```bash
git add src/api/chat/state_manager.py tests/test_agent_status_ttl.py
git commit -m "fix(state): enforce strict LRU upper bound and active TTL eviction on AgentStatusManager"
```

---

### Task 5: Chạy Toàn Bộ Regression Suite & Kiểm Chứng Không Hồi Quy

**Files:**
- Test all:
  - `tests/test_db_connection_pool.py`
  - `tests/test_db_import_performance.py`
  - `tests/test_monitor_logs_memory.py`
  - `tests/test_agent_status_ttl.py`
  - `tests/test_memory_db.py`
  - `tests/test_cors_security.py`
  - `tests/test_pty_security.py`
  - `tests/test_auto_heal_security.py`
  - `tests/test_auth_security.py`
  - `tests/test_api_endpoints.py`

- [x] **Step 1: Thực thi kiểm thử trọn bộ Phase 1 + Phase 2**

Chạy:
```bash
./venv/bin/pytest tests/test_db_connection_pool.py tests/test_db_import_performance.py tests/test_monitor_logs_memory.py tests/test_agent_status_ttl.py tests/test_memory_db.py tests/test_cors_security.py tests/test_pty_security.py tests/test_auto_heal_security.py tests/test_auth_security.py tests/test_api_endpoints.py -v
```
Kỳ vọng: Tất cả các bài kiểm tra đều vượt qua 100% (Green).

- [x] **Step 2: Commit xác nhận hoàn thành Giai đoạn 2**

```bash
git commit --allow-empty -m "chore: verify phase 2 performance and database stability suite"
```
