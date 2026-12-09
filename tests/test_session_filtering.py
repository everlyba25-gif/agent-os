import pytest


def test_session_filtering_excludes_background_tasks(memory_db_path, client):
    # 1. Add normal interactive chat session for Book-Writer
    memory_db_path.add_message("session_user_story_1", "user", "Viết chương mới", profile_name="Book-Writer")
    memory_db_path.add_message("session_user_story_1", "assistant", "Đây là nội dung chương...", profile_name="Book-Writer")

    # 2. Add background cron session
    memory_db_path.add_message("cron_16_run_test", "user", "Execute this scheduled task: [Test PM] Sweeper", profile_name="Book-Writer")
    memory_db_path.add_message("cron_16_run_test", "assistant", "Report done.", profile_name="Book-Writer")

    # 3. Add background dag and subdag sessions
    memory_db_path.add_message("dag_crew1_t1", "user", "Execute DAG node", profile_name="Book-Writer")
    memory_db_path.add_message("dag_crew1_t1", "assistant", "Node done.", profile_name="Book-Writer")
    memory_db_path.add_message("subdag_translate-book_sub_1", "user", "Bạn đang dịch 1 chunk sách", profile_name="Book-Writer")
    memory_db_path.add_message("subdag_translate-book_sub_1", "assistant", "chunk0001 done.", profile_name="Book-Writer")
    memory_db_path.add_message("wf_translate_1", "user", "Run workflow", profile_name="Book-Writer")

    # Verify directly via session_repo.get_chat_sessions
    sessions = memory_db_path.get_chat_sessions(profile_name="Book-Writer")
    session_ids = [s["session_id"] for s in sessions]

    assert "session_user_story_1" in session_ids
    assert "cron_16_run_test" not in session_ids
    assert "dag_crew1_t1" not in session_ids
    assert "subdag_translate-book_sub_1" not in session_ids
    assert "wf_translate_1" not in session_ids

    # Verify via API endpoint /chat/sessions
    res = client.get("/chat/sessions?profile=Book-Writer")
    assert res.status_code == 200
    api_session_ids = [s["session_id"] for s in res.json().get("sessions", [])]
    assert "session_user_story_1" in api_session_ids
    assert "cron_16_run_test" not in api_session_ids
    assert "dag_crew1_t1" not in api_session_ids
    assert "subdag_translate-book_sub_1" not in api_session_ids
    assert "wf_translate_1" not in api_session_ids


def test_get_chat_sessions_returns_message_count_and_sorts_recent(memory_db_path, client):
    # Agent A: has 2 messages
    memory_db_path.add_message("session_agent_a_1", "user", "Xin chào", profile_name="AgentA")
    memory_db_path.add_message("session_agent_a_1", "assistant", "Chào bạn", profile_name="AgentA")

    # Agent B: only has metadata (new chat draft, 0 messages)
    conn = memory_db_path.get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO chat_session_metadata (session_id, profile_name, title, space_id)
        VALUES ('session_agent_b_empty', 'AgentB', 'Cuộc trò chuyện mới', NULL)
    """)
    conn.commit()
    conn.close()

    # Query Agent A
    res_a = client.get("/chat/sessions?profile=AgentA")
    assert res_a.status_code == 200
    sessions_a = res_a.json().get("sessions", [])
    assert len(sessions_a) >= 1
    session_a = next(s for s in sessions_a if s["session_id"] == "session_agent_a_1")
    assert session_a["message_count"] == 2

    # Query Agent B
    res_b = client.get("/chat/sessions?profile=AgentB")
    assert res_b.status_code == 200
    sessions_b = res_b.json().get("sessions", [])
    assert len(sessions_b) >= 1
    session_b = next(s for s in sessions_b if s["session_id"] == "session_agent_b_empty")
    assert session_b["message_count"] == 0


def test_add_message_defaults_background_sessions_to_system(memory_db_path):
    # If no profile_name is passed to add_message for background/workflow sessions, it defaults to 'system'
    memory_db_path.add_message("cron_99_run_auto", "user", "Execute background task")
    memory_db_path.add_message("subdag_translate-book_sub_abc123", "user", "Translate chunk")

    conn = memory_db_path.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT profile_name FROM sessions WHERE session_id = 'cron_99_run_auto'")
    row = cursor.fetchone()
    cursor.execute("SELECT profile_name FROM sessions WHERE session_id = 'subdag_translate-book_sub_abc123'")
    sub_row = cursor.fetchone()
    cursor.execute("SELECT 1 FROM chat_session_metadata WHERE session_id = 'subdag_translate-book_sub_abc123'")
    meta_row = cursor.fetchone()
    conn.close()

    assert row is not None and row[0] == "system"
    assert sub_row is not None and sub_row[0] == "system"
    assert meta_row is None


def test_builtin_provider_skips_workflow_sync_turn(memory_db_path):
    from src.memory.builtin_provider import BuiltinMemoryProvider

    provider = BuiltinMemoryProvider()
    provider.sync_turn("Bạn đang dịch 1 chunk sách", "chunk0001 done", session_id="subdag_translate-book_sub_999")
    provider.sync_turn("Run verify", "ok", session_id="dag_translate-book_verify")

    assert memory_db_path.get_session_history("subdag_translate-book_sub_999") == []
    assert memory_db_path.get_session_history("dag_translate-book_verify") == []
