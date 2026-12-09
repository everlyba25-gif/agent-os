import os
import shutil
import tempfile
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from src.agents.collaboration.chief_of_staff import (
    ChiefOfStaffOrchestrator,
    ExecutiveDecomposition,
    DelegatedTaskContract
)
from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager
from src.agents.collaboration.orchestrator_service import CrewOrchestratorService


def test_chief_of_staff_explicit_filename_inference():
    """Verify Chief of Staff accurately extracts explicitly requested filenames instead of hardcoded defaults."""
    cos = ChiefOfStaffOrchestrator(crew_id="crew_dynamic_test")

    # When fallback extraction triggers without structured LLM
    with patch("src.agents.collaboration.chief_of_staff.get_llm") as mock_get_llm:
        mock_llm = MagicMock()
        mock_llm.with_structured_output.side_effect = Exception("Fallback")
        mock_res = MagicMock()
        mock_res.content = "Tôi sẽ giao Senior Developer tạo database_schema.sql"
        mock_llm.ainvoke = AsyncMock(return_value=mock_res)
        mock_get_llm.return_value = mock_llm

        import asyncio
        res = asyncio.run(cos.execute_turn(user_prompt="Hãy thiết kế cơ sở dữ liệu và lưu vào database_schema.sql"))
        tasks = res.get("tasks", [])
        assert len(tasks) > 0
        assert tasks[0]["output_artifact"] == "database_schema.sql"


def test_goal_workspace_manager_dynamic_artifacts():
    """Verify GoalWorkspaceManager correctly lists, resolves and detects widget types for any file extension."""
    tmp_dir = tempfile.mkdtemp()
    try:
        mgr = GoalWorkspaceManager(base_dir=tmp_dir)
        crew_id = "crew_test"
        goal_id = "goal_test_01"

        # Write arbitrary dynamic deliverables
        mgr.write_artifact(crew_id, goal_id, "openapi.yaml", "openapi: 3.1.0\ninfo:\n  title: API")
        mgr.write_artifact(crew_id, goal_id, "database_schema.sql", "CREATE TABLE users (id INT);")
        mgr.write_artifact(crew_id, goal_id, "financial_plan.csv", "Category,Amount\nR&D,50000\nMarketing,30000")
        mgr.write_artifact(crew_id, goal_id, "kanban_tasks.json", '[{"id": 1, "title": "Setup CI"}]')

        files = mgr.list_goal_artifacts(crew_id, goal_id)
        filenames = {f["name"]: f for f in files}

        assert "openapi.yaml" in filenames
        assert filenames["openapi.yaml"]["widget_type"] == "code_diff"
        assert "YAML" in filenames["openapi.yaml"]["label"]

        assert "database_schema.sql" in filenames
        assert filenames["database_schema.sql"]["widget_type"] == "code_diff"
        assert "SQL" in filenames["database_schema.sql"]["label"]

        assert "financial_plan.csv" in filenames
        assert filenames["financial_plan.csv"]["widget_type"] == "spreadsheet"

        assert "kanban_tasks.json" in filenames
        assert filenames["kanban_tasks.json"]["widget_type"] == "kanban"

        # Verify filename resolution
        assert mgr.resolve_filename("openapi.yaml") == "openapi.yaml"
        assert mgr.resolve_filename("database_schema.sql") == "database_schema.sql"
        assert mgr.resolve_filename("specs") == "specs.md"
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


@pytest.mark.anyio
async def test_executive_brief_includes_dynamic_custom_artifacts():
    """Verify Executive Morning Brief dynamically discovers and lists custom artifacts."""
    tmp_dir = tempfile.mkdtemp()
    try:
        cos = ChiefOfStaffOrchestrator(crew_id="crew_dyn_brief")
        workspace_manager = GoalWorkspaceManager(base_dir=tmp_dir)

        # Write custom non-hardcoded deliverables
        workspace_manager.write_artifact("crew_dyn_brief", "goal_dyn_01", "specs", "# Architecture Specs")
        workspace_manager.write_artifact("crew_dyn_brief", "goal_dyn_01", "openapi.yaml", "openapi: 3.1.0")
        workspace_manager.write_artifact("crew_dyn_brief", "goal_dyn_01", "benchmark_report.csv", "Metric,Score\nQPS,12000")

        mock_crew_repo = MagicMock()
        mock_crew_repo.get_crew.return_value = {"id": "crew_dyn_brief", "name": "Dynamic Crew"}
        mock_crew_repo.get_crew_members.return_value = [{"employee_id": "senior_developer", "id": "senior_developer"}]
        mock_crew_repo.get_action_approvals.return_value = []

        with patch("src.repositories.crew_repo.CrewRepository", return_value=mock_crew_repo):
            brief = await cos.generate_executive_brief(
                crew_id="crew_dyn_brief",
                goal_id="goal_dyn_01",
                workspace_manager=workspace_manager
            )

            assert "specs.md" in brief
            assert "openapi.yaml" in brief
            assert "benchmark_report.csv" in brief
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

