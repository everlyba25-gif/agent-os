import pytest
from starlette.testclient import TestClient
from src.api.main import app


def test_global_http_exception_format():
    client = TestClient(app)
    # A non-existent endpoint triggers 404 HTTPException
    response = client.get("/api/v1/non_existent_route_12345")
    assert response.status_code == 404
    data = response.json()
    assert data.get("error") is True
    assert "detail" in data
    assert data.get("status_code") == 404


def test_global_unhandled_exception_returns_clean_500(monkeypatch):
    client = TestClient(app, raise_server_exceptions=False)

    # Inject a temporary buggy endpoint to simulate unexpected server crash
    @app.get("/test-internal-crash-simulated")
    async def crash_endpoint():
        raise RuntimeError("Simulated unexpected crash")

    response = client.get("/test-internal-crash-simulated")
    assert response.status_code == 500
    data = response.json()
    assert data.get("error") is True
    assert "detail" in data
    assert data.get("status_code") == 500
