from __future__ import annotations
import json
import uuid
import pytest

from src.memory.db import memory_db
from src.agents.workflows.daemon import (
    save_checkpoint,
    get_latest_checkpoint,
    scan_and_recover_runs,
    recover_interrupted_workflows,
)
from src.agents.workflows.state import WorkflowStateContainer


def test_scan_and_recover_runs():
    # Kiểm tra daemon tìm thấy run bị bỏ dở và khôi phục
    recovered = scan_and_recover_runs()
    assert isinstance(recovered, list)


def test_save_checkpoint_and_get_latest():
    run_id = f"test_run_{uuid.uuid4().hex[:8]}"
    crew_id = f"test_crew_{uuid.uuid4().hex[:8]}"

    # Save checkpoint 1
    chk1_id = save_checkpoint(
        run_id=run_id,
        crew_id=crew_id,
        node_id="node_a",
        state={"step": 1, "data": "alpha"},
        node_results={"node_a": "alpha"}
    )
    assert chk1_id is not None

    latest = get_latest_checkpoint(run_id)
    assert latest is not None
    assert latest["id"] == chk1_id
    assert latest["run_id"] == run_id
    assert latest["crew_id"] == crew_id
    assert latest["node_id"] == "node_a"
    assert latest["state"] == {"step": 1, "data": "alpha"}
    assert latest["node_results"] == {"node_a": "alpha"}

    # Save checkpoint 2
    chk2_id = save_checkpoint(
        run_id=run_id,
        crew_id=crew_id,
        node_id="node_b",
        state={"step": 2, "data": "beta"},
        node_results={"node_a": "alpha", "node_b": "beta"}
    )
    assert chk2_id is not None

    latest2 = get_latest_checkpoint(run_id)
    assert latest2 is not None
    assert latest2["id"] == chk2_id
    assert latest2["node_id"] == "node_b"
    assert latest2["state"]["step"] == 2
    assert latest2["node_results"]["node_b"] == "beta"


def test_scan_and_recover_interrupted_run():
    run_id = f"crash_run_{uuid.uuid4().hex[:8]}"
    crew_id = f"crash_crew_{uuid.uuid4().hex[:8]}"

    tasks = [
        {"id": "node_1", "type": "input", "label": "Node 1", "prompt": "val1"},
        {"id": "node_2", "type": "input", "label": "Node 2", "prompt": "val2"},
    ]
    edges = [{"from": "node_1", "to": "node_2"}]

    with memory_db.connection_scope() as conn:
        c = conn.cursor()
        c.execute(
            "INSERT INTO workflows (id, crew_id, name, tasks, edges, status) VALUES (?, ?, ?, ?, ?, 'active')",
            (crew_id, crew_id, "Crash Test WF", json.dumps(tasks), json.dumps(edges))
        )
        c.execute(
            "INSERT OR REPLACE INTO cron_runs (id, cron_task_id, status) VALUES (?, 0, 'running')",
            (run_id,)
        )
        c.execute(
            "INSERT OR REPLACE INTO workflow_node_results (crew_id, node_id, run_id, status, result) VALUES (?, ?, ?, 'done', ?)",
            (crew_id, "node_1", run_id, "val1")
        )
        c.execute(
            "INSERT OR REPLACE INTO workflow_node_results (crew_id, node_id, run_id, status, result) VALUES (?, ?, ?, 'running', NULL)",
            (crew_id, "node_2", run_id)
        )

    # Save checkpoint for node_1
    save_checkpoint(
        run_id=run_id,
        crew_id=crew_id,
        node_id="node_1",
        state={"nodes": {"node_1": "val1"}},
        node_results={"node_1": "val1"}
    )

    # Scan and recover without auto_resume thread dispatch
    recovered = scan_and_recover_runs(auto_resume=False)
    assert any(
        (r == run_id or (isinstance(r, dict) and r.get("run_id") == run_id))
        for r in recovered
    )

    # Verify node_2 was reset to 'idle' in DB so it can be resumed
    results = memory_db.get_workflow_results(crew_id, run_id=run_id)
    node_2_res = next(r for r in results if r["node_id"] == "node_2")
    assert node_2_res["status"] == "idle"


