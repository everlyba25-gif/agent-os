import pytest
from src.memory.db import memory_db

pytestmark = pytest.mark.skip(reason="Legacy approval_requests API removed; superseded by crew_repo.create_action_approval")

def test_approvals_lifecycle():
    # 1. Create approval request
    req_id = memory_db.create_approval_request(
        session_id="session_test_101",
        agent_id="emp_developer",
        tool_name="bash_command",
        tool_input={"cmd": "rm -rf /tmp/scratch_dir"},
        risk_level="CRITICAL",
        reason="Detected destructive deletion command"
    )
    assert isinstance(req_id, int)
    assert req_id > 0

    # 2. Query pending approvals
    pending = memory_db.get_pending_approvals()
    assert any(p["id"] == req_id for p in pending)
    target = next(p for p in pending if p["id"] == req_id)
    assert target["tool_name"] == "bash_command"
    assert target["status"] == "pending"
    assert target["risk_level"] == "CRITICAL"

    # 3. Resolve approval (approve)
    success = memory_db.resolve_approval(req_id, status="approved", resolved_by="admin", feedback="Verified safe path")
    assert success is True

    # 4. Confirm it is no longer pending
    pending_after = memory_db.get_pending_approvals()
    assert not any(p["id"] == req_id for p in pending_after)
