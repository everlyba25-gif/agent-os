import os
import shutil
import pytest
from starlette.testclient import TestClient
from src.api.main import app

def test_multi_goal_lifecycle_and_zero_collision_e2e():
    """
    End-to-End integration test verifying:
    1. Independent Goal 1 and Goal 2 creation
    2. Strict artifact isolation (specs.md, diff.patch, todos.json)
    3. User revisit, edit specs, and append incremental tasks to past goals
    4. Zero collision between goals
    5. Backwards compatibility with legacy endpoints
    """
    client = TestClient(app)
    crew_id = "crew_multi_goal_test"

    # Step 1: Initialize crew
    crew_res = client.post("/api/v1/crews/", json={
        "id": crew_id,
        "name": "E2E Multi-Goal Squad",
        "chief_of_staff_id": "emp_projects_manager_01",
        "description": "Multi-Goal isolation testing crew"
    })
    assert crew_res.status_code == 200

    try:
        # Step 2: Create Goal 1 (VietQR Payment)
        res_g1 = client.post(f"/api/v1/crews/{crew_id}/goals", json={
            "title": "Goal 1: VietQR Payment Integration",
            "raw_prompt": "Build VietQR dynamic QR generation and webhook callback verification."
        })
        assert res_g1.status_code == 200
        g1_data = res_g1.json()
        goal_1_id = g1_data["id"]
        assert g1_data["status"].lower() == "in_progress"
        assert g1_data["title"] == "Goal 1: VietQR Payment Integration"

        # Write Goal 1 artifacts
        res_g1_specs = client.put(f"/api/v1/crews/{crew_id}/goals/{goal_1_id}/artifacts/specs", json={
            "content": "# VietQR Technical Specification\n\nEndpoint: POST /api/v1/vietqr/generate\nWebhook: POST /api/v1/vietqr/callback"
        })
        assert res_g1_specs.status_code == 200

        res_g1_diff = client.put(f"/api/v1/crews/{crew_id}/goals/{goal_1_id}/artifacts/diff", json={
            "content": "--- a/src/payments/vietqr.py\n+++ b/src/payments/vietqr.py\n+def generate_vietqr_code(amount: int):\n+    return {'qr_code': 'data:image/png;base64,...'}"
        })
        assert res_g1_diff.status_code == 200

        res_g1_todo1 = client.post(f"/api/v1/crews/{crew_id}/goals/{goal_1_id}/todos", json={
            "title": "Build dynamic QR generation endpoint",
            "assigned_to": "backend-dev"
        })
        assert res_g1_todo1.status_code == 200

        # Step 3: Create Goal 2 (Executive Analytics Dashboard)
        res_g2 = client.post(f"/api/v1/crews/{crew_id}/goals", json={
            "title": "Goal 2: Executive Analytics Dashboard",
            "raw_prompt": "Build real-time revenue analytics dashboard and MRR charts."
        })
        assert res_g2.status_code == 200
        g2_data = res_g2.json()
        goal_2_id = g2_data["id"]
        assert goal_2_id != goal_1_id

        # Write Goal 2 artifacts
        res_g2_specs = client.put(f"/api/v1/crews/{crew_id}/goals/{goal_2_id}/artifacts/specs", json={
            "content": "# Executive Analytics Dashboard Specification\n\nWidgets: Revenue Chart, Active Users, MRR"
        })
        assert res_g2_specs.status_code == 200

        res_g2_diff = client.put(f"/api/v1/crews/{crew_id}/goals/{goal_2_id}/artifacts/diff", json={
            "content": "--- a/src/dashboard/charts.py\n+++ b/src/dashboard/charts.py\n+class RevenueChartView:\n+    def render(self): return {'mrr': 150000}"
        })
        assert res_g2_diff.status_code == 200

        res_g2_todo1 = client.post(f"/api/v1/crews/{crew_id}/goals/{goal_2_id}/todos", json={
            "title": "Design Figma mockup for MRR widgets",
            "assigned_to": "figma-bro"
        })
        assert res_g2_todo1.status_code == 200

        # Step 4: Verify Zero Collision / Strict Isolation
        # Verify Goal 1 Specs & Diff
        g1_read_specs = client.get(f"/api/v1/crews/{crew_id}/goals/{goal_1_id}/artifacts/specs").json()
        assert "VietQR Technical Specification" in g1_read_specs["content"]
        assert "Executive Analytics" not in g1_read_specs["content"]

        g1_read_diff = client.get(f"/api/v1/crews/{crew_id}/goals/{goal_1_id}/artifacts/diff").json()
        assert "generate_vietqr_code" in g1_read_diff["content"]
        assert "RevenueChartView" not in g1_read_diff["content"]

        g1_read_todos = client.get(f"/api/v1/crews/{crew_id}/goals/{goal_1_id}/todos").json()
        assert len(g1_read_todos) == 1
        assert g1_read_todos[0]["title"] == "Build dynamic QR generation endpoint"
        assert g1_read_todos[0]["assigned_to"] == "backend-dev"

        # Verify Goal 2 Specs & Diff
        g2_read_specs = client.get(f"/api/v1/crews/{crew_id}/goals/{goal_2_id}/artifacts/specs").json()
        assert "Executive Analytics Dashboard Specification" in g2_read_specs["content"]
        assert "VietQR Technical" not in g2_read_specs["content"]

        g2_read_diff = client.get(f"/api/v1/crews/{crew_id}/goals/{goal_2_id}/artifacts/diff").json()
        assert "RevenueChartView" in g2_read_diff["content"]
        assert "generate_vietqr_code" not in g2_read_diff["content"]

        g2_read_todos = client.get(f"/api/v1/crews/{crew_id}/goals/{goal_2_id}/todos").json()
        assert len(g2_read_todos) == 1
        assert g2_read_todos[0]["title"] == "Design Figma mockup for MRR widgets"
        assert g2_read_todos[0]["assigned_to"] == "figma-bro"

        # Step 5: User Revisits Goal 1 to Edit Specs & Append Incremental Task
        res_g1_edit_specs = client.put(f"/api/v1/crews/{crew_id}/goals/{goal_1_id}/artifacts/specs", json={
            "content": "# VietQR Technical Specification v2\n\nAdded: Idempotency keys & retry policy"
        })
        assert res_g1_edit_specs.status_code == 200

        res_g1_todo2 = client.post(f"/api/v1/crews/{crew_id}/goals/{goal_1_id}/todos", json={
            "title": "Implement webhook idempotency and retry worker",
            "assigned_to": "qa-reviewer"
        })
        assert res_g1_todo2.status_code == 200

        # Step 6: Verify Revisit Modifications and Persistent Isolation
        # Goal 1 updated cleanly:
        g1_updated_specs = client.get(f"/api/v1/crews/{crew_id}/goals/{goal_1_id}/artifacts/specs").json()
        assert "VietQR Technical Specification v2" in g1_updated_specs["content"]
        assert "Idempotency keys" in g1_updated_specs["content"]

        g1_updated_todos = client.get(f"/api/v1/crews/{crew_id}/goals/{goal_1_id}/todos").json()
        assert len(g1_updated_todos) == 2
        todo_titles = [t["title"] for t in g1_updated_todos]
        assert "Build dynamic QR generation endpoint" in todo_titles
        assert "Implement webhook idempotency and retry worker" in todo_titles

        # Goal 2 must remain 100% UNTOUCHED:
        g2_unaffected_specs = client.get(f"/api/v1/crews/{crew_id}/goals/{goal_2_id}/artifacts/specs").json()
        assert "Executive Analytics Dashboard Specification" in g2_unaffected_specs["content"]
        assert "v2" not in g2_unaffected_specs["content"]

        g2_unaffected_todos = client.get(f"/api/v1/crews/{crew_id}/goals/{goal_2_id}/todos").json()
        assert len(g2_unaffected_todos) == 1
        assert g2_unaffected_todos[0]["title"] == "Design Figma mockup for MRR widgets"

        # Step 7: Backwards Compatibility with Legacy Endpoints
        legacy_specs = client.get(f"/api/v1/crews/{crew_id}/artifacts/specs")
        assert legacy_specs.status_code == 200
        assert "content" in legacy_specs.json()

        # Step 8: Listing all goals for the crew
        list_goals = client.get(f"/api/v1/crews/{crew_id}/goals").json()
        assert len(list_goals) >= 2
        goal_ids = [g["id"] for g in list_goals]
        assert goal_1_id in goal_ids
        assert goal_2_id in goal_ids

    finally:
        # Cleanup test workspace
        ws_path = f"workspaces/{crew_id}"
        if os.path.exists(ws_path):
            shutil.rmtree(ws_path, ignore_errors=True)
