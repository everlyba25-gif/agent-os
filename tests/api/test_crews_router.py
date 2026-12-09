import pytest
from fastapi.testclient import TestClient
from src.api.main import app
from src.repositories.crew_repo import CrewRepository

def test_crews_crud_and_messages(client, isolate_db):
    crew_repo = CrewRepository(isolate_db.conn_mgr)

    # 1. Create Crew
    create_payload = {
        "id": "crew_test_101",
        "name": "E-Commerce Checkout Squad",
        "project_id": "proj_123",
        "chief_of_staff_id": "cos_alpha",
        "status": "active"
    }
    res = client.post("/api/v1/crews", json=create_payload)
    assert res.status_code == 200, res.text
    crew_data = res.json()
    assert crew_data["id"] == "crew_test_101"

    # 2. Get Crew
    res = client.get("/api/v1/crews/crew_test_101")
    assert res.status_code == 200
    assert res.json()["name"] == "E-Commerce Checkout Squad"

    # 3. Add Member
    member_payload = {
        "bot_template_id": "senior_developer",
        "agent_name": "Senior Coder",
        "role_type": "WORKER"
    }
    res = client.post("/api/v1/crews/crew_test_101/members", json=member_payload)
    assert res.status_code == 200
    assert res.json()["bot_template_id"] == "senior_developer"

    # 4. List Members
    res = client.get("/api/v1/crews/crew_test_101/members")
    assert res.status_code == 200
    members = res.json()
    assert len(members) == 1
    assert members[0]["role_type"] == "WORKER"

    # 5. Send Message
    msg_payload = {
        "sender_id": "cos_alpha",
        "receiver_id": "senior_developer",
        "message_type": "TASK_DISPATCH",
        "content": "Implement Stripe checkout session @senior_developer"
    }
    res = client.post("/api/v1/crews/crew_test_101/messages", json=msg_payload)
    assert res.status_code == 200
    msg = res.json()
    assert "senior_developer" in msg["mentions"]

    # 6. List Messages
    res = client.get("/api/v1/crews/crew_test_101/messages")
    assert res.status_code == 200
    msgs = res.json()
    assert len(msgs) >= 1
    assert msgs[0]["sender_id"] == "cos_alpha"

    # 7. Action Approvals
    app_res = crew_repo.create_approval(
        crew_id="crew_test_101",
        task_id=99,
        action_type="GIT_PUSH",
        payload={"commit": "abc1234"},
        reason="Deploy checkout feature"
    )
    app_id = app_res["id"] if isinstance(app_res, dict) else app_res
    res = client.get("/api/v1/crews/crew_test_101/approvals")
    assert res.status_code == 200
    apps = res.json()
    assert len(apps) == 1
    assert apps[0]["id"] == app_id

    # 8. Resolve Approval
    resolve_payload = {
        "decision": "APPROVED",
        "reviewer_id": "tech_lead_user",
        "notes": "Verified unit tests passed"
    }
    res = client.post(f"/api/v1/crews/crew_test_101/approvals/{app_id}/resolve", json=resolve_payload)
    assert res.status_code == 200
    resolved = res.json()
    assert resolved["status"] == "APPROVED"

    # 9. Delete Crew
    del_res = client.delete("/api/v1/crews/crew_test_101")
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "success"

    # Verify crew is deleted
    res_after = client.get("/api/v1/crews/crew_test_101")
    assert res_after.status_code == 404
