import pytest
import asyncio
from unittest.mock import MagicMock
from src.agents.workflows.engine import (
    process_approval_decision,
    resume_after_approval,
    _execute_dag_workflow,
)
from src.api.workflow_sse import workflow_broadcaster


@pytest.fixture
def memory_db(isolate_db):
    return isolate_db


def test_process_approval_decision(memory_db):
    # Kiểm tra cập nhật trạng thái khi người dùng phê duyệt
    res = process_approval_decision("test_crew", "test_run", "gate_1", decision="APPROVED", feedback="LGTM")
    assert res is True

    # Verify workflow_approvals table
    conn = memory_db.get_connection()
    c = conn.cursor()
    c.execute(
        "SELECT crew_id, run_id, node_id, status, decision, feedback, resolved_at FROM workflow_approvals WHERE run_id = ?",
        ("test_run",)
    )
    row = c.fetchone()
    assert row is not None
    assert row[0] == "test_crew"
    assert row[1] == "test_run"
    assert row[2] == "gate_1"
    assert row[3] == "approved"
    assert row[4] == "APPROVED"
    assert row[5] == "LGTM"
    assert row[6] is not None

    # Verify workflow_node_results table
    c.execute(
        "SELECT status, result FROM workflow_node_results WHERE crew_id = ? AND run_id = ? AND node_id = ?",
        ("test_crew", "test_run", "gate_1")
    )
    node_row = c.fetchone()
    assert node_row is not None
    assert node_row[0] == "done"
    conn.close()


def test_process_approval_decision_rejected(memory_db):
    res = process_approval_decision("test_crew", "test_run_rej", "gate_1", decision="REJECTED", feedback="Needs fix")
    assert res is True

    conn = memory_db.get_connection()
    c = conn.cursor()
    c.execute(
        "SELECT status, decision, feedback FROM workflow_approvals WHERE run_id = ?",
        ("test_run_rej",)
    )
    row = c.fetchone()
    assert row is not None
    assert row[0] == "rejected"
    assert row[1] == "REJECTED"
    assert row[2] == "Needs fix"

    c.execute(
        "SELECT status, result FROM workflow_node_results WHERE crew_id = ? AND run_id = ? AND node_id = ?",
        ("test_crew", "test_run_rej", "gate_1")
    )
    node_row = c.fetchone()
    assert node_row is not None
    assert node_row[0] == "rejected"
    conn.close()


def test_workflow_execution_stops_at_approval_gate(memory_db):
    crew_id = "test_wf_gate"
    run_id = "run_gate_001"

    tasks = [
        {"id": "n1", "type": "input", "prompt": "Initial input"},
        {"id": "gate_1", "type": "approval", "prompt": "Awaiting human review"},
        {"id": "n3", "type": "input", "prompt": "Post approval action"}
    ]
    edges = [
        {"from": "n1", "to": "gate_1"},
        {"from": "gate_1", "to": "n3"}
    ]

    memory_db.save_workflow({
        "id": crew_id,
        "crew_id": crew_id,
        "tasks": tasks,
        "edges": edges,
        "name": "Gate Test Workflow"
    })

    # Execute workflow DAG
    _execute_dag_workflow(crew_id, tasks, edges, run_id=run_id)

    # Verify node states in DB
    results = {r["node_id"]: r for r in memory_db.get_workflow_results(crew_id, run_id=run_id)}
    assert results["n1"]["status"] == "done"
    assert results["gate_1"]["status"] == "waiting_approval"
    assert results["n3"]["status"] == "idle"

    # Verify workflow_approvals pending entry
    conn = memory_db.get_connection()
    c = conn.cursor()
    c.execute(
        "SELECT status, prompt_message FROM workflow_approvals WHERE crew_id = ? AND run_id = ? AND node_id = ?",
        (crew_id, run_id, "gate_1")
    )
    row = c.fetchone()
    assert row is not None
    assert row[0] == "pending"
    assert row[1] == "Awaiting human review"
    conn.close()


