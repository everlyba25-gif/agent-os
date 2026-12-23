"""Unit tests for Unified Audit Ledger redaction, filtering, and safe CSV export."""

import sqlite3
from src.database.migrations.schema import init_all_tables
from src.safety.audit_ledger import (
    escape_csv_cell,
    export_audit_events_csv,
    query_audit_events,
    record_audit_event,
    redact_payload,
)


def _make_conn():
    conn = sqlite3.connect(":memory:")
    init_all_tables(conn)
    return conn


def test_redact_payload_strips_secrets():
    raw = {
        "to": "alice@example.com",
        "api_key": "sk-123456",
        "nested": {"password": "hunter2", "note": "hello"},
    }
    safe = redact_payload(raw)
    assert safe["to"] == "alice@example.com"
    assert "sk-123456" not in str(safe["api_key"])
    assert "[REDACTED len=9]" == safe["api_key"]
    assert "hunter2" not in str(safe["nested"]["password"])
    assert safe["nested"]["note"] == "hello"


def test_escape_csv_cell_prevents_formula_injection():
    assert escape_csv_cell("=SUM(A1:A2)") == "'=SUM(A1:A2)"
    assert escape_csv_cell("+cmd|' /C calc'!A0") == "'+cmd|' /C calc'!A0"
    assert escape_csv_cell("-1+1") == "'-1+1"
    assert escape_csv_cell("@HYPERLINK") == "'@HYPERLINK"
    assert escape_csv_cell("normal text") == "normal text"


def test_record_query_and_nobody_watching_filter():
    conn = _make_conn()
    try:
        record_audit_event(conn, "read_file", "allowed", crew_id="c1", initiator_kind="person")
        record_audit_event(conn, "send_email", "refused", crew_id="c1", initiator_kind="routine", payload={"secret": "xyz"})
        record_audit_event(conn, "delete_file", "paused_for_approval", crew_id="c1", initiator_kind="handoff")

        all_rows = query_audit_events(conn, crew_id="c1")
        assert len(all_rows) == 3

        nw = query_audit_events(conn, crew_id="c1", nobody_watching=True)
        assert len(nw) == 2
        assert {r["initiator_kind"] for r in nw} == {"routine", "handoff"}

        # Ensure secret was never persisted in plaintext
        assert all("xyz" not in str(r["payload_summary"]) for r in nw)
    finally:
        conn.close()


def test_export_csv_escapes_and_audits_itself():
    conn = _make_conn()
    try:
        record_audit_event(
            conn,
            "=EVIL_TOOL()",
            "refused",
            crew_id="c1",
            policy_rule="+rule_1",
            payload={"cmd": "-rm"},
        )
        csv_text, truncated, count = export_audit_events_csv(conn, crew_id="c1")
        assert truncated is False
        assert count == 1
        assert "'=EVIL_TOOL()" in csv_text
        assert "'+rule_1" in csv_text

        # Export must record audit.exported event
        exported = query_audit_events(conn, crew_id="c1", search="audit.exported")
        assert len(exported) == 1
    finally:
        conn.close()
