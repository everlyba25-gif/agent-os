"""
Unit tests for split_message_chunks and Universal Auto-Resume Goal Fencing.
"""

import pytest
from src.utils.telegram_format import split_message_chunks
from src.agents.runner import build_resumption_context_prompt


def test_split_message_chunks_under_limit():
    text = "Short message under limit."
    chunks = split_message_chunks(text, max_chars=100)
    assert len(chunks) == 1
    assert chunks[0] == text


def test_split_message_chunks_over_limit():
    paragraphs = [f"Paragraph {i}: " + ("x" * 150) for i in range(10)]
    full_text = "\n\n".join(paragraphs)

    chunks = split_message_chunks(full_text, max_chars=400)
    assert len(chunks) > 1

    # Verify each chunk stays under limit
    for chunk in chunks:
        assert len(chunk) <= 400

    # Verify all content is preserved
    reconstructed = "\n".join(chunks)
    for i in range(10):
        assert f"Paragraph {i}:" in reconstructed


def test_auto_resume_goal_fencing_prompt_injection():
    prompt = build_resumption_context_prompt("sess_123", "Tiếp tục")
    assert "[SYSTEM GOAL RE-ALIGNMENT GUARD]" in prompt
    assert "DO NOT perform duplicate web searches" in prompt
