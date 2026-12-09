import pytest
from src.memory.db import memory_db

pytestmark = pytest.mark.skip(reason="Legacy /api/approvals/pending endpoints removed; superseded by /crews/{crew_id}/approvals")

def test_approvals_api_endpoints(client, isolate_db):
    # Setup pending approval
    req_id = isolate_db.create_approval_request(
        session_id="api_sess_1",
        agent_id="emp_qa",
        tool_name="database_drop",
        tool_input={"table": "temp_logs"},
        risk_level="CRITICAL",
        reason="Drop table requested"
    )

    # 1. GET pending
    res = client.get("/api/approvals/pending")
    assert res.status_code == 200
    items = res.json().get("approvals", [])
    assert any(i["id"] == req_id for i in items)

    # 2. POST resolve
    res_post = client.post(f"/api/approvals/{req_id}/resolve", json={
        "status": "approved",
        "feedback": "Confirmed safe to drop temp table"
    })
    assert res_post.status_code == 200
    assert res_post.json()["success"] is True

    # 3. Verify no longer pending
    res2 = client.get("/api/approvals/pending")
    items2 = res2.json().get("approvals", [])
    assert not any(i["id"] == req_id for i in items2)
