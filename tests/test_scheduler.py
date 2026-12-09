"""Tests for src.agents.scheduler."""

from unittest.mock import MagicMock

import pytest

import src.agents.scheduler as scheduler
from src.agents.scheduler import load_cron_tasks, start_scheduler, _execute_cron_job


def test_load_cron_tasks_adds_job(memory_db_path, reset_scheduler, monkeypatch):
    fake = MagicMock()
    fake.get_jobs.return_value = []
    fake.get_job.return_value = None
    monkeypatch.setattr(scheduler, "_scheduler", fake)
    monkeypatch.setattr(scheduler, "memory_db", memory_db_path)

    monkeypatch.setattr(
        memory_db_path, "get_all_cron_tasks",
        lambda: [{
            "id": 1, "cron_expression": "0 9 * * *", "title": "t",
            "status": "active", "description": "", "script_path": None,
            "skills": None, "deliver_to": "Local"
        }]
    )

    load_cron_tasks()
    assert fake.add_job.called


def test_start_scheduler(monkeypatch, reset_scheduler):
    fake_scheduler_instance = MagicMock()
    fake_class = MagicMock(return_value=fake_scheduler_instance)
    monkeypatch.setattr(scheduler, "BackgroundScheduler", fake_class)

    start_scheduler()

    assert scheduler._scheduler is not None
    assert fake_scheduler_instance.start.called
    scheduler._scheduler = None


def test_start_scheduler_idempotent(monkeypatch, reset_scheduler):
    fake_scheduler_instance = MagicMock()
    fake_class = MagicMock(return_value=fake_scheduler_instance)
    monkeypatch.setattr(scheduler, "BackgroundScheduler", fake_class)

    start_scheduler()
    instance_after_first = scheduler._scheduler
    start_scheduler()
    assert scheduler._scheduler is instance_after_first
    scheduler._scheduler = None


def test_execute_cron_job_local(memory_db_path, fake_llm, fake_executor, monkeypatch):
    calls = {}
    monkeypatch.setattr(scheduler, "memory_db", memory_db_path)

    monkeypatch.setattr(memory_db_path, "add_cron_run",
                        lambda *a, **k: calls.setdefault("add", True))
    monkeypatch.setattr(memory_db_path, "append_cron_run_log", lambda *a, **k: None)
    monkeypatch.setattr(memory_db_path, "update_cron_run_status",
                        lambda *a, **k: calls.setdefault("status", a[1] if len(a) > 1 else k.get("status")))

    # Prevent writing to real ./temp/ directory during tests
    import glob as _glob
    monkeypatch.setattr(_glob, "glob", lambda *a, **k: [])  # No subfolder files
    monkeypatch.setattr("builtins.open", lambda *a, **k: type('FakeFile', (), {
        '__enter__': lambda s: s, '__exit__': lambda s, *a: None, 'write': lambda s, v: None, 'read': lambda s: ""
    })())
    monkeypatch.setattr("os.makedirs", lambda *a, **k: None)

    _execute_cron_job(
        task_id=99, title="Job", description="do it",
        script_path=None, skills=None, deliver_to="Local"
    )

    assert calls.get("status") == "success"


def test_execute_cron_job_with_skills(memory_db_path, fake_llm, fake_executor, monkeypatch):
    calls = {}
    monkeypatch.setattr(scheduler, "memory_db", memory_db_path)
    monkeypatch.setattr(memory_db_path, "add_cron_run", lambda *a, **k: None)
    monkeypatch.setattr(memory_db_path, "append_cron_run_log", lambda *a, **k: None)
    monkeypatch.setattr(memory_db_path, "update_cron_run_status",
                        lambda *a, **k: calls.setdefault("status", a[1] if len(a) > 1 else None))

    # Prevent writing to real ./temp/ directory during tests
    import glob as _glob
    monkeypatch.setattr(_glob, "glob", lambda *a, **k: [])
    monkeypatch.setattr("builtins.open", lambda *a, **k: type('FakeFile', (), {
        '__enter__': lambda s: s, '__exit__': lambda s, *a: None, 'write': lambda s, v: None, 'read': lambda s: ""
    })())
    monkeypatch.setattr("os.makedirs", lambda *a, **k: None)

    from src.skills.manager import skill_manager
    monkeypatch.setattr(skill_manager, "read_skill", lambda name: "skill body")

    _execute_cron_job(
        task_id=100, title="Job", description="d",
        script_path=None, skills="foo", deliver_to="Local"
    )
    assert calls.get("status") == "success"


