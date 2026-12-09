import pytest
from src.database.connection import DatabaseConnectionManager
from src.repositories.automation_repo import AutomationRepository

def test_automation_repo_cron_and_workflows(tmp_path):
    mgr = DatabaseConnectionManager(str(tmp_path / "automations.db"))
    repo = AutomationRepository(mgr)
    repo.init_schema()

    cron = repo.save_cron_task({"name": "Morning Summary", "cron_expression": "0 9 * * *", "action": "summarize"})
    cron_id = cron["id"]

    repo.record_cron_run(cron_task_id=cron_id, status="success", result="Completed 5 items")
    runs = repo.get_cron_runs(cron_id)
    assert len(runs) == 1
    assert runs[0]["status"] == "success"

    wf = repo.save_workflow({"id": "wf-1", "name": "News Pipeline", "steps": []})
    assert wf["id"] == "wf-1"
    fetched_wf = repo.get_workflow("wf-1")
    assert fetched_wf["name"] == "News Pipeline"
