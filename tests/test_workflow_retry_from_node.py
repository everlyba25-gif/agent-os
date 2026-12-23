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


def test_retry_blocked_when_upstream_has_error_or_aborted(client, memory_db, monkeypatch):
    crew_id = "test_retry_upstream_blocked"
    run_id = "run-upstream-err"

    tasks = [
        {"id": "n1", "type": "agent", "label": "Node 1", "prompt": "Step 1"},
        {"id": "n2", "type": "agent", "label": "Node 2", "prompt": "Step 2"},
        {"id": "n3", "type": "agent", "label": "Node 3", "prompt": "Step 3"},
    ]
    edges = [
        {"from": "n1", "to": "n2"},
        {"from": "n2", "to": "n3"},
    ]
    memory_db.save_workflow({
        "id": crew_id,
        "crew_id": crew_id,
        "tasks": tasks,
        "edges": edges,
        "name": "Upstream Guard WF",
    })

    conn = memory_db.get_connection()
    c = conn.cursor()
    c.execute(
        "INSERT OR REPLACE INTO workflow_node_results (crew_id, node_id, run_id, status, result) VALUES (?, ?, ?, ?, ?)",
        (crew_id, "n1", run_id, "done", "Result 1"),
    )
    c.execute(
        "INSERT OR REPLACE INTO workflow_node_results (crew_id, node_id, run_id, status, result) VALUES (?, ?, ?, ?, ?)",
        (crew_id, "n2", run_id, "error", "Boom"),
    )
    c.execute(
        "INSERT OR REPLACE INTO workflow_node_results (crew_id, node_id, run_id, status, result) VALUES (?, ?, ?, ?, ?)",
        (crew_id, "n3", run_id, "aborted", "Aborted"),
    )
    conn.commit()
    conn.close()

    mock_dispatch = MagicMock()
    monkeypatch.setattr("src.agents.workflows.engine.dispatch_workflow_layer", mock_dispatch)

    # Retrying from n3 must be rejected because upstream n2 is in error state
    res = client.post(
        f"/api/workflows/{crew_id}/runs/{run_id}/resume",
        json={"from_node_id": "n3"},
    )
    assert res.status_code == 400
    assert not mock_dispatch.called

    # Retrying from n2 is allowed because upstream n1 is done
    res_ok = client.post(
        f"/api/workflows/{crew_id}/runs/{run_id}/resume",
        json={"from_node_id": "n2"},
    )
    assert res_ok.status_code == 200
    assert mock_dispatch.called


