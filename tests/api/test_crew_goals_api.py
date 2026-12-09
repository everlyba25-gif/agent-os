import pytest
from starlette.testclient import TestClient
from src.api.main import app
from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager

def test_crew_goals_api_lifecycle():
    client = TestClient(app)
    
    # 1. Create a crew
    crew_res = client.post("/api/v1/crews", json={"name": "Goal Squad", "description": "Goal API Test"})
    assert crew_res.status_code == 200
    crew_id = crew_res.json()["id"]
    
    # 2. Create an Executive Goal
    res = client.post(f"/api/v1/crews/{crew_id}/goals", json={
        "title": "VietQR Payment Gateway",
        "raw_prompt": "Build VietQR payment feature with webhooks",
        "metadata": {"priority": "high"}
    })
    assert res.status_code == 200
    goal_data = res.json()
    assert goal_data["title"] == "VietQR Payment Gateway"
    assert goal_data["status"] == "in_progress"
    goal_id = goal_data["id"]
    
    # 3. List goals
    res_list = client.get(f"/api/v1/crews/{crew_id}/goals")
    assert res_list.status_code == 200
    goals = res_list.json()
    assert len(goals) >= 1
    assert any(g["id"] == goal_id for g in goals)
    
    # 4. Get specific goal
    res_get = client.get(f"/api/v1/crews/{crew_id}/goals/{goal_id}")
    assert res_get.status_code == 200
    assert res_get.json()["id"] == goal_id
    
    # 5. Patch goal status
    res_patch = client.patch(f"/api/v1/crews/{crew_id}/goals/{goal_id}", json={
        "status": "review",
        "progress_percentage": 85
    })
    assert res_patch.status_code == 200
    assert res_patch.json()["status"] == "review"
    assert res_patch.json()["progress_percentage"] == 85
    
    # 6. Put & Get artifact for this goal
    put_art = client.put(f"/api/v1/crews/{crew_id}/goals/{goal_id}/artifacts/specs", json={
        "content": "## Scoped VietQR Specs\n- Step 1: Generate QR"
    })
    assert put_art.status_code == 200
    
    get_art = client.get(f"/api/v1/crews/{crew_id}/goals/{goal_id}/artifacts/specs")
    assert get_art.status_code == 200
    assert "Scoped VietQR Specs" in get_art.json()["content"]
    
    # 7. Append todo item
    res_todo = client.post(f"/api/v1/crews/{crew_id}/goals/{goal_id}/todos", json={
        "title": "Write unit tests for VietQR",
        "assigned_to": "qa-reviewer"
    })
    assert res_todo.status_code == 200
    todos = res_todo.json()["todos"]
    assert len(todos) >= 1
    assert any(t["title"] == "Write unit tests for VietQR" for t in todos)
