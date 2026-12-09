import pytest
from src.agents.tool_scoper import (
    classify_message_intent,
    scope_agent_tools,
    DOMAIN_TOOLSETS,
    ToolScopeResult,
    get_domain_tool_names,
)
from src.api.tools import AGENT_TOOLS


def test_classify_message_intent():
    assert classify_message_intent("Viết cho tôi chương 3 của cuốn sách") == "writing"
    assert classify_message_intent("Hãy tạo trang tài liệu trong space") == "writing"
    assert classify_message_intent("Chạy lệnh git commit và tạo PR") == "coding"
    assert classify_message_intent("Chạy script trong sandbox terminal") == "coding"
    assert classify_message_intent("Tìm kiếm thông tin thị trường xe điện 2026") == "research"
    assert classify_message_intent("Tạo task mới trên Kanban board") == "operations"
    assert classify_message_intent("Xin chào bạn có khỏe không") == "general"


def test_scope_agent_tools_with_explicit_policy():
    result = scope_agent_tools(toolset_policy=["read_file", "write_file", "terminal"])
    assert isinstance(result, ToolScopeResult)
    # Core tools (read_skill, run_skill, update_memory, memory) are always preserved
    assert set(result.tool_names) == {"read_file", "write_file", "terminal", "read_skill", "run_skill", "update_memory", "memory"}
    assert result.domain == "custom_policy"


def test_scope_agent_tools_for_writing_domain():
    result = scope_agent_tools(surface="canvas", user_prompt="Soạn thảo dàn ý chương 1")
    assert result.domain == "writing"
    # Scoped tools should be much smaller than 28 tools
    assert len(result.tools) <= 12
    assert "review_space_page" in result.tool_names
    assert "terminal" not in result.tool_names
    assert "git_create_branch_and_commit" not in result.tool_names


def test_scope_agent_tools_for_coding_domain():
    result = scope_agent_tools(user_prompt="Kiểm tra code và chạy terminal pytest")
    assert result.domain == "coding"
    assert "terminal" in result.tool_names
    assert "read_file" in result.tool_names
    assert "review_space_page" not in result.tool_names


def test_scope_agent_tools_fallback_general():
    result = scope_agent_tools(user_prompt="Hôm nay thời tiết thế nào?")
    assert result.domain == "general"
    assert len(result.tools) <= 12
    assert len(result.tools) < len(AGENT_TOOLS)


def test_domain_tool_names_integrity():
    for domain, tools in DOMAIN_TOOLSETS.items():
        assert len(tools) > 0
        for t in tools:
            assert isinstance(t, str)
