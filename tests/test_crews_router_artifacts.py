import pytest
from httpx import AsyncClient, ASGITransport
from src.api.main import app
from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager

@pytest.mark.anyio
async def test_get_goal_files_categorized(tmp_path):
    mgr = GoalWorkspaceManager()
    crew_id = "crew_research"
    goal_id = "goal_cat_api_test"
    mgr.write_artifact(crew_id, goal_id, "final_report.md", "# Final Report")
    mgr.write_artifact(crew_id, goal_id, "market_survey.md", "# Survey")
    mgr.write_artifact(crew_id, goal_id, "review_report.md", "# Review")
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get(f"/api/v1/crews/{crew_id}/goals/{goal_id}/files")
        assert resp.status_code == 200
        data = resp.json()
        assert "primary_file" in data
        assert data["primary_file"]["name"] == "final_report.md"
        assert len(data["supporting_files"]) >= 1
        assert len(data["audit_files"]) >= 1
        assert "files" in data


@pytest.mark.anyio
async def test_get_crew_goal_tasks_genuine_progress():
    from src.memory.db import memory_db
    crew_id = "crew_research"
    goal_id = "goal_test_progress_gen"
    memory_db.kanban_repo.add_task("Task 1", crew_id=crew_id, goal_id=goal_id, status="in_progress")
    memory_db.kanban_repo.add_task("Task 2", crew_id=crew_id, goal_id=goal_id, status="todo")
    memory_db.kanban_repo.add_task("Task 3", crew_id=crew_id, goal_id=goal_id, status="todo")
    memory_db.kanban_repo.add_task("Task 4", crew_id=crew_id, goal_id=goal_id, status="todo")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get(f"/api/v1/crews/{crew_id}/goals/{goal_id}/tasks")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_tasks"] == 4
        assert data["completed_tasks"] == 0
        assert data["in_progress_tasks"] == 1
        # Genuine progress: must be 0%, not artificial 25% or 15%
        assert data["progress_percentage"] == 0

