import pytest
import asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from src.agents.collaboration.chief_of_staff import ChiefOfStaffOrchestrator, ExecutiveDecomposition, DelegatedTaskContract
from src.agents.collaboration.orchestrator_service import CrewOrchestratorService
from src.agents.collaboration.envelope import AgentMessageEnvelope
from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager


def test_chief_of_staff_context_ingestion():
    """Verify that CoS ingests existing specs.md and workspace files into LLM context."""
    async def _run():
        cos = ChiefOfStaffOrchestrator(crew_id="test_crew_ingest", chief_agent_id="test_cos")
        
        # Mock workspace manager
        mock_mgr = MagicMock(spec=GoalWorkspaceManager)
        mock_mgr.read_artifact.side_effect = lambda crew_id, goal_id, name: "# Existing Architecture Spec\nArchitecture is microservices." if name == "specs" else None
        
        mock_goal = {
            "id": "goal_123",
            "title": "Build Architecture",
            "raw_prompt": "Setup basic core architecture",
            "status": "IN_PROGRESS",
            "domain_type": "SOFTWARE_ENGINEERING"
        }
        
        mock_decomp = ExecutiveDecomposition(
            summary="Đã đọc tài liệu thiết kế. Hệ thống kiến trúc microservices đã rõ ràng.",
            master_document="",
            update_specs_artifact=False,
            reasoning_steps=["Đọc file specs.md hiện có", "Đánh giá kiến trúc"],
            tasks=[
                DelegatedTaskContract(
                    task_id="task_01",
                    title="Triển khai microservices",
                    assigned_bot="Senior Developer",
                    instruction="Viết mã nguồn microservices",
                    output_artifact="diff.patch"
                )
            ],
            needs_user_input=False,
            is_conversational_only=False
        )

        with patch("src.agents.collaboration.chief_of_staff.get_llm") as mock_get_llm, \
             patch("src.memory.db.memory_db") as mock_db:
            
            mock_db.crew_goal_repo.get_goal.return_value = mock_goal
            mock_structured_llm = MagicMock()
            mock_structured_llm.ainvoke = AsyncMock(return_value=mock_decomp)
            mock_get_llm.return_value.with_structured_output.return_value = mock_structured_llm
            
            result = await cos.execute_turn(
                user_prompt="Hãy review tài liệu thiết kế",
                chat_history=[],
                goal_id="goal_123",
                workspace_manager=mock_mgr
            )
            
            # Verify LLM was invoked with existing specs in context
            call_args = mock_structured_llm.ainvoke.call_args[0][0]
            full_prompt_text = "".join([m.content for m in call_args])
            assert "Existing Architecture Spec" in full_prompt_text
            assert "microservices" in full_prompt_text
            assert result["needs_user_input"] is False
            assert len(result["tasks"]) == 1
            assert any("Senior Developer" in d for d in result["delegations"])

    asyncio.run(_run())


def test_chief_of_staff_safe_artifact_preservation():
    """Verify that CoS does not corrupt or overwrite specs.md when user asks an inquiry or when update_specs_artifact is False."""
    async def _run():
        cos = ChiefOfStaffOrchestrator(crew_id="test_crew_safe", chief_agent_id="test_cos")
        
        mock_mgr = MagicMock(spec=GoalWorkspaceManager)
        mock_mgr.read_artifact.return_value = "# Original Pristine Specs\nDo not overwrite!"
        
        # Mock decomposition where update_specs_artifact is False
        mock_decomp = ExecutiveDecomposition(
            summary="Chưa có đủ yêu cầu để cập nhật spec. Bạn muốn hệ thống chạy trên nền tảng nào?",
            master_document="",
            update_specs_artifact=False,
            reasoning_steps=["Phân tích câu hỏi người dùng", "Nhận thấy thiếu thông tin nền tảng"],
            tasks=[],
            needs_user_input=True,
            is_conversational_only=True
        )

        with patch("src.agents.collaboration.chief_of_staff.get_llm") as mock_get_llm, \
             patch("src.memory.db.memory_db") as mock_db:
            
            mock_db.crew_goal_repo.get_goal.return_value = None
            mock_structured_llm = MagicMock()
            mock_structured_llm.ainvoke = AsyncMock(return_value=mock_decomp)
            mock_get_llm.return_value.with_structured_output.return_value = mock_structured_llm
            
            result = await cos.execute_turn(
                user_prompt="Hệ thống có chạy được trên Mac không?",
                chat_history=[],
                goal_id="goal_safe",
                workspace_manager=mock_mgr
            )
            
            # Verify write_artifact was NEVER called to overwrite specs.md
            mock_mgr.write_artifact.assert_not_called()
            assert result["needs_user_input"] is True
            assert result["is_conversational_only"] is True

    asyncio.run(_run())


