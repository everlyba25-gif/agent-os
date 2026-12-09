import pytest
from src.database.connection import DatabaseConnectionManager
from src.repositories.kanban_repo import KanbanRepository

def test_kanban_repo_projects_and_tasks(tmp_path):
    mgr = DatabaseConnectionManager(str(tmp_path / "kanban.db"))
    repo = KanbanRepository(mgr)
    repo.init_schema()

    proj = repo.create_project(name="AgentOS Refactoring", description="Refactoring plan")
    proj_id = proj["id"]

    task = repo.create_task(project_id=proj_id, title="Implement Repositories", description="Task 3", status="todo")
    assert task["title"] == "Implement Repositories"
    task_id = task["id"]

    repo.update_task_status(task_id, status="done")
    updated = repo.get_task(task_id)
    assert updated["status"] == "done"

    assert repo.delete_task(task_id) is True