def test_scan_and_recover_with_auto_resume(monkeypatch):
    run_id = f"resume_run_{uuid.uuid4().hex[:8]}"
    crew_id = f"resume_crew_{uuid.uuid4().hex[:8]}"

    tasks = [
        {"id": "n1", "type": "input", "label": "N1", "prompt": "p1"},
        {"id": "n2", "type": "input", "label": "N2", "prompt": "p2"},
    ]
    edges = [{"from": "n1", "to": "n2"}]

    with memory_db.connection_scope() as conn:
        c = conn.cursor()
        c.execute(
            "INSERT INTO workflows (id, crew_id, name, tasks, edges, status) VALUES (?, ?, ?, ?, ?, 'active')",
            (crew_id, crew_id, "Resume Test WF", json.dumps(tasks), json.dumps(edges))
        )
        c.execute(
            "INSERT OR REPLACE INTO cron_runs (id, cron_task_id, status) VALUES (?, 0, 'running')",
            (run_id,)
        )
        c.execute(
            "INSERT OR REPLACE INTO workflow_node_results (crew_id, node_id, run_id, status, result) VALUES (?, ?, ?, 'running', NULL)",
            (crew_id, "n1", run_id)
        )

    dispatched = []

    def mock_dispatch(cid, t, e, kanban_task_id=None, run_id=None, is_resume=False):
        dispatched.append({
            "crew_id": cid,
            "tasks": t,
            "edges": e,
            "run_id": run_id,
            "is_resume": is_resume
        })

    monkeypatch.setattr("src.agents.workflows.engine.dispatch_workflow_layer", mock_dispatch)

    recovered = scan_and_recover_runs(auto_resume=True)
    assert any(
        (r == run_id or (isinstance(r, dict) and r.get("run_id") == run_id))
        for r in recovered
    )

    assert len(dispatched) >= 1
    target_dispatch = next(d for d in dispatched if d["run_id"] == run_id)
    assert target_dispatch["crew_id"] == crew_id
    assert target_dispatch["is_resume"] is True


def test_workflow_engine_saves_checkpoint_on_node_completion(monkeypatch):
    from src.agents.workflows.engine import _execute_dag_workflow

    monkeypatch.setattr("src.api.workflow_sse.workflow_broadcaster.publish_sync", lambda *args, **kwargs: None)

    crew_id = f"chk_engine_{uuid.uuid4().hex[:6]}"
    run_id = f"run_{uuid.uuid4().hex[:6]}"

    tasks = [
        {"id": "step_a", "type": "input", "label": "Step A", "prompt": "value_a"},
        {"id": "step_b", "type": "input", "label": "Step B", "prompt": "value_b"},
    ]
    edges = [{"from": "step_a", "to": "step_b"}]

    _execute_dag_workflow(crew_id, tasks, edges, run_id=run_id)

    # Check that checkpoints were saved for both nodes
    latest = get_latest_checkpoint(run_id)
    assert latest is not None
    assert latest["run_id"] == run_id
    assert latest["crew_id"] == crew_id
    assert latest["node_id"] == "step_b"
    assert latest["node_results"].get("step_a") == "value_a"
    assert latest["node_results"].get("step_b") == "value_b"


def test_workflow_resumes_from_checkpoint_state(monkeypatch):
    from src.agents.workflows.engine import _execute_dag_workflow

    monkeypatch.setattr("src.api.workflow_sse.workflow_broadcaster.publish_sync", lambda *args, **kwargs: None)

    crew_id = f"resume_state_{uuid.uuid4().hex[:6]}"
    run_id = f"run_{uuid.uuid4().hex[:6]}"

    tasks = [
        {"id": "producer", "type": "input", "label": "Producer", "prompt": '{"val": 42}'},
        {"id": "consumer", "type": "input", "label": "Consumer", "prompt": "Result is {{nodes.producer.val}}"},
    ]
    edges = [{"from": "producer", "to": "consumer"}]

    # Simulate producer already finished and checkpoint saved
    memory_db.update_workflow_node_status(crew_id, "producer", "done", '{"val": 42}', run_id=run_id)
    state = WorkflowStateContainer()
    state.set_node_output("producer", {"val": 42})
    save_checkpoint(
        run_id=run_id,
        crew_id=crew_id,
        node_id="producer",
        state=state.to_dict(),
        node_results={"producer": '{"val": 42}'}
    )

    # Resume workflow with is_resume=True
    res_state = _execute_dag_workflow(crew_id, tasks, edges, run_id=run_id, is_resume=True)
    assert res_state.get_node_output("consumer") == "Result is 42"


