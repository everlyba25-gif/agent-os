import pytest
import uuid
from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)

def test_spaces_api_full_flow():
    uid = uuid.uuid4().hex[:8]
    space_name = f"API Test Space {uid}"

    # 1. Create Space
    res = client.post("/api/spaces", json={"name": space_name, "description": "Testing API", "icon": "file-text"})
    assert res.status_code == 200, res.text
    space_data = res.json()["space"]
    space_id = space_data["id"]
    assert space_data["name"] == space_name

    # 2. Get Space
    res = client.get(f"/api/spaces/{space_id}")
    assert res.status_code == 200
    assert res.json()["space"]["id"] == space_id

    # 3. Create Page in Space
    res = client.post(f"/api/spaces/{space_id}/pages", json={
        "title": "API Page v1",
        "content": "# Test Content",
        "author": "tester"
    })
    assert res.status_code == 200, f"Error creating page: {res.text}"
    page_data = res.json()["page"]
    page_id = page_data["id"]
    assert page_data["revision"] == 1

    # 4. Update Page with matching expected_revision
    res = client.put(f"/api/spaces/{space_id}/pages/{page_id}", json={
        "title": "API Page v2",
        "content": "# Test Content v2",
        "expected_revision": 1
    })
    assert res.status_code == 200
    assert res.json()["page"]["revision"] == 2

    # 5. Update Page with mismatching expected_revision (Should return 409 Conflict)
    res = client.put(f"/api/spaces/{space_id}/pages/{page_id}", json={
        "title": "Stale Edit",
        "content": "# Stale",
        "expected_revision": 1
    })
    assert res.status_code == 409
    assert "Conflict" in res.json()["detail"]

    # 6. Create Review Draft
    res = client.post(f"/api/spaces/{space_id}/reviews", json={
        "title": "Draft Document",
        "content": "# Draft Content",
        "notes": "Testing review card flow"
    })
    assert res.status_code == 200
    review_data = res.json()["review"]
    review_id = review_data["id"]
    assert review_data["status"] == "pending"

    # 7. Get Review by ID
    res = client.get(f"/api/spaces/reviews/{review_id}")
    assert res.status_code == 200
    assert res.json()["review"]["id"] == review_id

    # 8. Approve Review
    res = client.post(f"/api/spaces/reviews/{review_id}/approve", json={
        "final_title": "Approved Document",
        "reviewer": "human_reviewer"
    })
    assert res.status_code == 200
    approve_body = res.json()
    assert approve_body["status"] == "approved"
    assert approve_body["page"]["title"] == "Approved Document"
    created_page_id = approve_body["page"]["id"]

    # 9. Clean up
    client.delete(f"/api/spaces/{space_id}/pages/{page_id}")
    client.delete(f"/api/spaces/{space_id}/pages/{created_page_id}")
    client.delete(f"/api/spaces/{space_id}")