def test_orchestrator_halts_cascade_on_user_input_needed():
    """Verify that orchestrator halts downstream worker execution when CoS needs user clarification."""
    async def _run():
        orch = CrewOrchestratorService()
        
        mock_cos_result = {
            "content": "Vui lòng cung cấp tài liệu thiết kế hoặc link figma trước khi triển khai.",
            "specs_content": "",
            "delegations": [],
            "tasks": [],
            "needs_user_input": True,
            "is_conversational_only": False,
            "compute_time_s": 0.8,
            "tokens": 45,
            "reasoning_steps": ["Kiểm tra tài liệu đầu vào", "Phát hiện thiếu spec"],
            "update_specs_artifact": False
        }

        envelope = AgentMessageEnvelope.create(
            crew_id="test_crew_halt",
            sender_id="user",
            receiver_id="all",
            content="Hãy phân tích tài liệu"
        )

        with patch("src.agents.collaboration.chief_of_staff.ChiefOfStaffOrchestrator.execute_turn", new_callable=AsyncMock) as mock_cos_exec, \
             patch.object(orch, "execute_specialist_worker_loop", new_callable=AsyncMock) as mock_worker_loop, \
             patch("src.memory.db.memory_db") as mock_db:
            
            mock_db.crew_repo.get_crew.return_value = {"id": "test_crew_halt", "domain_type": "SOFTWARE_ENGINEERING"}
            mock_db.crew_repo.get_crew_members.return_value = []
            mock_cos_exec.return_value = mock_cos_result
            
            await orch.handle_incoming_message(envelope)
            
            # Verify worker loop was NOT called because cascade halted
            mock_worker_loop.assert_not_called()
            
            # Verify message persisted with AWAITING_USER_INPUT status
            created_msg_call = mock_db.crew_repo.create_team_message.call_args[1]
            assert created_msg_call["metadata"]["status"] == "AWAITING_USER_INPUT"
            assert created_msg_call["metadata"]["compute_time_s"] == 0.8

    asyncio.run(_run())


def test_orchestrator_direct_specialist_mention_routing():
    """Verify that @bot mention routes directly to specialist without full CoS re-decomposition."""
    async def _run():
        orch = CrewOrchestratorService()
        
        envelope = AgentMessageEnvelope.create(
            crew_id="test_crew_direct",
            sender_id="user",
            receiver_id="all",
            content="@Senior Developer hãy kiểm tra hàm tính thuế"
        )

        with patch.object(orch, "execute_specialist_worker_loop", new_callable=AsyncMock) as mock_worker_loop, \
             patch("src.agents.collaboration.chief_of_staff.ChiefOfStaffOrchestrator.execute_turn", new_callable=AsyncMock) as mock_cos_exec, \
             patch("src.memory.db.memory_db") as mock_db:
            
            mock_db.crew_repo.get_crew.return_value = {
                "id": "test_crew_direct",
                "domain_type": "SOFTWARE_ENGINEERING",
                "chief_of_staff_id": "emp_projects_manager_01"
            }
            mock_db.crew_repo.get_crew_members.return_value = [
                {"employee_id": "emp_senior_developer", "role_in_crew": "specialist"},
                {"employee_id": "emp_projects_manager_01", "role_in_crew": "chief_of_staff"}
            ]
            
            await orch.handle_incoming_message(envelope)
            
            # Direct mention must trigger specialist worker loop directly
            mock_worker_loop.assert_called_once()
            call_kwargs = mock_worker_loop.call_args[1]
            assert call_kwargs["assigned_bot_id"] == "senior_developer"
            assert "@Senior Developer" in call_kwargs["task_instruction"]
            
            # Chief of staff decomposition should NOT have been invoked
            mock_cos_exec.assert_not_called()

    asyncio.run(_run())


def test_orchestrator_specialist_blocked_status_handling():
    """Verify that when worker returns BLOCKED status, peer review is not called and status is BLOCKED."""
    async def _run():
        orch = CrewOrchestratorService()
        
        mock_mgr = MagicMock(spec=GoalWorkspaceManager)
        mock_mgr.read_artifact.return_value = ""

        with patch("src.agents.collaboration.orchestrator_service.get_llm") as mock_get_llm, \
             patch.object(orch, "execute_peer_review_turn", new_callable=AsyncMock) as mock_peer_review, \
             patch("src.memory.db.memory_db") as mock_db:
            
            # Worker LLM responds with BLOCKED
            mock_llm_instance = MagicMock()
            mock_resp = MagicMock()
            mock_resp.content = "Status: BLOCKED - Artifact Missing\nCannot execute because inputs are missing."
            mock_llm_instance.ainvoke = AsyncMock(return_value=mock_resp)
            mock_get_llm.return_value = mock_llm_instance
            
            result = await orch.execute_specialist_worker_loop(
                crew_id="test_crew_blocked",
                assigned_bot_id="senior_developer",
                task_instruction="Thực hiện kiểm thử",
                input_artifacts=["specs.md"],
                output_artifact="diff.patch",
                goal_id="goal_test",
                workspace_manager=mock_mgr,
                domain_type="SOFTWARE_ENGINEERING"
            )
            
            # Check that result is marked BLOCKED and peer review was aborted
            assert result["success"] is False
            assert result["status"] == "BLOCKED"
            mock_peer_review.assert_not_called()
            
            # Check that message created has BLOCKED status and empty output_artifacts
            created_msg_call = mock_db.crew_repo.create_team_message.call_args[1]
            assert created_msg_call["metadata"]["status"] == "BLOCKED"
            assert created_msg_call["metadata"]["output_artifacts"] == []

    asyncio.run(_run())


