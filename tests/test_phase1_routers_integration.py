"""Integration tests for Phase 1 approvals_router, audit_router, and orchestrator policy wiring."""

import sqlite3
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.database.migrations.schema import init_all_tables
from src.api.approvals_router import approvals_router
from src.api.audit_router import audit_router


class _FakeDB:
    def __init__(self, conn):
        self.conn = conn


def _setup_client(monkeypatch):
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    init_all_tables(conn)
    fake_db = _FakeDB(conn)

    import src.api.approvals_router as appr_mod
    import src.api.audit_router as audit_mod
    monkeypatch.setattr(appr_mod, "_get_conn", lambda: conn)
    monkeypatch.setattr(audit_mod, "_get_conn", lambda: conn)

    app = FastAPI()
    app.include_router(approvals_router, prefix="/api/v1")
    app.include_router(audit_router, prefix="/api/v1")
    return TestClient(app), conn, fake_db


def test_policy_and_unattended_loosening_blocked(monkeypatch):
    client, conn, _ = _setup_client(monkeypatch)
    try:
        # Unattended run trying to loosen mode to auto MUST get 403
        r = client.put(
            "/api/v1/approvals/policy",
            json={"scope": "crew", "scope_id": "c1", "mode": "auto", "initiator_kind": "routine"},
        )
        assert r.status_code == 403

        # Person setting mode to auto succeeds and records audit
        r2 = client.put(
            "/api/v1/approvals/policy",
            json={"scope": "crew", "scope_id": "c1", "mode": "auto", "ask_before": "every_change", "initiator_kind": "person"},
        )
        assert r2.status_code == 200
        assert r2.json()["mode"] == "auto"

        snap = client.get("/api/v1/approvals/policy?crew_id=c1")
        assert snap.status_code == 200
        assert snap.json()["mode"] == "auto"
        assert snap.json()["ask_before"] == "every_change"

        # Audit log should have both refused & allowed entries
        logs = client.get("/api/v1/audit-logs?crew_id=c1").json()["items"]
        assert len(logs) == 2
        assert {l["outcome"] for l in logs} == {"refused", "allowed"}
    finally:
        conn.close()


def test_tool_permissions_and_csv_export(monkeypatch):
    client, conn, _ = _setup_client(monkeypatch)
    try:
        # Unattended always_allow MUST get 403
        r_bad = client.put(
            "/api/v1/approvals/tool-permissions",
            json={"scope": "crew", "scope_id": "c1", "app_id": "gmail", "tool_name": "send_email", "level": "always_allow", "initiator_kind": "goal"},
        )
        assert r_bad.status_code == 403

        # Spoofing attempt: X-OpenBot-Initiator=routine + body claiming person MUST STILL get 403
        r_spoof = client.put(
            "/api/v1/approvals/tool-permissions",
            headers={"X-OpenBot-Initiator": "routine"},
            json={"scope": "crew", "scope_id": "c1", "app_id": "gmail", "tool_name": "send_email", "level": "always_allow", "initiator_kind": "person"},
        )
        assert r_spoof.status_code == 403

        # Person can set blocked
        r_ok = client.put(
            "/api/v1/approvals/tool-permissions",
            json={"scope": "crew", "scope_id": "c1", "app_id": "gmail", "tool_name": "send_email", "level": "blocked"},
        )
        assert r_ok.status_code == 200

        # List permissions
        perms = client.get("/api/v1/approvals/tool-permissions?scope=crew&scope_id=c1").json()
        assert len(perms) == 1
        assert perms[0]["level"] == "blocked"

        # Export CSV
        exp = client.get("/api/v1/audit-logs/export?crew_id=c1")
        assert exp.status_code == 200
        assert "text/csv" in exp.headers["content-type"]
        assert exp.headers["openbot-export-row-count"] == "1"
    finally:
        conn.close()
