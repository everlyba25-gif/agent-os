import os
import pytest
from src.learning.engine import continuous_learning_engine
from src.skills.manager import SKILLS_DIR, DRAFTS_DIR

def test_continuous_learning_create_and_approve_proposal():
    skill_name = "test-ci-pipeline-flow"
    
    # 1. Create Proposal
    proposal = continuous_learning_engine.create_proposal(
        skill_name=skill_name,
        title="CI Pipeline Automation",
        description="Tự động kiểm tra cú pháp và chạy test trước khi commit",
        instructions="1. Chạy pytest.\n2. Chạy ruff check.\n3. Thông báo kết quả.",
        examples="./venv/bin/pytest tests/",
        category="devops",
        confidence_score=0.9
    )
    assert proposal["skill_name"] == skill_name
    assert proposal["status"] == "PROPOSED"

    # Verify draft file created
    draft_file = os.path.join(DRAFTS_DIR, f"{skill_name}.md")
    assert os.path.exists(draft_file)

    # 2. Approve Proposal
    res = continuous_learning_engine.approve_proposal(
        proposal_id=proposal["id"],
        review_note="Approved for internal dev use"
    )
    assert res["success"] is True
    assert res["proposal"]["status"] == "APPROVED"

    # Verify deployed to skills/
    deployed_file = os.path.join(SKILLS_DIR, f"{skill_name}.md")
    assert os.path.exists(deployed_file)

    # Clean up test files
    if os.path.exists(deployed_file):
        os.remove(deployed_file)


def test_continuous_learning_reject_proposal():
    skill_name = "test-bad-flaky-flow"
    
    # 1. Create Proposal
    proposal = continuous_learning_engine.create_proposal(
        skill_name=skill_name,
        title="Flaky Script",
        description="Một script không ổn định",
        instructions="Lệnh linh tinh",
        confidence_score=0.4
    )

    # 2. Reject Proposal
    res = continuous_learning_engine.reject_proposal(
        proposal_id=proposal["id"],
        reason="Chất lượng chưa đạt yêu cầu"
    )
    assert res["success"] is True
    assert res["proposal"]["status"] == "REJECTED"
    assert res["proposal"]["review_note"] == "Chất lượng chưa đạt yêu cầu"

    # Verify draft file removed
    draft_file = os.path.join(DRAFTS_DIR, f"{skill_name}.md")
    assert not os.path.exists(draft_file)
