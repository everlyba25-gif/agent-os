import pytest
from src.agents.strategy import get_strategy_for_profile, DefaultExecutionStrategy
from src.agents.profiles.book_writer_strategy import BookWriterStrategy


def test_default_strategy_does_not_inject_book_writing_directives():
    """Verify that general agents (developer, general, researcher) do not get chapter directives."""
    strategy = get_strategy_for_profile("developer")
    assert isinstance(strategy, DefaultExecutionStrategy)

    prompt = strategy.build_resumption_prompt("sess_123", "Tiếp tục công việc")
    assert "Completed Chapters" not in prompt
    assert "Write Chapter" not in prompt
    assert "merge_book_chapters" not in prompt
    assert "Tiếp tục công việc" in prompt


def test_book_writer_strategy_injected_for_book_writer_profile():
    """Verify that book-writer profile correctly resolves to BookWriterStrategy."""
    strategy = get_strategy_for_profile("book-writer")
    assert isinstance(strategy, BookWriterStrategy)


def test_book_writer_strategy_detects_chapter_continuation():
    """Verify BookWriterStrategy constructs chapter prompt when given relevant context."""
    strategy = BookWriterStrategy()
    prompt = strategy.build_resumption_prompt("", "Viết tiếp nội dung sách")
    assert "AUTOMATIC TASK RESUMPTION CONTROLLER" in prompt
