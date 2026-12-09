import os
import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from src.api.main import app
from src.safety.auth import create_access_token
from src.safety.sandbox import parse_and_validate_allowlisted_command, safe_terminal_execute
from src.sandbox.manager import SandboxManager
from src.safety.tenant import scoped_tenant_filter, set_current_tenant, current_tenant_id
from src.database.migrations.schema import SCHEMA_VERSION


def test_sandbox_allowlist_blocks_chaining_and_unlisted_binaries():
    ok, _, reason = parse_and_validate_allowlisted_command("echo hello; rm -rf /tmp/x")
    assert ok is False
    assert "BLOCKED" in reason

    ok2, _, reason2 = parse_and_validate_allowlisted_command("nc -e /bin/sh 127.0.0.1 4444")
    assert ok2 is False
    assert "allowlist" in reason2.lower()

    ok3, tokens3, _ = parse_and_validate_allowlisted_command("python3 -c 'print(42)'")
    assert ok3 is True
    assert tokens3[0] == "python3"

    out = safe_terminal_execute("echo ok && id", strict_allowlist=True)
    assert "Execution Error: BLOCKED" in out


def test_sandbox_manager_blocks_traversal_and_runs_allowlisted(tmp_path):
    mgr = SandboxManager(base_dir=tmp_path)
    err = mgr.execute_command("agent_p3", "cat ../../.env")
    assert "BLOCKED" in err

    ok_out = mgr.execute_command("agent_p3", "echo sandbox-allowlist-pass")
    assert "sandbox-allowlist-pass" in ok_out
    assert "Exit Code: 0" in ok_out


def test_pty_websocket_auth_and_admin_rbac(client):
    # 1. Missing token -> 1008
    with pytest.raises(WebSocketDisconnect) as exc1:
        with client.websocket_connect("/pty"):
            pass
    assert exc1.value.code == 1008

    # 2. Non-admin token -> 1008
    dev_token = create_access_token({"sub": "dev_pty", "role": "developer"})
    with pytest.raises(WebSocketDisconnect) as exc2:
        with client.websocket_connect(f"/pty?token={dev_token}"):
            pass
    assert exc2.value.code == 1008


def test_documents_router_rejects_unauthenticated_upload_in_prod(client, monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("JWT_SECRET_KEY", "phase3-test-jwt-secret-key-at-least-32-bytes")

    res = client.post(
        "/api/projects/999/okf/bundle/import",
        files={"file": ("bundle.okf", b"dummy", "application/octet-stream")},
    )
    assert res.status_code == 401


def test_schema_migrations_table_records_version(isolate_db):
    with isolate_db.connection_scope() as conn:
        row = conn.execute(
            "SELECT version, name FROM schema_migrations WHERE version = ?",
            (SCHEMA_VERSION,),
        ).fetchone()
    assert row is not None
    assert row[0] == SCHEMA_VERSION


def test_cross_tenant_scoping_helper():
    tok = set_current_tenant("tenant_x")
    try:
        clause, params = scoped_tenant_filter("crews")
        assert "crews.tenant_id = ?" in clause
        assert params == ("tenant_x",)
    finally:
        current_tenant_id.reset(tok)
