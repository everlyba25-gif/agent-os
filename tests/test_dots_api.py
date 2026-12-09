import pytest

pytestmark = pytest.mark.skip(reason="Legacy /api/dots endpoints removed")

def test_dots_lifecycle_endpoints(client):
    res = client.get("/api/dots/status")
    assert res.status_code == 200
    assert "daemon_running" in res.json()

    res_start = client.post("/api/dots/daemon/start")
    assert res_start.status_code == 200
    assert res_start.json()["success"] is True

    res_stop = client.post("/api/dots/daemon/stop")
    assert res_stop.status_code == 200
    assert res_stop.json()["success"] is True
