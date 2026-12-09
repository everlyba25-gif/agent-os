import asyncio
import tempfile
import shutil
from unittest.mock import AsyncMock, patch
from src.agents.collaboration.chief_of_staff import ChiefOfStaffOrchestrator
from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager

def test_chief_of_staff_scopes_to_active_goal():
    async def _run():
        tmp_dir = tempfile.mkdtemp()
        try:
            cos = ChiefOfStaffOrchestrator(crew_id="crew_1", chief_agent_id="cos1")
            workspace_manager = GoalWorkspaceManager(base_dir=tmp_dir)
            
            mock_llm = AsyncMock()
            mock_llm.ainvoke.return_value.content = "Plan for Goal A. Delegate to @senior_developer"
            
            with patch("src.agents.collaboration.chief_of_staff.get_llm", return_value=mock_llm):
                res = await cos.execute_turn(
                    user_prompt="Build VietQR Checkout",
                    goal_id="goal_test_a",
                    workspace_manager=workspace_manager
                )
                assert res is not None
                assert "@senior_developer" in res["delegations"]
                
            specs = workspace_manager.read_artifact("crew_1", "goal_test_a", "specs")
            assert specs is not None
            assert "VietQR Checkout" in specs
            assert "Plan for Goal A" in specs
            
            # Now test incremental refinement
            mock_llm.ainvoke.return_value.content = "Incremental refund feature. Delegate to @qa_security_reviewer"
            with patch("src.agents.collaboration.chief_of_staff.get_llm", return_value=mock_llm):
                res2 = await cos.execute_turn(
                    user_prompt="Add auto-refund feature",
                    goal_id="goal_test_a",
                    workspace_manager=workspace_manager
                )
                assert res2 is not None
                assert "@qa_security_reviewer" in res2["delegations"]
                
            updated_specs = workspace_manager.read_artifact("crew_1", "goal_test_a", "specs")
            assert "VietQR Checkout" in updated_specs
            assert "Incremental refund feature" in updated_specs
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    asyncio.run(_run())
