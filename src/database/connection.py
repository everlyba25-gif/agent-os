"""
Database Connection Manager — Thread-safe SQLite with Connection Pooling & WAL Mode
"""
import os
import sqlite3
import threading
from typing import Optional, Callable
from contextlib import contextmanager

from src.memory.connection_pool import SQLiteConnectionPool, PooledConnectionWrapper


class DatabaseConnectionManager:
    def __init__(
        self,
        db_path: Optional[str] = None,
        max_connections: Optional[int] = None,
        on_first_connect: Optional[Callable[[sqlite3.Connection], None]] = None,
    ):
        self._db_path = db_path or os.getenv("DB_PATH", "memory.db")
        self._max_connections = max_connections or int(os.getenv("SQLITE_POOL_SIZE", "10"))
        self._pool_lock = threading.Lock()
        self._pool: Optional[SQLiteConnectionPool] = None
        self._on_first_connect = on_first_connect
        self._initialized = False

    @property
    def db_path(self) -> str:
        return self._db_path

    @db_path.setter
    def db_path(self, val: str):
        with self._pool_lock:
            if val != self._db_path:
                self._db_path = val
                if self._pool is not None:
                    self._pool.close_all()
                    self._pool = None

    def _get_pool(self) -> SQLiteConnectionPool:
        with self._pool_lock:
            if self._pool is None or self._pool._closed:
                self._pool = SQLiteConnectionPool(
                    db_path=self._db_path,
                    max_connections=self._max_connections,
                    timeout=30.0,
                )
            return self._pool

    def get_connection(self) -> PooledConnectionWrapper:
        conn = self._get_pool().acquire_managed()
        if self._on_first_connect is not None and not self._initialized:
            with self._pool_lock:
                if not self._initialized:
                    self._initialized = True
                    try:
                        self._on_first_connect(conn)
                    except Exception:
                        self._initialized = False
                        conn.close()
                        raise
        return conn

    @contextmanager
    def transaction(self):
        conn = self.get_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def close(self):
        with self._pool_lock:
            if self._pool is not None:
                self._pool.close_all()
                self._pool = None
