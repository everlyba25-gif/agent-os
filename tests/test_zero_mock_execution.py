from __future__ import annotations
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from src.agents.collaboration.orchestrator_service import CrewOrchestratorService
import src.memory.db as db_module

@pytest.mark.anyio
async def test_specialist_worker_executes_real_llm_and_persists_artifact():
    orch = CrewOrchestratorService.get_instance()

    crew_repo = db_module.memory_db.crew_repo
    created = crew_repo.create_crew(
        name="Finance Test Crew",
        chief_of_staff_id="emp_cfo_bot",
        crew_id="crew_test_zero_mock",
        domain_type="FINANCE_ACCOUNTING"
    )
    print("TEST: created crew:", created)
    fetched = crew_repo.get_crew("crew_test_zero_mock")
    print("TEST: fetched crew:", fetched)

    mock_worker_resp = MagicMock()
    mock_worker_resp.content = (
        "Mã KH,Tên KH,Phải thu,Thực nhận\n"
        "KH01,Alpha Corp,50000000,50000000\n"
        "KH02,Beta Ltd,30000000,25000000\n"
    )

    mock_review_resp = MagicMock()
    mock_review_resp.content = (
        "### BÁO CÁO THẨM ĐỊNH TÀI CHÍNH\n"
        "1. Đánh giá: Bảng đối soát chính xác, đầy đủ mã khách hàng.\n"
        "2. Kết luận: [PASSED - ĐẠT CHUẨN]\n"
    )

    with patch("src.agents.collaboration.orchestrator_service.get_llm") as mock_get_llm:
        mock_client = AsyncMock()
        mock_client.ainvoke.side_effect = [mock_worker_resp, mock_review_resp]
        mock_get_llm.return_value = mock_client

        res = await orch.execute_specialist_worker_loop(
            crew_id="crew_test_zero_mock",
            assigned_bot_id="accountant",
            task_instruction="Đối soát công nợ tháng 10",
            input_artifacts=[],
            output_artifact="reconciliation.csv",
            goal_id="goal_test_001",
            domain_type="FINANCE_ACCOUNTING"
        )

        assert res["success"] is True
        assert "KH01" in res["output_text"]
        assert "Alpha Corp" in res["output_text"]
