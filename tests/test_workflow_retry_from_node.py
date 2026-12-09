import pytest
from unittest.mock import MagicMock
import src.memory.db as db_module


@pytest.fixture
def memory_db(isolate_db):
    return isolate_db


def test_retry_nonexistent_node(client):
    res = client.post("/api/workflows/test-wf/runs/run-999/retry-node", json={"node_id": "invalid_node"})
    assert res.status_code in (404, 400)


def test_retry_valid_workflow_and_node(client, memory_db, monkeypatch):
    crew_id = "test_retry_wf"
    run_id = "run-test-123"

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
        "name": "Retry Workflow"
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
    c.execute(
        "INSERT OR REPLACE INTO workflow_node_results (crew_id, node_id, run_id, status, result) VALUES (?, ?, ?, ?, ?)",
        (crew_id, "n3", run_id, "aborted", "Aborted")
    )
    conn.commit()
    conn.close()

    mock_dispatch = MagicMock()
    monkeypatch.setattr("src.agents.workflows.engine.dispatch_workflow_layer", mock_dispatch)

    # Retry from n2 with prompt override
    res = client.post(
        f"/api/workflows/{crew_id}/runs/{run_id}/retry-node",
        json={"node_id": "n2", "override_prompt": "Step 2 Overridden"}
    )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "resumed"
    assert data["node_id"] == "n2"
    assert data["run_id"] == run_id

    # Verify DB statuses: n1 is still done, n2 and n3 are reset to idle
    conn = memory_db.get_connection()
    c = conn.cursor()
    c.execute("SELECT node_id, status, result FROM workflow_node_results WHERE crew_id = ? AND run_id = ?", (crew_id, run_id))
    rows = {row[0]: (row[1], row[2]) for row in c.fetchall()}
    conn.close()

    assert rows["n1"][0] == "done"
    assert rows["n1"][1] == "Result 1"
    assert rows["n2"][0] == "idle"
    assert rows["n2"][1] is None
    assert rows["n3"][0] == "idle"
    assert rows["n3"][1] is None

    # Verify dispatch called
    assert mock_dispatch.called
    call_args = mock_dispatch.call_args
    assert call_args[0][0] == crew_id
    # Check that task n2 had prompt overridden
    dispatched_tasks = call_args[0][1]
    n2_task = next(t for t in dispatched_tasks if t["id"] == "n2")
    assert n2_task["prompt"] == "Step 2 Overridden"


def test_retry_invalid_node_in_existing_workflow(client, memory_db):
    crew_id = "test_retry_invalid_node"
    tasks = [{"id": "n1", "type": "agent", "prompt": "Step 1"}]
    memory_db.save_workflow({
        "id": crew_id,
        "crew_id": crew_id,
        "tasks": tasks,
        "edges": [],
        "name": "Single Node WF"
    })

    res = client.post(
        f"/api/workflows/{crew_id}/runs/run-001/retry-node",
        json={"node_id": "non_existent_node"}
    )
    assert res.status_code == 404


def test_resume_from_node_branching_descendants(memory_db, monkeypatch):
    from src.agents.workflows.engine import resume_from_node

    crew_id = "wf_branching"
    run_id = "run-branch-1"

    # Graph:
    #      n1
    #     /  \
    #    n2   n3
    #    |    |
    #    n4   n5
    tasks = [
        {"id": "n1", "type": "input", "prompt": "root"},
        {"id": "n2", "type": "agent", "prompt": "branch a"},
        {"id": "n3", "type": "agent", "prompt": "branch b"},
        {"id": "n4", "type": "output", "prompt": "leaf a"},
        {"id": "n5", "type": "output", "prompt": "leaf b"},
    ]
    edges = [
        {"from": "n1", "to": "n2"},
        {"from": "n1", "to": "n3"},
        {"from": "n2", "to": "n4"},
        {"from": "n3", "to": "n5"},
    ]
    memory_db.save_workflow({
        "id": crew_id,
        "crew_id": crew_id,
        "tasks": tasks,
        "edges": edges,
        "name": "Branching WF"
    })

    # Seed all as done except n2 error, n4 aborted
    conn = memory_db.get_connection()
    c = conn.cursor()
    for nid, st in [("n1", "done"), ("n2", "error"), ("n3", "done"), ("n4", "aborted"), ("n5", "done")]:
        c.execute(
            "INSERT OR REPLACE INTO workflow_node_results (crew_id, node_id, run_id, status, result) VALUES (?, ?, ?, ?, ?)",
            (crew_id, nid, run_id, st, f"{nid} res")
        )
    conn.commit()
    conn.close()

    mock_dispatch = MagicMock()
    monkeypatch.setattr("src.agents.workflows.engine.dispatch_workflow_layer", mock_dispatch)

    # Resume from n2: should reset ONLY n2 and n4. n1, n3, n5 must remain untouched!
    success = resume_from_node(crew_id, run_id, "n2")
    assert success is True

    conn = memory_db.get_connection()
    c = conn.cursor()
    c.execute("SELECT node_id, status FROM workflow_node_results WHERE crew_id = ? AND run_id = ?", (crew_id, run_id))
    rows = dict(c.fetchall())
    conn.close()

    assert rows["n1"] == "done"
    assert rows["n3"] == "done"
    assert rows["n5"] == "done"
    assert rows["n2"] == "idle"
    assert rows["n4"] == "idle"


def test_dag_execution_resumes_without_rerunning_completed_nodes(memory_db):
    from src.agents.workflows.engine import _execute_dag_workflow

    crew_id = "wf_resume_exec"
    run_id = "run-resume-999"

    tasks = [
        {"id": "n1", "type": "input", "prompt": "Original output from n1"},
        {"id": "n2", "type": "input", "prompt": "New output from n2"},
    ]
    edges = [
        {"from": "n1", "to": "n2"}
    ]

    # Pre-populate DB: n1 is done with special result; n2 is idle
    conn = memory_db.get_connection()
    c = conn.cursor()
    c.execute(
        "INSERT OR REPLACE INTO workflow_node_results (crew_id, node_id, run_id, status, result) VALUES (?, ?, ?, ?, ?)",
        (crew_id, "n1", run_id, "done", "Precomputed Output 1")
    )
    c.execute(
        "INSERT OR REPLACE INTO workflow_node_results (crew_id, node_id, run_id, status, result) VALUES (?, ?, ?, ?, ?)",
        (crew_id, "n2", run_id, "idle", None)
    )
    conn.commit()
    conn.close()

    # Execute workflow synchronously with is_resume=True
    _execute_dag_workflow(crew_id, tasks, edges, run_id=run_id, is_resume=True)

    # Check results in DB
    results = memory_db.get_workflow_results(crew_id, run_id=run_id)
    res_by_id = {r["node_id"]: r for r in results}

    # n1 must retain its original precomputed result and done status
    assert res_by_id["n1"]["status"] == "done"
    assert res_by_id["n1"]["result"] == "Precomputed Output 1"

    # n2 should have run and finished done
    assert res_by_id["n2"]["status"] == "done"
    assert res_by_id["n2"]["result"] == "New output from n2"
