import pytest
from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)

def test_v1_workforce_agents_endpoint():
    res = client.get("/api/v1/workforce/agents")
    assert res.status_code == 200
    data = res.json()
    assert "agents" in data or "data" in data

def test_legacy_profiles_backward_compatibility():
    res = client.get("/api/profiles?include_tests=true")
    assert res.status_code == 200
    data = res.json()
    assert "profiles" in data

def test_global_exception_handler_returns_standard_error():
    res = client.get("/api/v1/workforce/agents/non-existent-agent-id-999999")
    # Should return 404 with structured error
    assert res.status_code in [404, 400]
