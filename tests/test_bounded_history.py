import pytest
from langchain_core.messages import HumanMessage, AIMessage
from src.api.chat.execution import build_bounded_chat_history


def test_build_bounded_chat_history_empty():
    res = build_bounded_chat_history([])
    assert res == []


def test_build_bounded_chat_history_excludes_current_user_message():
    raw = [
        (1, "user", "Xin chao"),
        (2, "assistant", "Toi la Agent"),
        (3, "user", "Viet chuong 1"),
    ]
    res = build_bounded_chat_history(raw, current_message="Viet chuong 1")
    assert len(res) == 2
    assert res[0].content == "Xin chao"
    assert res[1].content == "Toi la Agent"


def test_build_bounded_chat_history_truncates_large_messages():
    huge_content = "A" * 5000
    raw = [
        (1, "user", "Yeu cau"),
        (2, "assistant", huge_content),
        (3, "user", "Cau hoi moi"),
    ]
    res = build_bounded_chat_history(raw, current_message="Cau hoi moi", per_message_max_chars=2000)
    assert len(res) == 2
    assistant_msg = res[1].content
    assert len(assistant_msg) < 3000
    assert "Nội dung dài" in assistant_msg
    assert assistant_msg.startswith("A" * 1200)
    assert assistant_msg.endswith("A" * 600)


def test_build_bounded_chat_history_enforces_max_total_chars():
    raw = []
    for i in range(20):
        role = "user" if i % 2 == 0 else "assistant"
        raw.append((i, role, f"Message {i} " + "X" * 1500))

    res = build_bounded_chat_history(raw, max_messages=12, max_total_chars=8000, per_message_max_chars=2000)
    total_len = sum(len(m.content) for m in res)
    assert total_len <= 10000
    assert len(res) <= 12
