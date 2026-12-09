import pytest
import json


def test_schedule_and_toggle_endpoint(client, memory_db_path):
    # Setup test workflow
    memory_db_path.save_workflow(
        crew_id_or_data="test-api-wf",
        tasks="[]",
        edges="[]",
        name="Test API Workflow"
    )

    # 1. Configure schedule
    res = client.post("/api/workflows/test-api-wf/schedule", json={
        "trigger_type": "schedule",
        "cron_expression": "0 8 * * *",
        "schedule_status": "active",
        "deliver_to": "space",
        "delivery_target": "space_default"
    })
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["status"] == "success"

    # 2. Verify schedule fields returned in get_workflow
    wf_res = client.get("/api/workflows/test-api-wf")
    assert wf_res.status_code == 200, wf_res.text
    wf_data = wf_res.json()
    assert wf_data["trigger_type"] == "schedule"
    assert wf_data["cron_expression"] == "0 8 * * *"
    assert wf_data["schedule_status"] == "active"
    assert wf_data["deliver_to"] == "space"

    # 3. Toggle schedule to paused
    toggle_res = client.post("/api/workflows/test-api-wf/schedule/toggle", json={"status": "paused"})
    assert toggle_res.status_code == 200, toggle_res.text
    assert toggle_res.json()["schedule_status"] == "paused"

    # 4. Check workflow runs endpoint
    runs_res = client.get("/api/workflows/test-api-wf/runs")
    assert runs_res.status_code == 200, runs_res.text
    assert "runs" in runs_res.json()


def test_schedule_edge_cases(client, memory_db_path):
    # Setup test workflow
    memory_db_path.save_workflow(
        crew_id_or_data="wf-edge-case",
        tasks="[]",
        edges="[]",
        name="Edge Case Workflow"
    )

    # 1. Invalid cron expression should return 400 Bad Request
    res_bad_cron = client.post("/api/workflows/wf-edge-case/schedule", json={
        "trigger_type": "schedule",
        "cron_expression": "invalid-cron-string",
        "schedule_kind": "cron"
    })
    assert res_bad_cron.status_code == 400
    assert "Cấu hình lịch trình không hợp lệ" in res_bad_cron.json()["detail"]

    # 2. Scheduling non-existent workflow should return 404 Not Found
    res_not_found = client.post("/api/workflows/non-existent-wf/schedule", json={
        "trigger_type": "schedule",
        "cron_expression": "0 8 * * *",
        "schedule_kind": "cron"
    })
    assert res_not_found.status_code == 404

    # 3. Toggling non-existent workflow should return 404 Not Found
    res_toggle_not_found = client.post("/api/workflows/non-existent-wf/schedule/toggle", json={
        "status": "active"
    })
    assert res_toggle_not_found.status_code == 404

    # 4. Switching trigger_type to manual should succeed
    res_manual = client.post("/api/workflows/wf-edge-case/schedule", json={
        "trigger_type": "manual",
        "schedule_status": "paused"
    })
    assert res_manual.status_code == 200
    wf_res = client.get("/api/workflows/wf-edge-case")
    assert wf_res.json()["trigger_type"] == "manual"

