import os
import pytest
from src.agents.tool_result_guard import guard_tool_output, MAX_TOOL_INLINE_CHARS, PREVIEW_CHARS


def test_guard_tool_output_small():
    small_text = "This is a short output from a tool."
    res = guard_tool_output("web_search", small_text, session_id="test_session")
    assert res == small_text


def test_guard_tool_output_large():
    large_text = "Line of data content.\n" * 1000  # ~22,000 characters
    assert len(large_text) > MAX_TOOL_INLINE_CHARS

    res = guard_tool_output("web_extract", large_text, session_id="test_cron_1")
    
    # Check that in-context response is truncated and contains warning
    assert "DỮ LIỆU ĐẦU RA LỚN" in res
    assert f"{len(large_text):,}" in res
    assert "temp/tool_results/test_cron_1" in res
    assert len(res) < MAX_TOOL_INLINE_CHARS
    
    # Extract file path from message
    import re
    match = re.search(r'`(temp/tool_results/test_cron_1/[^`]+)`', res)
    assert match is not None
    rel_path = match.group(1)
    
    workspace_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    full_path = os.path.join(workspace_root, rel_path)
    
    assert os.path.exists(full_path)
    with open(full_path, "r", encoding="utf-8") as f:
        saved_content = f.read()
    assert saved_content == large_text


def test_guard_tool_output_custom_limit():
    text = "A" * 5000
    res = guard_tool_output("terminal", text, session_id="custom_test", custom_max_chars=200)
    assert "DỮ LIỆU ĐẦU RA LỚN: 5,000" in res
    assert len(res) < 1000
