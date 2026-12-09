import os
import sys
import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.api.main import app


@pytest.fixture
def client():
    return TestClient(app)


def test_cors_blocks_unauthorized_external_origin(client):
    """Xác nhận CORS từ chối header Access-Control-Allow-Origin đối với domain độc hại."""
    headers = {
        "Origin": "https://malicious-attacker.com",
        "Access-Control-Request-Method": "POST",
    }
    response = client.options("/chat", headers=headers)
    assert response.headers.get("access-control-allow-origin") != "https://malicious-attacker.com"


def test_cors_allows_local_dev_origins(client):
    """Xác nhận CORS chấp nhận origin phát triển cục bộ hợp lệ và cho phép credentials."""
    headers = {
        "Origin": "http://localhost:3000",
        "Access-Control-Request-Method": "POST",
    }
    response = client.options("/chat", headers=headers)
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"
    assert response.headers.get("access-control-allow-credentials") == "true"


def test_cors_allows_port_5020_origin(client):
    """Xác nhận CORS chấp nhận origin cổng 5020 (Agent OS UI secondary port)."""
    headers = {
        "Origin": "http://localhost:5020",
        "Access-Control-Request-Method": "POST",
    }
    response = client.options("/chat", headers=headers)
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5020"
