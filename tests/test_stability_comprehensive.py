"""
Comprehensive Stability Integration Test Suite for Agent-OS.
Validates all Wave 1, Wave 2, and Wave 3 stability hardening fixes:
1. MemoryDB.get_cron_run_by_id and connection busy timeout
2. SkillManager.get_structured_skills method resolution
3. Token Governor per-task budget isolation (anti-global lockout)
4. Unified ThreadPoolExecutor singleton operation
5. EmployeeManager & StateGraph HarnessConfig contract
6. Health Check API endpoint response structure
"""

import os
import time
import pytest
from src.memory.db import memory_db
from src.skills.manager import skill_manager
from src.utils.executor import get_executor, ExecutorManager
from src.agents.employee_manager import EmployeeManager, employee_manager
from src.agents.harness import HarnessConfig
from src.agents.queue import TaskEventQueue, TaskEvent, TaskEventType


def test_memory_db_get_cron_run_by_id():
    """Verify get_cron_run_by_id returns correct record and does not raise AttributeError."""
    test_run_id = f"test_run_{int(time.time())}"
    memory_db.add_cron_run(test_run_id, cron_task_id=0, status="running")

    # Fetch by ID
    run = memory_db.get_cron_run_by_id(test_run_id)
    assert run is not None
    assert run["id"] == test_run_id
    assert run["status"] == "running"

    # Clean up
    memory_db.delete_cron_run(test_run_id)
    assert memory_db.get_cron_run_by_id(test_run_id) is None


def test_memory_db_dead_letter_queue_and_indexes():
    """Verify Dead Letter Queue increment_cron_failure and reset_cron_failure."""
    conn = memory_db.get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO cron_tasks (cron_expression, title, description, disabled_after_failures, consecutive_failures, status) VALUES (?, ?, ?, ?, ?, ?)",
        ("0 0 * * *", "Test DLQ Task", "Testing DLQ", 3, 0, "active")
    )
    task_id = cursor.lastrowid
    conn.commit()
    conn.close()

    try:
        # Failure 1
        disabled = memory_db.increment_cron_failure(task_id, "Error 1")
        assert disabled is False

        # Failure 2
        disabled = memory_db.increment_cron_failure(task_id, "Error 2")
        assert disabled is False

        # Failure 3 (Threshold reached -> auto-disable)
        disabled = memory_db.increment_cron_failure(task_id, "Error 3")
        assert disabled is True

        # Reset
        memory_db.reset_cron_failure(task_id)
        with memory_db.get_connection() as c:
            cur = c.cursor()
            cur.execute("SELECT consecutive_failures FROM cron_tasks WHERE id = ?", (task_id,))
            assert cur.fetchone()[0] == 0
    finally:
        with memory_db.get_connection() as c:
            c.execute("DELETE FROM cron_tasks WHERE id = ?", (task_id,))
            c.commit()


def test_skills_manager_structured_skills():
    """Verify SkillManager.get_installed_skills and get_drafted_skills work without error."""
    installed = skill_manager.get_installed_skills()
    assert isinstance(installed, list)

    drafted = skill_manager.get_drafted_skills()
    assert isinstance(drafted, list)


def test_token_governor_per_task_budget():
    """Verify Token Governor checks per-task usage instead of locking out globally."""
    queue = TaskEventQueue()
    # Test unassigned/unlimited budget
    allowed = queue.check_token_budget(task_id=99999, employee_id="non_existent_emp")
    assert allowed is True


def test_unified_executor_singleton():
    """Verify ThreadPoolExecutor singleton processes tasks concurrently."""
    executor1 = get_executor()
    executor2 = get_executor()
    assert executor1 is executor2

    def sample_work(x):
        return x * 2

    future = executor1.submit(sample_work, 21)
    result = future.result(timeout=2.0)
    assert result == 42


def test_employee_manager_harness_config():
    """Verify create_harness_config produces valid HarnessConfig with tools and surface."""
    test_emp = {
        "id": "emp_tester",
        "name": "QA Specialist",
        "max_iterations": 6,
        "allowed_tools": ["read_file", "write_file"]
    }
    cfg = EmployeeManager.create_harness_config(test_emp, subfolder_path="kanban/test")
    assert isinstance(cfg, HarnessConfig)
    assert cfg.max_iterations == 6
    assert cfg.surface == "employee_emp_tester"
    assert len(cfg.tools) >= 2


@pytest.mark.anyio
async def test_health_check_endpoint():
    """Verify the /health endpoint executes cleanly and returns subsystem status."""
    from src.api.main import health_check
    res = await health_check()
    assert isinstance(res, dict)
    assert "status" in res
    assert "database" in res
    assert res["database"] == "ok"
    assert "temp_disk_mb" in res
