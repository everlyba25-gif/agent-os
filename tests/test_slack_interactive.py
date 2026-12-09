import pytest
from src.memory.db import memory_db
from src.spaces.service import spaces_service
from src.gateway.slack.blocks import (
    build_space_review_block,
    build_review_status_block,
    build_kanban_approval_block
)
from src.gateway.slack.interactive import handle_slack_interaction

def test_build_space_review_block():
    review_data = {
        "review_id": "rev_test_123",
        "space_id": "space_default",
        "title": "Kiến trúc Hệ thống",
        "content": "# Nội dung kiến trúc...",
        "notes": "Vui lòng xem xét các rủi ro bảo mật",
        "created_by": "emp_developer"
    }

    blocks = build_space_review_block(review_data)
    assert isinstance(blocks, list)
    assert len(blocks) >= 4

    # Check header
    header_block = blocks[0]
    assert header_block["type"] == "header"
    assert "Kiến trúc Hệ thống" in header_block["text"]["text"]

    # Check action buttons
    action_block = next(b for b in blocks if b["type"] == "actions")
    elements = action_block["elements"]
    assert len(elements) == 2
    approve_btn = elements[0]
    assert approve_btn["action_id"] == "approve_space_review"
    assert approve_btn["value"] == "rev_test_123"

def test_handle_slack_interaction_approve_review():
    # Setup test review draft
    space = memory_db.create_space("space_slack_test", "Slack Test Space")
    review = spaces_service.create_review_draft(
        space_id="space_slack_test",
        title="Kế hoạch Q4",
        content="Nội dung kế hoạch...",
        notes="Ghi chú thẩm định",
        author="emp_developer"
    )
    rev_id = review["id"]

    # Simulate Slack block_actions payload
    payload = {
        "type": "block_actions",
        "user": {
            "id": "U123456",
            "name": "alex_manager"
        },
        "channel": {"id": "C999999"},
        "message": {"ts": "1728000000.999"},
        "actions": [
            {
                "action_id": "approve_space_review",
                "value": rev_id
            }
        ]
    }

    res = handle_slack_interaction(payload)
    assert res["status"] == "approved"
    assert res["review_id"] == rev_id
    assert res["page"] is not None
    assert res["page"]["title"] == "Kế hoạch Q4"

    # Verify review in DB
    updated_review = spaces_service.get_review(rev_id)
    assert updated_review["status"] == "approved"

def test_handle_slack_interaction_decline_review():
    # Setup test review draft
    review = spaces_service.create_review_draft(
        space_id="space_default",
        title="Bản kế hoạch bị từ chối",
        content="Nội dung sơ sài...",
        author="emp_developer"
    )
    rev_id = review["id"]

    payload = {
        "type": "block_actions",
        "user": {
            "id": "U123456",
            "name": "alex_manager"
        },
        "actions": [
            {
                "action_id": "decline_space_review",
                "value": rev_id
            }
        ]
    }

    res = handle_slack_interaction(payload)
    assert res["status"] == "declined"
    assert res["review_id"] == rev_id

    updated_review = spaces_service.get_review(rev_id)
    assert updated_review["status"] == "declined"
    assert "alex_manager" in updated_review["rejection_reason"]
