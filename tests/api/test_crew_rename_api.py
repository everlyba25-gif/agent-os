import pytest
from fastapi.testclient import TestClient
from src.api.main import app
from src.repositories.crew_repo import CrewRepository

def test_rename_crew_api(client, isolate_db):
    # 1. Create crew
    create_payload = {
        "id": "crew_rename_test_01",
        "name": "Initial Squad Name",
        "description": "Initial Squad Description",
        "chief_of_staff_id": "cos_alpha",
        "status": "active"
    }
    res = client.post("/api/v1/crews", json=create_payload)
    assert res.status_code == 200, res.text
    crew_id = res.json()["id"]

    # 2. Patch rename crew
    patch_res = client.patch(f"/api/v1/crews/{crew_id}", json={"name": "Renamed Squad Name"})
    assert patch_res.status_code == 200, patch_res.text
    assert patch_res.json()["name"] == "Renamed Squad Name"

    # 3. Verify via GET
    get_res = client.get(f"/api/v1/crews/{crew_id}")
    assert get_res.status_code == 200
    assert get_res.json()["name"] == "Renamed Squad Name"

def test_rename_goal_api(client, isolate_db):
    # 1. Create crew
    create_payload = {
        "id": "crew_goal_rename_test",
        "name": "Goal Rename Squad",
        "chief_of_staff_id": "cos_alpha"
    }
    res = client.post("/api/v1/crews", json=create_payload)
    assert res.status_code == 200
    crew_id = res.json()["id"]

    # 2. Create goal
    goal_res = client.post(
        f"/api/v1/crews/{crew_id}/goals",
        json={"title": "Initial Goal Title", "raw_prompt": "Run tasks"}
    )
    assert goal_res.status_code == 200
    goal_id = goal_res.json()["id"]

    # 3. Patch rename goal
    patch_res = client.patch(
        f"/api/v1/crews/{crew_id}/goals/{goal_id}",
        json={"title": "Updated Goal Title"}
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["title"] == "Updated Goal Title"

    # 4. Verify via GET
    get_res = client.get(f"/api/v1/crews/{crew_id}/goals/{goal_id}")
    assert get_res.status_code == 200
    assert get_res.json()["title"] == "Updated Goal Title"