def test_retry_from_completed_node_clears_steps_duration_and_preserves_vars(client, memory_db, monkeypatch):
    from src.agents.workflows.lifecycle import save_run_variables

    crew_id = "test_retry_done_node_vars"
    run_id = "run-done-vars-1"

    tasks = [
        {"id": "n1", "type": "input", "label": "N1", "prompt": "Start {{book_title}}"},
        {"id": "n2", "type": "agent", "label": "N2", "prompt": "Translate {{book_title}}"},
        {"id": "n3", "type": "output", "label": "N3", "prompt": "Export {{output_fmt|pdf}}"},
    ]
    edges = [
        {"from": "n1", "to": "n2"},
        {"from": "n2", "to": "n3"},
    ]
    memory_db.save_workflow({
        "id": crew_id,
        "crew_id": crew_id,
        "tasks": tasks,
        "edges": edges,
        "name": "Vars Retry WF",
    })
    save_run_variables(crew_id, run_id, {"book_title": "Clean Architecture", "output_fmt": "epub"})

    conn = memory_db.get_connection()
    c = conn.cursor()
    c.execute(
        "INSERT OR REPLACE INTO workflow_node_results (crew_id, node_id, run_id, status, result, steps, duration_ms) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (crew_id, "n1", run_id, "done", "R1", '[{"tool":"t1"}]', 120),
    )
    c.execute(
        "INSERT OR REPLACE INTO workflow_node_results (crew_id, node_id, run_id, status, result, steps, duration_ms) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (crew_id, "n2", run_id, "done", "R2", '[{"tool":"t2"}]', 2500),
    )
    c.execute(
        "INSERT OR REPLACE INTO workflow_node_results (crew_id, node_id, run_id, status, result, steps, duration_ms) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (crew_id, "n3", run_id, "done", "R3", '[{"tool":"t3"}]', 800),
    )
    conn.commit()
    conn.close()

    mock_dispatch = MagicMock()
    monkeypatch.setattr("src.agents.workflows.engine.dispatch_workflow_layer", mock_dispatch)

    res = client.post(
        f"/api/workflows/{crew_id}/runs/{run_id}/resume",
        json={"from_node_id": "n2"},
    )
    assert res.status_code == 200
    assert mock_dispatch.called

    dispatched_tasks = mock_dispatch.call_args[0][1]
    n2_task = next(t for t in dispatched_tasks if t["id"] == "n2")
    n3_task = next(t for t in dispatched_tasks if t["id"] == "n3")
    assert n2_task["prompt"] == "Translate Clean Architecture"
    assert n3_task["prompt"] == "Export epub"

    conn = memory_db.get_connection()
    c = conn.cursor()
    c.execute(
        "SELECT node_id, status, result, steps, duration_ms FROM workflow_node_results WHERE crew_id = ? AND run_id = ?",
        (crew_id, run_id),
    )
    rows = {r[0]: r for r in c.fetchall()}
    conn.close()

    assert rows["n1"][1] == "done"
    assert rows["n1"][3] == '[{"tool":"t1"}]'
    assert rows["n1"][4] == 120
    assert rows["n2"][1] == "idle"
    assert rows["n2"][2] is None
    assert rows["n2"][3] is None
    assert rows["n2"][4] is None
    assert rows["n3"][1] == "idle"
    assert rows["n3"][3] is None
    assert rows["n3"][4] is None


def test_retry_clears_node_checkpoints_and_stale_output_artifacts(client, memory_db, monkeypatch):
    import os
    from src.agents.workflows.daemon import save_checkpoint

    crew_id = "test_retry_clean_node_state"
    run_id = "run-clean-123456"

    tasks = [
        {"id": "n1", "type": "input", "label": "N1", "prompt": "Input", "output_artifact": "n1_out.md"},
        {"id": "n2", "type": "agent", "label": "N2", "prompt": "Process", "output_artifact": "n2_out.md"},
        {"id": "n3", "type": "output", "label": "N3", "prompt": "Output", "output_artifact": "n3_out.md"},
    ]
    edges = [
        {"from": "n1", "to": "n2"},
        {"from": "n2", "to": "n3"},
    ]
    memory_db.save_workflow({
        "id": crew_id,
        "crew_id": crew_id,
        "tasks": tasks,
        "edges": edges,
        "name": "Clean Retry WF",
    })

    conn = memory_db.get_connection()
    c = conn.cursor()
    for nid in ("n1", "n2", "n3"):
        c.execute(
            "INSERT OR REPLACE INTO workflow_node_results (crew_id, node_id, run_id, status, result) VALUES (?, ?, ?, ?, ?)",
            (crew_id, nid, run_id, "done", f"{nid} old result"),
        )
    conn.commit()
    conn.close()

    save_checkpoint(run_id, crew_id, "n1", {"nodes": {"n1": "n1 old result"}}, {"n1": "n1 old result"})
    save_checkpoint(run_id, crew_id, "n2", {"nodes": {"n1": "n1 old result", "n2": "n2 old result"}}, {"n1": "n1 old result", "n2": "n2 old result"})
    save_checkpoint(run_id, crew_id, "n3", {"nodes": {"n1": "n1 old result", "n2": "n2 old result", "n3": "n3 old result"}}, {"n1": "n1 old result", "n2": "n2 old result", "n3": "n3 old result"})

    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    run_dir = os.path.join(project_root, "temp", "workflows", f"workflow_{crew_id}", "runs", f"20261217_000000_{run_id[:6]}")
    os.makedirs(run_dir, exist_ok=True)
    for fname in ("n1_out.md", "n2_out.md", "n3_out.md"):
        with open(os.path.join(run_dir, fname), "w", encoding="utf-8") as f:
            f.write(f"old {fname}")

    mock_dispatch = MagicMock()
    monkeypatch.setattr("src.agents.workflows.engine.dispatch_workflow_layer", mock_dispatch)

    try:
        res = client.post(f"/api/workflows/{crew_id}/runs/{run_id}/resume", json={"from_node_id": "n2"})
        assert res.status_code == 200
        assert mock_dispatch.called

        # Upstream n1 checkpoint & artifact remain; n2/n3 checkpoints & artifacts are cleared
        conn = memory_db.get_connection()
        c = conn.cursor()
        c.execute("SELECT node_id FROM workflow_checkpoints WHERE crew_id = ? AND run_id = ?", (crew_id, run_id))
        remaining_cp_nodes = {r[0] for r in c.fetchall()}
        conn.close()

        assert remaining_cp_nodes == {"n1"}
        assert os.path.isfile(os.path.join(run_dir, "n1_out.md"))
        assert not os.path.exists(os.path.join(run_dir, "n2_out.md"))
        assert not os.path.exists(os.path.join(run_dir, "n3_out.md"))
    finally:
        import shutil
        shutil.rmtree(os.path.join(project_root, "temp", "workflows", f"workflow_{crew_id}"), ignore_errors=True)