def test_qa_security_reviewer_direct_mention_and_anti_self_review():
    """Verify that @qa_security_reviewer directly sets review report artifact and skips self peer-review."""
    async def _run():
        orch = CrewOrchestratorService()
        
        envelope = AgentMessageEnvelope.create(
            crew_id="test_crew_qa",
            sender_id="user",
            receiver_id="all",
            content="@qa_security_reviewer hãy review tài liệu thiết kế"
        )

        with patch.object(orch, "execute_specialist_worker_loop", new_callable=AsyncMock) as mock_worker_loop, \
             patch("src.agents.collaboration.chief_of_staff.ChiefOfStaffOrchestrator.execute_turn", new_callable=AsyncMock) as mock_cos_exec, \
             patch("src.memory.db.memory_db") as mock_db:
            
            mock_db.crew_repo.get_crew.return_value = {
                "id": "test_crew_qa",
                "domain_type": "SOFTWARE_ENGINEERING",
                "chief_of_staff_id": "emp_projects_manager_01"
            }
            mock_db.crew_repo.get_crew_members.return_value = [
                {"employee_id": "emp_qa_security_reviewer", "role_in_crew": "specialist"},
                {"employee_id": "emp_projects_manager_01", "role_in_crew": "chief_of_staff"}
            ]
            
            await orch.handle_incoming_message(envelope)
            
            # Direct mention must trigger specialist worker loop directly
            mock_worker_loop.assert_called_once()
            call_kwargs = mock_worker_loop.call_args[1]
            assert call_kwargs["assigned_bot_id"] == "qa_security_reviewer"
            # Output artifact must be review/audit report, NOT diff.patch
            assert "security_review_report.md" in call_kwargs["output_artifact"] or "qa_audit.md" in call_kwargs["output_artifact"]
            
            # Chief of staff decomposition should NOT have been invoked
            mock_cos_exec.assert_not_called()

    asyncio.run(_run())


def test_sanitize_artifact_filename_helper():
    """Verify artifact filename sanitization strips Vietnamese or-clauses, parens, and spaces."""
    from src.agents.collaboration.orchestrator_service import sanitize_artifact_filename
    
    assert sanitize_artifact_filename("specs_content.md (hoặc error_report.md)") == "specs_content.md"
    assert sanitize_artifact_filename("report.md or error.txt") == "report.md"
    assert sanitize_artifact_filename("my custom file.patch") == "my_custom_file.patch"
    assert sanitize_artifact_filename("") == "deliverable.md"
    assert sanitize_artifact_filename(None) == "deliverable.md"


def test_anti_self_review_skips_peer_review_turn():
    """Verify that when worker is qa_security_reviewer, closed-loop peer review is not triggered."""
    async def _run():
        orch = CrewOrchestratorService()
        mock_mgr = MagicMock(spec=GoalWorkspaceManager)
        mock_mgr.read_artifact.return_value = ""

        with patch("src.agents.collaboration.orchestrator_service.get_llm") as mock_get_llm, \
             patch.object(orch, "execute_peer_review_turn", new_callable=AsyncMock) as mock_peer_review, \
             patch("src.memory.db.memory_db") as mock_db:
            
            mock_llm_instance = MagicMock()
            mock_resp = MagicMock()
            mock_resp.content = "# Báo cáo review bảo mật\nThiết kế đạt chuẩn OWASP."
            mock_llm_instance.ainvoke = AsyncMock(return_value=mock_resp)
            mock_get_llm.return_value = mock_llm_instance
            
            result = await orch.execute_specialist_worker_loop(
                crew_id="test_crew_anti_self",
                assigned_bot_id="qa_security_reviewer",
                task_instruction="Review tài liệu bảo mật",
                input_artifacts=["specs.md"],
                output_artifact="security_review_report.md",
                goal_id="goal_anti_self",
                workspace_manager=mock_mgr,
                domain_type="SOFTWARE_ENGINEERING"
            )
            
            assert result["success"] is True
            # Peer review must be SKIPPED to avoid self-review loop
            mock_peer_review.assert_not_called()
            
            created_msg_call = mock_db.crew_repo.create_team_message.call_args[1]
            assert created_msg_call["sender_name"] == "QA & Security Reviewer"

    asyncio.run(_run())
