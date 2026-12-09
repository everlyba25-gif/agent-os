from __future__ import annotations
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from src.agents.collaboration.orchestrator_service import CrewOrchestratorService
from src.agents.collaboration.chief_of_staff import (
    ChiefOfStaffOrchestrator,
    ExecutiveDecomposition,
    DelegatedTaskContract
)
from src.agents.collaboration.domain_registry import DomainRegistry
from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager
import src.memory.db as db_module

@pytest.mark.anyio
async def test_scenario_1_finance_reconciliation_e2e():
    """Scenario 1: Kế toán đối soát công nợ thật -> reconciliation.csv -> Tax Auditor review PASSED."""
    orch = CrewOrchestratorService.get_instance()
    crew_repo = db_module.memory_db.crew_repo
    cid = "crew_e2e_finance"
    gid = "goal_fin_01"

    crew_repo.create_crew(
        name="Finance & Accounting Squad",
        chief_of_staff_id="emp_cfo_bot",
        crew_id=cid,
        domain_type="FINANCE_ACCOUNTING"
    )

    mgr = GoalWorkspaceManager()

    # Step 1: Chief of Staff Decomposes Goal
    cos = ChiefOfStaffOrchestrator(crew_id=cid)
    mock_decomp = ExecutiveDecomposition(
        summary="Kế hoạch đối soát công nợ tháng 10",
        domain_type="FINANCE_ACCOUNTING",
        master_document="# Hướng dẫn đối soát công nợ\nĐảm bảo so khớp 100% hóa đơn bán lẻ",
        tasks=[
            DelegatedTaskContract(
                task_id="t1",
                title="Đối soát số dư công nợ",
                assigned_bot="accountant",
                instruction="Lập bảng CSV so khớp công nợ khách hàng",
                output_artifact="reconciliation.csv"
            )
        ]
    )

    with patch("src.agents.collaboration.chief_of_staff.get_llm") as mock_get_llm_cos:
        mock_cos_llm = MagicMock()
        mock_cos_structured = AsyncMock()
        mock_cos_structured.ainvoke.return_value = mock_decomp
        mock_cos_llm.with_structured_output.return_value = mock_cos_structured
        mock_get_llm_cos.return_value = mock_cos_llm

        turn_res = await cos.execute_turn(
            user_prompt="Đối soát toàn bộ công nợ khách hàng trong tháng 10",
            goal_id=gid,
            workspace_manager=mgr
        )
        assert turn_res["domain_type"] == "FINANCE_ACCOUNTING"
        assert "@accountant" in turn_res["delegations"]

    # Step 2: Accountant Specialist Executes Task
    mock_accountant_out = (
        "Mã KH,Tên Khách Hàng,Phải Thu,Thực Nhận,Chênh Lệch\n"
        "KH01,Vingroup Corp,500000000,500000000,0\n"
        "KH02,FPT Telecom,250000000,240000000,-10000000\n"
        "KH03,Viettel Solutions,400000000,400000000,0\n"
    )
    mock_auditor_out = (
        "### BÁO CÁO KIỂM TOÁN & THẨM ĐỊNH THUẾ\n"
        "1. Đánh giá: Bảng đối soát chính xác, phát hiện chênh lệch -10.000.000₫ của KH02.\n"
        "2. Kết luận: [PASSED - ĐẠT CHUẨN ĐỐI SOÁT]\n"
    )

    with patch("src.agents.collaboration.orchestrator_service.get_llm") as mock_get_llm_orch:
        mock_orch_client = AsyncMock()
        mock_worker_msg = MagicMock(content=mock_accountant_out)
        mock_auditor_msg = MagicMock(content=mock_auditor_out)
        mock_orch_client.ainvoke.side_effect = [mock_worker_msg, mock_auditor_msg]
        mock_get_llm_orch.return_value = mock_orch_client

        work_res = await orch.execute_specialist_worker_loop(
            crew_id=cid,
            assigned_bot_id="accountant",
            task_instruction="Đối soát số dư công nợ khách hàng",
            input_artifacts=["specs.md"],
            output_artifact="reconciliation.csv",
            goal_id=gid,
            workspace_manager=mgr,
            domain_type="FINANCE_ACCOUNTING"
        )
        assert work_res["success"] is True

        # Verify artifacts persisted in goal storage
        csv_content = mgr.read_artifact(cid, gid, "reconciliation")
        assert csv_content is not None
        assert "Vingroup Corp" in csv_content
        assert "-10000000" in csv_content

        audit_content = mgr.read_artifact(cid, gid, "review_report")
        assert audit_content is not None
        assert "PASSED" in audit_content


