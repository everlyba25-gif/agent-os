import pytest
from fastapi.testclient import TestClient
from src.memory.db import memory_db

def test_workforce_api_crud_and_activation(client, isolate_db):
    # Ensure clean state
    try:
        isolate_db.delete_profile("Architect-Agent")
    except Exception:
        pass
    for e in isolate_db.get_employees():
        if e.get("name") == "Architect-Agent":
            isolate_db.delete_employee(e["id"])

    # 1. Test List Agents
    res = client.get("/api/v1/workforce/agents")
    assert res.status_code == 200
    data = res.json()
    assert "agents" in data
    assert isinstance(data["agents"], list)

    # 2. Test Create Unified Agent
    new_agent_payload = {
        "name": "Architect-Agent",
        "role_title": "Principal Architect",
        "department": "Engineering",
        "llm_provider": "Default",
        "model": "claude-3-7-sonnet",
        "soul_markdown": "You are a software architect.",
        "allowed_tools": ["web_search", "read_file", "write_file"],
        "color": "#6366f1"
    }
    create_res = client.post("/api/v1/workforce/agents", json=new_agent_payload)
    assert create_res.status_code == 200
    created_agent = create_res.json()["agent"]
    assert created_agent["name"] == "Architect-Agent"
    agent_id = created_agent["id"]

    # 3. Test Activate Agent for Chat
    act_res = client.post(f"/api/v1/workforce/agents/{agent_id}/activate")
    assert act_res.status_code == 200
    assert act_res.json()["ok"] is True

    # Verify active profile in isolate_db
    active = isolate_db.get_active_profile()
    assert active is not None
    assert active["name"] == "Architect-Agent"

    # 4. Cleanup
    del_res = client.delete(f"/api/v1/workforce/agents/{agent_id}")
    assert del_res.status_code == 200

    # Reset active profile to default
    try:
        isolate_db.set_active_profile("default")
    except Exception:
        pass


def test_workforce_api_execution_settings_and_chat_toggle(client, isolate_db):
    agent_name = "Test-Dev-Agent"
    try:
        isolate_db.delete_profile(agent_name)
    except Exception:
        pass

    # 1. Create agent with full execution settings
    payload = {
        "name": agent_name,
        "role_title": "Fullstack Developer",
        "llm_provider": "OpenRouter",
        "model": "anthropic/claude-3.5-sonnet",
        "soul_markdown": "Senior Developer Persona",
        "llm_timeout": 45,
        "max_iterations": 35,
        "auto_resume": True,
        "max_auto_resumes": 4,
        "is_chat_enabled": True,
        "color": "#10b981",
        "allowed_tools": ["read_file", "write_file"],
        "allowed_skills": ["git"]
    }
    create_res = client.post("/api/v1/workforce/agents", json=payload)
    assert create_res.status_code == 200
    agent = create_res.json()["agent"]
    agent_id = agent["id"]
    assert agent["llm_timeout"] == 45
    assert agent["max_iterations"] == 35
    assert agent["auto_resume"] is True
    assert agent["max_auto_resumes"] == 4
    assert agent["is_chat_enabled"] is True

    # 2. Update agent via PUT endpoint
    update_payload = {
        "name": agent_name,
        "role_title": "Lead Developer",
        "llm_provider": "Anthropic",
        "model": "claude-3-7-sonnet",
        "soul_markdown": "Updated Persona",
        "llm_timeout": 60,
        "max_iterations": 50,
        "auto_resume": False,
        "max_auto_resumes": 2,
        "is_chat_enabled": False,
        "color": "#ef4444"
    }
    put_res = client.put(f"/api/v1/workforce/agents/{agent_id}", json=update_payload)
    assert put_res.status_code == 200, put_res.text
    updated = put_res.json()["agent"]
    assert updated["role_title"] == "Lead Developer"
    assert updated["llm_timeout"] == 60
    assert updated["max_iterations"] == 50
    assert updated["auto_resume"] is False
    assert updated["is_chat_enabled"] is False

    # 3. Toggle chat flag via toggle endpoint
    toggle_res = client.post(f"/api/v1/workforce/agents/{agent_id}/toggle-chat", json={"enabled": True})
    assert toggle_res.status_code == 200
    assert toggle_res.json()["is_chat_enabled"] is True

    # 4. Verify /api/profiles returns is_chat_enabled
    prof_res = client.get("/api/profiles?include_tests=true")
    assert prof_res.status_code == 200
    found_prof = next((p for p in prof_res.json()["profiles"] if p["name"] == agent_name), None)
    assert found_prof is not None
    assert found_prof.get("is_chat_enabled") == 1 or found_prof.get("is_chat_enabled") is True

    # 5. Cleanup
    client.delete(f"/api/v1/workforce/agents/{agent_id}")



