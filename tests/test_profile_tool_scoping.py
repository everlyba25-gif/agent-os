from src.agents.harness import get_profile_tools, PROFILE_CHAT

def test_book_writer_tool_scoping():
    tools = get_profile_tools("Book-Writer")
    tool_names = [t.name for t in tools]
    
    # Book-Writer chỉ cần các công cụ thiết yếu, gồm cả gộp chương và xuất EPUB
    assert "read_file" in tool_names
    assert "write_file" in tool_names
    assert "web_search" in tool_names
    assert "read_skill" in tool_names

    # Không được chứa các công cụ DevOps / Kanban / Cron gây bloat
    assert "create_kanban_task" not in tool_names
    assert "create_cron_task" not in tool_names
    assert "git_create_branch_and_commit" not in tool_names
    assert "terminal" not in tool_names
    assert len(tools) <= 8

def test_default_chat_retains_standard_tools():
    tools = get_profile_tools("default")
    assert len(tools) >= 10
