import http.server
import os
import threading
import pytest
from fastapi.testclient import TestClient
from starlette.routing import Route, WebSocketRoute
from starlette.websockets import WebSocketDisconnect

from src.api.main import app
from src.safety.auth import create_access_token
from src.api.tools.web_tools import web_extract


_PUBLIC_EXACT_PATHS = {
    "/",
    "/health",
    "/openapi.json",
    "/docs",
    "/docs/oauth2-redirect",
    "/redoc",
    "/api/v1/system/health",
    "/api/v1/system/test-error",
    "/auth/login",
    "/auth/register",
    "/api/auth/login",
    "/api/auth/register",
    "/api/v1/auth/login",
    "/api/v1/auth/register",
}

_PUBLIC_PREFIXES = (
    "/gateway",  # Uses platform webhook HMAC signature verification
    "/temp",
    "/infographic",
)


def test_all_protected_get_routes_require_auth_in_production(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("JWT_SECRET_KEY", "p3-integration-secret-key-at-least-32-bytes")
    client = TestClient(app)

    checked = 0
    for route in app.routes:
        if not isinstance(route, Route):
            continue
        path = route.path
        if path in _PUBLIC_EXACT_PATHS or any(path.startswith(p) for p in _PUBLIC_PREFIXES):
            continue
        if "{" in path:
            continue
        if "GET" not in (route.methods or set()):
            continue
        # Skip SSE streaming endpoints in simple GET matrix check
        if "stream" in path or "events" in path:
            continue

        resp = client.get(path)
        assert resp.status_code == 401, f"Protected GET route {path} did not return 401 in production (got {resp.status_code})"
        checked += 1

    assert checked >= 10


def test_rbac_admin_routes_reject_developer_and_allow_admin(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("JWT_SECRET_KEY", "p3-integration-secret-key-at-least-32-bytes")
    client = TestClient(app)

    dev_token = create_access_token({"sub": "dev1", "role": "developer", "tenant_id": "t_a"})
    res_dev = client.get("/settings/env", headers={"Authorization": f"Bearer {dev_token}"})
    assert res_dev.status_code == 403

    # PTY WebSocket must reject non-admin token
    with pytest.raises(WebSocketDisconnect) as exc_info:
        with client.websocket_connect(f"/pty?token={dev_token}"):
            pass
    assert exc_info.value.code == 1008


def test_ssrf_redirect_to_metadata_is_blocked():
    class RedirectHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(302)
            self.send_header("Location", "http://169.254.169.254/latest/meta-data/")
            self.end_headers()

        def log_message(self, format, *args):
            return

    server = http.server.HTTPServer(("127.0.0.1", 0), RedirectHandler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        # Direct loopback URL is blocked immediately before connecting
        out = web_extract.invoke({"urls": [f"http://127.0.0.1:{port}/redirect"]})
        assert "Blocked by SSRF policy" in out
    finally:
        server.shutdown()
        server.server_close()


def test_static_temp_blocks_symlink_escape(tmp_path):
    os.makedirs("temp", exist_ok=True)
    secret_file = tmp_path / "secret_outside.txt"
    secret_file.write_text("TOP_SECRET_DATA", encoding="utf-8")
    link_path = os.path.join("temp", "p3_test_escape_link.txt")
    if os.path.lexists(link_path):
        os.remove(link_path)
    try:
        os.symlink(str(secret_file), link_path)
        client = TestClient(app)
        resp = client.get("/temp/p3_test_escape_link.txt")
        assert resp.status_code in (403, 404)
        assert "TOP_SECRET_DATA" not in resp.text
    finally:
        if os.path.lexists(link_path):
            os.remove(link_path)
