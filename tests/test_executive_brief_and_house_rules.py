import asyncio
import tempfile
import shutil
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from src.agents.collaboration.chief_of_staff import (
    ChiefOfStaffOrchestrator,
    ExecutiveDecomposition,
    DelegatedTaskContract
)
from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager
from src.agents.collaboration.house_rules import HOUSE_RULES

@pytest.mark.anyio
async def test_house_rules_in_system_instruction():
    cos = ChiefOfStaffOrchestrator(crew_id="crew_test_hr")
    
    mock_decomp = ExecutiveDecomposition(
        summary="Test Plan",
        domain_type="SOFTWARE_ENGINEERING",
        master_document="Plan",
        tasks=[]
    )
    
    with patch("src.agents.collaboration.chief_of_staff.get_llm") as mock_get_llm:
        mock_llm = MagicMock()
        mock_structured = AsyncMock()
        mock_structured.ainvoke.return_value = mock_decomp
        mock_llm.with_structured_output.return_value = mock_structured
        mock_get_llm.return_value = mock_llm
        
        await cos.execute_turn(user_prompt="Audit smart contract")
        
        call_args = mock_structured.ainvoke.call_args[0][0]
        sys_msg = call_args[0].content
        assert "QUY TẮC VẬN HÀNH BẤT BIẾN" in sys_msg or "HOUSE RULES" in sys_msg
        assert "DRAFT ONLY" in sys_msg
        assert "KHÔNG ĐOÁN MÒ" in sys_msg


@pytest.mark.anyio
async def test_executive_brief_generation_under_300_words():
    tmp_dir = tempfile.mkdtemp()
    try:
        cos = ChiefOfStaffOrchestrator(crew_id="crew_grok_test")
        workspace_manager = GoalWorkspaceManager(base_dir=tmp_dir)
        
        # Write some artifacts to simulate shipped work
        workspace_manager.write_artifact("crew_grok_test", "goal_test_01", "specs", "# System Specifications\nArchitecture details")
        workspace_manager.write_artifact("crew_grok_test", "goal_test_01", "diff", "--- a/main.py\n+++ b/main.py\n@@ -1 +1 @@")
        
        # Mock CrewRepository to return pending approval
        mock_crew_repo = MagicMock()
        mock_crew_repo.get_crew.return_value = {"id": "crew_grok_test", "name": "Core Engineering Squad"}
        mock_crew_repo.get_crew_members.return_value = [
            {"employee_id": "senior_developer", "id": "senior_developer"},
            {"employee_id": "qa_security_reviewer", "id": "qa_security_reviewer"},
        ]
        mock_crew_repo.get_action_approvals.return_value = [
            {
                "id": "appr_test_99",
                "action_type": "DEPLOY_PRODUCTION",
                "risk_level": "high",
                "action_payload": {"reason": "Triển khai bản vá v1.2 lên production"}
            }
        ]
        
        with patch("src.repositories.crew_repo.CrewRepository", return_value=mock_crew_repo):
            brief = await cos.generate_executive_brief(
                crew_id="crew_grok_test",
                goal_id="goal_test_01",
                workspace_manager=workspace_manager
            )
            
            # Assert 5 sections exist
            assert "### 1. HOÀN THÀNH" in brief or "### 1. SHIPPED" in brief
            assert "### 2. CẦN DUYỆT" in brief or "### 2. DECIDE TODAY" in brief
            assert "### 3. ĐIỂM NGHẼN" in brief or "### 3. BLOCKED" in brief
            assert "### 4. TẠM HOÃN" in brief or "### 4. SKIPPED" in brief
            assert "### 5. CHỈ SỐ HOẠT ĐỘNG" in brief or "### 5. METRICS" in brief
            
            # Assert shipped artifacts
            assert "specs.md" in brief
            assert "diff.patch" in brief
            
            # Assert pending approval in decide today
            assert "DEPLOY_PRODUCTION" in brief
            assert "appr_test_99" in brief
            
            # Assert strict word count (< 300 words)
            words = brief.split()
            word_count = len(words)
            assert word_count < 300, f"Executive brief exceeded 300 words: {word_count} words"
            
            # Check persistence in goal workspace
            saved_brief = workspace_manager.read_artifact("crew_grok_test", "goal_test_01", "brief")
            assert saved_brief is not None
            assert "BÁO CÁO ĐIỀU HÀNH SÁNG" in saved_brief or "MORNING REPORT" in saved_brief
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