def test_resume_after_approval_flow(memory_db):
    crew_id = "test_wf_resume_gate"
    run_id = "run_gate_resume_001"

    tasks = [
        {"id": "n1", "type": "input", "prompt": "Initial input"},
        {"id": "gate_1", "type": "approval", "prompt": "Please verify before deploy"},
        {"id": "n3", "type": "input", "prompt": "Deploy finished"}
    ]
    edges = [
        {"from": "n1", "to": "gate_1"},
        {"from": "gate_1", "to": "n3"}
    ]

    memory_db.save_workflow({
        "id": crew_id,
        "crew_id": crew_id,
        "tasks": tasks,
        "edges": edges,
        "name": "Resume Gate Workflow"
    })

    # First run stops at gate_1
    _execute_dag_workflow(crew_id, tasks, edges, run_id=run_id)

    results_before = {r["node_id"]: r for r in memory_db.get_workflow_results(crew_id, run_id=run_id)}
    assert results_before["gate_1"]["status"] == "waiting_approval"
    assert results_before["n3"]["status"] == "idle"

    # Resume after approval
    res = resume_after_approval(crew_id, run_id, "gate_1", decision="APPROVED", feedback="Approved by QA")
    assert res is True

    # After resume, synchronous DAG completion:
    # Notice: resume_after_approval calls dispatch_workflow_layer which runs in a thread or sync.
    # In dispatch_workflow_layer it starts a thread, or if synchronous, let's wait or run DAG with is_resume
    import time
    for _ in range(50):
        results_after = {r["node_id"]: r for r in memory_db.get_workflow_results(crew_id, run_id=run_id)}
        if results_after.get("n3", {}).get("status") == "done":
            break
        time.sleep(0.05)

    results_after = {r["node_id"]: r for r in memory_db.get_workflow_results(crew_id, run_id=run_id)}
    assert results_after["gate_1"]["status"] == "done"
    assert results_after["n3"]["status"] == "done"


def test_resume_after_approval_rejected(memory_db):
    crew_id = "test_wf_reject_gate"
    run_id = "run_gate_reject_001"

    tasks = [
        {"id": "n1", "type": "input", "prompt": "Step 1"},
        {"id": "gate_1", "type": "approval", "prompt": "Sign off gate"},
        {"id": "n3", "type": "input", "prompt": "Step 3"}
    ]
    edges = [
        {"from": "n1", "to": "gate_1"},
        {"from": "gate_1", "to": "n3"}
    ]

    memory_db.save_workflow({
        "id": crew_id,
        "crew_id": crew_id,
        "tasks": tasks,
        "edges": edges,
        "name": "Reject Gate Workflow"
    })

    _execute_dag_workflow(crew_id, tasks, edges, run_id=run_id)

    res = resume_after_approval(crew_id, run_id, "gate_1", decision="REJECTED", feedback="Vetoed")
    assert res is True

    results = {r["node_id"]: r for r in memory_db.get_workflow_results(crew_id, run_id=run_id)}
    assert results["gate_1"]["status"] == "rejected"
    assert results["n3"]["status"] == "aborted"


def test_approve_endpoint_api(client, memory_db):
    crew_id = "test_api_gate"
    run_id = "run_api_001"

    tasks = [
        {"id": "gate_1", "type": "approval", "prompt": "Approve this release"}
    ]
    edges = []

    memory_db.save_workflow({
        "id": crew_id,
        "crew_id": crew_id,
        "tasks": tasks,
        "edges": edges,
        "name": "API Gate Workflow"
    })

    # Seed initial waiting_approval status
    memory_db.update_workflow_node_status(crew_id, "gate_1", "waiting_approval", "Approve this release", node_type="approval", run_id=run_id)

    # Valid approval call
    res = client.post(
        f"/api/workflows/{crew_id}/runs/{run_id}/approve",
        json={"node_id": "gate_1", "decision": "APPROVED", "feedback": "Ship it"}
    )
    assert res.status_code == 200
    assert res.json() == {"status": "success", "decision": "APPROVED"}

    # Invalid crew / node call
    res_bad = client.post(
        f"/api/workflows/nonexistent_crew/runs/{run_id}/approve",
        json={"node_id": "gate_1", "decision": "APPROVED"}
    )
    assert res_bad.status_code == 400


@pytest.mark.anyio
async def test_approval_gate_emits_sse_event(isolate_db):
    crew_id = "test_sse_gate"
    run_id = "run_sse_gate_001"

    queue = workflow_broadcaster.subscribe(run_id)

    tasks = [
        {"id": "gate_1", "type": "approval", "prompt": "Authorize production migration"}
    ]
    edges = []

    isolate_db.save_workflow({
        "id": crew_id,
        "crew_id": crew_id,
        "tasks": tasks,
        "edges": edges,
        "name": "SSE Gate Workflow"
    })

    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, _execute_dag_workflow, crew_id, tasks, edges, None, None, run_id, False)

    events = []
    try:
        while True:
            msg = await asyncio.wait_for(queue.get(), timeout=1.5)
            events.append(msg)
            if msg.get("data", {}).get("status") == "waiting_approval":
                break
    finally:
        workflow_broadcaster.unsubscribe(run_id, queue)

    assert any(
        e["event"] == "node_status_change" and e["data"].get("status") == "waiting_approval" and e["data"].get("node_id") == "gate_1"
        for e in events
    )
