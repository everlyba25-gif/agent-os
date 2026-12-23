from __future__ import annotations
import time
import threading
import pytest
from src.agents.workflows.engine import execute_for_each_fanout, _execute_dag_workflow
from src.agents.workflows.state import WorkflowStateContainer


def test_for_each_fanout():
    """Canonical test from task brief."""
    items = ["item1", "item2", "item3"]
    results = execute_for_each_fanout(items, worker_func=lambda x: f"processed_{x}", max_concurrency=2)
    assert results == ["processed_item1", "processed_item2", "processed_item3"]


def test_for_each_fanout_empty_items():
    """Handles None and empty collections gracefully."""
    assert execute_for_each_fanout([], worker_func=lambda x: x, max_concurrency=3) == []
    assert execute_for_each_fanout(None, worker_func=lambda x: x, max_concurrency=3) == []


def test_for_each_fanout_concurrency_limit_respected():
    """Ensures active workers never exceed max_concurrency."""
    lock = threading.Lock()
    active_workers = 0
    max_active_observed = 0

    def worker(x):
        nonlocal active_workers, max_active_observed
        with lock:
            active_workers += 1
            if active_workers > max_active_observed:
                max_active_observed = active_workers
        time.sleep(0.05)
        with lock:
            active_workers -= 1
        return x * 2

    items = list(range(10))
    results = execute_for_each_fanout(items, worker_func=worker, max_concurrency=3)
    assert results == [i * 2 for i in items]
    assert max_active_observed <= 3


def test_for_each_fanout_exception_isolation():
    """
    Self-review requirement: Exception isolation per item.
    One item failure must not crash the entire thread pool or cancel other workers.
    """
    def flaky_worker(x):
        if x == 2:
            raise ValueError("Failure on item 2")
        return f"ok_{x}"

    items = [1, 2, 3, 4]
    results = execute_for_each_fanout(items, worker_func=flaky_worker, max_concurrency=2)

    assert results[0] == "ok_1"
    assert isinstance(results[1], dict)
    assert results[1]["status"] == "error"
    assert "Failure on item 2" in results[1]["error"]
    assert results[1]["item"] == 2
    assert results[2] == "ok_3"
    assert results[3] == "ok_4"


def test_for_each_fanout_order_preserved_with_variable_latencies():
    """Ensure output list order matches input item order regardless of completion time."""
    def staggered_worker(item):
        delay, val = item
        time.sleep(delay)
        return val

    # Fast items scheduled later must not overtake slow items scheduled earlier
    items = [(0.06, "A"), (0.01, "B"), (0.04, "C"), (0.005, "D")]
    results = execute_for_each_fanout(items, worker_func=staggered_worker, max_concurrency=4)
    assert results == ["A", "B", "C", "D"]


def test_for_each_dag_node_typed_state_flow(monkeypatch):
    """
    Integration test:
    1. Input node produces structured JSON with items list.
    2. for_each node consumes {{nodes.fetch_data.items}} with concurrency limit.
    3. Downstream input node accesses {{nodes.batch_process[0]}} and {{nodes.batch_process[1]}}.
    """
    monkeypatch.setattr("src.api.workflow_sse.workflow_broadcaster.publish_sync", lambda *args, **kwargs: None)

    crew_id = "test_for_each_crew_1"
    run_id = "run_for_each_1"

    tasks = [
        {
            "id": "fetch_data",
            "type": "input",
            "label": "Fetch Data",
            "prompt": '{"items": ["apple", "banana", "cherry"]}'
        },
        {
            "id": "batch_process",
            "type": "for_each",
            "label": "Process Items",
            "items_source": "{{nodes.fetch_data.items}}",
            "worker_func": lambda fruit: f"fresh_{fruit}",
            "concurrency_limit": 2
        },
        {
            "id": "aggregate",
            "type": "input",
            "label": "Aggregate",
            "prompt": "First: {{nodes.batch_process[0]}}, Second: {{nodes.batch_process[1]}}"
        }
    ]
    edges = [
        {"from": "fetch_data", "to": "batch_process"},
        {"from": "batch_process", "to": "aggregate"}
    ]

    state = _execute_dag_workflow(crew_id, tasks, edges, run_id=run_id)

    # Verify batch results in typed state
    batch_out = state.get_node_output("batch_process")
    assert batch_out == ["fresh_apple", "fresh_banana", "fresh_cherry"]

    # Verify downstream consumption of list index
    agg_out = state.get_node_output("aggregate")
    assert agg_out == "First: fresh_apple, Second: fresh_banana"


