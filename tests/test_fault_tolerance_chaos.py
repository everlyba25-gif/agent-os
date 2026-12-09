import time
from datetime import datetime, timedelta, timezone
import pytest

from src.api.llm import (
    is_provider_cooling_down,
    mark_provider_failed,
    clear_provider_cooldowns,
    provider_cooldowns,
    COOLDOWN_DURATION,
)
from src.agents.orchestrator import recover_stale_running_tasks


@pytest.fixture(autouse=True)
def clean_circuit_breaker():
    """Ensure circuit breaker cooldowns are reset before and after each test."""
    clear_provider_cooldowns()
    yield
    clear_provider_cooldowns()


def test_circuit_breaker_mark_failed_and_cooldown():
    """Verifies standard provider failure triggers the expected cooldown period."""
    assert not is_provider_cooling_down(0)
    assert not is_provider_cooling_down(1)

    # Mark provider 0 as failed
    mark_provider_failed(0, Exception("500 Internal Server Error"))

    # Provider 0 should be cooling down, provider 1 should remain unaffected
    assert is_provider_cooling_down(0)
    assert not is_provider_cooling_down(1)

    # Verify expiration timestamp is within expected window (~300 seconds)
    exp_time = provider_cooldowns[0]
    now = time.time()
    assert now < exp_time <= now + COOLDOWN_DURATION + 2


def test_circuit_breaker_ignores_cancellations():
    """Client disconnects or user cancellations should NOT trigger provider cooldown."""
    mark_provider_failed(0, Exception("client disconnected"))
    assert not is_provider_cooling_down(0)

    mark_provider_failed(0, Exception("Request cancelled_by_user"))
    assert not is_provider_cooling_down(0)

    import asyncio
    mark_provider_failed(0, asyncio.CancelledError())
    assert not is_provider_cooling_down(0)


def test_circuit_breaker_extended_auth_failure_cooldown():
    """Auth failures (401, invalid_api_key) should trigger an extended 30-day cooldown."""
    mark_provider_failed(2, Exception("401 Unauthorized: invalid_api_key"))
    assert is_provider_cooling_down(2)

    now = time.time()
    # 30 days is 86400 * 30 = 2,592,000s
    assert provider_cooldowns[2] > now + (86400 * 25)


def test_circuit_breaker_expiry_and_clear():
    """Verifies that expired cooldowns are cleaned up and clear_provider_cooldowns resets state."""
    # Simulate an expired cooldown
    provider_cooldowns[5] = time.time() - 50
    assert not is_provider_cooling_down(5)
    assert 5 not in provider_cooldowns

    # Add active cooldown and clear
    mark_provider_failed(6, Exception("Connection reset"))
    assert 6 in provider_cooldowns
    clear_provider_cooldowns()
    assert len(provider_cooldowns) == 0
    assert not is_provider_cooling_down(6)


def test_recover_stale_running_tasks_force_all(isolate_db):
    """Simulates startup recovery where all orphaned 'running' tasks are reset to 'ready'."""
    db = isolate_db
    with db.connection_scope() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO kanban_tasks (title, description, status, execution_id, locked_at) VALUES (?, ?, ?, ?, ?)",
            ("Zombie Task 1", "Crash orphan", "running", "exec_orphan_1", datetime.now(timezone.utc).isoformat())
        )
        task_id_1 = cursor.lastrowid
        cursor.execute(
            "INSERT INTO kanban_tasks (title, description, status, execution_id, locked_at) VALUES (?, ?, ?, ?, ?)",
            ("Zombie Task 2", "Crash orphan", "running", "exec_orphan_2", datetime.now(timezone.utc).isoformat())
        )
        task_id_2 = cursor.lastrowid

    try:
        # Run startup force_all recovery
        recovered = recover_stale_running_tasks(force_all=True)
        assert recovered >= 2

        with db.connection_scope() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT status, execution_id, locked_at FROM kanban_tasks WHERE id IN (?, ?)", (task_id_1, task_id_2))
            rows = cursor.fetchall()
            for status, exec_id, locked_at in rows:
                assert status == "ready"
                assert exec_id is None
                assert locked_at is None
    finally:
        with db.connection_scope() as conn:
            conn.execute("DELETE FROM kanban_tasks WHERE id IN (?, ?)", (task_id_1, task_id_2))


def test_recover_stale_running_tasks_timed_threshold(isolate_db):
    """Verifies timed recovery only resets tasks that exceed timeout_seconds."""
    db = isolate_db
    now = datetime.now(timezone.utc)
    old_time = (now - timedelta(minutes=15)).isoformat()
    fresh_time = now.isoformat()

    with db.connection_scope() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO kanban_tasks (title, description, status, execution_id, locked_at) VALUES (?, ?, ?, ?, ?)",
            ("Old Stale Task", "stale", "running", "exec_old", old_time)
        )
        stale_id = cursor.lastrowid
        cursor.execute(
            "INSERT INTO kanban_tasks (title, description, status, execution_id, locked_at) VALUES (?, ?, ?, ?, ?)",
            ("Active Fresh Task", "fresh", "running", "exec_fresh", fresh_time)
        )
        fresh_id = cursor.lastrowid

    try:
        # Timeout 300s (5m). Old task is 15m old (should reset), fresh task is 0m old (should remain running).
        recovered = recover_stale_running_tasks(force_all=False, timeout_seconds=300)
        assert recovered >= 1

        with db.connection_scope() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, status FROM kanban_tasks WHERE id IN (?, ?)", (stale_id, fresh_id))
            status_map = dict(cursor.fetchall())
            assert status_map[stale_id] == "ready"
            assert status_map[fresh_id] == "running"
    finally:
        with db.connection_scope() as conn:
            conn.execute("DELETE FROM kanban_tasks WHERE id IN (?, ?)", (stale_id, fresh_id))

