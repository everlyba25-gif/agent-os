"""
Base Repository — Abstract Data Access Layer
"""
import sqlite3
from src.database.connection import DatabaseConnectionManager


class BaseRepository:
    def __init__(self, conn_mgr: DatabaseConnectionManager):
        self.conn_mgr = conn_mgr

    def get_connection(self) -> sqlite3.Connection:
        return self.conn_mgr.get_connection()

    def init_schema(self) -> None:
        """Initializes all database tables idempotently on the underlying connection."""
        from src.database.migrations.schema import init_all_tables

        conn = self.get_connection()
        try:
            init_all_tables(conn)
        finally:
            conn.close()