def test_for_each_dag_node_newline_items_source(monkeypatch):
    """Integration test: items_source parsed from newline-split text."""
    monkeypatch.setattr("src.api.workflow_sse.workflow_broadcaster.publish_sync", lambda *args, **kwargs: None)

    crew_id = "test_for_each_crew_newline"
    run_id = "run_for_each_newline"

    tasks = [
        {
            "id": "batch_newline",
            "type": "for_each",
            "label": "Newline Batch",
            "items_source": "user_1\nuser_2\nuser_3",
            "worker_func": lambda user: user.upper(),
            "concurrency_limit": 3
        }
    ]
    edges = []

    state = _execute_dag_workflow(crew_id, tasks, edges, run_id=run_id)
    assert state.get_node_output("batch_newline") == ["USER_1", "USER_2", "USER_3"]


def test_for_each_dag_node_json_array_items_source(monkeypatch):
    """Integration test: items_source parsed from JSON array string."""
    monkeypatch.setattr("src.api.workflow_sse.workflow_broadcaster.publish_sync", lambda *args, **kwargs: None)

    crew_id = "test_for_each_crew_json"
    run_id = "run_for_each_json"

    tasks = [
        {
            "id": "batch_json",
            "type": "for_each",
            "label": "JSON Array Batch",
            "items_source": '["doc1.pdf", "doc2.pdf"]',
            "worker_func": lambda doc: f"indexed_{doc}",
            "concurrency_limit": 2
        }
    ]
    edges = []

    state = _execute_dag_workflow(crew_id, tasks, edges, run_id=run_id)
    assert state.get_node_output("batch_json") == ["indexed_doc1.pdf", "indexed_doc2.pdf"]


def test_for_each_dag_node_exception_isolation_in_workflow(monkeypatch):
    """Integration test: Workflow executes to completion when one item fails in for_each node."""
    monkeypatch.setattr("src.api.workflow_sse.workflow_broadcaster.publish_sync", lambda *args, **kwargs: None)

    crew_id = "test_for_each_crew_error"
    run_id = "run_for_each_error"

    def flaky_func(val):
        if val == "bad":
            raise RuntimeError("Corrupted payload")
        return f"clean_{val}"

    tasks = [
        {
            "id": "batch_flaky",
            "type": "for_each",
            "label": "Flaky Batch",
            "items_source": '["good1", "bad", "good2"]',
            "worker_func": flaky_func,
            "concurrency_limit": 2
        }
    ]
    edges = []

    state = _execute_dag_workflow(crew_id, tasks, edges, run_id=run_id)
    out = state.get_node_output("batch_flaky")
    assert len(out) == 3
    assert out[0] == "clean_good1"
    assert out[1]["status"] == "error"
    assert "Corrupted payload" in out[1]["error"]
    assert out[2] == "clean_good2"


def test_for_each_glob_items_source_and_workspace_boundary(tmp_path, monkeypatch):
    """Glob items_source expands files strictly inside run_workspace_dir and supports batch alias + {{item_index}}."""
    import os
    from src.agents.workflows.node_runner import extract_for_each_items

    monkeypatch.setattr("src.api.workflow_sse.workflow_broadcaster.publish_sync", lambda *args, **kwargs: None)

    chunks_dir = tmp_path / "chunks"
    chunks_dir.mkdir()
    (chunks_dir / "c02.md").write_text("second", encoding="utf-8")
    (chunks_dir / "c01.md").write_text("first", encoding="utf-8")

    # Path escape outside workspace must be ignored
    items_escape = extract_for_each_items(
        {"items_source": "glob:../*.py"},
        run_workspace_dir=str(chunks_dir),
    )
    assert items_escape == []

    items_glob = extract_for_each_items(
        {"items_source": "glob:chunks/*.md"},
        run_workspace_dir=str(tmp_path),
    )
    assert [it["name"] for it in items_glob] == ["c01.md", "c02.md"]
    assert items_glob[0]["rel_path"] == os.path.join("chunks", "c01.md")

    # Legacy `batch` alias runs through _execute_for_each_node with sub_tasks + {{item_index}}
    items_mode_glob = extract_for_each_items(
        {"items_source": "chunks/*.md", "items_mode": "glob"},
        run_workspace_dir=str(tmp_path),
    )
    assert len(items_mode_glob) == 2

    crew_id = "test_batch_alias_glob"
    run_id = "run_batch_alias_glob"
    tasks = [
        {
            "id": "batch_files",
            "type": "batch",
            "label": "Legacy Batch Alias",
            "items_source": items_glob,
            "sub_tasks": [
                {
                    "id": "sub_fmt",
                    "type": "agent",
                    "label": "Format item",
                    "worker_func": lambda it, _lr, _ls: f"{it['name']}#{it['size']}",
                }
            ],
            "sub_edges": [],
            "concurrency_limit": 2,
        }
    ]
    state = _execute_dag_workflow(crew_id, tasks, [], run_id=run_id)
    assert state.get_node_output("batch_files") == ["c01.md#5", "c02.md#6"]


