import pytest
from src.agents.collaboration.team_graph import (
    TeamCollaborationGraph,
    TeamExecutionState,
    CollaborationStage
)

def test_team_graph_lifecycle_and_peer_review_loop():
    graph = TeamCollaborationGraph(
        crew_id="crew_1",
        lead_agent_id="emp_projects_manager",
        worker_agent_id="emp_senior_dev",
        reviewer_agent_id="emp_qa_reviewer",
        max_review_loops=2
    )

    state = TeamExecutionState(
        goal="Implement OAuth rate limiter",
        stage=CollaborationStage.PLANNING
    )

    # 1. Step Planning -> Working
    next_stage, state = graph.transition(state, action="PLAN_APPROVED", data={"specs": "specs.md"})
    assert next_stage == CollaborationStage.WORKING
    assert state.shared_state["specs"] == "specs.md"

    # 2. Step Working -> Peer Review
    next_stage, state = graph.transition(state, action="SUBMIT_FOR_REVIEW", data={"diff": "diff.patch"})
    assert next_stage == CollaborationStage.PEER_REVIEW
    assert state.shared_state["diff"] == "diff.patch"

    # 3. QA review fails -> loop back to Working (Loop 1)
    next_stage, state = graph.transition(state, action="REVIEW_FAILED", data={"feedback": "CSRF missing"})
    assert next_stage == CollaborationStage.WORKING
    assert state.review_loop_count == 1
    assert state.shared_state["feedback"] == "CSRF missing"

    # 4. Dev resubmits -> Peer Review
    next_stage, state = graph.transition(state, action="SUBMIT_FOR_REVIEW", data={"diff": "diff_v2.patch"})
    assert next_stage == CollaborationStage.PEER_REVIEW

    # 5. QA review passes -> Action Approval
    next_stage, state = graph.transition(state, action="REVIEW_PASSED", data={"report": "qa_pass.md"})
    assert next_stage == CollaborationStage.AWAITING_APPROVAL
    assert state.is_gated is True

    # 6. User approves -> Completed
    next_stage, state = graph.transition(state, action="USER_APPROVED", data={"merge": True})
    assert next_stage == CollaborationStage.COMPLETED
    assert state.is_gated is False

def test_team_graph_circuit_breaker():
    graph = TeamCollaborationGraph(
        crew_id="crew_1",
        lead_agent_id="emp_projects_manager",
        worker_agent_id="emp_senior_dev",
        reviewer_agent_id="emp_qa_reviewer",
        max_review_loops=2
    )

    state = TeamExecutionState(goal="Bug fix", stage=CollaborationStage.WORKING)
    
    # Loop 1 fail
    _, state = graph.transition(state, "SUBMIT_FOR_REVIEW")
    _, state = graph.transition(state, "REVIEW_FAILED")
    assert state.stage == CollaborationStage.WORKING
    assert state.review_loop_count == 1

    # Loop 2 fail -> reaches max_review_loops -> ESCALATED
    _, state = graph.transition(state, "SUBMIT_FOR_REVIEW")
    next_stage, state = graph.transition(state, "REVIEW_FAILED")
    assert next_stage == CollaborationStage.ESCALATED
    assert "Escalating" in state.error