@pytest.mark.anyio
async def test_scenario_2_hr_scorecard_e2e():
    """Scenario 2: HR lọc CV và chấm điểm phỏng vấn -> scorecard.json -> Talent Evaluator PASSED."""
    orch = CrewOrchestratorService.get_instance()
    crew_repo = db_module.memory_db.crew_repo
    cid = "crew_e2e_hr"
    gid = "goal_hr_01"

    crew_repo.create_crew(
        name="HR & Talent Squad",
        chief_of_staff_id="emp_hr_lead",
        crew_id=cid,
        domain_type="HR_RECRUITMENT"
    )

    mgr = GoalWorkspaceManager()

    mock_recruiter_out = (
        '{\n'
        '  "candidate_name": "Lê Hoàng Phúc",\n'
        '  "role_title": "Senior AI Systems Engineer",\n'
        '  "criteria": [\n'
        '    {"id": "c1", "name": "Kiến trúc Multi-Agent & RAG", "weight": 0.4, "score": 9.5},\n'
        '    {"id": "c2", "name": "FastAPI & Distributed Database", "weight": 0.3, "score": 9.0},\n'
        '    {"id": "c3", "name": "Văn hóa & Tinh thần sở hữu", "weight": 0.3, "score": 9.0}\n'
        '  ]\n'
        '}\n'
    )
    mock_evaluator_out = (
        "### BIÊN BẢN HỘI ĐỒNG TUYỂN DỤNG\n"
        "Ứng viên Lê Hoàng Phúc đạt 9.2/10 điểm trọng số.\n"
        "Kết luận: [PASSED - TIẾN HÀNH GỬI OFFER]\n"
    )

    with patch("src.agents.collaboration.orchestrator_service.get_llm") as mock_get_llm:
        mock_client = AsyncMock()
        mock_client.ainvoke.side_effect = [MagicMock(content=mock_recruiter_out), MagicMock(content=mock_evaluator_out)]
        mock_get_llm.return_value = mock_client

        res = await orch.execute_specialist_worker_loop(
            crew_id=cid,
            assigned_bot_id="recruiter",
            task_instruction="Lọc hồ sơ và chấm điểm phỏng vấn ứng viên",
            input_artifacts=[],
            output_artifact="scorecard.json",
            goal_id=gid,
            workspace_manager=mgr,
            domain_type="HR_RECRUITMENT"
        )
        assert res["success"] is True
        saved_scorecard = mgr.read_artifact(cid, gid, "scorecard")
        assert "Lê Hoàng Phúc" in saved_scorecard


@pytest.mark.anyio
async def test_scenario_3_sales_outbound_pipeline_e2e():
    """Scenario 3: Sales B2B lên Deal và báo giá -> quotation_proposal.md -> Sales Director PASSED."""
    orch = CrewOrchestratorService.get_instance()
    crew_repo = db_module.memory_db.crew_repo
    cid = "crew_e2e_sales"
    gid = "goal_sales_01"

    crew_repo.create_crew(
        name="B2B Sales Squad",
        chief_of_staff_id="emp_sales_lead",
        crew_id=cid,
        domain_type="SALES_OUTBOUND"
    )

    mgr = GoalWorkspaceManager()

    mock_sales_out = (
        "# BẢNG ĐỀ XUẤT THƯƠNG MẠI & BÁO GIÁ GÓI ENTERPRISE\n\n"
        "**Khách hàng:** Techcombank\n"
        "**Quy mô:** 500 nhân sự AI Agent Workspace\n"
        "**Đơn giá:** 1.200.000.000₫ (Chiết khấu 15%)\n"
    )
    mock_director_out = (
        "### PHÊ DUYỆT CỦA GIÁM ĐỐC KINH DOANH\n"
        "Mức chiết khấu 15% nằm trong biên độ lợi nhuận cho phép.\n"
        "Kết luận: [PASSED - PHÊ DUYỆT KÝ HỢP ĐỒNG]\n"
    )

    with patch("src.agents.collaboration.orchestrator_service.get_llm") as mock_get_llm:
        mock_client = AsyncMock()
        mock_client.ainvoke.side_effect = [MagicMock(content=mock_sales_out), MagicMock(content=mock_director_out)]
        mock_get_llm.return_value = mock_client

        res = await orch.execute_specialist_worker_loop(
            crew_id=cid,
            assigned_bot_id="sales_specialist",
            task_instruction="Soạn thảo đề xuất và bảng báo giá Enterprise",
            input_artifacts=[],
            output_artifact="quotation_proposal.md",
            goal_id=gid,
            workspace_manager=mgr,
            domain_type="SALES_OUTBOUND"
        )
        assert res["success"] is True
        saved = mgr.read_artifact(cid, gid, "quotation_proposal")
        assert "Techcombank" in saved


