"""Tests for Production Hardening:
- History API endpoint exception safety (cursor / conn initialization)
- Settings API admin role enforcement & secret masking
- Settings API CRLF injection prevention
- PTY WebSocket admin role enforcement
- Chat message validation (length limits and non-empty)
"""

import os
import sys
import pytest
from datetime import timedelta
from fastapi.testclient import TestClient

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.api.main import app
from src.safety.auth import create_access_token
from src.memory.db import memory_db


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture(autouse=True)
def seed_test_users(isolate_db):
    """Ensure test users exist in DB with proper roles."""
    import src.memory.db as db_module
    db = db_module.memory_db
    if not db.get_user_by_username("admin_user"):
        db.create_user(username="admin_user", hashed_password="pw", role="admin")
    if not db.get_user_by_username("viewer_user"):
        db.create_user(username="viewer_user", hashed_password="pw", role="viewer")


def test_history_endpoint_does_not_crash(client):
    """Xác nhận GET /history không bị lỗi NameError: cursor is not defined."""
    response = client.get("/history")
    assert response.status_code == 200
    data = response.json()
    assert "sessions" in data
    assert isinstance(data["sessions"], list)


def test_settings_env_requires_admin_token(client):
    """Xác nhận GET /settings/env từ chối truy cập không có token hoặc không phải admin."""
    # 1. Anonymous request -> 401
    r_anon = client.get("/settings/env")
    assert r_anon.status_code in (401, 403)

    # 2. Viewer role request -> 403
    viewer_token = create_access_token({"sub": "viewer_user", "role": "viewer"})
    r_viewer = client.get("/settings/env", headers={"Authorization": f"Bearer {viewer_token}"})
    assert r_viewer.status_code == 403

    # 3. Admin role request -> 200
    admin_token = create_access_token({"sub": "admin_user", "role": "admin"})
    r_admin = client.get("/settings/env", headers={"Authorization": f"Bearer {admin_token}"})
    assert r_admin.status_code == 200


def test_settings_env_masks_sensitive_values(client):
    """Xác nhận GET /settings/env tự động che giấu các khóa nhạy cảm (API keys, passwords)."""
    admin_token = create_access_token({"sub": "admin_user", "role": "admin"})
    r = client.get("/settings/env", headers={"Authorization": f"Bearer {admin_token}"})
    assert r.status_code == 200
    env_data = r.json().get("env", {})
    
    # Check that keys containing KEY, PASS, SECRET, TOKEN do not expose plaintext
    for k, v in env_data.items():
        upper = k.upper()
        if any(secret_term in upper for secret_term in ("KEY", "SECRET", "PASS", "TOKEN")):
            if v:
                assert "masked" in v or "***" in v or v == "********"


def test_settings_env_blocks_crlf_injection(client):
    """Xác nhận POST /settings/env từ chối key hoặc value có chứa ký tự xuống dòng CRLF."""
    admin_token = create_access_token({"sub": "admin_user", "role": "admin"})
    payload = {"env_vars": {"MALICIOUS_KEY\nINJECTED": "value"}}
    r = client.post("/settings/env", json=payload, headers={"Authorization": f"Bearer {admin_token}"})
    assert r.status_code == 400

    payload_val = {"env_vars": {"SAFE_KEY": "value\nEVIL=true"}}
    r_val = client.post("/settings/env", json=payload_val, headers={"Authorization": f"Bearer {admin_token}"})
    assert r_val.status_code == 400


def test_pty_rejects_viewer_role(client):
    """Xác nhận WebSocket /pty từ chối người dùng có role viewer (chỉ cho phép admin)."""
    from starlette.websockets import WebSocketDisconnect
    viewer_token = create_access_token({"sub": "viewer_user", "role": "viewer"})
    with pytest.raises(WebSocketDisconnect) as exc_info:
        with client.websocket_connect(f"/pty?token={viewer_token}") as websocket:
            websocket.receive_text()
    assert exc_info.value.code == 1008


def test_chat_message_validation(client):
    """Xác nhận /chat từ chối tin nhắn rỗng hoặc tin nhắn vượt quá giới hạn 50,000 ký tự."""
    # Blank message
    r_blank = client.post("/chat", json={"session_id": "s1", "message": "   "})
    assert r_blank.status_code == 422

    # Oversized message (> 50k chars)
    oversized = "A" * 50001
    r_over = client.post("/chat", json={"session_id": "s1", "message": oversized})
    assert r_over.status_code == 422
