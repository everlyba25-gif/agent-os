import pytest
from fastapi.testclient import TestClient
from src.api.main import app
from src.safety.auth import create_access_token

client = TestClient(app)

def test_crews_api_production_unauthenticated_blocked(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("JWT_SECRET_KEY", "super-secret-key-for-test-suite-auth-123456")
    
    # Attempt to list crews without token
    response = client.get("/crews")
    assert response.status_code == 401
    assert "Authentication required" in response.json().get("detail", "")

def test_crews_api_production_authenticated_allowed(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("JWT_SECRET_KEY", "super-secret-key-for-test-suite-auth-123456")
    
    token = create_access_token({"sub": "test_sec_user", "role": "developer"})
    headers = {"Authorization": f"Bearer {token}"}
    
    response = client.get("/crews", headers=headers)
    assert response.status_code == 200

def test_crews_api_development_allows_unauthenticated(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    response = client.get("/crews")
    assert response.status_code == 200

def test_crews_api_blocks_path_traversal_attempts():
    # Attempt path traversal with ".." in artifact name
    response = client.get("/crews/crew_123/artifacts/malicious..secret")
    assert response.status_code == 400
    assert "path traversal" in response.json().get("detail", "").lower()
    
    # Attempt with illegal characters
    response2 = client.get("/crews/crew_123/artifacts/bad;injection")
    assert response2.status_code == 400
    
    # Attempt on goal artifact
    response3 = client.get("/crews/crew_123/goals/goal_123/artifacts/escape..test")
    assert response3.status_code == 400
