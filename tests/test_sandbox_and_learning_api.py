import pytest
from starlette.testclient import TestClient
from src.api.main import app
from src.learning.engine import continuous_learning_engine

client = TestClient(app)

def test_sandbox_api_full_flow():
    agent_id = "api_test_dev"

    # 1. Status (auto provision)
    res = client.get(f"/api/sandbox/{agent_id}/status")
    assert res.status_code == 200
    data = res.json()
    assert data["sandbox"]["agent_id"] == agent_id

    # 2. List sandboxes
    res = client.get("/api/sandbox/list")
    assert res.status_code == 200
    assert any(s["agent_id"] == agent_id for s in res.json()["sandboxes"])

    # 3. Takeover
    res = client.post(f"/api/sandbox/{agent_id}/takeover?operator_name=lead_dev")
    assert res.status_code == 200
    assert res.json()["status"] == "HUMAN_CONTROL"
    assert res.json()["takeover_by"] == "lead_dev"

    # 4. Check status during takeover
    res = client.get(f"/api/sandbox/{agent_id}/status")
    assert res.json()["sandbox"]["status"] == "HUMAN_CONTROL"

    # 5. Release takeover
    res = client.post(f"/api/sandbox/{agent_id}/release", json={"handover_note": "Fixed environment variables"})
    assert res.status_code == 200
    assert res.json()["status"] == "RUNNING"
    assert res.json()["last_handover_note"] == "Fixed environment variables"

    # 6. Audit logs
    res = client.get(f"/api/sandbox/{agent_id}/logs")
    assert res.status_code == 200
    assert len(res.json()["logs"]) >= 2

    # 7. List files
    res = client.get(f"/api/sandbox/{agent_id}/files")
    assert res.status_code == 200
    assert "files" in res.json()


def test_learning_api_full_flow():
    # 1. Create a proposal via engine directly
    prop = continuous_learning_engine.create_proposal(
        skill_name="api-test-learning-flow",
        title="API Test Learning Skill",
        description="Đề xuất kỹ năng qua API",
        instructions="Step 1. Run checks\nStep 2. Deploy",
        category="testing",
        confidence_score=0.9
    )
    prop_id = prop["id"]

    # 2. List proposals
    res = client.get("/api/learning/proposals?status=PROPOSED")
    assert res.status_code == 200
    proposals = res.json()["proposals"]
    assert any(p["id"] == prop_id for p in proposals)

    # 3. Get specific proposal detail
    res = client.get(f"/api/learning/proposals/{prop_id}")
    assert res.status_code == 200
    assert res.json()["proposal"]["skill_name"] == "api-test-learning-flow"
    assert "Instructions" in res.json()["draft_content"]

    # 4. Approve proposal
    res = client.post(f"/api/learning/proposals/{prop_id}/approve", json={"review_note": "Approved via REST API"})
    assert res.status_code == 200
    assert res.json()["success"] is True
    assert res.json()["proposal"]["status"] == "APPROVED"

    # Clean up deployed file
    from src.skills.manager import SKILLS_DIR
    import os
    deployed = os.path.join(SKILLS_DIR, "api-test-learning-flow.md")
    if os.path.exists(deployed):
        os.remove(deployed)