def test_execute_cron_job_no_agent(memory_db_path, monkeypatch, tmp_path):
    calls = {}
    monkeypatch.setattr(scheduler, "memory_db", memory_db_path)
    monkeypatch.setattr(memory_db_path, "add_cron_run", lambda *a, **k: None)
    monkeypatch.setattr(memory_db_path, "append_cron_run_log", lambda *a, **k: None)
    monkeypatch.setattr(memory_db_path, "update_cron_run_status",
                        lambda *a, **k: calls.setdefault("status", a[1] if len(a) > 1 else None))

    script_file = tmp_path / "test_script.py"
    script_file.write_text("print('Hello from script!')")

    _execute_cron_job(
        task_id=101, title="NoAgent Job", description="script only",
        script_path=str(script_file), skills=None, deliver_to="Local",
        no_agent=True
    )
    assert calls.get("status") == "success"


def test_execute_cron_job_dedup_lock(memory_db_path, monkeypatch):
    monkeypatch.setattr(scheduler, "memory_db", memory_db_path)
    # Simulate job already running
    scheduler._running_job_ids.add(999)
    try:
        calls = []
        monkeypatch.setattr(memory_db_path, "add_cron_run", lambda *a, **k: calls.append("added"))
        _execute_cron_job(task_id=999, title="Dup Job", description="")
        # Should have skipped execution
        assert len(calls) == 0
    finally:
        scheduler._running_job_ids.discard(999)


def test_parse_schedule_trigger():
    from src.agents.scheduler import parse_schedule_trigger

    # Interval
    t_int, kw_int = parse_schedule_trigger({"schedule_kind": "interval", "schedule_interval_minutes": 15})
    assert t_int == "interval"
    assert kw_int == {"minutes": 15}

    # Natural every Xh
    t_every, kw_every = parse_schedule_trigger({"cron_expression": "every 2h"})
    assert t_every == "interval"
    assert kw_every == {"minutes": 120}

    # Once
    t_once, kw_once = parse_schedule_trigger({"schedule_kind": "once", "schedule_run_at": "2026-09-01T10:00:00"})
    assert t_once == "date"
    assert kw_once == {"run_date": "2026-09-01T10:00:00"}

    # Standard Cron
    t_cron, kw_cron = parse_schedule_trigger({"cron_expression": "0 9 * * *"})
    assert t_cron == "cron"


def test_increment_cron_task_runs_auto_disable(memory_db_path):
    task_id = memory_db_path.add_cron_task(
        cron_expression="0 9 * * *",
        title="Limited Run Job",
        max_runs=2
    )

    t1 = memory_db_path.increment_cron_task_runs(task_id)
    assert t1['run_count'] == 1
    assert t1['status'] == 'active'

    t2 = memory_db_path.increment_cron_task_runs(task_id)
    assert t2['run_count'] == 2
    assert t2['status'] == 'disabled'


def test_recover_zombie_runs(memory_db_path):
    task_id = memory_db_path.add_cron_task(
        cron_expression="0 9 * * *",
        title="Zombie Test Job"
    )
    memory_db_path.add_cron_run("run_zombie_1", task_id, "running")
    # Timeout 0 will treat all running runs as zombie
    recovered = memory_db_path.recover_zombie_runs(timeout_seconds=0)
    assert recovered >= 1

    runs = memory_db_path.get_cron_runs(cron_task_id=task_id)
    target = next((r for r in runs if r['id'] == "run_zombie_1"), None)
    assert target is not None
    assert target['status'] == 'error'


def test_cron_resolve_execution_config_no_leak(memory_db_path):
    # Set a dummy active profile in Chat (e.g. max_iterations = 99)
    conn = memory_db_path.get_connection()
    c = conn.cursor()
    c.execute("""
        INSERT INTO agent_profiles (name, provider, model, is_active, max_iterations)
        VALUES ('chat_writer', 'OpenRouter', 'gpt-4', 1, 99)
    """)
    conn.commit()
    conn.close()

    # Cron resolving without custom profile should NOT get 99
    cfg = memory_db_path.resolve_execution_config("cron")
    assert cfg["max_iterations"] != 99

    cfg_none = memory_db_path.resolve_execution_config(None)
    assert cfg_none["max_iterations"] != 99


def test_cron_temp_path_isolation():
    from src.agents.harness import _enforce_temp_path, execution_subfolder

    token = execution_subfolder.set("crons/cron_1")
    try:
        # File path passed simply
        p1 = _enforce_temp_path("report.md")
        assert "temp/crons/cron_1/report.md" in p1.replace("\\", "/")

        # Even if agent erroneously prefixes chats/book-writer
        p2 = _enforce_temp_path("temp/chats/book-writer/report.md")
        assert "temp/crons/cron_1/report.md" in p2.replace("\\", "/")

        # Or duplicated crons
        p3 = _enforce_temp_path("temp/crons/cron_1/report.md")
        assert "temp/crons/cron_1/report.md" in p3.replace("\\", "/")
    finally:
        execution_subfolder.reset(token)


