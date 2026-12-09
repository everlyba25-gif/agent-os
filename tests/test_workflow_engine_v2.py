from __future__ import annotations
import os
import tempfile
import pytest
from unittest.mock import MagicMock

from src.agents.orchestrator import (
    validate_workflow_dag,
    build_upstream_context,
    trim_context_text,
    call_fast_router_llm,
)
from src.agents.harness import cleanup_circular_symlinks


def test_validate_workflow_dag_valid():
    tasks = [
        {"id": "n1", "type": "input"},
        {"id": "n2", "type": "agent"},
        {"id": "n3", "type": "output"},
    ]
    edges = [
        {"from": "n1", "to": "n2"},
        {"from": "n2", "to": "n3"},
    ]
    valid, err = validate_workflow_dag(tasks, edges)
    assert valid is True
    assert err is None


def test_validate_workflow_dag_cycle_detected():
    tasks = [
        {"id": "n1", "type": "agent"},
        {"id": "n2", "type": "agent"},
    ]
    edges = [
        {"from": "n1", "to": "n2"},
        {"from": "n2", "to": "n1"},
    ]
    valid, err = validate_workflow_dag(tasks, edges)
    assert valid is False
    assert "Cycle detected" in err


def test_validate_workflow_dag_nonexistent_node():
    tasks = [{"id": "n1", "type": "input"}]
    edges = [{"from": "n1", "to": "n99"}]
    valid, err = validate_workflow_dag(tasks, edges)
    assert valid is False
    assert "nonexistent target node" in err


def test_cleanup_circular_symlinks():
    with tempfile.TemporaryDirectory() as tmpdir:
        temp_sub = os.path.join(tmpdir, "temp", "workflows", "wf_test", "runs", "run1")
        os.makedirs(temp_sub, exist_ok=True)

        # Create a self-referential circular symlink
        circ_link = os.path.join(temp_sub, "temp")
        os.symlink(".", circ_link)
        assert os.path.islink(circ_link)

        # Run cleanup
        cleanup_circular_symlinks(tmpdir)

        # Verify symlink is removed
        assert not os.path.islink(circ_link)
        assert not os.path.exists(circ_link)


def test_trim_context_text():
    short_text = "Short text"
    assert trim_context_text(short_text, max_chars=100) == short_text

    long_text = "A" * 10000
    trimmed = trim_context_text(long_text, max_chars=1000)
    assert len(trimmed) < 2000
    assert "TRUNCATED" in trimmed


def test_build_upstream_context_ancestor_passing():
    tasks_by_id = {
        "n1": {"id": "n1", "type": "input", "label": "Topic"},
        "n2": {"id": "n2", "type": "agent", "label": "Deep Researcher"},
        "n3": {"id": "n3", "type": "router", "label": "Quality Gate"},
        "n4": {"id": "n4", "type": "output", "label": "Final Report"},
    }
    adj_in = {
        "n2": [{"from": "n1"}],
        "n3": [{"from": "n2"}],
        "n4": [{"from": "n3", "label": "YES"}],
    }
    node_results = {
        "n1": "AI agents overview",
        "n2": "Comprehensive 1500-word analysis of AI agent frameworks.",
        "n3": "YES: Quality passed.",
    }

    # For output node n4, direct parent is n3 which has very short output ("YES: Quality passed.")
    # build_upstream_context should automatically pull in ancestor n2!
    ctx = build_upstream_context("n4", adj_in, node_results, tasks_by_id, is_output_node=True)
    assert "Comprehensive 1500-word analysis" in ctx
    assert "Ancestor Reference" in ctx
    assert "YES: Quality passed" in ctx


def test_call_fast_router_llm(monkeypatch):
    monkeypatch.setattr("src.agents.laya_engine.get_laya_engine", lambda: (_ for _ in ()).throw(RuntimeError("Laya disabled for LLM unit test")))
    mock_llm = MagicMock()
    mock_resp = MagicMock()
    mock_resp.content = '{"decision": "YES", "reason": "All requirements met"}'
    mock_llm.invoke.return_value = mock_resp

    res = call_fast_router_llm(mock_llm, "Check if good", "context here", "Test Gate")
    assert res["decision"] == "YES"
    assert "All requirements met" in res["reason"]
