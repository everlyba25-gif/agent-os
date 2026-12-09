import os
import threading
import time
import pytest

from src.agents.workflows.engine import (
    _execute_subdag_for_item,
    _resolve_item_placeholders,
    execute_for_each_fanout,
)
from src.agents.workflows.state import WorkflowStateContainer


def test_resolve_item_placeholders_nested():
    state = WorkflowStateContainer(initial_state={"variables": {"style": "cinematic"}})
    item = {"id": "chunk_001", "meta": {"path": "chunks/chunk_001.txt"}}
    res = _resolve_item_placeholders(
        "Read {{item.meta.path}} for {{item.id}} style={{variables.style}}",
        item,
        state,
    )
    assert res == "Read chunks/chunk_001.txt for chunk_001 style=cinematic"


def test_subdag_state_isolation_and_parallel_merge():
    parent_state = WorkflowStateContainer(initial_state={"variables": {"prefix": "v1"}})
    items = [{"id": f"c{i}", "val": i * 10} for i in range(5)]

    def worker_a(item, local_res, local_state):
        time.sleep(0.01)
        return f"A:{item['id']}:{item['val']}"

    def worker_b(item, local_res, local_state):
        time.sleep(0.01)
        return f"B:{item['id']}:{local_state.get_variable('prefix')}"

    def worker_merge(item, local_res, local_state):
        return f"{local_res['sub_a']}+{local_res['sub_b']}"

    parent_task = {
        "id": "fe_node",
        "sub_tasks": [
            {"id": "sub_a", "type": "agent", "worker_func": worker_a},
            {"id": "sub_b", "type": "agent", "worker_func": worker_b},
            {"id": "sub_merge", "type": "output", "worker_func": worker_merge},
        ],
        "sub_edges": [
            {"from": "sub_a", "to": "sub_merge"},
            {"from": "sub_b", "to": "sub_merge"},
        ],
    }

    results = execute_for_each_fanout(
        items=list(enumerate(items)),
        worker_func=lambda pair: _execute_subdag_for_item(
            item=pair[1],
            item_idx=pair[0],
            total_items=len(items),
            parent_task=parent_task,
            crew_id="test_subdag",
            parent_state=parent_state,
        ),
        max_concurrency=3,
        return_exceptions=True,
    )

    assert len(results) == 5
    for i, r in enumerate(results):
        assert r == f"A:c{i}:{i * 10}+B:c{i}:v1"


def test_subdag_skip_if_exists(tmp_path):
    cached_file = tmp_path / "chunk_001.mp4"
    cached_file.write_bytes(b"video-bytes")

    called = {"count": 0}

    def should_not_run(item, local_res, local_state):
        called["count"] += 1
        return "ran"

    parent_task = {
        "id": "fe_cache",
        "skip_if_exists": "{{item.out}}",
        "sub_tasks": [{"id": "s1", "type": "agent", "worker_func": should_not_run}],
        "sub_edges": [],
    }
    res = _execute_subdag_for_item(
        item={"id": "chunk_001", "out": str(cached_file)},
        item_idx=0,
        total_items=1,
        parent_task=parent_task,
        crew_id="test_cache",
    )
    assert res["status"] == "skipped_cached"
    assert called["count"] == 0


def test_subdag_cancel_and_error_isolation():
    cancel_evt = threading.Event()
    cancel_evt.set()

    parent_task = {
        "id": "fe_cancel",
        "sub_tasks": [{"id": "s1", "type": "agent", "worker_func": lambda i, r, s: "ok"}],
        "sub_edges": [],
    }
    with pytest.raises(RuntimeError, match="cancelled"):
        _execute_subdag_for_item(
            item={"id": "c1"},
            item_idx=0,
            total_items=1,
            parent_task=parent_task,
            crew_id="test_cancel",
            cancel_evt=cancel_evt,
        )
