import pytest

pytestmark = pytest.mark.skip(reason="Legacy /api/dots/{id}/activity-stream endpoint removed")

def test_telemetry_stream_endpoint(client):
    with client.stream("GET", "/api/dots/emp_developer/activity-stream") as response:
        assert response.status_code == 200
        assert "text/event-stream" in response.headers["content-type"]
        line = next(response.iter_lines())
        if isinstance(line, bytes):
            line = line.decode("utf-8")
        assert "data:" in line or "ping" in line or "connected" in line
