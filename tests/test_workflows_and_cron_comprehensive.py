"""
Comprehensive test suite for all Workflows & Cron Jobs features.
Covers:
1. Workflow Engine & Orchestration (src.agents.orchestrator)
2. Workflow API Endpoints (src.api.workflow_router)
3. Workflow Variable Resolution & Helper Tools (src.api.tools.workflow_tools)
4. Scheduler & Cron Engine (src.agents.scheduler)
5. Cron Job API Endpoints (src.api.main)
6. Memory DB Persistence for Workflows and Cron Jobs (src.memory.db)
"""

import json
import time
from unittest.mock import MagicMock, patch
import pytest
from fastapi.testclient import TestClient

import src.agents.scheduler as scheduler
from src.agents.scheduler import load_cron_tasks, start_scheduler, _execute_cron_job
from src.agents.orchestrator import (
    get_tools_for_role,
    get_role_prompt,
    get_system_prompt_for_type,
    build_upstream_context,
    _execute_dag_workflow,
    dispatch_workflow_layer,
    stop_workflow_execution,
)
from src.api.tools.workflow_tools import resolve_workflow_vars
import src.api.main as main
from src.api.main import app


@pytest.fixture
def client(memory_db_path, monkeypatch):
    """Test client with isolated sqlite DB memory fixture."""
    monkeypatch.setattr(main, "memory_db", memory_db_path)
    monkeypatch.setattr("src.api.workflow_router.memory_db", memory_db_path)

    async def _fake_execute(*a, **k):
        return {"output": "Mock output", "intermediate_steps": []}

    monkeypatch.setattr(main, "execute_agent_with_fallbacks", _fake_execute)
    return TestClient(app)


# ─── 1. WORKFLOW VARIABLE RESOLUTION TESTS ───────────────────────────────────

def test_resolve_workflow_vars_required_and_defaults():
    text = "Hello {{user*}}, topic is {{topic|AI}}, today is [date]."
    vars_dict = {"user": "Alice"}
    resolved = resolve_workflow_vars(text, vars_dict)
    
    assert "Hello Alice" in resolved
    assert "topic is AI" in resolved
    assert "[date]" not in resolved

def test_resolve_workflow_vars_custom_override():
    text = "Topic: {{topic|DefaultTopic}}"
    vars_dict = {"topic": "CustomTopic"}
    resolved = resolve_workflow_vars(text, vars_dict)
    assert resolved == "Topic: CustomTopic"


# ─── 2. WORKFLOW ORCHESTRATOR & HARNESS TESTS ─────────────────────────────────

def test_orchestrator_role_tools():
    assert get_tools_for_role("input") == []
    assert len(get_tools_for_role("router")) > 0
    assert len(get_tools_for_role("tool")) > 0
    assert len(get_tools_for_role("output")) > 0
    assert len(get_tools_for_role("agent")) > 0

def test_orchestrator_role_prompts():
    assert "Researcher" in get_role_prompt("researcher")
    assert "Coder" in get_role_prompt("coder")

def test_orchestrator_system_prompts():
    sys_prompt = get_system_prompt_for_type("output", "Final Step", "wf-123")
    assert "wf-123" in sys_prompt
    assert "output formatter node" in sys_prompt

def test_build_upstream_context():
    adj_in = {"n2": [{"from": "n1", "label": ""}]}
    node_results = {"n1": "Result of n1"}
    tasks_by_id = {"n1": {"label": "Step 1"}}

    ctx = build_upstream_context("n2", adj_in, node_results, tasks_by_id)
    assert "Output from 'Step 1'" in ctx
    assert "Result of n1" in ctx

def test_stop_workflow_execution_not_running():
    # Stopping non-existent workflow returns True (or clean status)
    result = stop_workflow_execution("non-existent-crew")
    assert isinstance(result, bool)


# ─── 3. WORKFLOW DAG EXECUTION (Simulated & Mocked) ─────────────────────────

def test_dag_workflow_execution_success(memory_db_path, monkeypatch):
    """Tests full execution of a 2-node DAG (input -> output)."""
    monkeypatch.setattr("src.agents.orchestrator.memory_db", memory_db_path)

    tasks = [
        {"id": "n1", "type": "input", "label": "Start", "prompt": "Hello DAG"},
        {"id": "n2", "type": "output", "label": "End", "prompt": "Format output"}
    ]
    edges = [{"from": "n1", "to": "n2", "label": ""}]

    # Mock agent execution to avoid remote API calls
    fake_executor = MagicMock()
    fake_executor.invoke.return_value = {"output": "DAG Final Answer", "intermediate_steps": []}
    # runner.py does `from src.agents.harness import create_harnessed_executor`, so patch on runner module
    monkeypatch.setattr("src.agents.runner.create_harnessed_executor", lambda *a, **k: fake_executor)
    
    # Mock LLM for prompt formatting
    from langchain_core.messages import AIMessage
    fake_llm = MagicMock()
    fake_llm.invoke.return_value = AIMessage(content="DAG Final Answer")
    fake_llm.bind_tools.return_value = fake_llm
    monkeypatch.setattr("src.api.llm.get_llm", lambda *a, **k: fake_llm)

    _execute_dag_workflow("crew-dag-1", tasks, edges)

    results = memory_db_path.get_workflow_results("crew-dag-1")
    assert len(results) == 2
    statuses = {r["node_id"]: r["status"] for r in results}
    assert statuses["n1"] == "done"
    assert statuses["n2"] == "done"




