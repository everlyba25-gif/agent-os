import json
import pytest
from src.api.chat.router import (
    ChatRequest,
    ProactiveNotificationEvent,
    push_proactive_notification,
    chat_stream_sse,
)
from src.api.chat.state_manager import agent_status


def test_chat_request_validation():
    req = ChatRequest(session_id="test_sess_01", message="Xin chào Default Agent")
    assert req.session_id == "test_sess_01"
    assert req.message == "Xin chào Default Agent"


def test_chat_request_empty_message():
    with pytest.raises(ValueError):
        ChatRequest(session_id="test_sess_01", message="   ")


def test_proactive_notification_event_schema():
    raw_data = {
        "type": "PROACTIVE_AGENT_NOTIFICATION",
        "content": "Workflow 'data_sync' đã hoàn thành các bước.",
        "actions": [
            {
                "action": "WORKFLOW_TRIGGERED",
                "crew_id": "software_crew",
                "run_id": "run_abc_123"
            }
        ]
    }
    event = ProactiveNotificationEvent(**raw_data)
    assert event.type == "PROACTIVE_AGENT_NOTIFICATION"
    assert event.content == "Workflow 'data_sync' đã hoàn thành các bước."
    assert len(event.actions) == 1
    assert event.actions[0]["action"] == "WORKFLOW_TRIGGERED"
    assert event.actions[0]["run_id"] == "run_abc_123"

    dumped = event.model_dump()
    assert dumped["type"] == "PROACTIVE_AGENT_NOTIFICATION"
    assert dumped["content"] == raw_data["content"]
    assert dumped["actions"] == raw_data["actions"]


def test_push_proactive_notification():
    sess_id = "test_proactive_session_01"
    agent_status[sess_id] = {
        "status": "idle",
        "steps": [],
        "partial_response": "",
        "notifications": []
    }

    event = push_proactive_notification(
        session_id=sess_id,
        content="Trang mới đã được tạo trong không gian tài liệu.",
        actions=[{"action": "LIVING_PAGE_CREATED", "page_id": "page_xyz_789"}]
    )

    assert event.type == "PROACTIVE_AGENT_NOTIFICATION"
    assert event.session_id == sess_id
    assert len(agent_status[sess_id]["notifications"]) >= 1

    stored = agent_status[sess_id]["notifications"][-1]
    assert stored["type"] == "PROACTIVE_AGENT_NOTIFICATION"
    assert stored["actions"][0]["action"] == "LIVING_PAGE_CREATED"
    assert stored["actions"][0]["page_id"] == "page_xyz_789"


@pytest.mark.anyio
async def test_chat_stream_sse_proactive_event():
    sess_id = "test_sse_stream_proactive"
    agent_status[sess_id] = {
        "status": "idle",
        "steps": [],
        "partial_response": "",
        "notifications": [
            {
                "type": "PROACTIVE_AGENT_NOTIFICATION",
                "content": "Đề xuất chỉnh sửa trang mới",
                "actions": [{"action": "REVIEW_PROPOSED", "review_id": "rev_555"}]
            }
        ]
    }

    response = await chat_stream_sse(sess_id)
    chunks = []
    async for chunk in response.body_iterator:
        chunks.append(chunk)

    full_output = "".join(chunks)
    assert "event: proactive" in full_output
    assert "PROACTIVE_AGENT_NOTIFICATION" in full_output
    assert "REVIEW_PROPOSED" in full_output
    assert "event: done" in full_output
