import pytest
import uuid
from src.memory.db import memory_db

def test_voice_calls_crud(isolate_db):
    call_id = f"call_{uuid.uuid4().hex[:8]}"
    session_id = "test_voice_session_001"
    agent_id = "emp_developer"

    # 1. Create Call
    call = isolate_db.create_voice_call(call_id, session_id, agent_id)
    assert call["id"] == call_id
    assert call["status"] == "initiated"
    assert call["agent_id"] == agent_id

    # 2. Update to active
    updated = isolate_db.update_voice_call_status(call_id, "active")
    assert updated["status"] == "active"

    # 3. Update to ended with duration & transcript
    ended = isolate_db.update_voice_call_status(
        call_id=call_id,
        status="ended",
        duration_seconds=125,
        transcript="User: Xin chào\nAI: Chào bạn, tôi có thể giúp gì?",
    )
    assert ended["status"] == "ended"
    assert ended["duration_seconds"] == 125
    assert "Xin chào" in ended["transcript"]

    # 4. Save and Get Receipt
    receipt_id = f"rcpt_{uuid.uuid4().hex[:8]}"
    receipt = isolate_db.save_voice_call_receipt(
        receipt_id=receipt_id,
        call_id=call_id,
        session_id=session_id,
        agent_id=agent_id,
        duration_seconds=125,
        summary="Thảo luận về tính năng WebRTC Realtime Voice",
        confirmed_decisions=["Triển khai WebRTC audio", "Giới hạn 6 compute turns"],
        action_items=[{"task": "Viết tests", "assignee": "emp_developer"}]
    )
    assert receipt["call_id"] == call_id
    assert len(receipt["confirmed_decisions"]) == 2
    assert receipt["confirmed_decisions"][0] == "Triển khai WebRTC audio"
    assert len(receipt["action_items"]) == 1

    fetched_receipt = isolate_db.get_voice_call_receipt(call_id)
    assert fetched_receipt is not None
    assert fetched_receipt["summary"] == "Thảo luận về tính năng WebRTC Realtime Voice"

    # 5. List voice calls
    calls = isolate_db.list_voice_calls(session_id=session_id)
    assert len(calls) >= 1
    assert any(c["id"] == call_id for c in calls)

def test_agent_compute_permissions_crud(isolate_db):
    agent_id = "emp_researcher"

    # Default permissions
    default_perms = isolate_db.get_agent_compute_permissions(agent_id)
    assert default_perms["enabled"] is True
    assert default_perms["allow_browser"] is True
    assert default_perms["allow_files"] is True
    assert default_perms["allow_shell"] is False

    # Update permissions (e.g. grant shell)
    updated = isolate_db.set_agent_compute_permissions(
        agent_id=agent_id,
        enabled=True,
        allow_browser=True,
        allow_files=True,
        allow_shell=True
    )
    assert updated["allow_shell"] is True

    fetched = isolate_db.get_agent_compute_permissions(agent_id)
    assert fetched["allow_shell"] is True
