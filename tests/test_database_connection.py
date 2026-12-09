import os
import sqlite3
import pytest
from src.database.connection import DatabaseConnectionManager
from src.repositories.base import BaseRepository

def test_connection_manager_wal_and_transaction(tmp_path):
    db_file = str(tmp_path / "test_conn.db")
    mgr = DatabaseConnectionManager(db_file)
    conn = mgr.get_connection()
    try:
        # Check WAL mode
        cursor = conn.cursor()
        cursor.execute("PRAGMA journal_mode;")
        mode = cursor.fetchone()[0]
        assert str(mode).lower() == "wal"

        # Check busy timeout
        cursor.execute("PRAGMA busy_timeout;")
        timeout = cursor.fetchone()[0]
        assert int(timeout) >= 5000
    finally:
        conn.close()

    # Create table beforehand to test DML rollback
    setup_conn = mgr.get_connection()
    setup_conn.execute("CREATE TABLE test_tx (id INTEGER PRIMARY KEY, val TEXT);")
    setup_conn.commit()
    setup_conn.close()

    # Test transaction rollback on error
    with pytest.raises(ValueError):
        with mgr.transaction() as t_conn:
            t_conn.execute("INSERT INTO test_tx (val) VALUES ('persisted');")
            raise ValueError("Forced error to test rollback")

    # Table should be empty due to rollback
    check_conn = mgr.get_connection()
    try:
        cur = check_conn.cursor()
        cur.execute("SELECT COUNT(*) FROM test_tx;")
        assert cur.fetchone()[0] == 0
    finally:
        check_conn.close()


def test_base_repository_connection_delegation(tmp_path):
    db_file = str(tmp_path / "test_base_repo.db")
    mgr = DatabaseConnectionManager(db_file)
    repo = BaseRepository(mgr)
    conn = repo.get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT 1;")
        res = cur.fetchone()[0]
        assert res == 1
    finally:
        conn.close()
