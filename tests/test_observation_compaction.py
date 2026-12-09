from src.agents.tool_result_guard import guard_tool_output

def test_compact_large_write_file_observation():
    # Khi write_file thành công hoặc trả về chuỗi ngắn
    raw_obs = "Successfully wrote to temp/chats/book-writer/chapter_20.md"
    guarded = guard_tool_output("write_file", raw_obs)
    assert len(guarded) < 200

def test_compact_oversized_read_file_observation():
    # Giả lập đọc 500 dòng nội dung sách (~20.000 ký tự)
    huge_content = "Line content ...\n" * 1000
    guarded = guard_tool_output("read_file", huge_content, custom_max_chars=1200)
    assert len(guarded) <= 1500
    assert "... [Nội dung dài đã được nén lược bớt" in guarded
