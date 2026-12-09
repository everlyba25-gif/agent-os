from __future__ import annotations
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from src.agents.collaboration.team_graph import TeamCollaborationGraph, TeamExecutionState, CollaborationStage
from src.agents.collaboration.orchestrator_service import CrewOrchestratorService
from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager
import src.memory.db as db_module

def test_team_collaboration_graph_full_cycle():
    graph = TeamCollaborationGraph(
        crew_id="crew_test_graph",
        lead_agent_id="cfo",
        worker_agent_id="accountant",
        reviewer_agent_id="tax_auditor",
        max_review_loops=2
    )

    state = TeamExecutionState(goal="Đối soát quý 3")
    assert state.stage == CollaborationStage.INITIAL

    # Step 1: Init -> Planning
    stage, state = graph.transition(state, "START")
    assert stage == CollaborationStage.PLANNING

    # Step 2: Planning -> Working
    stage, state = graph.transition(state, "PLAN_APPROVED")
    assert stage == CollaborationStage.WORKING

    # Step 3: Working -> Peer Review
    stage, state = graph.transition(state, "SUBMIT_FOR_REVIEW")
    assert stage == CollaborationStage.PEER_REVIEW

    # Step 4: First review rejected -> back to Working
    stage, state = graph.transition(state, "REVIEW_FAILED")
    assert stage == CollaborationStage.WORKING
    assert state.review_loop_count == 1

    # Step 5: Working -> Peer Review again
    stage, state = graph.transition(state, "SUBMIT_FOR_REVIEW")
    assert stage == CollaborationStage.PEER_REVIEW

    # Step 6: Second review passed -> Awaiting approval
    stage, state = graph.transition(state, "REVIEW_PASSED")
    assert stage == CollaborationStage.AWAITING_APPROVAL
    assert state.is_gated is True

    # Step 7: Approved -> Completed
    stage, state = graph.transition(state, "USER_APPROVED")
    assert stage == CollaborationStage.COMPLETED
    assert state.is_gated is False

@pytest.mark.anyio
async def test_execute_peer_review_turn_for_all_five_domains():
    orch = CrewOrchestratorService.get_instance()
    crew_repo = db_module.memory_db.crew_repo

    domains = [
        ("FINANCE_ACCOUNTING", "reconciliation.csv", "tax_auditor"),
        ("HR_RECRUITMENT", "scorecard.json", "talent_evaluator"),
        ("SALES_OUTBOUND", "quotation_proposal.md", "sales_director"),
        ("WRITING_STUDIO", "draft.md", "editor_reviewer"),
        ("SOFTWARE_ENGINEERING", "diff.patch", "qa_security_reviewer"),
    ]

    for domain_type, artifact_name, expected_reviewer in domains:
        cid = f"crew_peer_{domain_type.lower()}"
        crew_repo.create_crew(
            name=f"Crew {domain_type}",
            chief_of_staff_id="cos_lead",
            crew_id=cid,
            domain_type=domain_type
        )

        mock_review_resp = MagicMock()
        mock_review_resp.content = (
            f"### Báo Cáo Thẩm Định Cho {domain_type}\n"
            "Chất lượng sản phẩm rất tốt.\n"
            "Kết luận: [PASSED - ĐẠT CHUẨN]"
        )

        with patch("src.agents.collaboration.orchestrator_service.get_llm") as mock_get_llm:
            mock_client = AsyncMock()
            mock_client.ainvoke.return_value = mock_review_resp
            mock_get_llm.return_value = mock_client

            mgr = GoalWorkspaceManager()
            mgr.write_artifact(cid, "goal_01", artifact_name.split(".")[0], "Dữ liệu mẫu")

            res = await orch.execute_peer_review_turn(
                crew_id=cid,
                goal_id="goal_01",
                domain_type=domain_type,
                reviewed_artifact=artifact_name,
                worker_bot_id="worker_01",
                workspace_manager=mgr
            )

            assert res["verdict"] == "PASSED"
            assert "Báo Cáo Thẩm Định" in res["report"]
