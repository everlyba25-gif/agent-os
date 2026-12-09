import pytest
import asyncio
from pathlib import Path
from unittest.mock import patch, MagicMock
from src.agents.collaboration.orchestrator_service import CrewOrchestratorService
from src.agents.collaboration.envelope import AgentMessageEnvelope
from src.agents.harness import get_workspace_path

def test_specialist_worker_execution_produces_diff():
    async def _run():
        crew_id = "test_crew_specialist_01"
        orchestrator = CrewOrchestratorService.get_instance()

        from src.memory.db import memory_db
        if not memory_db.crew_repo.get_crew(crew_id):
            memory_db.crew_repo.create_crew(
                name="Specialist Test Crew",
                chief_of_staff_id="emp_projects_manager_01",
                crew_id=crew_id
            )

        # Pre-populate specs.md
        specs_file = get_workspace_path(crew_id, zone="shared", filename="specs.md")
        specs_file.write_text("# Specs for Auth\nImplement OAuth endpoints", encoding="utf-8")

        # Run specialist loop
        res = await orchestrator.execute_specialist_worker_loop(
            crew_id=crew_id,
            assigned_bot_id="senior_developer",
            task_instruction="Implement the OAuth module per specs.md",
            input_artifacts=["specs.md"],
            output_artifact="diff.patch"
        )

        assert res["success"] is True
        diff_file = get_workspace_path(crew_id, zone="shared", filename="diff.patch")
        assert diff_file.exists()
        diff_content = diff_file.read_text(encoding="utf-8")
        assert "---" in diff_content or "diff" in diff_content.lower()

    asyncio.run(_run())