def test_dag_workflow_router_branching(memory_db_path, monkeypatch):
    """Tests routing node logic when router returns YES."""
    monkeypatch.setattr("src.agents.orchestrator.memory_db", memory_db_path)

    tasks = [
        {"id": "n1", "type": "input", "label": "Input", "prompt": "Check condition"},
        {"id": "n2", "type": "router", "label": "Quality Gate", "condition": "Is high quality?"},
        {"id": "n3", "type": "agent", "label": "Pass Path", "prompt": "Do pass work"},
        {"id": "n4", "type": "agent", "label": "Fail Path", "prompt": "Do fail work"}
    ]
    edges = [
        {"from": "n1", "to": "n2", "label": ""},
        {"from": "n2", "to": "n3", "label": "YES"},
        {"from": "n2", "to": "n4", "label": "NO"}
    ]

    # Mock router LLM outputting YES
    from langchain_core.messages import AIMessage
    fake_llm = MagicMock()
    fake_llm.invoke.return_value = AIMessage(content="YES - Quality check passed")
    fake_llm.bind_tools.return_value = fake_llm
    monkeypatch.setattr("src.api.llm.get_llm", lambda *a, **k: fake_llm)

    def mock_runner(*a, **k):
        return {"output": "YES - Quality check passed"}

    monkeypatch.setattr("src.agents.runner.execute_harnessed_agent_runner", mock_runner)

    _execute_dag_workflow("crew-router-1", tasks, edges)

    results = memory_db_path.get_workflow_results("crew-router-1")
    statuses = {r["node_id"]: r["status"] for r in results}

    assert statuses["n1"] == "done"
    assert statuses["n2"] == "done"
    assert statuses["n3"] == "done"     # YES branch executed
    assert statuses["n4"] == "skipped"  # NO branch skipped



# ─── 4. WORKFLOW REST API ENDPOINTS TESTS ────────────────────────────────────

def test_workflow_crud_endpoints(client):
    crew_id = "test-workflow-api"
    wf_payload = {
        "name": "⚡ API Test Workflow",
        "tasks": [{"id": "n1", "type": "input", "label": "Input", "prompt": "p1", "x": 100, "y": 100}],
        "edges": []
    }

    # Save / PUT
    res_put = client.put(f"/api/workflows/{crew_id}", json=wf_payload)
    assert res_put.status_code == 200
    assert res_put.json() == {"status": "success"}

    # Get single
    res_get = client.get(f"/api/workflows/{crew_id}")
    assert res_get.status_code == 200
    data = res_get.json()
    assert data["crewId"] == crew_id
    assert data["name"] == "⚡ API Test Workflow"
    assert len(data["tasks"]) == 1

    # Get all
    res_all = client.get("/api/workflows/")
    assert res_all.status_code == 200
    assert any(w["crew_id"] == crew_id for w in res_all.json()["workflows"])

    # Trace endpoint (empty results initially)
    res_trace = client.get(f"/api/workflows/{crew_id}/trace")
    assert res_trace.status_code == 200
    assert res_trace.json()["crewId"] == crew_id

    # Results endpoint
    res_results = client.get(f"/api/workflows/{crew_id}/results")
    assert res_results.status_code == 200
    assert res_results.json()["results"] == []

    # Stop endpoint
    res_stop = client.post(f"/api/workflows/{crew_id}/stop")
    assert res_stop.status_code == 200
    assert res_stop.json()["status"] == "stopped"

    # Delete
    res_del = client.delete(f"/api/workflows/{crew_id}")
    assert res_del.status_code == 200
    assert res_del.json() == {"status": "deleted"}


def test_workflow_dispatch_endpoint(client, monkeypatch):
    crew_id = "test-dispatch-api"
    dispatched = {}

    def mock_dispatch(cid, tasks, edges):
        dispatched["crew_id"] = cid
        dispatched["tasks_count"] = len(tasks)

    monkeypatch.setattr("src.agents.orchestrator.dispatch_workflow_layer", mock_dispatch)

    payload = {
        "name": "Dispatch Test",
        "tasks": [{"id": "n1", "type": "input", "label": "Start", "prompt": "Run {{topic*}}", "x": 0, "y": 0}],
        "edges": [],
        "variables": {"topic*": "AI Agents"}
    }

    res = client.post(f"/api/workflows/{crew_id}/dispatch", json=payload)
    assert res.status_code == 200
    assert res.json().get("status") == "started"
    assert "run_id" in res.json()
    assert dispatched.get("crew_id") == crew_id
    assert dispatched.get("tasks_count") == 1


