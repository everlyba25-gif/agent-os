import pytest
from unittest.mock import MagicMock, patch
from src.agents.workflows.router import call_fast_router_llm

def test_fast_router_laya_high_confidence():
    mock_llm = MagicMock()
    # High confidence condition
    res = call_fast_router_llm(
        llm=mock_llm,
        condition="Check if code review was approved",
        upstream_ctx="Code review passed with zero objections. LGTM!",
        task_label="Review Task"
    )
    assert res["decision"] == "YES"
    # Verify System 2 LLM was NOT invoked because Laya handled it in System 1
    mock_llm.invoke.assert_not_called()

def test_fast_router_fallback_to_llm_on_low_confidence():
    mock_llm = MagicMock()
    mock_resp = MagicMock()
    mock_resp.content = '{"decision": "YES", "reason": "LLM fallback decision"}'
    mock_llm.invoke.return_value = mock_resp

    # Force fallback by passing empty or ambiguous input with low confidence
    with patch("src.agents.laya_engine.LayaEngine.evaluate_condition") as mock_eval:
        mock_eval.return_value = {"decision": "YES", "low_confidence": True}
        res = call_fast_router_llm(
            llm=mock_llm,
            condition="Ambiguous condition",
            upstream_ctx="Some vague text",
            task_label="Ambiguous Task"
        )
        assert res["decision"] == "YES"
        mock_llm.invoke.assert_called_once()

def test_state_graph_qa_fail_laya():
    from src.agents.state_graph import MultiAgentStateGraph, GraphExecutionState
    edges = [
        {"from": "qa_review", "to": "developer_fix", "condition": "ON_QA_FAIL", "max_loops": 3},
        {"from": "qa_review", "to": "deploy", "condition": "ON_SUCCESS"}
    ]
    graph_def = {"nodes": [], "edges": edges}
    graph = MultiAgentStateGraph(project_id=1, graph_def=graph_def)
    state = GraphExecutionState(project_id=1, graph_def=graph_def)
    state.current_node_id = "qa_review"

    # Case 1: QA failed output -> should route to developer_fix
    fail_output = "Mã nguồn có lỗi cú pháp nghiêm trọng và 3 unit tests bị fail."
    next_node = graph.find_next_node("qa_review", fail_output, state)
    assert next_node == "developer_fix"

    # Case 2: QA passed output -> should NOT route to developer_fix, but to deploy
    state2 = GraphExecutionState(project_id=1, graph_def=graph_def)
    state2.current_node_id = "qa_review"
    pass_output = "All 10 tests passed with zero errors. Quality checks approved."
    next_node_pass = graph.find_next_node("qa_review", pass_output, state2)
    assert next_node_pass == "deploy"

