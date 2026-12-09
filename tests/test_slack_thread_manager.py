import pytest
from src.memory.db import memory_db
from src.gateway.slack.thread_manager import SlackThreadManager, slack_thread_manager

def test_slack_thread_subscription_crud():
    mgr = SlackThreadManager(db=memory_db)
    channel_id = "C_TEST_001"
    thread_ts = "1728000000.123456"
    session_id = f"slack_{channel_id}_{thread_ts}"

    # 1. Not subscribed initially
    assert mgr.is_subscribed(channel_id, thread_ts) is False
    assert mgr.get_subscription(channel_id, thread_ts) is None

    # 2. Subscribe
    sub = mgr.subscribe(channel_id, thread_ts, session_id, assigned_employee="emp_developer")
    assert sub["channel_id"] == channel_id
    assert sub["thread_ts"] == thread_ts
    assert sub["session_id"] == session_id
    assert sub["assigned_employee"] == "emp_developer"

    # 3. Check is_subscribed
    assert mgr.is_subscribed(channel_id, thread_ts) is True
    assert mgr.get_subscription(channel_id, thread_ts) is not None

    # 4. Update existing subscription (e.g. employee change)
    sub2 = mgr.subscribe(channel_id, thread_ts, session_id, assigned_employee="emp_qa")
    assert sub2["assigned_employee"] == "emp_qa"

    # 5. Unsubscribe
    res = mgr.unsubscribe(channel_id, thread_ts)
    assert res is True
    assert mgr.is_subscribed(channel_id, thread_ts) is False
    assert mgr.get_subscription(channel_id, thread_ts) is None
