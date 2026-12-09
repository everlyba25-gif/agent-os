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
                if self._raw_conn.in_transaction:
                    self._raw_conn.rollback()
            else:
                if self._raw_conn.in_transaction:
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

    def __setattr__(self, name: str, value):
        if name in ("_raw_conn", "_pool", "_is_released"):
            super().__setattr__(name, value)
        else:
            setattr(self._raw_conn, name, value)

    def __del__(self):
        if not getattr(self, "_is_released", True):
            try:
                self.close()
            except Exception as err:
                logger.debug(f"Error releasing pooled SQLite connection during GC: {err}")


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
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA busy_timeout=10000;")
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
            except Exception as err:
                logger.debug(f"Error closing SQLite connection on closed pool: {err}")
            return

        try:
            # Always rollback any uncommitted state and restore default row_factory
            if conn.in_transaction:
                conn.rollback()
            conn.row_factory = sqlite3.Row
            self._pool.put_nowait(conn)
        except (queue.Full, Exception) as rel_err:
            logger.debug(f"Discarding SQLite connection instead of returning to pool: {rel_err}")
            try:
                conn.close()
            except Exception as close_err:
                logger.debug(f"Error closing discarded SQLite connection: {close_err}")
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
                except Exception as err:
                    logger.debug(f"Error closing SQLite connection during pool shutdown: {err}")
            self._created_count = 0
