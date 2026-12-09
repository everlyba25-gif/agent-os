import os
import pytest
from src.memory.db import memory_db

def test_sandbox_db_crud_and_audit():
    # 1. Get or create sandbox
    agent_id = "test_agent_dev"
    sandbox_path = "data/sandboxes/test_agent_dev"
    
    sb = memory_db.get_or_create_sandbox(agent_id, sandbox_path)
    assert sb["agent_id"] == agent_id
    assert sb["sandbox_path"] == sandbox_path
    assert sb["status"] == "IDLE"

    # 2. Update status to HUMAN_CONTROL
    updated = memory_db.update_sandbox_status(
        agent_id=agent_id,
        status="HUMAN_CONTROL",
        takeover_by="admin_user"
    )
    assert updated["status"] == "HUMAN_CONTROL"
    assert updated["takeover_by"] == "admin_user"

    # 3. Release back to RUNNING with handover note
    released = memory_db.update_sandbox_status(
        agent_id=agent_id,
        status="RUNNING",
        handover_note="Finished editing config.json"
    )
    assert released["status"] == "RUNNING"
    assert released["takeover_by"] is None
    assert released["last_handover_note"] == "Finished editing config.json"

    # 4. Audit logging
    log_entry = memory_db.add_sandbox_audit_log(
        id="audit_log_1",
        agent_id=agent_id,
        actor_type="HUMAN",
        action_type="COMMAND",
        detail="npm install",
        result="exit code: 0"
    )
    assert log_entry["id"] == "audit_log_1"

    logs = memory_db.list_sandbox_audit_logs(agent_id)
    assert len(logs) >= 1
    assert logs[0]["detail"] == "npm install"


def test_learned_skills_proposals_db_crud():
    proposal = {
        "id": "prop_test_1",
        "skill_name": "auto-fix-lint",
        "title": "Tự động sửa lỗi linting",
        "category": "workflow",
        "description": "Tự động chạy ruff và black sửa lỗi code",
        "draft_file_path": "skills_drafts/auto-fix-lint.md",
        "source_session_ids": ["sess_123", "sess_456"],
        "confidence_score": 0.95,
        "status": "PROPOSED"
    }

    # Save proposal
    saved = memory_db.save_learned_skill_proposal(proposal)
    assert saved["id"] == "prop_test_1"

    # Get proposal
    fetched = memory_db.get_learned_skill_proposal("prop_test_1")
    assert fetched is not None
    assert fetched["skill_name"] == "auto-fix-lint"
    assert fetched["source_session_ids"] == ["sess_123", "sess_456"]

    # List proposals by status
    proposals = memory_db.list_learned_skill_proposals(status="PROPOSED")
    assert any(p["id"] == "prop_test_1" for p in proposals)

    # Update proposal status to APPROVED
    updated = memory_db.update_learned_skill_proposal_status(
        proposal_id="prop_test_1",
        status="APPROVED",
        review_note="Xác nhận hữu ích"
    )
    assert updated["status"] == "APPROVED"
    assert updated["review_note"] == "Xác nhận hữu ích"
