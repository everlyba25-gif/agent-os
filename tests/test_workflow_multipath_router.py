import json
import pytest
from unittest.mock import MagicMock
from langchain_core.messages import AIMessage

from src.agents.workflows.engine import evaluate_router_branches, _execute_dag_workflow


def test_evaluate_router_branches_matching():
    outgoing_edges = [
        {'to': 'node_bug', 'label': 'BUG'},
        {'to': 'node_feat', 'label': 'FEATURE'},
        {'to': 'node_doc', 'label': 'DOCS'},
    ]
    signals = evaluate_router_branches("BUG", outgoing_edges)
    assert signals[('node_router', 'node_bug')] == 'RESULT'
    assert signals[('node_router', 'node_feat')] == 'SKIPPED'
    assert signals[('node_router', 'node_doc')] == 'SKIPPED'


def test_evaluate_router_branches_case_insensitive():
    outgoing_edges = [
        {'to': 'node_bug', 'label': 'bug'},
        {'to': 'node_feat', 'label': 'Feature'},
        {'to': 'node_doc', 'label': 'DOCS'},
    ]
    # Input uppercase, edge label lowercase
    signals_upper = evaluate_router_branches("BUG", outgoing_edges)
    assert signals_upper[('node_router', 'node_bug')] == 'RESULT'
    assert signals_upper[('node_router', 'node_feat')] == 'SKIPPED'
    assert signals_upper[('node_router', 'node_doc')] == 'SKIPPED'

    # Input lowercase, edge label titlecase
    signals_lower = evaluate_router_branches("feature", outgoing_edges)
    assert signals_lower[('node_router', 'node_bug')] == 'SKIPPED'
    assert signals_lower[('node_router', 'node_feat')] == 'RESULT'
    assert signals_lower[('node_router', 'node_doc')] == 'SKIPPED'


def test_evaluate_router_branches_whitespace():
    outgoing_edges = [
        {'to': 'node_bug', 'label': '  BUG \n'},
        {'to': 'node_feat', 'label': 'FEATURE'},
    ]
    signals = evaluate_router_branches("   BUG   ", outgoing_edges)
    assert signals[('node_router', 'node_bug')] == 'RESULT'
    assert signals[('node_router', 'node_feat')] == 'SKIPPED'


def test_evaluate_router_branches_unlabeled_edges():
    outgoing_edges = [
        {'to': 'node_bug', 'label': 'BUG'},
        {'to': 'node_feat', 'label': 'FEATURE'},
        {'to': 'node_audit', 'label': ''},      # Unlabeled edge
        {'to': 'node_log'},                     # Edge missing label key
    ]
    signals = evaluate_router_branches("BUG", outgoing_edges)
    assert signals[('node_router', 'node_bug')] == 'RESULT'
    assert signals[('node_router', 'node_feat')] == 'SKIPPED'
    assert signals[('node_router', 'node_audit')] == 'RESULT'
    assert signals[('node_router', 'node_log')] == 'RESULT'


def test_evaluate_router_branches_json_structured():
    outgoing_edges = [
        {'to': 'node_bug', 'label': 'BUG'},
        {'to': 'node_feat', 'label': 'FEATURE'},
        {'to': 'node_doc', 'label': 'DOCS'},
    ]
    json_output = json.dumps({
        "selected_branch": "FEATURE",
        "rationale": "Request asks for dark mode toggle"
    })
    signals = evaluate_router_branches(json_output, outgoing_edges)
    assert signals[('node_router', 'node_bug')] == 'SKIPPED'
    assert signals[('node_router', 'node_feat')] == 'RESULT'
    assert signals[('node_router', 'node_doc')] == 'SKIPPED'


def test_evaluate_router_branches_markdown_json():
    outgoing_edges = [
        {'to': 'node_bug', 'label': 'BUG'},
        {'to': 'node_feat', 'label': 'FEATURE'},
        {'to': 'node_doc', 'label': 'DOCS'},
    ]
    md_json = '```json\n{"selected_branch": "DOCS", "rationale": "API documentation update"}\n```'
    signals = evaluate_router_branches(md_json, outgoing_edges)
    assert signals[('node_router', 'node_bug')] == 'SKIPPED'
    assert signals[('node_router', 'node_feat')] == 'SKIPPED'
    assert signals[('node_router', 'node_doc')] == 'RESULT'


