import os
import pytest
from src.agents.heartbeat_daemon import HeartbeatDaemon

def test_heartbeat_daemon_employee_not_found(isolate_db):
    daemon = HeartbeatDaemon(interval_seconds=1)
    status = daemon.tick_employee("non_existent_emp")
    assert status["state"] == "SKIPPED"
    assert "not found" in status["reason"].lower()

def test_heartbeat_daemon_idle_when_no_tasks(isolate_db):
    daemon = HeartbeatDaemon(interval_seconds=1)
    status = daemon.tick_employee("emp_developer")
    assert status["state"] == "IDLE"
    assert status["employee_id"] == "emp_developer"

def test_heartbeat_daemon_executes_actionable_task(isolate_db):
    task_id = isolate_db.add_kanban_task(
        title="Fix high CPU usage in worker daemon",
        description="Daemon crashes after 1 hour due to CPU spin",
        assigned_agent="emp_developer"
    )
    daemon = HeartbeatDaemon(interval_seconds=1)
    status = daemon.tick_employee("emp_developer")
    assert status["state"] == "EXECUTED_TASK"
    assert status["task_id"] == task_id
    assert daemon.employee_states.get("emp_developer") == "BUSY"

def test_heartbeat_daemon_feature_flag(monkeypatch):
    daemon = HeartbeatDaemon()
    monkeypatch.setenv("ENABLE_ALWAYS_ON_DOTS", "true")
    assert daemon.is_enabled() is True
    monkeypatch.setenv("ENABLE_ALWAYS_ON_DOTS", "false")
    assert daemon.is_enabled() is False

def test_heartbeat_daemon_start_stop():
    daemon = HeartbeatDaemon(interval_seconds=1)
    assert daemon.running is False
    daemon.start()
    assert daemon.running is True
    daemon.stop()
    assert daemon.running is False
