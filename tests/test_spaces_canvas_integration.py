import pytest
import sqlite3
from src.spaces.service import spaces_service
from src.agents.action_guard import verify_and_guard_agent_action

def test_database_spaces_and_pages_intact():
    """Verify that default space exists and newly created space/pages operate properly."""
    spaces = spaces_service.list_spaces()
    space_names = [s["name"] for s in spaces]
    assert "Chung / General" in space_names

    # Create novel space in isolated DB
    space_novel = spaces_service.create_space(
        name="Lưỡi Lê Và Mùi Nước Mía",
        description="Dự án tiểu thuyết Lưỡi Lê Và Mùi Nước Mía",
        icon="folder"
    )
    assert space_novel["name"] == "Lưỡi Lê Và Mùi Nước Mía"

    page = spaces_service.create_page(
        space_id=space_novel["id"],
        title="Outline và Style",
        content="# Outline và Style\n\nBắt đầu viết nội dung ở đây..."
    )
    assert page["title"] == "Outline và Style"

    pages = spaces_service.list_pages(space_novel["id"])
    assert len(pages) >= 1
    assert any(p["title"] == "Outline và Style" for p in pages)

    fetched = spaces_service.get_page(page["id"])
    assert fetched["title"] == "Outline và Style"
    assert "Bắt đầu viết nội dung ở đây" in fetched["content"]

def test_action_guard_blocks_fake_review_card_claim():
    """Ensure AI cannot claim to have created review cards without invoking tools."""
    fake_output = (
        "Tôi đã hoàn tất việc soạn thảo và gửi hai bản nháp chi tiết vào **Thẻ Thẩm Định (Review Card)** trên Canvas:\n"
        "1. Style Guide\n"
        "2. Outline\n"
        "Bạn vui lòng kiểm tra hai thẻ Review trên giao diện và nhấn [Phê duyệt & Lưu vào Space]"
    )
    report = verify_and_guard_agent_action(fake_output, "Hãy soạn dàn ý...", [], "session_test")
    assert not report.is_valid
    assert report.violation_type == "FAKE_REVIEW_CARD_CLAIM"
    assert "review_space_page" in report.retry_directive

def test_action_guard_allows_valid_review_tool_execution():
    """Ensure that when review_space_page is properly called, the response is accepted."""
    from langchain_core.messages import ToolMessage
    class MockAction:
        tool = "review_space_page"
        tool_input = {"title": "Outline và Style", "content": "Nội dung mới", "space_id": "space_8dc58c87cb"}

    steps = [(MockAction(), "````page-review\n{}\n````")]
    output_text = "Tôi đã gửi bản nháp vào Thẻ Thẩm Định để bạn duyệt."
    report = verify_and_guard_agent_action(output_text, "Hãy lưu vào space", steps, "session_test")
    assert report.is_valid
