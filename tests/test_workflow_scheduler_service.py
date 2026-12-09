import pytest
from unittest.mock import MagicMock, patch
from src.agents.crons.service import load_workflow_schedules


def test_load_workflow_schedules_registers_job():
    mock_sched = MagicMock()
    mock_sched.get_jobs.return_value = []
    mock_sched.get_job.return_value = None

    mock_db = MagicMock()
    mock_db.automation_repo.get_scheduled_workflows.return_value = [
        {
            "id": "wf-1",
            "crew_id": "daily-briefing",
            "name": "Daily Morning Briefing",
            "trigger_type": "schedule",
            "cron_expression": "0 7 * * *",
            "schedule_status": "active",
            "schedule_kind": "cron",
        }
    ]

    with patch("src.agents.crons.service._get_scheduler", return_value=mock_sched), \
         patch("src.agents.crons.service._get_db", return_value=mock_db), \
         patch("src.agents.crons.trigger.parse_schedule_trigger", return_value=("cron", {"hour": 7, "minute": 0})):
        
        load_workflow_schedules()

        mock_sched.add_job.assert_called_once()
        args, kwargs = mock_sched.add_job.call_args
        assert kwargs.get("id") == "wf_daily-briefing"
        assert args[1] == "cron"


def test_execute_scheduled_workflow_success_and_delivery():
    from src.agents.crons.executor import _execute_scheduled_workflow

    mock_wf = {
        "crew_id": "test-auto-wf",
        "name": "Auto Report",
        "tasks": '[{"id": "t1", "label": "Task 1"}]',
        "edges": '[]',
        "deliver_to": "slack",
        "delivery_target": "channel_alerts"
    }

    mock_db = MagicMock()
    mock_db.get_workflow.return_value = mock_wf

    with patch("src.memory.db.memory_db", mock_db), \
         patch("src.agents.workflows.engine.dispatch_workflow_layer", return_value={"status": "completed"}) as mock_dispatch, \
         patch("src.agents.crons.delivery._deliver_cron_result") as mock_deliver:

        _execute_scheduled_workflow("test-auto-wf")

        mock_dispatch.assert_called_once()
        mock_deliver.assert_called_once()
        args, kwargs = mock_deliver.call_args
        assert kwargs["deliver_to"] == "slack"
        mock_db.automation_repo.update_cron_run_status.assert_called_with(
            pytest.approx(mock_db.automation_repo.log_dag_run.call_args[1]["run_id"]),
            "success"
        )


def test_execute_scheduled_workflow_not_found():
    from src.agents.crons.executor import _execute_scheduled_workflow

    mock_db = MagicMock()
    mock_db.get_workflow.return_value = None

    with patch("src.memory.db.memory_db", mock_db), \
         patch("src.agents.workflows.engine.dispatch_workflow_layer") as mock_dispatch:

        _execute_scheduled_workflow("non-existent-wf")
        mock_dispatch.assert_not_called()

