import pytest
from src.agents.harness import get_profile_tools
from src.agents.runner import check_fake_claim_and_missing_files


def test_get_profile_tools_dynamic_scoping():
    # Writer profile gets scoped tools
    writer_tools = get_profile_tools("book-writer")
    assert len(writer_tools) <= 12
    tool_names = [getattr(t, "name", str(t)) for t in writer_tools]
    assert "review_space_page" in tool_names or "read_file" in tool_names
    assert "terminal" not in tool_names


def test_get_profile_tools_coder_scoping():
    coder_tools = get_profile_tools("coder")
    assert len(coder_tools) <= 12
    tool_names = [getattr(t, "name", str(t)) for t in coder_tools]
    assert "terminal" in tool_names
    assert "read_file" in tool_names
    assert "review_space_page" not in tool_names


def test_runner_fake_claim_check_uses_guard():
    is_fake, reason = check_fake_claim_and_missing_files(
        output_text="Tôi đã hoàn thành việc ghi dữ liệu vào đĩa.",
        current_input="Ghi file",
        steps_count=0,
        target_profile="default",
        steps=[]
    )
    assert is_fake is True
    assert "write_file" in reason
