import os
import shutil
import tempfile
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from src.agents.collaboration.orchestrator_service import CrewOrchestratorService
from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager

def test_specialist_diff_isolated_by_goal():
    async def _run():
        tmp_dir = tempfile.mkdtemp()
        try:
            from src.memory.db import memory_db
            memory_db.crew_repo.create_crew(
                name="Iso Squad",
                chief_of_staff_id="cos1",
                crew_id="crew_iso_1",
                workspace_dir=tmp_dir
            )
            workspace_mgr = GoalWorkspaceManager(base_dir=tmp_dir)
            orch = CrewOrchestratorService.get_instance()

            async def _fake_ainvoke(msgs, *args, **kwargs):
                prompt_text = " ".join(getattr(m, "content", str(m)) for m in msgs) if isinstance(msgs, list) else str(msgs)
                if "VietQR payment webhook" in prompt_text:
                    return MagicMock(content="--- a/pay.py\n+++ b/pay.py\n+# Implement VietQR payment webhook")
                return MagicMock(content="--- a/chart.py\n+++ b/chart.py\n+# Build Financial Revenue Chart")

            mock_llm = MagicMock()
            mock_llm.ainvoke = AsyncMock(side_effect=_fake_ainvoke)
            mock_llm.with_structured_output = None

            with patch("src.api.llm.get_llm", return_value=mock_llm):
                # Goal 1: VietQR Checkout
                res1 = await orch.execute_specialist_worker_loop(
                    crew_id="crew_iso_1",
                    assigned_bot_id="senior_developer",
                    task_instruction="Implement VietQR payment webhook",
                    input_artifacts=[],
                    output_artifact="diff.patch",
                    goal_id="goal_vietqr_01",
                    workspace_manager=workspace_mgr
                )
                assert res1 is not None
                
                # Goal 2: Financial Dashboard
                res2 = await orch.execute_specialist_worker_loop(
                    crew_id="crew_iso_1",
                    assigned_bot_id="senior_developer",
                    task_instruction="Build Financial Revenue Chart",
                    input_artifacts=[],
                    output_artifact="diff.patch",
                    goal_id="goal_dashboard_02",
                    workspace_manager=workspace_mgr
                )
                assert res2 is not None
            
            # Verify both diffs exist in their respective goal directories
            diff1 = workspace_mgr.read_artifact("crew_iso_1", "goal_vietqr_01", "diff")
            diff2 = workspace_mgr.read_artifact("crew_iso_1", "goal_dashboard_02", "diff")
            
            assert diff1 is not None
            assert diff2 is not None
            assert "VietQR payment webhook" in diff1
            assert "Financial Revenue Chart" in diff2
            assert diff1 != diff2
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    asyncio.run(_run())
