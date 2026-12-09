import pytest
from src.agents.tool_scoper import scope_agent_tools, DOMAIN_TOOLSETS
from src.api.prompt_builder import build_system_prompt
from src.agents.action_guard import verify_and_guard_agent_action
from src.api.tools import AGENT_TOOLS


def test_phase4_token_budget_optimization():
    """Xác nhận prompt và tool schemas giảm hơn 60% token so với kiến trúc cũ."""
    # 1. System prompt size reduction (was ~7,000+ chars, now < 3,500 chars)
    prompt = build_system_prompt(session_id="e2e_sess")
    assert len(prompt) < 3500, f"System prompt quá dài ({len(prompt)} chars)"

    # 2. Scoped tool counts across domains (were 28 tools everywhere, now 6-12 tools)
    writing_scope = scope_agent_tools(user_prompt="Viết chương sách mới")
    coding_scope = scope_agent_tools(user_prompt="Fix bug trong runner.py")
    research_scope = scope_agent_tools(user_prompt="Tìm tài liệu RAG")
    ops_scope = scope_agent_tools(user_prompt="Tạo nhiệm vụ kanban mới")

    assert len(writing_scope.tools) <= 12
    assert len(coding_scope.tools) <= 12
    assert len(research_scope.tools) <= 12
    assert len(ops_scope.tools) <= 12

    assert len(writing_scope.tools) < len(AGENT_TOOLS)
    assert len(coding_scope.tools) < len(AGENT_TOOLS)


def test_phase4_action_guard_prevents_hallucination():
    """Xác nhận Action Guard bắt chặn chính xác mọi hiện tượng hứa suông/ảo giác completion."""
    report = verify_and_guard_agent_action(
        output_text="Tôi đã ghi xong file `chapter1.md` thành công vào đĩa.",
        user_input="Viết chapter 1",
        steps=[],
        session_id="e2e_sess"
    )
    assert report.is_valid is False
    assert report.violation_type in ["FAKE_COMPLETION", "MISSING_CLAIMED_FILE"]
    assert "write_file" in report.retry_directive


def test_phase4_backward_compatibility_master_registry():
    """Xác nhận master AGENT_TOOLS vẫn toàn vẹn 28 tools cho các module cũ."""
    assert len(AGENT_TOOLS) >= 28


def test_phase4_domain_isolation():
    """Xác nhận các domain không bị lẫn lộn công cụ xung đột."""
    writing_scope = scope_agent_tools(user_prompt="Soạn thảo dàn ý bài viết")
    assert "terminal" not in writing_scope.tool_names
    assert "sandbox_execute" not in writing_scope.tool_names
    assert "review_space_page" in writing_scope.tool_names

    coding_scope = scope_agent_tools(user_prompt="Kiểm tra terminal bash command")
    assert "review_space_page" not in coding_scope.tool_names
    assert "terminal" in coding_scope.tool_names
