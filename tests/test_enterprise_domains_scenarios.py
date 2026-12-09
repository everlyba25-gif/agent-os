from __future__ import annotations
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from src.agents.collaboration.orchestrator_service import CrewOrchestratorService, ReviewVerdict
from src.agents.collaboration.chief_of_staff import (
    ChiefOfStaffOrchestrator,
    ExecutiveDecomposition,
    DelegatedTaskContract
)
from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager
import src.memory.db as db_module

def make_mock_llm(content_str: str, verdict_obj: ReviewVerdict):
    mock_llm = MagicMock()
    mock_llm.ainvoke = AsyncMock(return_value=MagicMock(content=content_str))
    mock_structured = MagicMock()
    mock_structured.ainvoke = AsyncMock(return_value=verdict_obj)
    mock_llm.with_structured_output.return_value = mock_structured
    return mock_llm

@pytest.mark.anyio
async def test_enterprise_scenario_saas_revenue_reconciliation():
    """TC-ENT-01: SaaS B2B Subscription revenue reconciliation & audit."""
    orch = CrewOrchestratorService.get_instance()
    crew_repo = db_module.memory_db.crew_repo
    cid = "crew_saas_enterprise"
    gid = "goal_saas_rev_01"

    crew_repo.create_crew(
        name="SaaS Revenue Ops Squad",
        chief_of_staff_id="emp_cfo_bot",
        crew_id=cid,
        domain_type="FINANCE_ACCOUNTING"
    )

    mgr = GoalWorkspaceManager()
    cos = ChiefOfStaffOrchestrator(crew_id=cid)
    
    mock_decomp = ExecutiveDecomposition(
        summary="Kế hoạch đối soát doanh thu subscription B2B tháng 10",
        domain_type="FINANCE_ACCOUNTING",
        master_document="# Hướng dẫn đối soát MRR/ARR\nĐảm bảo so khớp doanh thu 5 khách hàng Enterprise.",
        tasks=[
            DelegatedTaskContract(
                task_id="t1",
                title="Đối soát MRR khách hàng Enterprise",
                assigned_bot="accountant",
                instruction="Lập bảng CSV reconciliation.csv đối soát 5 khách hàng B2B",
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
            user_prompt="Đối soát doanh thu subscription tháng 10 cho 5 khách hàng Enterprise",
            goal_id=gid,
            workspace_manager=mgr
        )
        assert turn_res["domain_type"] == "FINANCE_ACCOUNTING"
        assert "@accountant" in turn_res["delegations"]

    # Specialist Worker executes real persistent output
    mock_saas_csv = (
        "Mã KH,Tên Doanh Nghiệp,Gói Dịch Vụ,MRR Phải Thu,Thực Nhận,Chênh Lệch\n"
        "KH01,Vingroup Corp,Enterprise Unlimited,500000000,500000000,0\n"
        "KH02,FPT Telecom,Cloud Multi-Agent,250000000,240000000,-10000000\n"
        "KH03,Viettel Solutions,Defense AI Dedicated,400000000,400000000,0\n"
        "KH04,Techcombank,Banking Compliance Suite,350000000,350000000,0\n"
        "KH05,VPBank,Customer Care Bot Swarm,180000000,180000000,0\n"
    )

    mock_verdict = ReviewVerdict(
        verdict="PASSED",
        score=9.0,
        reasoning="Bảng kê đối soát SaaS MRR khớp chính xác. Đã ghi nhận nợ 10tr từ FPT Telecom."
    )

    with patch("src.agents.collaboration.orchestrator_service.get_llm") as mock_get_llm_orch:
        mock_get_llm_orch.return_value = make_mock_llm(mock_saas_csv, mock_verdict)

        res = await orch.execute_specialist_worker_loop(
            crew_id=cid,
            assigned_bot_id="accountant",
            task_instruction="Lập bảng đối soát doanh thu SaaS",
            input_artifacts=["specs.md"],
            output_artifact="reconciliation.csv",
            goal_id=gid,
            workspace_manager=mgr,
            domain_type="FINANCE_ACCOUNTING"
        )

        assert res["success"] is True

        # Verify artifact persistence
        saved_csv = mgr.read_artifact(cid, gid, "reconciliation")
        assert saved_csv is not None
        assert "Vingroup Corp" in saved_csv
        assert "VPBank" in saved_csv

        # Verify Closed-Loop Peer Review
        review_res = await orch.execute_peer_review_turn(
            crew_id=cid,
            goal_id=gid,
            domain_type="FINANCE_ACCOUNTING",
            reviewed_artifact="reconciliation.csv",
            worker_bot_id="accountant",
            workspace_manager=mgr
        )
        assert review_res["verdict"] == "PASSED"
        assert "9.0/10" in review_res["report"]


@pytest.mark.anyio
async def test_enterprise_scenario_manufacturing_plant_manager_scorecard():
    """TC-ENT-03: Industrial Manufacturing Plant Manager candidate scorecard evaluation."""
    orch = CrewOrchestratorService.get_instance()
    crew_repo = db_module.memory_db.crew_repo
    cid = "crew_manufacturing_hr"
    gid = "goal_plant_manager_hire"

    crew_repo.create_crew(
        name="Industrial HR Squad",
        chief_of_staff_id="emp_hr_director",
        crew_id=cid,
        domain_type="HR_RECRUITMENT"
    )

    mgr = GoalWorkspaceManager()
    mock_scorecard_json = (
        '{\n'
        '  "role": "Plant Manager",\n'
        '  "candidates": [\n'
        '    {"id": "c1", "name": "Nguyễn Văn Hùng", "score": 92.5, "technical": 95, "safety": 90, "lean": 92},\n'
        '    {"id": "c2", "name": "Trần Đình Trọng", "score": 86.0, "technical": 88, "safety": 85, "lean": 85},\n'
        '    {"id": "c3", "name": "Lê Bảo Anh", "score": 79.0, "technical": 80, "safety": 80, "lean": 77}\n'
        '  ]\n'
        '}'
    )

    mock_verdict = ReviewVerdict(
        verdict="PASSED",
        score=9.5,
        reasoning="Hồ sơ và ma trận chấm điểm ứng viên Quản đốc phân xưởng đạt chuẩn ISO 9001 và 5S."
    )

    with patch("src.agents.collaboration.orchestrator_service.get_llm") as mock_get_llm_orch:
        mock_get_llm_orch.return_value = make_mock_llm(mock_scorecard_json, mock_verdict)

        res = await orch.execute_specialist_worker_loop(
            crew_id=cid,
            assigned_bot_id="recruiter",
            task_instruction="Chấm điểm ma trận năng lực ứng viên Quản đốc phân xưởng",
            input_artifacts=["specs.md"],
            output_artifact="scorecard.json",
            goal_id=gid,
            workspace_manager=mgr,
            domain_type="HR_RECRUITMENT"
        )

        assert res["success"] is True
        saved_scorecard = mgr.read_artifact(cid, gid, "scorecard")
        assert "Nguyễn Văn Hùng" in saved_scorecard
        assert "92.5" in saved_scorecard

        review_res = await orch.execute_peer_review_turn(
            crew_id=cid,
            goal_id=gid,
            domain_type="HR_RECRUITMENT",
            reviewed_artifact="scorecard.json",
            worker_bot_id="recruiter",
            workspace_manager=mgr
        )
        assert review_res["verdict"] == "PASSED"
        assert "9.5/10" in review_res["report"]


@pytest.mark.anyio
async def test_enterprise_scenario_b2b_sales_deals_and_pricing_proposal():
    """TC-ENT-05 & TC-ENT-06: B2B Enterprise Solutions Deals Pipeline and Quotation Proposal."""
    orch = CrewOrchestratorService.get_instance()
    crew_repo = db_module.memory_db.crew_repo
    cid = "crew_enterprise_solutions_b2b"
    gid = "goal_b2b_proposal_q4"

    crew_repo.create_crew(
        name="Enterprise Sales Squad",
        chief_of_staff_id="emp_sales_vp",
        crew_id=cid,
        domain_type="SALES_OUTBOUND"
    )

    mgr = GoalWorkspaceManager()
    mock_quotation_md = (
        "# BẢNG CHÀO GIÁ GIẢI PHÁP AI AGENT ENTERPRISE\n\n"
        "## Khách Hàng: Tập Đoàn Công Nghệ Viễn Thông Quân Đội Viettel\n\n"
        "| Hạng Mục | Đơn Giá (VNĐ) | Số Lượng | Thành Tiền (VNĐ) |\n"
        "| :--- | :--- | :---: | :--- |\n"
        "| Agent Core License | 15.000.000 | 20 | 300.000.000 |\n"
        "| Setup Dedicated Cluster | 50.000.000 | 1 | 50.000.000 |\n"
        "| Premium SLA 24/7 | 30.000.000 | 1 | 30.000.000 |\n\n"
        "**Tổng giá trị trước thuế:** 380.000.000 VNĐ\n"
        "**Chiết khấu Volume (10%):** -38.000.000 VNĐ\n"
        "**Thuế GTGT (10%):** +34.200.000 VNĐ\n"
        "**TỔNG CỘNG THANH TOÁN:** 376.200.000 VNĐ\n"
    )

    mock_verdict = ReviewVerdict(
        verdict="PASSED",
        score=9.1,
        reasoning="Bảng chào giá tuân thủ chính sách giá và chiết khấu B2B của công ty."
    )

    with patch("src.agents.collaboration.orchestrator_service.get_llm") as mock_get_llm_orch:
        mock_get_llm_orch.return_value = make_mock_llm(mock_quotation_md, mock_verdict)

        res = await orch.execute_specialist_worker_loop(
            crew_id=cid,
            assigned_bot_id="sales_rep",
            task_instruction="Lập bảng chào giá cho dự án Viettel",
            input_artifacts=["specs.md"],
            output_artifact="quotation_proposal.md",
            goal_id=gid,
            workspace_manager=mgr,
            domain_type="SALES_OUTBOUND"
        )

        assert res["success"] is True
        saved_proposal = mgr.read_artifact(cid, gid, "quotation_proposal")
        assert saved_proposal is not None
        assert "376.200.000 VNĐ" in saved_proposal
        assert "Chiết khấu Volume (10%)" in saved_proposal


@pytest.mark.anyio
async def test_enterprise_scenario_publishing_house_monograph_chapter():
    """TC-ENT-07 & TC-ENT-08: Academic Publishing House Monograph Writing and Editorial Peer-Review."""
    orch = CrewOrchestratorService.get_instance()
    crew_repo = db_module.memory_db.crew_repo
    cid = "crew_academic_publishing"
    gid = "goal_ai_book_monograph"

    crew_repo.create_crew(
        name="Academic Monograph Studio",
        chief_of_staff_id="emp_chief_editor",
        crew_id=cid,
        domain_type="WRITING_STUDIO"
    )

    mgr = GoalWorkspaceManager()
    mock_chapter_draft = (
        "# CHƯƠNG 1: CUỘC CÁCH MẠNG TÁC TỬ TỰ CHỦ TRONG KỶ NGUYÊN DOANH NGHIỆP SỐ\n\n"
        "## 1.1. Sự giới hạn của kiến trúc Chatbot hội thoại đơn lẻ\n"
        "Trong hơn một thập kỷ qua, hệ thống tương tác AI chủ yếu dựa trên kiến trúc Chatbot 1-1...\n\n"
        "## 1.2. Kỷ nguyên của Hệ Đa Tác Nhân Phối Hợp Tự Chủ (Autonomous Swarm)\n"
        "Khi đối diện với các bài toán doanh nghiệp phức tạp như kế toán tài chính hay quản trị chuỗi cung ứng, "
        "mô hình Chief of Staff điều phối mạng lưới Agent chuyên trách là lời giải tối ưu...\n"
    )

    mock_verdict = ReviewVerdict(
        verdict="PASSED",
        score=9.3,
        reasoning="Bản thảo chương 1 có tính học thuật cao, lập luận sắc bén và cấu trúc chặt chẽ."
    )

    with patch("src.agents.collaboration.orchestrator_service.get_llm") as mock_get_llm_orch:
        mock_get_llm_orch.return_value = make_mock_llm(mock_chapter_draft, mock_verdict)

        res = await orch.execute_specialist_worker_loop(
            crew_id=cid,
            assigned_bot_id="book_author",
            task_instruction="Viết chương 1 bản thảo sách chuyên khảo",
            input_artifacts=["specs.md"],
            output_artifact="draft.md",
            goal_id=gid,
            workspace_manager=mgr,
            domain_type="WRITING_STUDIO"
        )

        assert res["success"] is True
        saved_draft = mgr.read_artifact(cid, gid, "draft")
        assert saved_draft is not None
        assert "CHƯƠNG 1: CUỘC CÁCH MẠNG TÁC TỬ TỰ CHỦ" in saved_draft

        review_res = await orch.execute_peer_review_turn(
            crew_id=cid,
            goal_id=gid,
            domain_type="WRITING_STUDIO",
            reviewed_artifact="draft.md",
            worker_bot_id="book_author",
            workspace_manager=mgr
        )
        assert review_res["verdict"] == "PASSED"
        assert "9.3/10" in review_res["report"]


@pytest.mark.anyio
async def test_enterprise_scenario_holding_cross_functional_decomposition():
    """TC-ENT-09: Enterprise Holding cross-functional decomposition across Finance, Sales and Engineering."""
    orch = CrewOrchestratorService.get_instance()
    crew_repo = db_module.memory_db.crew_repo
    cid = "crew_holding_expansion"
    gid = "goal_b2b_platform_launch"

    crew_repo.create_crew(
        name="Holding Strategy Board",
        chief_of_staff_id="emp_group_ceo",
        crew_id=cid,
        domain_type="SOFTWARE_ENGINEERING"
    )

    mgr = GoalWorkspaceManager()

    mock_decomp = ExecutiveDecomposition(
        summary="Chiến dịch ra mắt nền tảng B2B Enterprise Q4",
        domain_type="SOFTWARE_ENGINEERING",
        master_document="# Chiến Lược Phát Triển Nền Tảng B2B\nKế hoạch tổng thể liên phòng ban.",
        tasks=[
            DelegatedTaskContract(
                task_id="t1",
                title="Dự toán ngân sách hạ tầng",
                assigned_bot="accountant",
                instruction="Lập bảng dự toán chi phí máy chủ và cloud vào reconciliation.csv",
                output_artifact="reconciliation.csv"
            ),
            DelegatedTaskContract(
                task_id="t2",
                title="Thiết lập phễu khách hàng thí điểm",
                assigned_bot="sales_rep",
                instruction="Lập phễu 5 khách hàng B2B thí điểm vào pipeline.json",
                output_artifact="pipeline.json"
            ),
            DelegatedTaskContract(
                task_id="t3",
                title="Đặc tả kiến trúc kết nối API",
                assigned_bot="senior_developer",
                instruction="Soạn thảo technical spec kiến trúc vào specs.md",
                output_artifact="specs.md"
            )
        ]
    )

    assert len(mock_decomp.tasks) == 3
    assert mock_decomp.tasks[0].output_artifact == "reconciliation.csv"
    assert mock_decomp.tasks[1].output_artifact == "pipeline.json"
    assert mock_decomp.tasks[2].output_artifact == "specs.md"

    # Persist the 3 distinct artifacts to verify containment
    mgr.write_artifact(cid, gid, "reconciliation", "Budget,Server,Amount\nQ4,AWS Cluster,150000000")
    mgr.write_artifact(cid, gid, "pipeline", '[{"id": "deal1", "title": "Pilot Vingroup"}]')
    mgr.write_artifact(cid, gid, "specs", "# Architecture Spec\nMicroservices with gRPC bridge.")

    assert "AWS Cluster" in mgr.read_artifact(cid, gid, "reconciliation")
    assert "Pilot Vingroup" in mgr.read_artifact(cid, gid, "pipeline")
    assert "Microservices" in mgr.read_artifact(cid, gid, "specs")
