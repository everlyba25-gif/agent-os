"""
Tests for Book-Writer Tool Scoping, Multi-File Completion Summaries, and Continuation Guidance.
"""
import os
import pytest
from pathlib import Path

from src.agents.tool_scoper import scope_agent_tools
from src.agents.runner import format_written_files_summary
from src.agents.profiles.book_writer_strategy import build_book_resumption_prompt


def test_book_writer_tools_in_regular_chat():
    """Verify Living Space review & mutation tools are excluded in regular chat sessions."""
    res = scope_agent_tools(
        user_prompt="Viết cuốn sách mới về đề tài lịch sử Sài Gòn",
        profile_name="book-writer",
        session_space_id=None,
        surface="chat"
    )
    tool_names = set(res.tool_names)
    
    # Writing & core file tools must be present
    assert "write_file" in tool_names
    assert "read_file" in tool_names
    assert "merge_book_chapters" in tool_names
    assert "export_to_epub" in tool_names
    
    # Space review card and mutation tools must NOT be present
    assert "review_space_page" not in tool_names
    # Knowledge search is read-only and stays available without a space
    assert "search_space_knowledge" in tool_names
    assert "list_spaces" not in tool_names
    assert "read_space_page" not in tool_names
    assert "edit_space_page" not in tool_names
    assert "list_space_pages" not in tool_names


def test_book_writer_tools_in_space_session():
    """Verify Living Space tools ARE included when session_space_id is explicitly provided."""
    res = scope_agent_tools(
        user_prompt="Viết tiếp chương mới trong không gian dự án",
        profile_name="book-writer",
        session_space_id="space_novel_123",
        surface="chat"
    )
    tool_names = set(res.tool_names)
    
    assert "write_file" in tool_names
    assert "review_space_page" in tool_names
    assert "search_space_knowledge" in tool_names
    assert "read_space_page" in tool_names


def test_format_written_files_summary_single_file(tmp_path):
    f1 = tmp_path / "chapter01.md"
    f1.write_text("Một hai ba bốn năm sáu bảy tám chín mười", encoding="utf-8")
    
    summary = format_written_files_summary([(str(f1), "success")])
    assert "✅ Đã hoàn thành việc soạn thảo và lưu tệp" in summary
    assert str(f1) in summary
    assert "Chương 2" in summary


def test_format_written_files_summary_multiple_files_outline(tmp_path):
    f_outline = tmp_path / "outline.md"
    f_outline.write_text("Dàn ý chi tiết 80 chương cho tiểu thuyết", encoding="utf-8")
    f_style = tmp_path / "style-guide.md"
    f_style.write_text("Quy chuẩn hành văn, nhân vật và phong cách", encoding="utf-8")
    
    summary = format_written_files_summary([
        (str(f_outline), "success"),
        (str(f_style), "success"),
    ])
    
    assert "✅ Đã hoàn thành việc soạn thảo và lưu 2 tệp lên đĩa thành công:" in summary
    assert str(f_outline) in summary
    assert str(f_style) in summary
    assert "Chương 1" in summary
    assert "tiếp tục" in summary


def test_format_written_files_summary_multiple_chapters(tmp_path):
    files = []
    for i in range(1, 6):
        f = tmp_path / f"chapter0{i}.md"
        f.write_text(f"Nội dung chương {i} rất gay cấn và hấp dẫn.", encoding="utf-8")
        files.append((str(f), "success"))
        
    summary = format_written_files_summary(files)
    
    assert "✅ Đã hoàn thành việc soạn thảo và lưu 5 tệp lên đĩa thành công:" in summary
    for f, _ in files:
        assert str(f) in summary
    assert "Chương 6" in summary
    assert "tiếp tục" in summary


def test_format_written_files_summary_deduplication(tmp_path):
    f = tmp_path / "chapter01.md"
    f.write_text("Draft content", encoding="utf-8")
    
    # Same file written twice in run
    summary = format_written_files_summary([
        (str(f), "first write"),
        (str(f), "second write"),
    ])
    
    # Should only report 1 file
    assert "✅ Đã hoàn thành việc soạn thảo và lưu tệp" in summary
    assert "lưu 2 tệp" not in summary


def test_other_chatbot_profiles_tool_scoping():
    """Verify other chatbots (Developer, Researcher, PM, Copywriter) are properly scoped and lack space review in regular chat."""
    # 1. Senior Fullstack Developer
    dev_res = scope_agent_tools(
        user_prompt="Viết unit tests cho module auth",
        profile_name="Senior Fullstack Developer",
        session_space_id=None,
        surface="chat"
    )
    assert dev_res.domain == "coding"
    assert "write_file" in dev_res.tool_names
    assert "read_file" in dev_res.tool_names
    assert "terminal" in dev_res.tool_names
    assert "review_space_page" not in dev_res.tool_names

    # 2. Senior Researcher
    res_res = scope_agent_tools(
        user_prompt="Nghiên cứu thị trường AI Agents",
        profile_name="Senior Researcher",
        session_space_id=None,
        surface="chat"
    )
    assert res_res.domain == "research"
    assert "web_search" in res_res.tool_names
    assert "read_file" in res_res.tool_names
    assert "review_space_page" not in res_res.tool_names

    # 3. Creative Copywriter & Author
    copy_res = scope_agent_tools(
        user_prompt="Soạn thảo bài viết blog công nghệ",
        profile_name="Creative Copywriter & Author",
        session_space_id=None,
        surface="chat"
    )
    assert copy_res.domain == "writing"
    assert "write_file" in copy_res.tool_names
    assert "export_to_epub" in copy_res.tool_names
    assert "review_space_page" not in copy_res.tool_names


def test_format_written_files_summary_code_files(tmp_path):
    """Verify code files display line counts (~X dòng) and universal continuation prompt."""
    py_file = tmp_path / "auth_service.py"
    py_file.write_text("import os\n\ndef login():\n    return True\n", encoding="utf-8")
    
    summary = format_written_files_summary([(str(py_file), "success")])
    assert "✅ Đã hoàn thành việc soạn thảo và lưu tệp" in summary
    assert "dòng" in summary
    assert "👉 Bạn có muốn tiếp tục bước tiếp theo không? (Gõ **'tiếp tục'** hoặc chỉ định yêu cầu tiếp theo)." in summary


def test_default_execution_strategy_continuation():
    """Verify DefaultExecutionStrategy generates structured prompt with continuation directive."""
    from src.agents.strategy import get_strategy_for_profile
    strategy = get_strategy_for_profile("Senior Fullstack Developer")
    prompt = strategy.build_resumption_prompt("session_test_dummy", "tiếp tục")
    assert "[TASK RESUMPTION CONTROLLER]" in prompt
    assert "DIRECTIVE" in prompt

