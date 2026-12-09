import pytest
from unittest.mock import MagicMock
from src.api.chat.state_manager import agent_status
from src.api.chat.router import active_chat_tasks


def test_active_sessions_endpoint_empty(client):
    """When no agent is running, active_sessions should be empty or reflect only active sessions."""
    res = client.get("/chat/active-sessions")
    assert res.status_code == 200
    data = res.json()
    assert "active_sessions" in data
    assert isinstance(data["active_sessions"], list)


def test_active_sessions_endpoint_with_running_session(client):
    """Verify that sessions in thinking/running status are surfaced in active-sessions endpoint."""
    test_sid = "test_deep_research_sid_123"
    agent_status[test_sid] = {
        "status": "thinking",
        "steps": ["Step 1: Analyzing query", "Step 2: Searching knowledge base"],
        "partial_response": "Found 3 relevant items...",
        "cancelled": False
    }

    try:
        res = client.get("/chat/active-sessions")
        assert res.status_code == 200
        data = res.json()
        matching = [s for s in data["active_sessions"] if s["session_id"] == test_sid]
        assert len(matching) == 1
        assert matching[0]["status"] == "thinking"
        assert matching[0]["step_count"] == 2
        assert matching[0]["current_step"] == "Step 2: Searching knowledge base"

        # Verify chat/status endpoint also returns live steps
        status_res = client.get(f"/chat/status?session_id={test_sid}")
        assert status_res.status_code == 200
        status_data = status_res.json()
        assert status_data["status"] == "thinking"
        assert len(status_data["steps"]) == 2
    finally:
        agent_status.pop(test_sid, None)


def test_cancel_chat_stops_active_task(client):
    """Verify that calling /chat/cancel flags cancellation and cancels running background task."""
    test_sid = "test_cancel_sid_456"
    agent_status[test_sid] = {
        "status": "thinking",
        "steps": [],
        "cancelled": False
    }

    # Mock an asyncio task
    mock_task = MagicMock()
    mock_task.done.return_value = False
    active_chat_tasks[test_sid] = mock_task

    try:
        res = client.post("/chat/cancel", json={"session_id": test_sid})
        assert res.status_code == 200
        assert res.json()["status"] == "cancelled"
        assert agent_status[test_sid]["cancelled"] is True
        mock_task.cancel.assert_called_once()
        assert test_sid not in active_chat_tasks
    finally:
        agent_status.pop(test_sid, None)
        active_chat_tasks.pop(test_sid, None)
