import os
import json
import time
import pytest
import asyncio
from datetime import datetime, timedelta

import src.memory.db as db_module
from src.agents.queue import task_event_queue, TaskEvent, TaskEventType
from src.api.kanban import (
    unblock_downstream_tasks,
    get_task_checklist,
    save_task_checklist,
    slugify_name,
    instantiate_pattern_tasks
)
from src.api.kanban.projects import create_kanban_project_api
from src.api.kanban.artifacts import read_agent_file
from src.agents.orchestrator import recover_stale_running_tasks, _parse_datetime_safe


def test_sse_event_queue_registration_and_unregistration():
    """Verify that handlers can register and cleanly unregister to prevent memory leaks."""
    received = []

    def handler(evt: TaskEvent):
        received.append(evt)

    task_event_queue.register_handler(handler)
    
    # Publish event
    task_event_queue.publish(TaskEvent(
        event_type=TaskEventType.TASK_STATUS_CHANGED,
        task_id=101,
        payload={"status": "running"}
    ))
    time.sleep(0.05)
    assert len(received) >= 1

    # Unregister handler
    task_event_queue.unregister_handler(handler)
    initial_count = len(received)

    # Publish another event - should NOT be delivered to unregistered handler
    task_event_queue.publish(TaskEvent(
        event_type=TaskEventType.TASK_STATUS_CHANGED,
        task_id=101,
        payload={"status": "done"}
    ))
    time.sleep(0.05)
    assert len(received) == initial_count


def test_unblock_downstream_fan_in_join_all():
    """Verify JOIN_ALL barrier logic: downstream only unblocks when ALL upstream tasks finish."""
    conn = db_module.memory_db.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO kanban_projects (name, category) VALUES ('FanIn Test', 'company')")
        pid = cursor.lastrowid

        # Create two parallel upstream tasks
        cursor.execute(
            "INSERT INTO kanban_tasks (title, project_id, status) VALUES ('Branch A', ?, 'todo')",
            (pid,)
        )
        task_a = cursor.lastrowid

        cursor.execute(
            "INSERT INTO kanban_tasks (title, project_id, status) VALUES ('Branch B', ?, 'todo')",
            (pid,)
        )
        task_b = cursor.lastrowid

        # Create downstream task blocked by BOTH task_a and task_b
        cursor.execute(
            "INSERT INTO kanban_tasks (title, project_id, status, blocked_by_task_ids) VALUES ('Barrier Join', ?, 'blocked', ?)",
            (pid, json.dumps([task_a, task_b]))
        )
        task_join = cursor.lastrowid
        conn.commit()
    finally:
        conn.close()

    # Step 1: Finish task_a only -> task_join should NOT be unblocked yet
    unblocked = unblock_downstream_tasks(task_a, project_id=pid)
    assert task_join not in unblocked

    conn = db_module.memory_db.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT status, blocked_by_task_ids FROM kanban_tasks WHERE id = ?", (task_join,))
        status, remaining = cursor.fetchone()
        assert status == 'blocked'
        assert json.loads(remaining) == [task_b]
    finally:
        conn.close()

    # Step 2: Finish task_b -> task_join now unblocks and becomes 'ready'
    unblocked = unblock_downstream_tasks(task_b, project_id=pid)
    assert task_join in unblocked

    conn = db_module.memory_db.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT status, blocked_by_task_ids FROM kanban_tasks WHERE id = ?", (task_join,))
        status, remaining = cursor.fetchone()
        assert status == 'ready'
        assert json.loads(remaining) == []
    finally:
        conn.close()


def test_parse_datetime_safe_multi_format():
    """Verify safe parsing of ISO, SQLite standard, and timestamp formats."""
    # 1. ISO format with 'T' and microseconds
    dt_iso = _parse_datetime_safe("2026-09-03T12:00:00.123456")
    assert dt_iso is not None and dt_iso.year == 2026

    # 2. SQLite format with space
    dt_sqlite = _parse_datetime_safe("2026-09-03 12:00:00")
    assert dt_sqlite is not None and dt_sqlite.month == 9

    # 3. Numeric timestamp
    now_ts = time.time()
    dt_ts = _parse_datetime_safe(str(now_ts))
    assert dt_ts is not None

    # 4. Invalid input
    assert _parse_datetime_safe("invalid-date") is None
    assert _parse_datetime_safe(None) is None


def test_recover_stale_running_tasks():
    """Verify zombie tasks stuck in 'running' for > 30 mins are reset to 'ready'."""
    conn = db_module.memory_db.get_connection()
    try:
        cursor = conn.cursor()
        # Insert a stale task updated 45 minutes ago in ISO format
        stale_time = (datetime.now() - timedelta(minutes=45)).isoformat()
        cursor.execute(
            "INSERT INTO kanban_tasks (title, status, updated_at) VALUES ('Stale Task', 'running', ?)",
            (stale_time,)
        )
        stale_id = cursor.lastrowid
        conn.commit()
    finally:
        conn.close()

    recovered_count = recover_stale_running_tasks(timeout_minutes=30)
    assert recovered_count >= 1

    conn = db_module.memory_db.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT status FROM kanban_tasks WHERE id = ?", (stale_id,))
        new_status = cursor.fetchone()[0]
        assert new_status == 'ready'
    finally:
        conn.close()


@pytest.mark.anyio
async def test_create_project_sqlite_fallback():
    """Verify project creation falls back gracefully to SQLite when Poledoc is unavailable."""
    result = await create_kanban_project_api({
        "name": "Fallback Test Project",
        "description": "Testing resilient DB write",
        "category": "personal"
    })
    assert "id" in result
    assert result["name"] == "Fallback Test Project"
    assert result["category"] == "personal"

    conn = db_module.memory_db.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT name, category FROM kanban_projects WHERE id = ?", (result["id"],))
        row = cursor.fetchone()
        assert row is not None
        assert row[0] == "Fallback Test Project"
        assert row[1] == "personal"
    finally:
        conn.close()


def test_task_checklist_helpers():
    """Verify checklist persistence and JSON serialization."""
    conn = db_module.memory_db.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO kanban_tasks (title, status) VALUES ('Checklist Task', 'todo')")
        tid = cursor.lastrowid
        conn.commit()
    finally:
        conn.close()

    items = [{"text": "Item 1", "done": False}, {"text": "Item 2", "done": True}]
    save_task_checklist(tid, items)
    loaded = get_task_checklist(tid)
    assert len(loaded) == 2
    assert loaded[0]["text"] == "Item 1"
    assert loaded[1]["done"] is True
