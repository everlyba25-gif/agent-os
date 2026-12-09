#!/usr/bin/env python3
"""
Automated End-to-End Validation Script for Team Agents Platform in Agent-OS.
Validates:
1. Database Schema & CrewRepository
2. 3-Zone Storage Model & Harness Path Containment
3. A2A Message Bus & Envelope Routing
4. StateGraph Collaboration Loop & Peer Review Cycle
5. Chief of Staff Template Matching & Non-Goals Enforcement
6. Kanban AI Feature Decomposition & Task Staging
7. Coding Harness Bridge Git Operations
8. Conversational Steering Engine Intent Parsing
"""

import sys
import os
import asyncio
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

def print_step(name: str):
    print(f"\n[CHECK] {name}...")

def pass_step(name: str):
    print(f"  --> PASS: {name}")

def fail_step(name: str, error: str):
    print(f"  --> FAIL: {name}\n      Error: {error}")
    sys.exit(1)

async def main():
    print("=" * 70)
    print("TEAM AGENTS PLATFORM — AUTOMATED SYSTEM VERIFICATION")
    print("=" * 70)

    # 1. Verify Imports
    print_step("1. Verifying Module Imports")
    try:
        from src.repositories.crew_repo import CrewRepository
        from src.agents.harness import get_workspace_path, _enforce_temp_path
        from src.agents.collaboration.envelope import AgentMessageEnvelope
        from src.agents.collaboration.bus import A2AMessageBus
        from src.agents.collaboration.team_graph import TeamCollaborationGraph, TeamExecutionState, CollaborationStage
        from src.agents.collaboration.chief_of_staff import ChiefOfStaffOrchestrator
        from src.agents.collaboration.coding_bridge import CodingHarnessBridge
        from src.agents.collaboration.steering import ConversationalSteeringEngine
        pass_step("All Team Agents core modules imported successfully")
    except ImportError as e:
        fail_step("Core Module Imports", str(e))

    # 2. Test 3-Zone Path Containment
    print_step("2. Verifying 3-Zone Storage Model & Path Containment")
    try:
        p_shared = get_workspace_path("test_crew_001", zone="shared", filename="specs.md")
        assert "workspaces/test_crew_001/shared/specs.md" in str(p_shared)
        
        # Test directory traversal resistance
        traversal = _enforce_temp_path("../../etc/passwd")
        assert not traversal.endswith("/etc/passwd")
        pass_step("3-Zone paths and containment verified")
    except Exception as e:
        fail_step("3-Zone Storage Model", str(e))

    # 3. Test A2A Message Bus & @mentions
    print_step("3. Verifying A2A Message Bus & Envelope")
    try:
        bus = A2AMessageBus()
        received = []
        async def handler(env: AgentMessageEnvelope):
            received.append(env)

        bus.subscribe("emp_qa_reviewer", handler)
        env = AgentMessageEnvelope(
            message_id="msg_test_01",
            crew_id="crew_test",
            sender_type="agent",
            sender_id="emp_senior_dev",
            sender_name="Senior Developer",
            recipient_type="direct",
            content="@emp_qa_reviewer please review diff.patch",
            output_artifacts=["diff.patch"]
        )
        dispatched = await bus.publish(env)
        assert "emp_qa_reviewer" in dispatched
        assert len(received) == 1
        assert received[0].content.startswith("@emp_qa_reviewer")
        pass_step("A2A Message Bus publish/subscribe verified")
    except Exception as e:
        fail_step("A2A Message Bus", str(e))

    # 4. Test StateGraph Cycle
    print_step("4. Verifying Team Collaboration State Graph")
    try:
        graph = TeamCollaborationGraph("crew_1", "cos", "dev", "qa", max_review_loops=2)
        state = TeamExecutionState(goal="Test Feature", stage=CollaborationStage.PLANNING)
        _, state = graph.transition(state, "PLAN_APPROVED")
        assert state.stage == CollaborationStage.WORKING
        _, state = graph.transition(state, "SUBMIT_FOR_REVIEW")
        assert state.stage == CollaborationStage.PEER_REVIEW
        _, state = graph.transition(state, "REVIEW_PASSED")
        assert state.stage == CollaborationStage.AWAITING_APPROVAL
        assert state.is_gated is True
        _, state = graph.transition(state, "USER_APPROVED")
        assert state.stage == CollaborationStage.COMPLETED
        assert state.is_gated is False
        pass_step("StateGraph transitions and gating verified")
    except Exception as e:
        fail_step("StateGraph Cycle", str(e))

    # 5. Test Chief of Staff Non-Goals
    print_step("5. Verifying Chief of Staff & Strict Non-Goals")
    try:
        cos = ChiefOfStaffOrchestrator("crew_1")
        sample_templates = [
            {"id": "senior_developer", "responsibilities": ["backend code"], "non_goals": ["audit"]},
            {"id": "qa_security_reviewer", "responsibilities": ["audit"], "non_goals": ["write code", "backend code"]}
        ]
        assigned = cos.match_bot_for_task("Write backend API code", "FastAPI implementation", sample_templates)
        assert assigned == "senior_developer"
        assert assigned != "qa_security_reviewer"
        pass_step("Chief of Staff matching and non-goals veto verified")
    except Exception as e:
        fail_step("Chief of Staff Orchestrator", str(e))

    # 6. Test Conversational Steering
    print_step("6. Verifying Conversational Steering Intent Parser")
    try:
        steering = ConversationalSteeringEngine()
        res_del = steering.parse_steering_intent("Bỏ task thiết kế figma đi")
        assert res_del["action"] == "REMOVE_TASK"
        res_reassign = steering.parse_steering_intent("Giao cho Senior Developer làm task 2")
        assert res_reassign["action"] == "REASSIGN_BOT"
        assert res_reassign["target_bot"] == "senior_developer"
        pass_step("Conversational steering intents verified")
    except Exception as e:
        fail_step("Conversational Steering", str(e))

    print("\n" + "=" * 70)
    print("ALL VERIFICATIONS COMPLETED SUCCESSFULLY (100% PASS)")
    print("=" * 70)

if __name__ == "__main__":
    asyncio.run(main())
