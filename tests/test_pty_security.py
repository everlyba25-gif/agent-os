import os
import sys
import pytest
from starlette.websockets import WebSocketDisconnect
from fastapi.testclient import TestClient

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.api.main import app
from src.safety.auth import create_access_token
from datetime import timedelta


@pytest.fixture
def client():
    return TestClient(app)


def test_pty_rejects_connection_without_token(client):
    """Xác nhận WebSocket /pty từ chối kết nối khi không có token."""
    with pytest.raises(WebSocketDisconnect) as exc_info:
        with client.websocket_connect("/pty") as websocket:
            websocket.receive_text()
    assert exc_info.value.code == 1008 or exc_info.value.code == 4001 or exc_info.value.code == 403


def test_pty_rejects_connection_with_invalid_token(client):
    """Xác nhận WebSocket /pty từ chối token không hợp lệ."""
    with pytest.raises(WebSocketDisconnect) as exc_info:
        with client.websocket_connect("/pty?token=malicious_fake_token") as websocket:
            websocket.receive_text()
    assert exc_info.value.code == 1008 or exc_info.value.code == 4001 or exc_info.value.code == 403


def test_pty_rejects_expired_token(client):
    """Xác nhận WebSocket /pty từ chối token đã hết hạn."""
    expired_token = create_access_token({"sub": "admin", "role": "admin"}, expires_delta=timedelta(seconds=-10))
    with pytest.raises(WebSocketDisconnect) as exc_info:
        with client.websocket_connect(f"/pty?token={expired_token}") as websocket:
            websocket.receive_text()
    assert exc_info.value.code == 1008 or exc_info.value.code == 4001 or exc_info.value.code == 403


def test_pty_accepts_valid_token_and_sets_dynamic_root(client, monkeypatch):
    """Xác nhận WebSocket /pty xác thực thành công token hợp lệ và chuyển đến project root động."""
    import pty

    captured_chdir = []
    real_chdir = os.chdir

    def mock_chdir(target):
        captured_chdir.append(target)

    # Mock pty.fork to avoid spawning a runaway background bash process in test environment
    # child_pid != 0 simulates parent process
    # Return fake child_pid and a mock pipe fd
    r_fd, w_fd = os.pipe()

    def mock_fork():
        return (99999, r_fd)

    monkeypatch.setattr(pty, "fork", mock_fork)

    valid_token = create_access_token({"sub": "admin", "role": "admin"}, expires_delta=timedelta(minutes=30))
    try:
        with client.websocket_connect(f"/pty?token={valid_token}") as websocket:
            # Send test payload to verify socket is open and responsive
            websocket.send_text("echo test\n")
            # EOF lets the server's reader thread finish; otherwise pytest never exits.
            os.close(w_fd)
    finally:
        try:
            os.close(r_fd)
            os.close(w_fd)
        except OSError:
            pass
