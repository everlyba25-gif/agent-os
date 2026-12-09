import pytest
from fastapi.testclient import TestClient
from src.api.main import app

@pytest.fixture
def client():
    return TestClient(app)

def test_space_session_lifecycle(client):
    space_id = "space_test_book_123"
    
    # 1. Get or create space session
    res = client.get(f"/api/chat/spaces/{space_id}/session?title=Test+Book+Chat")
    assert res.status_code == 200, res.text
    data = res.json()
    assert "session_id" in data
    session_id = data["session_id"]
    assert data["space_id"] == space_id
    
    # 2. Subsequent call returns the same session
    res2 = client.get(f"/api/chat/spaces/{space_id}/session")
    assert res2.status_code == 200
    assert res2.json()["session_id"] == session_id
    
    # 3. Check /chat/sessions strictly excludes space sessions from chat recents
    res_list = client.get("/chat/sessions")
    assert res_list.status_code == 200
    sessions = res_list.json().get("sessions", [])
    matched = [s for s in sessions if s.get("session_id") == session_id]
    assert len(matched) == 0, "Space sessions must not leak into chat recents"
