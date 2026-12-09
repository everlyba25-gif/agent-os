import pytest
from src.agents.workflows.validator import validate_workflow_graph, validate_workflow_dag


def test_bounded_cycle_allowed():
    tasks = [
        {"id": "n_dev", "type": "agent"},
        {"id": "n_qa", "type": "agent"},
        {"id": "n_human", "type": "approval"}
    ]
    edges = [
        {"from": "n_dev", "to": "n_qa"},
        {"from": "n_qa", "to": "n_dev", "is_loop": True, "max_loops": 3, "fallback_node": "n_human"},
    ]
    valid, err = validate_workflow_graph(tasks, edges)
    assert valid is True
    assert err is None


def test_unbounded_cycle_rejected():
    tasks = [{"id": "n1"}, {"id": "n2"}]
    edges = [
        {"from": "n1", "to": "n2"},
        {"from": "n2", "to": "n1"} # Chưa khai báo is_loop
    ]
    valid, err = validate_workflow_graph(tasks, edges)
    assert valid is False
    assert "Uncontrolled cycle detected" in err


def test_loop_edge_invalid_max_loops():
    tasks = [
        {"id": "n_dev"},
        {"id": "n_qa"},
        {"id": "n_fallback"}
    ]
    edges = [
        {"from": "n_dev", "to": "n_qa"},
        {"from": "n_qa", "to": "n_dev", "is_loop": True, "max_loops": 0, "fallback_node": "n_fallback"}
    ]
    valid, err = validate_workflow_graph(tasks, edges)
    assert valid is False
    assert "max_loops > 0" in err


def test_loop_edge_missing_or_invalid_fallback():
    tasks = [
        {"id": "n_dev"},
        {"id": "n_qa"}
    ]
    edges = [
        {"from": "n_dev", "to": "n_qa"},
        {"from": "n_qa", "to": "n_dev", "is_loop": True, "max_loops": 3, "fallback_node": "nonexistent_node"}
    ]
    valid, err = validate_workflow_graph(tasks, edges)
    assert valid is False
    assert "fallback_node" in err


def test_validate_workflow_dag_delegates():
    tasks = [
        {"id": "n_dev"},
        {"id": "n_qa"},
        {"id": "n_human"}
    ]
    edges = [
        {"from": "n_dev", "to": "n_qa"},
        {"from": "n_qa", "to": "n_dev", "is_loop": True, "max_loops": 2, "fallback_node": "n_human"}
    ]
    valid, err = validate_workflow_dag(tasks, edges)
    assert valid is True
    assert err is None


def test_find_cycle_nodes():
    from src.agents.workflows.engine import find_cycle_nodes

    adj_out = {
        "n_dev": [{"to": "n_qa", "is_loop": False}, {"to": "n_log", "is_loop": False}],
        "n_qa": [{"to": "n_dev", "is_loop": True}, {"to": "n_prod", "is_loop": False}],
        "n_log": [],
        "n_prod": []
    }
    cycle = find_cycle_nodes("n_dev", "n_qa", adj_out)
    assert cycle == {"n_dev", "n_qa"}
    assert "n_log" not in cycle
    assert "n_prod" not in cycle


def test_bounded_feedback_loop_self_corrects_and_succeeds(monkeypatch, memory_db_path):
    from src.agents.workflows.engine import _execute_dag_workflow

    tasks = [
        {"id": "n_dev", "type": "agent", "label": "Dev Agent", "prompt": "Write code"},
        {"id": "n_qa", "type": "router", "label": "QA Reviewer", "condition": "PASS or FAIL"},
        {"id": "n_done", "type": "input", "label": "Done", "prompt": "All good"},
        {"id": "n_human", "type": "input", "label": "Human Escalation", "prompt": "Escalated"}
    ]
    edges = [
        {"from": "n_dev", "to": "n_qa"},
        {"from": "n_qa", "to": "n_dev", "label": "FAIL", "is_loop": True, "max_loops": 3, "fallback_node": "n_human"},
        {"from": "n_qa", "to": "n_done", "label": "PASS"}
    ]

    qa_call_count = 0
    dev_prompts = []

    def mock_runner(*a, **k):
        dev_prompts.append(k.get("input_text", ""))
        return {"output": "Code written v1" if len(dev_prompts) == 1 else "Code written v2"}

    monkeypatch.setattr("src.agents.runner.execute_runner_with_fallbacks", mock_runner)

    def mock_router(*a, **k):
        nonlocal qa_call_count
        qa_call_count += 1
        if qa_call_count == 1:
            return {"decision": "FAIL", "reason": "Syntax error on line 4"}
        return {"decision": "PASS", "reason": "All tests green"}

    monkeypatch.setattr("src.agents.workflows.engine.call_fast_router_llm", mock_router)

    _execute_dag_workflow("crew-loop-test-1", tasks, edges)

    results = memory_db_path.get_workflow_results("crew-loop-test-1")
    statuses = {r["node_id"]: r["status"] for r in results}

    assert statuses["n_dev"] == "done"
    assert statuses["n_qa"] == "done"
    assert statuses["n_done"] == "done"
    assert statuses["n_human"] == "skipped"
    assert qa_call_count == 2
    assert len(dev_prompts) == 2
    assert "Syntax error on line 4" in dev_prompts[1]


def test_bounded_feedback_loop_breaker_trips_to_fallback(monkeypatch, memory_db_path):
    from src.agents.workflows.engine import _execute_dag_workflow

    tasks = [
        {"id": "n_dev", "type": "agent", "label": "Dev Agent", "prompt": "Write code"},
        {"id": "n_qa", "type": "router", "label": "QA Reviewer", "condition": "PASS or FAIL"},
        {"id": "n_done", "type": "input", "label": "Done", "prompt": "All good"},
        {"id": "n_human", "type": "input", "label": "Human Escalation", "prompt": "Escalated"}
    ]
    edges = [
        {"from": "n_dev", "to": "n_qa"},
        {"from": "n_qa", "to": "n_dev", "label": "FAIL", "is_loop": True, "max_loops": 2, "fallback_node": "n_human"},
        {"from": "n_qa", "to": "n_done", "label": "PASS"}
    ]

    qa_call_count = 0
    dev_call_count = 0

    def mock_runner(*a, **k):
        nonlocal dev_call_count
        dev_call_count += 1
        return {"output": f"Code attempt {dev_call_count}"}

    monkeypatch.setattr("src.agents.runner.execute_runner_with_fallbacks", mock_runner)

    def mock_router(*a, **k):
        nonlocal qa_call_count
        qa_call_count += 1
        return {"decision": "FAIL", "reason": f"Persistent bug attempt {qa_call_count}"}

    monkeypatch.setattr("src.agents.workflows.engine.call_fast_router_llm", mock_router)

    _execute_dag_workflow("crew-loop-test-breaker", tasks, edges)

    results = memory_db_path.get_workflow_results("crew-loop-test-breaker")
    statuses = {r["node_id"]: r["status"] for r in results}

    assert statuses["n_human"] == "done", "Fallback human escalation node must be executed"
    assert statuses["n_done"] == "skipped", "Normal done node should be skipped"
    assert qa_call_count == 3
    assert dev_call_count == 3