def test_recover_interrupted_workflows_alias():
    res = recover_interrupted_workflows(auto_resume=False)
    assert isinstance(res, list)


def test_scan_and_recover_deduplicates_same_input_runs(monkeypatch):
    crew_id = f"dedup_crew_{uuid.uuid4().hex[:6]}"
    older_run = f"run_old_{uuid.uuid4().hex[:6]}"
    newer_run = f"run_new_{uuid.uuid4().hex[:6]}"
    tasks = [
        {"id": "prepare-request", "type": "tool", "label": "Prep", "prompt": "p"},
        {"id": "translate-batches", "type": "tool", "label": "Trans", "prompt": "t"},
    ]
    edges = [{"from": "prepare-request", "to": "translate-batches"}]
    prep_res = json.dumps({"status": "ok", "request": {"input": "/tmp/SharedBook.pdf"}})

    with memory_db.connection_scope() as conn:
        c = conn.cursor()
        c.execute(
            "INSERT INTO workflows (id, crew_id, name, tasks, edges, status) VALUES (?, ?, ?, ?, ?, 'active')",
            (crew_id, crew_id, "Dedup Test", json.dumps(tasks), json.dumps(edges)),
        )
        c.execute(
            "INSERT INTO workflow_node_results (crew_id, node_id, run_id, status, result, updated_at) VALUES (?, 'prepare-request', ?, 'done', ?, '2026-12-06 08:00:00')",
            (crew_id, older_run, prep_res),
        )
        c.execute(
            "INSERT INTO workflow_node_results (crew_id, node_id, run_id, status, result, updated_at) VALUES (?, 'translate-batches', ?, 'running', NULL, '2026-12-06 08:01:00')",
            (crew_id, older_run),
        )
        c.execute(
            "INSERT INTO workflow_node_results (crew_id, node_id, run_id, status, result, updated_at) VALUES (?, 'prepare-request', ?, 'done', ?, '2026-12-06 08:10:00')",
            (crew_id, newer_run, prep_res),
        )
        c.execute(
            "INSERT INTO workflow_node_results (crew_id, node_id, run_id, status, result, updated_at) VALUES (?, 'translate-batches', ?, 'running', NULL, '2026-12-06 08:11:00')",
            (crew_id, newer_run),
        )

    dispatched = []
    monkeypatch.setattr(
        "src.agents.workflows.engine.dispatch_workflow_layer",
        lambda cid, t, e, kanban_task_id=None, run_id=None, is_resume=False: dispatched.append(run_id),
    )

    try:
        recovered = scan_and_recover_runs(auto_resume=True)
        recovered_ids = {r.get("run_id") for r in recovered if isinstance(r, dict)}
        assert newer_run in recovered_ids
        assert older_run not in recovered_ids
        assert newer_run in dispatched
        assert older_run not in dispatched

        old_rows = memory_db.get_workflow_results(crew_id, run_id=older_run)
        old_tb = next(r for r in old_rows if r["node_id"] == "translate-batches")
        assert old_tb["status"] == "aborted"
    finally:
        with memory_db.connection_scope() as conn:
            c = conn.cursor()
            c.execute("DELETE FROM workflow_node_results WHERE crew_id = ?", (crew_id,))
            c.execute("DELETE FROM workflows WHERE crew_id = ?", (crew_id,))


def test_prune_old_run_workspaces_preserves_completed_deliverables(tmp_path):
    from src.agents.workflows.artifact_handoff import prune_old_run_workspaces

    runs_dir = tmp_path / "runs"
    runs_dir.mkdir()
    completed = runs_dir / "20261206_010000_done01"
    (completed / "Book_temp").mkdir(parents=True)
    (completed / "Book_temp" / "book.pdf").write_bytes(b"%PDF-1.4")

    incomplete = []
    for i in range(6):
        d = runs_dir / f"20261206_02000{i}_inc00{i}"
        d.mkdir()
        incomplete.append(d)

    prune_old_run_workspaces(str(runs_dir), current_folder=None, max_incomplete_runs=3, max_completed_runs=20)
    assert completed.exists()
    assert not incomplete[0].exists()
    assert incomplete[-1].exists()