def test_evaluate_router_branches_dict_input():
    outgoing_edges = [
        {'to': 'node_bug', 'label': 'BUG'},
        {'to': 'node_feat', 'label': 'FEATURE'},
    ]
    payload = {"selected_branch": "BUG", "rationale": "High priority issue"}
    signals = evaluate_router_branches(payload, outgoing_edges)
    assert signals[('node_router', 'node_bug')] == 'RESULT'
    assert signals[('node_router', 'node_feat')] == 'SKIPPED'


def test_evaluate_router_branches_plaintext_colon_prefix():
    outgoing_edges = [
        {'to': 'node_bug', 'label': 'BUG'},
        {'to': 'node_feat', 'label': 'FEATURE'},
    ]
    formatted_output = "BUG: NullPointerException in auth service"
    signals = evaluate_router_branches(formatted_output, outgoing_edges)
    assert signals[('node_router', 'node_bug')] == 'RESULT'
    assert signals[('node_router', 'node_feat')] == 'SKIPPED'


def test_evaluate_router_branches_custom_router_id():
    outgoing_edges = [
        {'to': 'target_a', 'label': 'BRANCH_A'},
        {'to': 'target_b', 'label': 'BRANCH_B'},
    ]
    signals = evaluate_router_branches("BRANCH_B", outgoing_edges, router_id="router_task_42")
    assert signals[('router_task_42', 'target_a')] == 'SKIPPED'
    assert signals[('router_task_42', 'target_b')] == 'RESULT'


def test_evaluate_router_branches_no_match():
    outgoing_edges = [
        {'to': 'node_bug', 'label': 'BUG'},
        {'to': 'node_feat', 'label': 'FEATURE'},
        {'to': 'node_always', 'label': ''},
    ]
    signals = evaluate_router_branches("UNKNOWN_CATEGORY", outgoing_edges)
    assert signals[('node_router', 'node_bug')] == 'SKIPPED'
    assert signals[('node_router', 'node_feat')] == 'SKIPPED'
    assert signals[('node_router', 'node_always')] == 'RESULT'


def test_dag_workflow_multipath_routing_end_to_end(memory_db_path, monkeypatch):
    """End-to-end DAG execution with 3-way router node choosing 'FEATURE' branch."""
    monkeypatch.setattr("src.agents.orchestrator.memory_db", memory_db_path)

    tasks = [
        {"id": "n1", "type": "input", "label": "User Request", "prompt": "Add export button"},
        {"id": "n_router", "type": "router", "label": "Classifier", "condition": "Classify as BUG, FEATURE, or DOCS"},
        {"id": "n_bug", "type": "agent", "label": "Bug Handler", "prompt": "Fix bug"},
        {"id": "n_feat", "type": "agent", "label": "Feature Handler", "prompt": "Build feature"},
        {"id": "n_doc", "type": "agent", "label": "Doc Handler", "prompt": "Write docs"},
    ]
    edges = [
        {"from": "n1", "to": "n_router", "label": ""},
        {"from": "n_router", "to": "n_bug", "label": "BUG"},
        {"from": "n_router", "to": "n_feat", "label": "FEATURE"},
        {"from": "n_router", "to": "n_doc", "label": "DOCS"},
    ]

    # Mock router LLM outputting JSON with selected_branch = FEATURE
    fake_llm = MagicMock()
    fake_llm.invoke.return_value = AIMessage(
        content=json.dumps({"selected_branch": "FEATURE", "rationale": "User requested new export button"})
    )
    fake_llm.bind_tools.return_value = fake_llm
    monkeypatch.setattr("src.api.llm.get_llm", lambda *a, **k: fake_llm)

    def mock_runner(*a, **k):
        return {"output": "Handled successfully"}

    monkeypatch.setattr("src.agents.runner.execute_harnessed_agent_runner", mock_runner)

    _execute_dag_workflow("crew-multi-router-test", tasks, edges)

    results = memory_db_path.get_workflow_results("crew-multi-router-test")
    statuses = {r["node_id"]: r["status"] for r in results}

    assert statuses["n1"] == "done"
    assert statuses["n_router"] == "done"
    assert statuses["n_feat"] == "done", "FEATURE branch should be executed"
    assert statuses["n_bug"] == "skipped", "BUG branch should be skipped"
    assert statuses["n_doc"] == "skipped", "DOCS branch should be skipped"