def test_for_each_item_max_retries_and_batch_size_waves(monkeypatch):
    """Per-item retries recover from transient 429 failures and batch_size splits waves cleanly."""
    import json
    from src.memory.db import memory_db

    monkeypatch.setattr("src.api.workflow_sse.workflow_broadcaster.publish_sync", lambda *args, **kwargs: None)
    # Keep backoff sleep near-instant in tests
    monkeypatch.setattr("src.agents.workflows.retry.time.sleep", lambda _sec: None)

    attempts: dict = {}

    def transient_worker(val):
        attempts[val] = attempts.get(val, 0) + 1
        if val == "b" and attempts[val] < 3:
            raise RuntimeError("429 rate limit exceeded")
        return f"ok_{val}"

    crew_id = "test_for_each_waves_retries"
    run_id = "run_for_each_waves_retries"
    tasks = [
        {
            "id": "wave_node",
            "type": "for_each",
            "label": "Wave Retry Batch",
            "items_source": ["a", "b", "c", "d", "e"],
            "worker_func": transient_worker,
            "concurrency_limit": 2,
            "batch_size": 2,
            "item_max_retries": 2,
            "item_backoff_factor": 1.0,
        }
    ]
    state = _execute_dag_workflow(crew_id, tasks, [], run_id=run_id)
    assert state.get_node_output("wave_node") == ["ok_a", "ok_b", "ok_c", "ok_d", "ok_e"]
    assert attempts["b"] == 3

    rows = memory_db.get_workflow_results(crew_id, run_id=run_id)
    row = next(r for r in rows if r["node_id"] == "wave_node")
    assert row["status"] == "done"
    persisted_steps = json.loads(row["steps"] or "[]")
    assert len(persisted_steps) == 5
    assert all(s["tool"].endswith("done") for s in persisted_steps)


def test_run_skill_cancels_subprocess_on_cancel_event(tmp_path):
    """run_skill terminates its spawned subprocess promptly when active_workflow_cancel_var is set."""
    import sys
    import threading
    import time
    from src.agents.cancellation import active_workflow_cancel_var
    from src.api.tools.skill_tools import run_skill

    # Point project skills dir check to an empty minimal python skill script inside skills/
    skill_dir = tmp_path / "sleep_skill" / "scripts"
    skill_dir.mkdir(parents=True)
    script = skill_dir / "sleeper.py"
    script.write_text("import time\ntime.sleep(30)\n", encoding="utf-8")

    # Monkeypatch project root lookup inside run_skill via temporary symlink/script inside real skills?
    # Simpler: point os.path.abspath inside run_skill? Wait: run_skill checks `skills/<skill_name>/scripts`.
    # Create a temporary test script under real skills/_test_cancel_probe/scripts and clean it up in finally.
    import os
    import shutil
    proj_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    probe_root = os.path.join(proj_root, "skills", "_test_cancel_probe")
    probe_scripts = os.path.join(probe_root, "scripts")
    os.makedirs(probe_scripts, exist_ok=True)
    try:
        with open(os.path.join(probe_scripts, "sleeper.py"), "w", encoding="utf-8") as f:
            f.write(f"import sys, time\nprint('started', flush=True)\ntime.sleep(30)\n")

        evt = threading.Event()
        token = active_workflow_cancel_var.set(evt)
        timer = threading.Timer(0.25, evt.set)
        timer.start()
        t0 = time.monotonic()
        try:
            out = run_skill.invoke({
                "skill_name": "_test_cancel_probe",
                "action": "sleeper.py",
                "action_args": "",
            })
        finally:
            timer.cancel()
            active_workflow_cancel_var.reset(token)

        elapsed = time.monotonic() - t0
        assert elapsed < 5.0
        assert "cancelled" in str(out).lower() or "aborted" in str(out).lower()
    finally:
        shutil.rmtree(probe_root, ignore_errors=True)


