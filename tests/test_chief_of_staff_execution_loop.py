import pytest
import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, patch, MagicMock
from src.agents.collaboration.chief_of_staff import ChiefOfStaffOrchestrator
from src.agents.collaboration.envelope import AgentMessageEnvelope
from src.agents.collaboration.orchestrator_service import CrewOrchestratorService
from src.agents.harness import get_workspace_path

def test_chief_of_staff_turn_writes_specs_and_delegates():
    async def _run():
        crew_id = "test_crew_cos_01"
        cos = ChiefOfStaffOrchestrator(crew_id=crew_id, chief_agent_id="emp_projects_manager_01")

        # Mock LLM response
        mock_llm_response = MagicMock()
        mock_llm_response.content = (
            "Chào bạn, tôi đã phân tích yêu cầu.\n"
            "Kiến trúc đã được lưu vào specs.md.\n"
            "@senior_developer Bạn hãy triển khai mã nguồn ban đầu."
        )

        with patch("src.agents.collaboration.chief_of_staff.get_llm") as mock_get_llm:
            mock_client = AsyncMock()
            mock_client.with_structured_output = None
            mock_client.ainvoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_client

            result = await cos.execute_turn(
                user_prompt="Hãy xây dựng module xác thực OAuth2 cho hệ thống.",
                chat_history=[]
            )

            assert result["specs_path"] is not None
            assert Path(result["specs_path"]).exists()
            specs_content = Path(result["specs_path"]).read_text(encoding="utf-8")
            assert "OAuth2" in specs_content or "Technical Specification" in specs_content
            assert "@senior_developer" in result["delegations"]

    asyncio.run(_run())