# ─── 5. CRON JOBS & SCHEDULER TESTS ──────────────────────────────────────────

def test_cron_endpoints_full_lifecycle(client, monkeypatch):
    import src.agents.scheduler as scheduler_mod
    monkeypatch.setattr(scheduler_mod, "load_cron_tasks", lambda: None)
    monkeypatch.setattr("src.api.cron_router._execute_cron_job", lambda *a, **k: None)

    # 1. Create Cron Job
    create_req = {
        "cron_expression": "*/10 * * * *",
        "title": "Daily News Digest",
        "description": "Fetch top news every 10 min",
        "script_path": "",
        "skills": "",
        "deliver_to": "Local"
    }
    r_create = client.post("/cron", json=create_req)
    assert r_create.status_code == 200
    cron_id = r_create.json()["id"]

    # 2. Get list of tasks
    r_list = client.get("/cron")
    assert r_list.status_code == 200
    tasks = r_list.json()["tasks"]
    assert any(t["id"] == cron_id for t in tasks)

    # 3. Update Cron Job
    update_req = {
        "cron_expression": "0 8 * * *",
        "title": "Updated Morning Digest",
        "description": "Fetch news at 8AM",
        "script_path": "",
        "skills": "web_search",
        "deliver_to": "Local"
    }
    r_update = client.put(f"/cron/{cron_id}", json=update_req)
    assert r_update.status_code == 200
    assert r_update.json()["status"] == "ok"

    # 4. Toggle Status
    r_toggle = client.post(f"/cron/{cron_id}/toggle", json={"status": "disabled"})
    assert r_toggle.status_code == 200
    assert r_toggle.json()["status"] == "ok"

    # 5. Trigger Manual Run (via BackgroundTask mock)
    r_trigger = client.post(f"/cron/{cron_id}/trigger")
    assert r_trigger.status_code == 200
    assert r_trigger.json()["status"] == "ok"

    # 6. Delete Cron Job
    r_del = client.delete(f"/cron/{cron_id}")
    assert r_del.status_code == 200
    assert r_del.json()["status"] == "ok"



def test_cron_runs_history_endpoints(client, memory_db_path):
    db = memory_db_path
    cid = db.add_cron_task("0 12 * * *", "Test Job")

    # Add cron run
    run_id = "run-test-123"
    db.add_cron_run(run_id, cid, "running")
    db.append_cron_run_log(run_id, "Execution started...\n")
    db.update_cron_run_status(run_id, "success")

    # GET all runs
    res_all_runs = client.get("/cron/runs")
    assert res_all_runs.status_code == 200
    runs = res_all_runs.json()["runs"]
    assert any(r["id"] == run_id and r["status"] == "success" for r in runs)

    # GET runs by job ID
    res_job_runs = client.get(f"/cron/{cid}/runs")
    assert res_job_runs.status_code == 200
    assert len(res_job_runs.json()["runs"]) >= 1

    # DELETE run
    res_del_run = client.delete(f"/cron/runs/{run_id}")
    assert res_del_run.status_code == 200
    assert res_del_run.json()["status"] == "ok"


def test_execute_cron_job_failure_handling(memory_db_path, monkeypatch):
    """Tests _execute_cron_job records failure status when an exception occurs."""
    monkeypatch.setattr(scheduler, "memory_db", memory_db_path)

    calls = {}
    monkeypatch.setattr(memory_db_path, "add_cron_run", lambda *a, **k: None)
    monkeypatch.setattr(memory_db_path, "append_cron_run_log", lambda *a, **k: None)
    monkeypatch.setattr(memory_db_path, "update_cron_run_status",
                        lambda run_id, status: calls.setdefault("status", status))

    # Force raise inside execution
    def mock_runner(*a, **k):
        raise RuntimeError("Execution Crash")

    monkeypatch.setattr("src.agents.runner.execute_harnessed_agent_runner", mock_runner)

    _execute_cron_job(
        task_id=999, title="Failing Job", description="Will fail",
        script_path=None, skills=None, deliver_to="Local"
    )

    assert calls.get("status") in ("failed", "error")


# ─── 6. MEMORY DB PERSISTENCE UNIT TESTS ─────────────────────────────────────

def test_memory_db_cron_and_workflow_cascade(memory_db_path):
    db = memory_db_path

    # Test workflow node results cleanup
    db.save_workflow("crew-cascade", "[]", "[]", "Cascade Test")
    db.update_workflow_node_status("crew-cascade", "n1", "done", "ok", "agent", 100)
    assert len(db.get_workflow_results("crew-cascade")) == 1

    db.delete_workflow("crew-cascade")
    assert db.get_workflow("crew-cascade") is None
    assert db.get_workflow_results("crew-cascade") == []

    # Test cron cancel running runs
    cid = db.add_cron_task("0 * * * *", "Cancel Test")
    db.add_cron_run("run-cancel-1", cid, "running")
    db.cancel_running_cron_runs(cid)
    
    runs = db.get_cron_runs(cid)
    assert any(r["id"] == "run-cancel-1" and r["status"] == "stopped" for r in runs)

