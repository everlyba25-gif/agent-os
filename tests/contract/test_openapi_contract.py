"""
Contract Tests for Agent OS API using Schemathesis.

These tests validate that the API conforms to its OpenAPI specification
and that requests/responses match the defined schemas.
"""
import pytest

schemathesis = pytest.importorskip("schemathesis")
from hypothesis import given, settings

from src.api.main import app
from tests.conftest import client

# Load the OpenAPI schema from the FastAPI app
schema = schemathesis.from_path("/openapi.json", app=app)


@schema.parametrize()
@settings(max_examples=10, deadline=None)
@given(case=schema)
def test_api_conforms_to_schema(case, client):
    """Test that all API endpoints conform to their OpenAPI schema."""
    response = case.call(client)
    case.validate_response(response)


# Specific endpoint tests for critical paths
class TestAuthEndpoints:
    """Contract tests for authentication endpoints."""

    def test_login_endpoint_schema(self, client):
        """Test login endpoint request/response schema."""
        from schemathesis import from_pytest_fixture
        
        # Test valid login
        response = client.post(
            "/api/auth/login",
            json={"username": "test", "password": "test123"}
        )
        # Should return 401 for invalid credentials, not 500
        assert response.status_code in (200, 401, 422)

    def test_register_endpoint_schema(self, client):
        """Test register endpoint request/response schema."""
        response = client.post(
            "/api/auth/register",
            json={"username": "newuser", "password": "StrongPass123"}
        )
        # Should return 201, 400, 403, or 422
        assert response.status_code in (200, 201, 400, 403, 422)


class TestHealthEndpoints:
    """Contract tests for health/monitoring endpoints."""

    def test_health_endpoint_schema(self, client):
        """Test health endpoint returns valid schema."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert data["status"] in ("healthy", "degraded", "unhealthy")
        assert "database" in data
        assert "provider" in data

    def test_monitor_logs_endpoint_schema(self, client):
        """Test monitor logs endpoint."""
        response = client.get("/monitor/logs")
        # Requires auth, so may return 401
        assert response.status_code in (200, 401)


class TestWorkspaceEndpoints:
    """Contract tests for workspace endpoints."""

    def test_workspace_list_schema(self, client):
        """Test workspace list endpoint."""
        response = client.get("/api/workspace")
        assert response.status_code in (200, 401)


# Negative testing - invalid inputs should return proper error responses
class TestNegativeCases:
    """Test that invalid inputs are properly rejected."""

    def test_invalid_login_returns_422(self, client):
        """Missing fields should return 422."""
        response = client.post("/api/auth/login", json={})
        assert response.status_code == 422

    def test_invalid_register_returns_422(self, client):
        """Invalid password should return 422."""
        response = client.post(
            "/api/auth/register",
            json={"username": "test", "password": "short"}
        )
        assert response.status_code == 422