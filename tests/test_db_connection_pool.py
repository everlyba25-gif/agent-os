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
                cursor.execute("UPDATE counter SET count = count + 1 WHERE id = 1")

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
