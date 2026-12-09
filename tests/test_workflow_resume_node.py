import pytest
from unittest.mock import MagicMock
import json


@pytest.fixture
def memory_db(isolate_db):
    return isolate_db


def test_resume_endpoint_with_from_node_id(client, memory_db, monkeypatch):
    crew_id = "test_resume_api_wf"
    run_id = "run-resume-001"

    tasks = [
        {"id": "n1", "type": "agent", "prompt": "Step 1"},
        {"id": "n2", "type": "agent", "prompt": "Step 2"},
        {"id": "n3", "type": "agent", "prompt": "Step 3"}
    ]
    edges = [
        {"from": "n1", "to": "n2"},
        {"from": "n2", "to": "n3"}
    ]

    memory_db.save_workflow({
        "id": crew_id,
        "crew_id": crew_id,
        "tasks": tasks,
        "edges": edges,
        "name": "Resume API Workflow"
    })

    # Seed mock node results in DB
    conn = memory_db.get_connection()
    c = conn.cursor()
    c.execute(
        "INSERT OR REPLACE INTO workflow_node_results (crew_id, node_id, run_id, status, result) VALUES (?, ?, ?, ?, ?)",
        (crew_id, "n1", run_id, "done", "Result 1")
    )
    c.execute(
        "INSERT OR REPLACE INTO workflow_node_results (crew_id, node_id, run_id, status, result) VALUES (?, ?, ?, ?, ?)",
        (crew_id, "n2", run_id, "error", "Failed")
    )
    conn.commit()
    conn.close()

    mock_dispatch = MagicMock()
    monkeypatch.setattr("src.agents.workflows.engine.dispatch_workflow_layer", mock_dispatch)

    # Call /resume with from_node_id
    res = client.post(
        f"/api/workflows/{crew_id}/runs/{run_id}/resume",
        json={"from_node_id": "n2", "override_prompt": "Step 2 Fixed"}
    )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "resumed"
    assert data["node_id"] == "n2"
    assert data["run_id"] == run_id

    # Verify n1 stays done and n2 is reset
    conn = memory_db.get_connection()
    c = conn.cursor()
    c.execute("SELECT node_id, status FROM workflow_node_results WHERE crew_id = ? AND run_id = ?", (crew_id, run_id))
    rows = dict(c.fetchall())
    conn.close()

    assert rows["n1"] == "done"
    assert rows["n2"] == "idle"
    assert mock_dispatch.called