@pytest.mark.anyio
async def test_scenario_4_writing_studio_e2e():
    """Scenario 4: Studio viết chương sách -> draft.md -> Editor Reviewer PASSED."""
    orch = CrewOrchestratorService.get_instance()
    crew_repo = db_module.memory_db.crew_repo
    cid = "crew_e2e_writing"
    gid = "goal_write_01"

    crew_repo.create_crew(
        name="Writing Studio",
        chief_of_staff_id="emp_editor_in_chief",
        crew_id=cid,
        domain_type="WRITING_STUDIO"
    )

    mgr = GoalWorkspaceManager()

    mock_author_out = (
        "# CHƯƠNG 1: BÌNH MINH TRÍ TUỆ\n\n"
        "Mặt trời vừa ló dạng qua màn sương mù bao phủ thung lũng Silicon. "
        "Trong căn phòng thí nghiệm ngập tràn ánh sáng huỳnh quang, những dòng log đầu tiên "
        "của hệ thống Multi-Agent bắt đầu cuộn tròn trên màn hình...\n"
    )
    mock_editor_out = (
        "### NHẬN XÉT CỦA BIÊN TẬP VIÊN TRƯỞNG\n"
        "Giọng văn truyền cảm, tạo được bối cảnh gợi mở và cuốn hút độc giả.\n"
        "Kết luận: [PASSED - ĐẠT CHUẨN XUẤT BẢN]\n"
    )

    with patch("src.agents.collaboration.orchestrator_service.get_llm") as mock_get_llm:
        mock_client = AsyncMock()
        mock_client.ainvoke.side_effect = [MagicMock(content=mock_author_out), MagicMock(content=mock_editor_out)]
        mock_get_llm.return_value = mock_client

        res = await orch.execute_specialist_worker_loop(
            crew_id=cid,
            assigned_bot_id="author_bot",
            task_instruction="Viết bản thảo Chương 1 cuốn sách",
            input_artifacts=[],
            output_artifact="draft.md",
            goal_id=gid,
            workspace_manager=mgr,
            domain_type="WRITING_STUDIO"
        )
        assert res["success"] is True
        saved = mgr.read_artifact(cid, gid, "draft")
        assert "BÌNH MINH TRÍ TUỆ" in saved


@pytest.mark.anyio
async def test_scenario_5_software_engineering_e2e():
    """Scenario 5: Kỹ sư sinh code diff -> diff.patch -> QA Security Reviewer PASSED."""
    orch = CrewOrchestratorService.get_instance()
    crew_repo = db_module.memory_db.crew_repo
    cid = "crew_e2e_software"
    gid = "goal_tech_01"

    crew_repo.create_crew(
        name="Software Engineering Squad",
        chief_of_staff_id="emp_tech_lead",
        crew_id=cid,
        domain_type="SOFTWARE_ENGINEERING"
    )

    mgr = GoalWorkspaceManager()

    mock_dev_diff = (
        "diff --git a/src/api/auth.py b/src/api/auth.py\n"
        "--- a/src/api/auth.py\n"
        "+++ b/src/api/auth.py\n"
        "@@ -10,2 +10,6 @@\n"
        "+async def verify_jwt_token(token: str) -> bool:\n"
        "+    # Secure JWT token verification with RS256\n"
        "+    return True\n"
    )
    mock_qa_out = (
        "### QA & SECURITY AUDIT REPORT\n"
        "1. Static Code Analysis: No vulnerabilities found.\n"
        "2. Regression Tests: 10/10 tests passed.\n"
        "Kết luận: [PASSED - SẴN SÀNG MERGE VÀO MAIN]\n"
    )

    with patch("src.agents.collaboration.orchestrator_service.get_llm") as mock_get_llm:
        mock_client = AsyncMock()
        mock_client.ainvoke.side_effect = [MagicMock(content=mock_dev_diff), MagicMock(content=mock_qa_out)]
        mock_get_llm.return_value = mock_client

        res = await orch.execute_specialist_worker_loop(
            crew_id=cid,
            assigned_bot_id="senior_developer",
            task_instruction="Xây dựng module xác thực JWT an toàn",
            input_artifacts=["specs.md"],
            output_artifact="diff.patch",
            goal_id=gid,
            workspace_manager=mgr,
            domain_type="SOFTWARE_ENGINEERING"
        )
        assert res["success"] is True
        saved = mgr.read_artifact(cid, gid, "diff")
        assert "verify_jwt_token" in saved
        audit = mgr.read_artifact(cid, gid, "qa_audit")
        assert "PASSED" in audit
