"""Tests for Phase 1 OpenBot Chat-First Control Plane DB schema."""

import sqlite3
from src.database.migrations.schema import init_all_tables


def _table_names(conn: sqlite3.Connection) -> set[str]:
    rows = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    return {r[0] for r in rows}


def _index_names(conn: sqlite3.Connection) -> set[str]:
    rows = conn.execute("SELECT name FROM sqlite_master WHERE type='index'").fetchall()
    return {r[0] for r in rows}


def _column_names(conn: sqlite3.Connection, table: str) -> set[str]:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return {r[1] for r in rows}


def test_phase1_schema_idempotent():
    conn = sqlite3.connect(":memory:")
    try:
        init_all_tables(conn)
        init_all_tables(conn)  # must be safe to run twice

        tables = _table_names(conn)
        for expected in (
            "approval_policies",
            "tool_permissions",
            "approval_rules",
            "action_audit_logs",
            "needs_you_items",
        ):
            assert expected in tables, f"Missing table: {expected}"

        indexes = _index_names(conn)
        for idx in (
            "idx_tool_permissions_scope",
            "idx_approval_rules_scope",
            "idx_action_audit_crew_time",
            "idx_action_audit_initiator",
            "idx_needs_you_status",
        ):
            assert idx in indexes, f"Missing index: {idx}"

        cron_cols = _column_names(conn, "cron_tasks")
        for col in ("consecutive_failures", "only_if_rule", "is_draft", "last_simulated_at"):
            assert col in cron_cols, f"Missing cron_tasks column: {col}"
    finally:
        conn.close()
