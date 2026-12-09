import pytest
from src.memory.db import memory_db


def test_memory_db_add_message_dedup(memory_db_path):
    # Immediate duplicate of same role and content should return existing ID and not create duplicate row
    sid = "test_dedup_sess"
    id1 = memory_db_path.add_message(sid, "user", "Xin chào")
    id2 = memory_db_path.add_message(sid, "user", "Xin chào")
    assert id1 == id2

    history = memory_db_path.get_session_history(sid)
    assert len(history) == 1
    assert history[0][1] == "user"
    assert history[0][2] == "Xin chào"


def test_memory_db_get_session_history_defense_dedup(memory_db_path):
    sid = "test_history_defense"
    conn = memory_db_path.get_connection()
    c = conn.cursor()
    # Insert duplicated consecutive messages
    c.execute("INSERT INTO sessions (session_id, role, content) VALUES (?, ?, ?)", (sid, "user", "Prompt A"))
    c.execute("INSERT INTO sessions (session_id, role, content) VALUES (?, ?, ?)", (sid, "user", "Prompt A"))
    c.execute("INSERT INTO sessions (session_id, role, content) VALUES (?, ?, ?)", (sid, "assistant", "Response A"))
    c.execute("INSERT INTO sessions (session_id, role, content) VALUES (?, ?, ?)", (sid, "assistant", "Response A"))
    conn.commit()
    conn.close()

    history = memory_db_path.get_session_history(sid)
    assert len(history) == 2
    assert history[0][1] == "user" and history[0][2] == "Prompt A"
    assert history[1][1] == "assistant" and history[1][2] == "Response A"

