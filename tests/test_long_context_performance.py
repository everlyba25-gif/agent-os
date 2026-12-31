import pytest
from src.api.prompt_builder import build_system_prompt
from src.agents.harness import get_profile_tools
from src.agents.tool_result_guard import guard_tool_output
from src.safety.checkpoint import create_checkpoint, rollback_checkpoint

def test_book_writer_system_prompt_token_budget():
    """Đảm bảo System Prompt của Book-Writer không vượt quá trần 3.000 tokens (~14.000 ký tự)."""
    sys_prompt = build_system_prompt("session_bench", platform="cli", model="deepseek-v4.1-flash:free")
    char_len = len(sys_prompt)
    assert char_len <= 14000, f"System prompt quá dài ({char_len} chars), vượt ngân sách token tối ưu!"

def test_book_writer_tool_schema_budget():
    """Đảm bảo tổng số công cụ cho Book-Writer chỉ gồm các công cụ thiết yếu (kể cả gộp chương và xuất EPUB), không vượt quá 8."""
    tools = get_profile_tools("Book-Writer")
    assert len(tools) <= 8, f"Quá nhiều công cụ ({len(tools)} tools) làm nặng schema LLM!"
    tool_names = [t.name for t in tools]
    assert "write_file" in tool_names
    assert "read_file" in tool_names
    assert "terminal" not in tool_names
    assert "create_kanban_task" not in tool_names

def test_scratchpad_compaction_under_massive_text():
    """Đảm bảo một chương sách 6.000 từ (~35.000 ký tự) khi đọc qua tool_result_guard không làm nổ scratchpad."""
    huge_chapter = "Đây là một đoạn văn bản tiểu thuyết rất dài.\n" * 1500  # ~70,000 ký tự
    guarded = guard_tool_output("read_file", huge_chapter, custom_max_chars=2500)
    assert len(guarded) <= 3000
    assert "... [Nội dung dài đã được nén lược bớt" in guarded

def test_safe_checkpoint_during_draft(tmp_path):
    """Đảm bảo việc ghi file và checkpoint độc lập với Git repo và phục hồi được chính xác."""
    draft_file = tmp_path / "chapter_23.md"
    draft_file.write_text("Nội dung nháp chương 23 v1", encoding="utf-8")
    
    # Checkpoint
    create_checkpoint(str(draft_file), message="Draft v1 checkpoint")
    
    # Giả lập sửa đè
    draft_file.write_text("Nội dung nháp chương 23 v2", encoding="utf-8")
    
    # Phục hồi
    rollback_checkpoint(str(draft_file))
    assert draft_file.read_text(encoding="utf-8") == "Nội dung nháp chương 23 v1"
