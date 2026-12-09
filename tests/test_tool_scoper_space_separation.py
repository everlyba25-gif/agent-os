import pytest
from src.agents.tool_scoper import scope_agent_tools

def test_book_writer_pure_session_excludes_space_tools(isolate_db):
    pure_sid = "pure_book_writer_sess"
    isolate_db.create_chat_session(session_id=pure_sid, profile_name="Book-Writer", space_id=None)

    res = scope_agent_tools(profile_name="Book-Writer", surface="chat", user_prompt="Lên dàn ý cuốn sách mới", session_id=pure_sid)
    tool_names = set(res.tool_names)
    
    assert "write_file" in tool_names
    assert "read_file" in tool_names
    assert "merge_book_chapters" in tool_names
    # Space tools must be strictly absent in pure session
    assert "review_space_page" not in tool_names
    assert "edit_space_page" not in tool_names
    assert "read_space_page" not in tool_names
    assert "list_spaces" not in tool_names

def test_book_writer_space_session_includes_space_tools(isolate_db):
    space_sid = "space_bound_writer_sess"
    isolate_db.create_chat_session(session_id=space_sid, profile_name="Book-Writer", space_id="space_novel_123")

    res = scope_agent_tools(profile_name="Book-Writer", surface="chat", user_prompt="Lên dàn ý cuốn sách mới", session_id=space_sid)
    tool_names = set(res.tool_names)

    assert "write_file" in tool_names
    assert "review_space_page" in tool_names
    assert "read_space_page" in tool_names
    assert "edit_space_page" in tool_names
