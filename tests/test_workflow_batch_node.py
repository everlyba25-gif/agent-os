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
