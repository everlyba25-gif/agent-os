import pytest
from fastapi.testclient import TestClient
from src.api.main import app
from src.agents.collaboration.bus import A2AMessageBus

client = TestClient(app)

def test_sse_stream_receives_events():
    crew_id = "test_crew_sse_01"
    bus = A2AMessageBus.get_instance(crew_id)

    # Test connection endpoint headers with limit=1 to receive the initial event cleanly
    with client.stream("GET", f"/api/v1/crews/{crew_id}/stream?limit=1") as response:
        assert response.status_code == 200
        assert "text/event-stream" in response.headers["content-type"]

        # Read the first connected line
        line = next(response.iter_lines())
        assert "connected" in line or "ping" in line or "data" in line
