from __future__ import annotations
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from src.agents.collaboration.chief_of_staff import (
    ChiefOfStaffOrchestrator,
    ExecutiveDecomposition,
    DelegatedTaskContract
)

def test_executive_decomposition_schema():
    decomp = ExecutiveDecomposition(
        summary="Kế hoạch đối soát công nợ tháng 10",
        domain_type="FINANCE_ACCOUNTING",
        master_document="# Đặc tả đối soát\nChi tiết các khoản thu",
        tasks=[
            DelegatedTaskContract(
                task_id="t1",
                title="Đối soát số dư",
                assigned_bot="accountant",
                instruction="Lập bảng CSV so khớp công nợ",
                output_artifact="reconciliation.csv"
            )
        ]
    )
    assert decomp.domain_type == "FINANCE_ACCOUNTING"
    assert len(decomp.tasks) == 1
    assert decomp.tasks[0].assigned_bot == "accountant"

@pytest.mark.anyio
async def test_chief_of_staff_structured_output_turn():
    cos = ChiefOfStaffOrchestrator(crew_id="crew_test_cos")

    mock_decomposition = ExecutiveDecomposition(
        summary="Kế hoạch tuyển dụng Quý 4",
        domain_type="HR_RECRUITMENT",
        master_document="# Kế hoạch tuyển dụng Senior AI Engineer",
        tasks=[
            DelegatedTaskContract(
                task_id="t1",
                title="Lọc CV ứng viên",
                assigned_bot="recruiter",
                instruction="Đánh giá 10 hồ sơ theo rubric",
                output_artifact="scorecard.json"
            )
        ]
    )

    with patch("src.agents.collaboration.chief_of_staff.get_llm") as mock_get_llm:
        mock_llm = MagicMock()
        mock_structured = AsyncMock()
        mock_structured.ainvoke.return_value = mock_decomposition
        mock_llm.with_structured_output.return_value = mock_structured
        mock_get_llm.return_value = mock_llm

        res = await cos.execute_turn(
            user_prompt="Lọc danh sách 10 CV ứng viên cho vị trí Senior AI Engineer",
            goal_id="goal_hr_01"
        )

        assert res["domain_type"] == "HR_RECRUITMENT"
        assert "@recruiter" in res["delegations"]
        assert len(res["tasks"]) == 1
        assert res["tasks"][0]["output_artifact"] == "scorecard.json"
        assert "Kế hoạch tuyển dụng" in res["content"]
