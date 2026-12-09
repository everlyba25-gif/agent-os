from src.agents.profiles.book_writer_strategy import (
    build_book_resumption_prompt,
    get_session_workspace_files
)

def test_book_resumption_strategy_isolated():
    prompt = build_book_resumption_prompt("test_session", "Tiếp tục")
    assert "AUTOMATIC TASK RESUMPTION CONTROLLER" in prompt or "Tiếp tục" in prompt

def test_runner_imports_from_strategy():
    from src.agents.runner import build_resumption_context_prompt
    assert callable(build_resumption_context_prompt)

def test_book_resumption_strategy_merge_directive():
    from unittest.mock import patch
    with patch("src.agents.profiles.book_writer_strategy.get_session_workspace_files") as mock_files:
        mock_files.return_value = [
            "temp/chats/book-writer/tieu-thu-trong-sinh/chapter1.md",
            "temp/chats/book-writer/tieu-thu-trong-sinh/chapter2.md"
        ]
        prompt = build_book_resumption_prompt("test_session_merge", "tiếp tục bước 1 Gộp nội dung")
        assert "merge_book_chapters" in prompt
        assert "MERGE ACTION DIRECTIVE" in prompt


