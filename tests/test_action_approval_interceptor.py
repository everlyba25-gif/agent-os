import asyncio
import pytest
from src.agents.collaboration.orchestrator_service import CrewOrchestratorService

def test_action_approval_suspends_and_resolves():
    async def _run():
        import src.memory.db as db_mod
        crew_id = "test_crew_approval_01"
        repo = db_mod.memory_db.crew_repo
        if not repo.get_crew(crew_id):
            repo.create_crew(name="Approval Test Crew", chief_of_staff_id="emp_projects_manager_01", crew_id=crew_id)

        orch = CrewOrchestratorService.get_instance()

        # Create an async task requesting approval for git push
        approval_future = asyncio.create_task(
            orch.request_action_approval(
                crew_id=crew_id,
                requesting_agent_id="senior_developer",
                action_type="git_push",
                action_payload={"branch": "main", "commit": "feat: oauth"},
                # The default policy allows git_push; this test covers suspend/resume.
                bypass_policy=True,
            )
        )

        await asyncio.sleep(0.05)
        # Check that approval record is created in DB
        pending = repo.get_action_approvals(crew_id, status="pending")
        assert len(pending) >= 1
        appr_id = pending[0]["id"]

        # Resolve approval as APPROVED
        orch.resolve_pending_approval(appr_id, decision="APPROVED")

        resolved_result = await asyncio.wait_for(approval_future, timeout=2.0)
        assert resolved_result["status"] == "APPROVED"

    asyncio.run(_run())
