import os
import sqlite3
from alembic import command
from alembic.config import Config


def test_alembic_upgrade_head_on_clean_sqlite_db(tmp_path, monkeypatch):
    db_file = tmp_path / "alembic_fresh.db"
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("DB_PATH", str(db_file))

    alembic_cfg = Config("alembic.ini")
    command.upgrade(alembic_cfg, "head")

    assert db_file.exists()
    conn = sqlite3.connect(str(db_file))
    try:
        tables = {
            row[0]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        assert "alembic_version" in tables
        assert "agent_profiles" in tables
        assert "users" in tables
        assert "crews" in tables
        assert "kanban_tasks" in tables
        ver = conn.execute("SELECT version_num FROM alembic_version").fetchone()[0]
        assert ver == "0001_initial_schema"
    finally:
        conn.close()
