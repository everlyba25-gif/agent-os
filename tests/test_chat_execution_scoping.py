import pytest
from src.agents.tool_scoper import scope_agent_tools


def test_chat_execution_resolves_scoped_tools():
    # Chat with writing intent gets writing tools
    res = scope_agent_tools(surface="chat", user_prompt="Soạn thảo bản nháp báo cáo thị trường")
    assert res.domain == "writing"
    assert "review_space_page" in res.tool_names
    assert "terminal" not in res.tool_names

    # Chat with coding intent gets coding tools
    res2 = scope_agent_tools(surface="chat", user_prompt="Chạy terminal test lỗi")
    assert res2.domain == "coding"
    assert "terminal" in res2.tool_names
    assert "review_space_page" not in res2.tool_names


def test_chat_execution_token_savings():
    res = scope_agent_tools(surface="chat", user_prompt="Tóm tắt tài liệu này")
    assert res.estimated_token_savings > 1000
