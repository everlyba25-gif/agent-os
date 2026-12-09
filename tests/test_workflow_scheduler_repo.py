import pytest
import sqlite3
import json
from src.database.connection import DatabaseConnectionManager
from src.repositories.automation_repo import AutomationRepository


@pytest.fixture
def repo(tmp_path):
    db_file = str(tmp_path / "test_workflows.db")
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE workflows (
            id TEXT PRIMARY KEY,
            crew_id TEXT UNIQUE,
            name TEXT,
            tasks TEXT,
            edges TEXT,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('''
        INSERT INTO workflows (id, crew_id, name, tasks, edges)
        VALUES ('wf-1', 'daily-briefing', 'Daily Briefing', '[]', '[]')
    ''')
    conn.commit()
    conn.close()

    conn_mgr = DatabaseConnectionManager(db_path=db_file)
    r = AutomationRepository(conn_mgr)
    return r


def test_ensure_columns_and_update_schedule(repo):
    repo.ensure_workflow_schedule_columns()

    success = repo.update_workflow_schedule(
        crew_id="daily-briefing",
        trigger_type="schedule",
        cron_expression="0 7 * * *",
        schedule_status="active",
        deliver_to="space",
        delivery_target="space_default",
        schedule_kind="cron",
        schedule_interval_minutes=None,
    )
    assert success is True

    scheduled = repo.get_scheduled_workflows()
    assert len(scheduled) == 1
    wf = scheduled[0]
    assert wf["crew_id"] == "daily-briefing"
    assert wf["trigger_type"] == "schedule"
    assert wf["cron_expression"] == "0 7 * * *"
    assert wf["schedule_status"] == "active"
    assert wf["deliver_to"] == "space"


def test_toggle_schedule_status(repo):
    repo.ensure_workflow_schedule_columns()
    repo.update_workflow_schedule(
        crew_id="daily-briefing",
        trigger_type="schedule",
        cron_expression="0 7 * * *",
        schedule_status="active",
    )

    toggled = repo.toggle_workflow_schedule("daily-briefing", "paused")
    assert toggled is True

    wf = repo.get_workflow("daily-briefing")
    assert wf["schedule_status"] == "paused"


def test_update_workflow_next_run(repo):
    repo.ensure_workflow_schedule_columns()
    updated = repo.update_workflow_next_run(
        crew_id="daily-briefing",
        next_run_at="2026-10-14T07:00:00Z",
        last_run_at="2026-10-13T07:00:00Z"
    )
    assert updated is True

    wf = repo.get_workflow("daily-briefing")
    assert wf["next_run_at"] == "2026-10-14T07:00:00Z"
    assert wf["last_run_at"] == "2026-10-13T07:00:00Z"
