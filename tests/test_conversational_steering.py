import pytest
from src.agents.collaboration.steering import parse_steering_intent, apply_steering_to_graph
from src.agents.collaboration.team_graph import TeamExecutionState, CollaborationStage

def test_parse_steering_intent():
    # Pause
    p1 = parse_steering_intent("Please pause the execution for a moment")
    assert p1["intent"] == "PAUSE"

    p2 = parse_steering_intent("Dừng lại một chút nhé")
    assert p2["intent"] == "PAUSE"

    # Resume
    r1 = parse_steering_intent("All good, continue")
    assert r1["intent"] == "RESUME"

    r2 = parse_steering_intent("Tiếp tục đi bot")
    assert r2["intent"] == "RESUME"

    # Pivot
    piv1 = parse_steering_intent("Actually, switch database from MySQL to PostgreSQL")
    assert piv1["intent"] == "PIVOT"
    assert "postgresql" in piv1["details"].lower()

    # Injected Instruction
    inj1 = parse_steering_intent("Make sure to add retry logic with exponential backoff")
    assert inj1["intent"] == "INJECT_INSTRUCTION"
    assert "retry logic" in inj1["details"].lower()

    # Approval resolution
    appr = parse_steering_intent("approve #appr_998877 with note LGTM")
    assert appr["intent"] == "APPROVE_ACTION"
    assert appr["target_id"] == "appr_998877"

def test_apply_steering_to_graph():
    initial_state: TeamExecutionState = {
        "crew_id": "crew_steering_1",
        "active_goal": "Build authentication system",
        "current_stage": CollaborationStage.PLANNING,
        "is_paused": False,
        "assigned_workers": ["senior_developer"],
        "assigned_auditors": ["qa_security_reviewer"],
        "active_worker_id": "senior_developer",
        "active_auditor_id": "qa_security_reviewer",
        "plan_spec_path": "specs.md",
        "implementation_diff_path": "diff.patch",
        "audit_report_path": "qa_report.md",
        "review_round": 1,
        "max_review_rounds": 3,
        "peer_review_status": "PENDING",
        "collaboration_context": {
            "steering_notes": [],
            "injected_instructions": []
        },
        "errors": []
    }

    # 1. Apply PAUSE
    paused_state = apply_steering_to_graph(initial_state, {"intent": "PAUSE"})
    assert paused_state["is_paused"] is True

    # 2. Apply RESUME
    resumed_state = apply_steering_to_graph(paused_state, {"intent": "RESUME"})
    assert resumed_state["is_paused"] is False

    # 3. Apply INJECT_INSTRUCTION
    injected_state = apply_steering_to_graph(resumed_state, {
        "intent": "INJECT_INSTRUCTION",
        "details": "Add 100% test coverage for auth endpoints"
    })
    assert len(injected_state["collaboration_context"]["injected_instructions"]) == 1
    assert "100% test coverage" in injected_state["collaboration_context"]["injected_instructions"][0]

    # 4. Apply PIVOT
    pivoted_state = apply_steering_to_graph(injected_state, {
        "intent": "PIVOT",
        "details": "Use Supabase Auth instead of custom JWT"
    })
    assert "Supabase Auth" in pivoted_state["active_goal"]
    assert len(pivoted_state["collaboration_context"]["steering_notes"]) >= 1
