import pytest
from starlette.testclient import TestClient
from src.api.main import app

@pytest.fixture
def client():
    return TestClient(app)

def test_v1_system_health(client):
    response = client.get("/api/v1/system/health")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["status"] == "healthy"
    assert "version" in body["data"]

def test_v1_exception_interceptor(client):
    # Testing that AgentOSException is caught and formatted into standard ApiResponse envelope
    response = client.get("/api/v1/system/test-error")
    assert response.status_code == 404
    body = response.json()
    assert body["success"] is False
    assert body["data"] is None
    assert body["error"]["code"] == "RESOURCE_NOT_FOUND"
    assert "not found" in body["error"]["message"].lower()

def test_legacy_backward_compatibility(client):
    # Verify legacy routes still work without disruption
    response = client.get("/api/workforce/agents")
    assert response.status_code == 200

def test_v1_agents_endpoint(client):
    response = client.get("/api/v1/agents")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert isinstance(body["data"], list)

