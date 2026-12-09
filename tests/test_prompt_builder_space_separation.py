import pytest
from src.api.prompt_builder import build_affirmative_tool_guidelines
from src.agents.profiles.book_writer_strategy import BookWriterStrategy

def test_prompt_guidelines_pure_session_has_no_living_space_hints():
    pure_tools = ["read_file", "write_file", "merge_book_chapters", "web_search"]
    guidelines = build_affirmative_tool_guidelines(scoped_tool_names=pure_tools)
    assert "Living Spaces & Canvas" not in guidelines
    assert "Thẻ Thẩm Định" not in guidelines
    assert "review_space_page" not in guidelines

def test_prompt_guidelines_none_scoped_has_no_living_space_hints():
    # If scoped_tool_names is None, it should not blindly inject living space hints
    guidelines = build_affirmative_tool_guidelines(scoped_tool_names=None)
    assert "Living Spaces & Canvas" not in guidelines

def test_prompt_guidelines_space_session_has_living_space_hints():
    space_tools = ["read_file", "write_file", "review_space_page"]
    guidelines = build_affirmative_tool_guidelines(scoped_tool_names=space_tools)
    assert "Living Spaces & Canvas" in guidelines
    assert "review_space_page" in guidelines

def test_book_writer_strategy_resumption_pure_session_strictly_file_based(isolate_db):
    sid = "pure_bw_strategy_test"
    isolate_db.create_chat_session(session_id=sid, profile_name="Book-Writer", space_id=None)
    
    strategy = BookWriterStrategy()
    prompt = strategy.build_resumption_prompt(session_id=sid, base_message="Tiếp tục viết chương tiếp theo")
    
    assert "review_space_page" not in prompt
    assert "Living Canvas" not in prompt
    assert "write_file" in prompt


def test_book_writer_strategy_resumption_space_session_includes_space_hints(isolate_db):
    sid = "space_bw_strategy_test"
    isolate_db.create_chat_session(session_id=sid, profile_name="Book-Writer", space_id="novel-space")
    
    strategy = BookWriterStrategy()
    prompt = strategy.build_resumption_prompt(session_id=sid, base_message="Tiếp tục viết chương tiếp theo")
    
    assert "review_space_page" in prompt
    assert "novel-space" in prompt or "Living Canvas" in prompt


def test_action_guard_pure_session_redirects_to_write_file():
    from src.agents.action_guard import verify_and_guard_agent_action
    
    report = verify_and_guard_agent_action(
        output_text="Tôi đã gửi bản nháp lên Thẻ Thẩm Định để bạn phê duyệt.",
        user_input="Viết chương 1",
        steps=[],
        session_id="test_pure_guard",
        scoped_tool_names=["read_file", "write_file"]
    )
    assert not report.is_valid
    assert report.violation_type == "SPACE_TOOL_UNAVAILABLE"
    assert "review_space_page" in report.retry_directive
    assert "write_file" in report.retry_directive


def test_action_guard_space_session_demands_review_space_page():
    from src.agents.action_guard import verify_and_guard_agent_action
    
    report = verify_and_guard_agent_action(
        output_text="Tôi đã gửi bản nháp lên Thẻ Thẩm Định để bạn phê duyệt.",
        user_input="Viết chương 1",
        steps=[],
        session_id="test_space_guard",
        scoped_tool_names=["read_file", "write_file", "review_space_page"]
    )
    assert not report.is_valid
    assert report.violation_type == "FAKE_REVIEW_CARD_CLAIM"
    assert "review_space_page" in report.retry_directive
