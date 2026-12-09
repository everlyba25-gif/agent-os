import asyncio
import pytest
from src.agents.collaboration.orchestrator_service import CrewOrchestratorService
from src.agents.collaboration.envelope import AgentMessageEnvelope

def test_conversational_steering_pause_and_resume():
    async def _run():
        import src.memory.db as db_mod
        crew_id = "test_crew_steering_01"
        repo = db_mod.memory_db.crew_repo
        if not repo.get_crew(crew_id):
            repo.create_crew(name="Steering Test Crew", chief_of_staff_id="emp_projects_manager_01", crew_id=crew_id)

        orch = CrewOrchestratorService.get_instance()
        await orch.ensure_crew_subscribed(crew_id)

        # 1. Send Pause Command
        pause_env = AgentMessageEnvelope.create(
            crew_id=crew_id,
            sender_id="user",
            content="Khoan đã, tạm dừng thực thi lại giúp tôi!"
        )
        await orch.handle_incoming_message(pause_env)
        assert orch.is_crew_paused(crew_id) is True

        # 2. Send Resume Command
        resume_env = AgentMessageEnvelope.create(
            crew_id=crew_id,
            sender_id="user",
            content="Được rồi, tiếp tục chạy đi!"
        )
        await orch.handle_incoming_message(resume_env)
        assert orch.is_crew_paused(crew_id) is False

    asyncio.run(_run())