def test_retry_translate_batches_cleans_chunks_and_progress_to_zero_percent(client, memory_db, monkeypatch):
    import json
    import os
    import shutil
    from src.services.workflow_artifacts import collect_live_batch_progress

    crew_id = "translate-book-test-retry"
    run_id = "run-tb-87pct-123456"

    tasks = [
        {"id": "convert-split", "type": "tool", "label": "Convert", "prompt": "convert"},
        {"id": "ensure-glossary", "type": "tool", "label": "Glossary", "prompt": "glossary"},
        {"id": "translate-batches", "type": "tool", "label": "Translate", "prompt": "translate"},
        {"id": "summary", "type": "output", "label": "Summary", "prompt": "summary"},
    ]
    edges = [
        {"from": "convert-split", "to": "ensure-glossary"},
        {"from": "ensure-glossary", "to": "translate-batches"},
        {"from": "translate-batches", "to": "summary"},
    ]
    memory_db.save_workflow({
        "id": crew_id,
        "crew_id": crew_id,
        "tasks": tasks,
        "edges": edges,
        "name": "Translate Book Retry Test",
    })

    conn = memory_db.get_connection()
    c = conn.cursor()
    for nid, st in [
        ("convert-split", "done"),
        ("ensure-glossary", "done"),
        ("translate-batches", "aborted"),
        ("summary", "aborted"),
    ]:
        c.execute(
            "INSERT OR REPLACE INTO workflow_node_results (crew_id, node_id, run_id, status, result) VALUES (?, ?, ?, ?, ?)",
            (crew_id, nid, run_id, st, f"{nid} res"),
        )
    conn.commit()
    conn.close()

    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    run_dir = os.path.join(project_root, "temp", "workflows", f"workflow_{crew_id}", "runs", f"20261217_161700_{run_id[:6]}")
    book_temp = os.path.join(run_dir, "mybook_temp")
    os.makedirs(book_temp, exist_ok=True)
    with open(os.path.join(run_dir, ".translate_book_temp_dir.txt"), "w", encoding="utf-8") as f:
        f.write(book_temp + "\n")
    with open(os.path.join(run_dir, "translate_progress.json"), "w", encoding="utf-8") as f:
        json.dump({"batch": 1, "total_batches": 3, "completed_chunks": 160, "total_chunks": 184, "phase": "translating"}, f)
    with open(os.path.join(book_temp, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump({"chunks": [{"id": f"chunk{i:04d}"} for i in range(1, 11)]}, f)
    with open(os.path.join(book_temp, "glossary.json"), "w", encoding="utf-8") as f:
        json.dump({"version": 2, "terms": [{"source": "Agent"}], "applied_meta_hashes": {"chunk0001": "abc"}}, f)
    with open(os.path.join(book_temp, "run_state.json"), "w", encoding="utf-8") as f:
        json.dump({"version": 1, "chunks": {"chunk0001": {}}}, f)

    for i in range(1, 11):
        with open(os.path.join(book_temp, f"chunk{i:04d}.md"), "w", encoding="utf-8") as f:
            f.write(f"source {i}")
        if i <= 8:
            with open(os.path.join(book_temp, f"output_chunk{i:04d}.md"), "w", encoding="utf-8") as f:
                f.write(f"translated {i}")
            with open(os.path.join(book_temp, f"output_chunk{i:04d}.meta.json"), "w", encoding="utf-8") as f:
                f.write("{}")

    mock_dispatch = MagicMock()
    monkeypatch.setattr("src.agents.workflows.engine.dispatch_workflow_layer", mock_dispatch)

    try:
        res = client.post(f"/api/workflows/{crew_id}/runs/{run_id}/resume", json={"from_node_id": "translate-batches"})
        assert res.status_code == 200
        assert mock_dispatch.called

        assert not os.path.exists(os.path.join(run_dir, "translate_progress.json"))
        assert not os.path.exists(os.path.join(book_temp, "run_state.json"))
        assert not any(fn.startswith("output_") for fn in os.listdir(book_temp))
        assert sum(1 for fn in os.listdir(book_temp) if fn.startswith("chunk") and fn.endswith(".md")) == 10

        glossary_after = json.load(open(os.path.join(book_temp, "glossary.json"), "r", encoding="utf-8"))
        assert glossary_after["terms"] == [{"source": "Agent"}]
        assert glossary_after["applied_meta_hashes"] == {}

        live_steps = collect_live_batch_progress(crew_id, run_id)
        assert live_steps is not None
        assert "0/10 chunks (0%)" in live_steps[0]["tool"]
    finally:
        shutil.rmtree(os.path.join(project_root, "temp", "workflows", f"workflow_{crew_id}"), ignore_errors=True)


def test_cleanup_reset_node_workspace_outputs_declarative():
    """Declarative workspace_outputs removes files/globs/dirs strictly inside run dir on retry."""
    import os
    import shutil
    from src.agents.workflows.lifecycle import _cleanup_reset_node_workspace_artifacts

    crew_id = "test_ws_outputs_cleanup"
    run_id = "runabc123456"
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    wf_dir = os.path.join(project_root, "temp", "workflows", f"workflow_{crew_id}")
    run_dir = os.path.join(wf_dir, "runs", f"20261220_120000_{run_id[:6]}")
    chunks_dir = os.path.join(run_dir, "chunks")
    keep_dir = os.path.join(run_dir, "keep")
    os.makedirs(chunks_dir, exist_ok=True)
    os.makedirs(keep_dir, exist_ok=True)

    with open(os.path.join(chunks_dir, "out_1.md"), "w", encoding="utf-8") as f:
        f.write("stale 1")
    with open(os.path.join(chunks_dir, "out_2.md"), "w", encoding="utf-8") as f:
        f.write("stale 2")
    with open(os.path.join(keep_dir, "input.txt"), "w", encoding="utf-8") as f:
        f.write("must remain")

    tasks = [
        {
            "id": "n1",
            "type": "tool",
            "workspace_outputs": ["keep/input.txt"],
        },
        {
            "id": "n2",
            "type": "for_each",
            "workspace_outputs": ["chunks/out_*.md", "../outside_escape.txt"],
        },
    ]

    outside_file = os.path.join(wf_dir, "runs", "outside_escape.txt")
    with open(outside_file, "w", encoding="utf-8") as f:
        f.write("safe outside")

    try:
        _cleanup_reset_node_workspace_artifacts(crew_id, run_id, {"n2"}, tasks)
        assert not os.path.exists(os.path.join(chunks_dir, "out_1.md"))
        assert not os.path.exists(os.path.join(chunks_dir, "out_2.md"))
        assert os.path.exists(os.path.join(keep_dir, "input.txt"))
        assert os.path.exists(outside_file)
    finally:
        shutil.rmtree(wf_dir, ignore_errors=True)
