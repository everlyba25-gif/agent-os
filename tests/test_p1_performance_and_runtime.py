import sqlite3
import threading
import time
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from src.api.main import app
from src.database.connection import DatabaseConnectionManager
from src.memory.db import MemoryDB
from src.safety.auth import create_access_token
from src.safety.crypto import get_encryption_key
from src.safety.ratelimit import SlidingWindowRateLimiter, rate_limiter


def test_connection_manager_uses_pool_and_resets_on_db_path_change(tmp_path):
    db1 = str(tmp_path / "one.db")
    db2 = str(tmp_path / "two.db")
    mgr = DatabaseConnectionManager(db_path=db1, max_connections=4)

    with mgr.get_connection() as conn:
        assert isinstance(conn.execute("SELECT 1 AS ok").fetchone(), sqlite3.Row)
        assert mgr._pool is not None
        assert mgr._pool.active_count == 1

    assert mgr._pool.available_count == 1

    # Changing db_path must close old pool and open a new one
    old_pool = mgr._pool
    mgr.db_path = db2
    assert old_pool._closed is True

    with mgr.get_connection() as conn2:
        conn2.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, val TEXT)")
        conn2.execute("INSERT INTO t (val) VALUES ('hello')")

    with mgr.get_connection() as conn3:
        row = conn3.execute("SELECT val FROM t").fetchone()
        assert row["val"] == "hello"

    mgr.close()


def test_memory_db_close_closes_pool(tmp_path):
    db_file = str(tmp_path / "mem.db")
    mdb = MemoryDB(db_path=db_file)
    with mdb.get_connection() as conn:
        conn.execute("SELECT 1").fetchone()
    assert mdb.conn_mgr._pool is not None
    pool_ref = mdb.conn_mgr._pool
    mdb.close()
    assert pool_ref._closed is True


def test_sqlite_pool_concurrent_reads_and_writes(tmp_path):
    db_file = str(tmp_path / "concurrent.db")
    mgr = DatabaseConnectionManager(db_path=db_file, max_connections=6)
    with mgr.transaction() as conn:
        conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY AUTOINCREMENT, worker INT)")

    errors = []

    def worker(idx: int):
        try:
            for _ in range(10):
                with mgr.transaction() as c:
                    c.execute("INSERT INTO items (worker) VALUES (?)", (idx,))
                with mgr.get_connection() as c:
                    c.execute("SELECT COUNT(*) FROM items").fetchone()
        except Exception as exc:
            errors.append(exc)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(12)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert errors == []
    with mgr.get_connection() as conn:
        total = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
        assert total == 120
    mgr.close()


def test_rate_limiter_evicts_expired_and_bounded_keys():
    limiter = SlidingWindowRateLimiter(default_limit=5, window_seconds=1, max_tracked_keys=3, cleanup_interval=0)
    limiter.is_allowed("k1")
    limiter.is_allowed("k2")
    limiter.is_allowed("k3")
    limiter.is_allowed("k4")
    assert len(limiter._history) <= 3

    time.sleep(1.05)
    limiter.is_allowed("k5")
    assert "k1" not in limiter._history
    assert "k5" in limiter._history


def test_rate_limit_middleware_distinct_jwt_buckets(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    rate_limiter.reset()
    client = TestClient(app)

    tok1 = create_access_token({"sub": "user_one", "role": "developer", "tenant_id": "t1"})
    tok2 = create_access_token({"sub": "user_two", "role": "developer", "tenant_id": "t2"})
    # Both JWTs share the exact same first 30 chars ("eyJhbGciOiJIUzI1NiIsInR5cCI6Ik")
    assert tok1[:25] == tok2[:25]

    r1 = client.get("/api/v1/system/health", headers={"Authorization": f"Bearer {tok1}"})
    r2 = client.get("/api/v1/system/health", headers={"Authorization": f"Bearer {tok2}"})
    assert r1.status_code == 200
    assert r2.status_code == 200
    # Second user should have its own fresh remaining count equal to first user's initial remaining
    assert r1.headers.get("X-RateLimit-Remaining") == r2.headers.get("X-RateLimit-Remaining")


def test_crypto_supports_fernet_key_env(monkeypatch):
    test_key = Fernet.generate_key().decode("utf-8")
    monkeypatch.delenv("AGENT_OS_ENCRYPTION_KEY", raising=False)
    monkeypatch.setenv("FERNET_KEY", test_key)
    assert get_encryption_key().decode("utf-8") == test_key
