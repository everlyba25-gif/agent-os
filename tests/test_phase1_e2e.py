import pytest
from src.memory.db import memory_db

def test_phase1_e2e_full_lifecycle(client, isolate_db):
    agent_name = "Phase1-E2E-Agent"

    # Pre-clean
    try:
        isolate_db.delete_profile(agent_name)
    except Exception:
        pass
    for e in isolate_db.get_employees():
        if e.get("name") == agent_name:
            isolate_db.delete_employee(e["id"])

    # 1. Create Agent
    create_payload = {
        "name": agent_name,
        "avatar": "🚀",
        "color": "#10b981",
        "role_title": "Release Engineer",
        "department": "Engineering",
        "llm_provider": "Default",
        "model": "deepseek-coder",
        "soul_markdown": "Ensure 100% production readiness.",
        "allowed_tools": ["read_file", "write_file"],
        "allowed_skills": []
    }
    create_res = client.post("/api/v1/workforce/agents", json=create_payload)
    assert create_res.status_code == 200
    created = create_res.json()["agent"]
    assert created["name"] == agent_name
    agent_id = created["id"]

    # 2. List Agents & verify unification
    list_res = client.get("/api/v1/workforce/agents")
    assert list_res.status_code == 200
    agents = list_res.json()["agents"]
    matching = [a for a in agents if a["name"] == agent_name]
    assert len(matching) == 1
    found = matching[0]
    assert found["role_title"] == "Release Engineer"
    assert found["department"] == "Engineering"

    # 3. Activate Agent and verify chat sync
    act_res = client.post(f"/api/v1/workforce/agents/{agent_id}/activate")
    assert act_res.status_code == 200
    active = isolate_db.get_active_profile()
    assert active["name"] == agent_name

    # 4. Edge Case: Duplicate Name Protection
    dup_res = client.post("/api/v1/workforce/agents", json=create_payload)
    assert dup_res.status_code == 400

    # 5. Edge Case: Special Characters in Name
    invalid_payload = dict(create_payload)
    invalid_payload["name"] = "Bad<Agent>/Name!"
    inv_res = client.post("/api/v1/workforce/agents", json=invalid_payload)
    assert inv_res.status_code == 400

    # 6. Edge Case: Protect Default Profile from Deletion
    del_default_res = client.delete("/api/v1/workforce/agents/default")
    assert del_default_res.status_code == 400

    # 7. Delete Agent & Cleanup
    del_res = client.delete(f"/api/v1/workforce/agents/{agent_id}")
    assert del_res.status_code == 200

    # Verify agent removed from list
    list_after = client.get("/api/v1/workforce/agents").json()["agents"]
    assert not any(a["name"] == agent_name for a in list_after)

    # Reset active profile
    isolate_db.set_active_profile("default")


def test_phase1_edge_case_empty_soul(client, isolate_db):
    agent_name = "Empty-Soul-Agent"
    # Pre-clean
    try:
        isolate_db.delete_profile(agent_name)
    except Exception:
        pass
    for e in isolate_db.get_employees():
        if e.get("name") == agent_name:
            isolate_db.delete_employee(e["id"])

    payload = {
        "name": agent_name,
        "soul_markdown": "",
        "department": "Operations"
    }
    create_res = client.post("/api/v1/workforce/agents", json=payload)
    assert create_res.status_code == 200
    agent_id = create_res.json()["agent"]["id"]

    act_res = client.post(f"/api/v1/workforce/agents/{agent_id}/activate")
    assert act_res.status_code == 200
    active = isolate_db.get_active_profile()
    assert active["name"] == agent_name

    # Cleanup
    client.delete(f"/api/v1/workforce/agents/{agent_id}")
    isolate_db.set_active_profile("default")
