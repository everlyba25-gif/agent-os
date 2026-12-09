import pytest
from src.agents.tool_scoper import scope_agent_tools
from src.api.prompt_builder import build_affirmative_tool_guidelines
from src.agents.profiles.book_writer_strategy import BookWriterStrategy
from src.agents.action_guard import verify_and_guard_agent_action

SPACE_TOOLS = {"review_space_page", "edit_space_page", "read_space_page", "list_spaces", "list_space_pages"}

def test_scenario_a_pure_session_end_to_end(client, isolate_db):
    """Scenario A: New session without selecting a Living Space (default chatbot behavior)."""
    sid = "e2e_pure_session_default"
    
    # 1. API: Create session without space_id
    res = client.post("/chat/session", json={
        "session_id": sid,
        "title": "Viết tiểu thuyết kiếm hiệp",
        "profile_name": "Book-Writer",
        "space_id": None
    })
    assert res.status_code == 200
    
    # Check session query returns space_id=None
    res_get = client.get(f"/chat/session/{sid}")
    assert res_get.status_code == 200
    assert res_get.json()["space_id"] is None
    
    # 2. Tool Scoping: Scoped tools must NOT contain any space tools
    scoped_res = scope_agent_tools(profile_name="Book-Writer", surface="chat", session_id=sid)
    tool_names = set(scoped_res.tool_names)
    
    for st in SPACE_TOOLS:
        assert st not in tool_names, f"Space tool {st} unexpectedly found in pure session!"
    assert "write_file" in tool_names
    assert "merge_book_chapters" in tool_names
    
    # 3. Prompt Builder Guidelines: Pure session must NOT have Living Space / Review card rules
    guidelines = build_affirmative_tool_guidelines(scoped_tool_names=list(tool_names))
    assert "Living Spaces & Canvas" not in guidelines
    assert "Thẻ Thẩm Định" not in guidelines
    assert "review_space_page" not in guidelines
    
    # 4. Book Writer Resumption Strategy: Pure session strictly directs to write_file
    strategy = BookWriterStrategy()
    resumption_prompt = strategy.build_resumption_prompt(session_id=sid, base_message="Viết chương 1")
    assert "review_space_page" not in resumption_prompt
    assert "Living Canvas" not in resumption_prompt
    assert "write_file" in resumption_prompt
    
    # 5. Action Guard: If model claims a review card without having the tool, guide back to write_file
    guard_report = verify_and_guard_agent_action(
        output_text="Tôi đã gửi bản nháp vào Thẻ Thẩm Định để bạn phê duyệt.",
        user_input="Viết chương 1",
        steps=[],
        session_id=sid,
        scoped_tool_names=list(tool_names)
    )
    assert not guard_report.is_valid
    assert guard_report.violation_type == "SPACE_TOOL_UNAVAILABLE"
    assert "write_file" in guard_report.retry_directive


def test_scenario_b_space_session_end_to_end(client, isolate_db):
    """Scenario B: Session with Living Space selected."""
    sid = "e2e_space_session_novel"
    space_id = "space_fantasy_novel_999"
    
    # 1. API: Create session with space_id
    res = client.post("/chat/session", json={
        "session_id": sid,
        "title": "Viết tiểu thuyết Fantasy trong Space",
        "profile_name": "Book-Writer",
        "space_id": space_id
    })
    assert res.status_code == 200
    
    res_get = client.get(f"/chat/session/{sid}")
    assert res_get.status_code == 200
    assert res_get.json()["space_id"] == space_id
    
    # 2. Tool Scoping: Must include space tools
    scoped_res = scope_agent_tools(profile_name="Book-Writer", surface="chat", session_id=sid)
    tool_names = set(scoped_res.tool_names)
    
    assert "review_space_page" in tool_names
    assert "edit_space_page" in tool_names
    assert "write_file" in tool_names
    
    # 3. Prompt Builder Guidelines: Must include Living Spaces guidelines
    guidelines = build_affirmative_tool_guidelines(scoped_tool_names=list(tool_names))
    assert "Living Spaces & Canvas" in guidelines
    assert "review_space_page" in guidelines
    
    # 4. Book Writer Resumption Strategy: Must include space tools tip
    strategy = BookWriterStrategy()
    resumption_prompt = strategy.build_resumption_prompt(session_id=sid, base_message="Viết chương 1")
    assert "review_space_page" in resumption_prompt
    assert space_id in resumption_prompt
    
    # 5. Action Guard: If model claims a review card without executing the tool, demand review_space_page
    guard_report = verify_and_guard_agent_action(
        output_text="Tôi đã gửi bản nháp vào Thẻ Thẩm Định để bạn phê duyệt.",
        user_input="Viết chương 1",
        steps=[],
        session_id=sid,
        scoped_tool_names=list(tool_names)
    )
    assert not guard_report.is_valid
    assert guard_report.violation_type == "FAKE_REVIEW_CARD_CLAIM"
    assert "review_space_page" in guard_report.retry_directive


def test_scenario_c_dynamic_transition_and_unbinding(client, isolate_db):
    """Scenario C: Switching from pure to space-bound and back to pure dynamically."""
    sid = "e2e_transition_session"
    
    # 1. Starts pure
    client.post("/chat/session", json={"session_id": sid, "profile_name": "Book-Writer"})
    tools_step1 = set(scope_agent_tools(profile_name="Book-Writer", surface="chat", session_id=sid).tool_names)
    assert "review_space_page" not in tools_step1
    
    # 2. User selects a Living Space in UI -> PATCH
    client.patch(f"/chat/session/{sid}", json={"space_id": "space_scifi_project"})
    tools_step2 = set(scope_agent_tools(profile_name="Book-Writer", surface="chat", session_id=sid).tool_names)
    assert "review_space_page" in tools_step2
    
    # 3. User unselects the space (switches back to pure local file saving) -> PATCH with empty string
    client.patch(f"/chat/session/{sid}", json={"space_id": ""})
    tools_step3 = set(scope_agent_tools(profile_name="Book-Writer", surface="chat", session_id=sid).tool_names)
    assert "review_space_page" not in tools_step3
    assert "write_file" in tools_step3


def test_scenario_d_legacy_and_edge_cases(client, isolate_db):
    """Scenario D: Legacy sessions with NULL space_id and nonexistent space_id."""
    # 1. Legacy session inserted without chat_session_metadata
    conn = isolate_db.get_connection()
    c = conn.cursor()
    c.execute("INSERT INTO sessions (session_id, role, content, profile_name, timestamp) VALUES (?, ?, ?, ?, ?)",
              ("legacy_session_no_meta", "user", "Hello legacy", "Book-Writer", "2026-10-01 10:00:00"))
    conn.commit()
    conn.close()
    
    tools = set(scope_agent_tools(profile_name="Book-Writer", surface="chat", session_id="legacy_session_no_meta").tool_names)
    assert "review_space_page" not in tools
    assert "write_file" in tools
    
    # 2. Non-existent session id
    tools_none = set(scope_agent_tools(profile_name="Book-Writer", surface="chat", session_id="completely_nonexistent_sid").tool_names)
    assert "review_space_page" not in tools_none