def test_batch_translator_concurrent_and_hard_error_cooldown(tmp_path, monkeypatch):
    """_run_with_limiter executes chunks in parallel and _mark_failed applies 1h cooldown for 410/degraded."""
    import importlib.util
    import os
    import sys
    import threading
    import time
    from pathlib import Path
    from src.agents.workflows.engine import SyncConcurrencyLimiter

    bt_path = Path(__file__).resolve().parent.parent / "skills" / "translate-book" / "scripts" / "batch_translator.py"
    spec = importlib.util.spec_from_file_location("tb_batch_translator_test", str(bt_path))
    assert spec and spec.loader
    bt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bt)

    # 1. Verify hard EOL/degraded cooldown duration is >= 1800s
    bt._COOLDOWNS.clear()
    bt._mark_failed(0, status_code=410, error_text="Gone")
    assert bt._COOLDOWNS[0] - time.time() >= 1800
    bt._COOLDOWNS.clear()
    bt._mark_failed(1, status_code=400, error_text="Model degraded")
    assert bt._COOLDOWNS[1] - time.time() >= 1800

    # 2. Verify _run_with_limiter executes 4 chunks concurrently instead of serially
    def fake_translate(_temp_dir, cid, *_args, **_kwargs):
        time.sleep(0.18)
        return "translated"

    monkeypatch.setattr(bt, "_translate_single_chunk", fake_translate)
    monkeypatch.setattr(bt, "_write_progress", lambda *a, **k: None)

    t_dir = tmp_path / "book_tmp"
    t_dir.mkdir()
    limiter = SyncConcurrencyLimiter(max_concurrent=4, rpm=600, tpm=1_000_000, min_concurrent=2, name="tb_test")
    succeeded = []
    retry_q = []
    failed = {}
    counts = {"already_done": 0, "translated": 0, "cached": 0}
    cancel_evt = threading.Event()
    t0 = time.monotonic()
    bt._run_with_limiter(
        limiter=limiter,
        chunk_ids=["c1", "c2", "c3", "c4"],
        temp_dir=t_dir,
        lang="vi",
        custom_instructions="",
        configs=[{"name": "mock", "model": "mock", "base_url": "http://localhost", "api_key": "k"}],
        request_timeout=10.0,
        cancel_event=cancel_evt,
        batch_deadline=time.monotonic() + 30.0,
        attempt_timeout=10.0,
        b_idx=1,
        total_batches=1,
        total_chunks=4,
        progress_counts=counts,
        failed_chunks=failed,
        phase="initial",
        label_prefix="Batch 1/1",
        succeeded=succeeded,
        retry_queue=retry_q,
    )
    elapsed = time.monotonic() - t0
    assert sorted(succeeded) == ["c1", "c2", "c3", "c4"]
    assert elapsed < 0.55, f"Expected parallel execution, took {elapsed:.2f}s"


def test_sync_concurrency_limiter_scale_down_does_not_deadlock():
    """Scaling SyncConcurrencyLimiter down mid-flight must never strand waiting workers."""
    import threading
    from src.agents.workflows.concurrency import SyncConcurrencyLimiter

    limiter = SyncConcurrencyLimiter(max_concurrent=4, rpm=600, tpm=1_000_000, min_concurrent=1, name="scale_test")
    cancel_evt = threading.Event()
    errors = []

    def _worker(i: int):
        try:
            acquired = limiter.acquire(cancel_event=cancel_evt)
            assert acquired is True
            # Trigger rate-limit scale-down while other workers are waiting to acquire
            if i == 0:
                limiter.release(success=False, error_type="429 rate limit")
            else:
                limiter.release(success=True)
        except Exception as exc:
            errors.append(exc)

    threads = [threading.Thread(target=_worker, args=(i,)) for i in range(12)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=3.0)
        assert not t.is_alive(), "Worker deadlocked inside SyncConcurrencyLimiter after scale-down!"
    assert not errors
    assert limiter._in_flight == 0

    # Verify cancel_event aborts blocked waiter promptly
    assert limiter.acquire() is True
    limiter.current_concurrent = 1
    blocked_done = []

    def _blocked_waiter():
        res = limiter.acquire(cancel_event=cancel_evt)
        blocked_done.append(res)

    bt = threading.Thread(target=_blocked_waiter)
    bt.start()
    cancel_evt.set()
    bt.join(timeout=2.0)
    assert not bt.is_alive()
    assert blocked_done == [False]
    limiter.release(success=True)
