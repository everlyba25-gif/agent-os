import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from src.agents.collaboration.orchestrator_service import CrewOrchestratorService
from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager

@pytest.mark.anyio
async def test_synthesize_master_deliverable(tmp_path):
    mgr = GoalWorkspaceManager(base_dir=str(tmp_path))
    crew_id = "crew_research"
    goal_id = "goal_synth_1"
    
    # Seed intermediate artifacts
    mgr.write_artifact(crew_id, goal_id, "market_survey.md", "Survey Data on Vector DBs")
    mgr.write_artifact(crew_id, goal_id, "pricing_feature_matrix.md", "Qdrant vs Milvus Benchmark")
    mgr.write_artifact(crew_id, goal_id, "feasibility_analysis.md", "Risk & Feasibility Analysis")
    
    orch = CrewOrchestratorService.get_instance()
    
    mock_llm_response = MagicMock()
    mock_llm_response.content = "# Báo Cáo Toàn Diện: Vector Database 2026\n\nNội dung tổng hợp đầy đủ..."
    
    with patch("src.agents.collaboration.orchestrator_service.get_llm") as mock_get_llm:
        mock_llm = MagicMock()
        mock_llm.ainvoke = AsyncMock(return_value=mock_llm_response)
        mock_get_llm.return_value = mock_llm
        
        filepath = await orch.synthesize_master_deliverable(
            crew_id=crew_id,
            goal_id=goal_id,
            objective="Báo cáo phân tích xu hướng công nghệ Vector Database năm 2026",
            domain_type="RESEARCH_INTELLIGENCE",
            workspace_manager=mgr
        )
        
        assert filepath is not None
        assert "final_report.md" in filepath
        content = mgr.read_artifact(crew_id, goal_id, "final_report.md")
        assert "Báo Cáo Toàn Diện" in content

        # Verify all input artifacts (including fallback primary market_survey.md) are passed to LLM prompt
        called_msgs = mock_llm.ainvoke.call_args[0][0]
        prompt_text = called_msgs[1].content
        assert "market_survey.md" in prompt_text
        assert "Survey Data on Vector DBs" in prompt_text
        assert "pricing_feature_matrix.md" in prompt_text
        assert "feasibility_analysis.md" in prompt_text


@pytest.mark.anyio
async def test_synthesize_master_deliverable_guardrail_and_fallback_primary(tmp_path):
    mgr = GoalWorkspaceManager(base_dir=str(tmp_path))
    crew_id = "crew_guardrail"
    goal_id = "goal_guardrail"
    
    # market_survey will be categorized as primary fallback
    mgr.write_artifact(crew_id, goal_id, "market_survey.md", "Market research content")
    # huge_report will be supporting with > 30000 chars
    huge_text = "A" * 35000
    mgr.write_artifact(crew_id, goal_id, "huge_report.md", huge_text)
    
    orch = CrewOrchestratorService.get_instance()
    mock_llm_response = MagicMock()
    mock_llm_response.content = "# Final Report"
    
    with patch("src.agents.collaboration.orchestrator_service.get_llm") as mock_get_llm:
        mock_llm = MagicMock()
        mock_llm.ainvoke = AsyncMock(return_value=mock_llm_response)
        mock_get_llm.return_value = mock_llm
        
        filepath = await orch.synthesize_master_deliverable(
            crew_id=crew_id,
            goal_id=goal_id,
            objective="Test Guardrail",
            domain_type="GENERAL",
            workspace_manager=mgr
        )
        assert filepath is not None
        called_msgs = mock_llm.ainvoke.call_args[0][0]
        prompt_text = called_msgs[1].content
        
        # Verify fallback primary is present
        assert "market_survey.md" in prompt_text
        assert "Market research content" in prompt_text
        # Verify truncation marker for > 30000 chars
        assert "... [Đã trích lược nội dung do vượt quá 30,000 ký tự] ..." in prompt_text



@pytest.mark.anyio
async def test_synthesize_master_deliverable_domain_filenames(tmp_path):
    mgr = GoalWorkspaceManager(base_dir=str(tmp_path))
    crew_id = "crew_dev"
    goal_id = "goal_synth_dev"
    
    mgr.write_artifact(crew_id, goal_id, "architecture.md", "System Architecture Spec")
    orch = CrewOrchestratorService.get_instance()
    
    mock_llm_response = MagicMock()
    mock_llm_response.content = "# Master Solution\n\nComplete Architecture..."
    
    with patch("src.agents.collaboration.orchestrator_service.get_llm") as mock_get_llm:
        mock_llm = MagicMock()
        mock_llm.ainvoke = AsyncMock(return_value=mock_llm_response)
        mock_get_llm.return_value = mock_llm
        
        # DEV domain -> master_solution.md
        filepath = await orch.synthesize_master_deliverable(
            crew_id=crew_id,
            goal_id=goal_id,
            objective="Build Agent System",
            domain_type="SOFTWARE_ENGINEERING",
            workspace_manager=mgr
        )
        assert filepath is not None
        assert "master_solution.md" in filepath
        assert mgr.read_artifact(crew_id, goal_id, "master_solution.md") is not None


@pytest.mark.anyio
async def test_synthesize_master_deliverable_empty_artifacts(tmp_path):
    mgr = GoalWorkspaceManager(base_dir=str(tmp_path))
    orch = CrewOrchestratorService.get_instance()
    res = await orch.synthesize_master_deliverable(
        crew_id="crew_empty",
        goal_id="goal_empty",
        objective="Empty Goal",
        workspace_manager=mgr
    )
    assert res is None


@pytest.mark.anyio
async def test_autonomous_execution_synthesis_hook():
    from src.api.crews_router import run_autonomous_crew_goal
    from src.memory.db import memory_db

    crew_id = "crew_auto_synth"
    goal_id = "goal_auto_synth"

    with patch.object(memory_db.kanban_repo, "get_tasks_by_goal") as mock_get_tasks, \
         patch.object(memory_db.crew_goal_repo, "get_goal") as mock_get_goal, \
         patch.object(memory_db.crew_goal_repo, "update_goal") as mock_update_goal, \
         patch.object(memory_db.crew_repo, "get_crew", return_value={"domain_type": "RESEARCH_INTELLIGENCE"}), \
         patch("src.agents.collaboration.orchestrator_service.CrewOrchestratorService.synthesize_master_deliverable", new_callable=AsyncMock) as mock_synth:
        
        mock_get_tasks.return_value = [
            {"id": 1, "status": "done", "order_index": 0},
            {"id": 2, "status": "done", "order_index": 1}
        ]
        mock_get_goal.return_value = {"id": goal_id, "title": "Research Vector DBs", "raw_prompt": "Vector DB deep dive"}
        mock_synth.return_value = "/path/to/final_report.md"

        await run_autonomous_crew_goal(crew_id, goal_id)

        mock_synth.assert_awaited_once()
        _, kwargs = mock_synth.call_args
        assert kwargs.get("crew_id") == crew_id
        assert kwargs.get("goal_id") == goal_id
        assert "Vector DB" in kwargs.get("objective")
        mock_update_goal.assert_called_with(goal_id, progress_percentage=100, status="completed")

