import pytest
import json
import uuid
from fastapi.testclient import TestClient
from src.api.main import app
from src.memory.db import memory_db

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_test_db():
    # Ensure memory_db tables and columns are initialized
    conn = memory_db.get_connection()
    try:
        from src.database.migrations.schema import init_all_tables
        init_all_tables(conn)
    finally:
        conn.close()

def test_unified_crew_kanban_lifecycle():
    crew_id = f"test_crew_{uuid.uuid4().hex[:6]}"
    goal_id = f"test_goal_{uuid.uuid4().hex[:6]}"

    try:
        # 1. Create a Crew
        crew_res = client.post("/api/v1/crews", json={
            "id": crew_id,
            "name": "Fullstack Engineering Team",
            "domain_type": "SOFTWARE_ENGINEERING"
        })
        assert crew_res.status_code == 200, f"Crew create failed: {crew_res.text}"

        # 2. Create an Executive Goal
        goal_res = client.post(f"/api/v1/crews/{crew_id}/goals", json={
            "title": "Tích hợp Google OAuth Provider",
            "raw_prompt": "Xây dựng tính năng đăng nhập Google OAuth, tạo diff và chạy audit bảo mật"
        })
        assert goal_res.status_code == 200, f"Goal create failed: {goal_res.text}"
        created_goal = goal_res.json()
        actual_goal_id = created_goal["id"]

        # 3. Test empty tasks state
        empty_res = client.get(f"/api/v1/crews/{crew_id}/goals/{actual_goal_id}/tasks")
        assert empty_res.status_code == 200
        empty_data = empty_res.json()
        assert empty_data["total_tasks"] == 0
        assert empty_data["progress_percentage"] == 0

        # 4. Decompose Goal via Chief of Staff
        decomp_res = client.post(f"/api/v1/crews/{crew_id}/goals/{actual_goal_id}/tasks/decompose", json={})
        assert decomp_res.status_code == 200, f"Decompose failed: {decomp_res.text}"
        decomp_data = decomp_res.json()
        assert decomp_data["created_count"] >= 3
        tasks = decomp_data["tasks"]

        # Verify artifact paths follow standard: workspaces/{crew_id}/goals/{goal_id}/...
        task1 = next(t for t in tasks if t["order_index"] == 1)
        assert f"workspaces/{crew_id}/goals/{actual_goal_id}/specs.md" in task1["output_artifact_path"]

        # Verify dependency mapping (Task 2 depends on Task 1)
        task2 = next(t for t in tasks if t["order_index"] == 2)
        blocked_by_2 = json.loads(task2["blocked_by_task_ids"]) if isinstance(task2["blocked_by_task_ids"], str) else task2["blocked_by_task_ids"]
        assert task1["id"] in blocked_by_2

        # 5. Transition Task 1: todo -> in_progress -> review -> done
        t1_id = task1["id"]
        client.post(f"/api/v1/crews/{crew_id}/tasks/{t1_id}/transition", json={"new_status": "in_progress"})

        # Complete Task 1
        t1_done_res = client.post(f"/api/v1/crews/{crew_id}/tasks/{t1_id}/transition", json={"new_status": "done"})
        assert t1_done_res.status_code == 200
        assert t1_done_res.json()["effective_status"] == "done"

        # Verify Task 2 is automatically unblocked
        t2_check = memory_db.kanban_repo.get_task(task2["id"])
        blocked_by_2_after = json.loads(t2_check["blocked_by_task_ids"]) if isinstance(t2_check["blocked_by_task_ids"], str) else t2_check["blocked_by_task_ids"]
        assert t1_id not in blocked_by_2_after

        # 6. Quality Gate: Role-Based Auto-Approval for Auditor Task
        task3 = next(t for t in tasks if t["order_index"] == 3)
        t3_id = task3["id"]

        # Transition Auditor task to review (non-high-risk) -> should auto-approve to done
        qg_res = client.post(f"/api/v1/crews/{crew_id}/tasks/{t3_id}/transition", json={
            "new_status": "review",
            "is_high_risk": False
        })
        assert qg_res.status_code == 200
        assert qg_res.json()["effective_status"] == "done", "Auditor task should auto-approve to done"

        # 7. Quality Gate: High-risk task requires human approval
        # Create a high risk task
        high_risk_task_id = memory_db.kanban_repo.add_task(
            title="Deploy to Production Server",
            crew_id=crew_id,
            goal_id=actual_goal_id,
            node_type="WORKER",
            priority="critical",
            status="in_progress"
        )

        hr_res = client.post(f"/api/v1/crews/{crew_id}/tasks/{high_risk_task_id}/transition", json={
            "new_status": "review",
            "is_high_risk": True
        })
        assert hr_res.status_code == 200
        hr_data = hr_res.json()
        assert hr_data["approval_required"] is True
        assert hr_data["effective_status"] == "review"

        # Human calls /approve
        approve_res = client.post(f"/api/v1/crews/{crew_id}/tasks/{high_risk_task_id}/approve", json={
            "comment": "Human verified deployment scripts"
        })
        assert approve_res.status_code == 200
        assert approve_res.json()["task"]["status"] == "done"

        # 8. Check overall goal progress metric
        final_tasks_res = client.get(f"/api/v1/crews/{crew_id}/goals/{actual_goal_id}/tasks")
        assert final_tasks_res.status_code == 200
        final_data = final_tasks_res.json()
        assert final_data["completed_tasks"] >= 3
        assert final_data["progress_percentage"] > 0

        # 9. Test Macro View vs Micro View (Multi-Goal Team Support)
        # Create a Second Executive Goal on the same Crew
        goal2_res = client.post(f"/api/v1/crews/{crew_id}/goals", json={
            "title": "Triển khai Rate Limiting Shield",
            "raw_prompt": "Xây dựng middleware rate limiting bảo vệ API"
        })
        assert goal2_res.status_code == 200
        goal2_id = goal2_res.json()["id"]

        # Decompose Goal 2
        decomp2_res = client.post(f"/api/v1/crews/{crew_id}/goals/{goal2_id}/tasks/decompose", json={})
        assert decomp2_res.status_code == 200
        assert decomp2_res.json()["created_count"] >= 3

        # Test Macro View via /api/v1/crews/{crew_id}/tasks
        macro_res = client.get(f"/api/v1/crews/{crew_id}/tasks")
        assert macro_res.status_code == 200
        macro_data = macro_res.json()
        assert macro_data["goal_id"] == "all"
        assert macro_data["total_tasks"] > final_data["total_tasks"], "Macro view should aggregate tasks across all goals"
        assert len(macro_data["goal_summaries"]) >= 2, "Goal summaries must report metrics for all goals"

        # Verify every task has goal_title populated
        for t in macro_data["tasks"]:
            assert "goal_title" in t and t["goal_title"] is not None

        # Test Macro View alias /goals/all/tasks
        all_alias_res = client.get(f"/api/v1/crews/{crew_id}/goals/all/tasks")
        assert all_alias_res.status_code == 200
        all_alias_data = all_alias_res.json()
        assert all_alias_data["total_tasks"] == macro_data["total_tasks"]

        # 10. Edge Case: Decompose on 'all' should return HTTP 400 validation error
        invalid_decomp = client.post(f"/api/v1/crews/{crew_id}/goals/all/tasks/decompose", json={})
        assert invalid_decomp.status_code == 400
        assert "chọn một mục tiêu cụ thể" in invalid_decomp.text

        # 11. Test Autonomous Goal Execution Endpoint (/goals/{goal_id}/execute)
        exec_res = client.post(f"/api/v1/crews/{crew_id}/goals/{goal2_id}/execute", json={})
        assert exec_res.status_code == 200
        exec_data = exec_res.json()
        assert exec_data["status"] == "executing"
        assert exec_data["goal_id"] == goal2_id

        # 12. Test Single Task Execution Endpoint (/tasks/{task_id}/run)
        first_task = macro_data["tasks"][0]
        run_res = client.post(f"/api/v1/crews/{crew_id}/tasks/{first_task['id']}/run")
        assert run_res.status_code == 200
        assert run_res.json()["status"] == "started"
    finally:
        # Teardown: Clean up ephemeral test crew so it never pollutes the database
        conn = memory_db.get_connection()
        try:
            cur = conn.cursor()
            cur.execute("DELETE FROM crew_members WHERE crew_id = ?", (crew_id,))
            cur.execute("DELETE FROM kanban_tasks WHERE crew_id = ?", (crew_id,))
            cur.execute("DELETE FROM crew_goals WHERE crew_id = ?", (crew_id,))
            cur.execute("DELETE FROM team_messages WHERE crew_id = ?", (crew_id,))
            cur.execute("DELETE FROM action_approvals WHERE crew_id = ?", (crew_id,))
            cur.execute("DELETE FROM workflows WHERE crew_id = ?", (crew_id,))
            cur.execute("DELETE FROM crews WHERE id = ?", (crew_id,))
            conn.commit()
        finally:
            conn.close()
        # Clean up ephemeral workspace folder if created
        import shutil
        shutil.rmtree(f"workspaces/{crew_id}", ignore_errors=True)

if __name__ == "__main__":
    conn = memory_db.get_connection()
    try:
        from src.database.migrations.schema import init_all_tables
        init_all_tables(conn)
    finally:
        conn.close()
    test_unified_crew_kanban_lifecycle()
    print("ALL TESTS PASSED SUCCESSFULLY!")

