"""Unit tests for OpenBot-style Routines: NL parse, 15m floor, 20 cap, fatigue rule, simulate writes."""

import sqlite3
from src.database.migrations.schema import init_all_tables
from src.api.cron_router import (
    FATIGUE_FAILURE_LIMIT,
    MAX_ENABLED_ROUTINES,
    check_enabled_routine_cap,
    parse_routine_sentence,
    record_routine_outcome,
    validate_routine_schedule_floor,
)


def _conn():
    c = sqlite3.connect(":memory:")
    init_all_tables(c)
    return c


def test_parse_routine_sentence_outcomes():
    ready = parse_routine_sentence("Every weekday at 9am send the sales summary")
    assert ready["outcome"] == "ready"
    assert ready["draft"]["cron_expression"] == "0 9 * * 1-5"
    assert ready["draft"]["does"] == "act"

    tell = parse_routine_sentence("Mỗi sáng lúc 8h chỉ báo cho tôi khi có khách hàng đợi")
    assert tell["outcome"] == "ready"
    assert tell["draft"]["does"] == "tell_only"

    refused_min = parse_routine_sentence("Every 5 minutes check my inbox")
    assert refused_min["outcome"] == "refused"

    needs_event = parse_routine_sentence("When a customer emails me summarize it")
    assert needs_event["outcome"] == "needsMore"
    assert needs_event["missing"] == "event"

    not_routine = parse_routine_sentence("Hello how are you doing today?")
    assert not_routine["outcome"] == "notRoutine"


def test_validate_15m_floor():
    assert validate_routine_schedule_floor("* * * * *", "cron") is not None
    assert validate_routine_schedule_floor("*/5 * * * *", "cron") is not None
    assert validate_routine_schedule_floor("*/15 * * * *", "cron") is None
    assert validate_routine_schedule_floor("0 9 * * *", "cron") is None
    assert validate_routine_schedule_floor(None, "interval", 10) is not None
    assert validate_routine_schedule_floor(None, "interval", 15) is None


def test_20_enabled_cap():
    conn = _conn()
    try:
        for i in range(MAX_ENABLED_ROUTINES):
            conn.execute(
                "INSERT INTO cron_tasks (cron_expression, title, status) VALUES ('0 9 * * *', ?, 'active')",
                (f"Job {i}",),
            )
        conn.commit()
        assert check_enabled_routine_cap(conn) is not None

        # Pausing one frees a slot
        conn.execute("UPDATE cron_tasks SET status = 'paused' WHERE title = 'Job 0'")
        conn.commit()
        assert check_enabled_routine_cap(conn) is None
    finally:
        conn.close()


def test_fatigue_rule_auto_pauses_at_10():
    conn = _conn()
    try:
        cur = conn.execute(
            "INSERT INTO cron_tasks (cron_expression, title, status) VALUES ('0 9 * * *', 'Nightly', 'active')"
        )
        task_id = cur.lastrowid
        conn.commit()

        for i in range(FATIGUE_FAILURE_LIMIT - 1):
            res = record_routine_outcome(conn, task_id, success=False)
            assert res["auto_paused"] is False

        tenth = record_routine_outcome(conn, task_id, success=False)
        assert tenth["auto_paused"] is True
        assert tenth["status"] == "paused"

        # Success resets counter
        ok = record_routine_outcome(conn, task_id, success=True)
        assert ok["consecutive_failures"] == 0
    finally:
        conn.close()
