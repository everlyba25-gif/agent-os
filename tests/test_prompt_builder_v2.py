import pytest
from src.api.prompt_builder import (
    build_system_prompt_parts,
    build_system_prompt,
    build_affirmative_tool_guidelines,
)


def test_prompt_no_shouting_negative_rules():
    prompt = build_system_prompt(session_id="test_session")

    # 14 negative caps-lock directives must be eliminated
    assert "BẮT BUỘC PHẢI GỌI CÔNG CỤ" not in prompt
    assert "TUYỆT ĐỐI KHÔNG ĐƯỢC" not in prompt
    assert "CẤM TỰ NHẬN ĐÃ HOÀN THÀNH" not in prompt
    assert "FAKE COMPLETION DISCIPLINE" not in prompt
    assert "NO PACKAGE INSTALLATIONS IN TERMINAL" not in prompt


def test_prompt_length_reduction():
    prompt = build_system_prompt(session_id="test_session")
    # New prompt must be concise: under 3,500 characters (~700 tokens)
    assert len(prompt) < 3500, f"Prompt too large: {len(prompt)} chars"


def test_prompt_contains_affirmative_guidelines():
    prompt = build_system_prompt(session_id="test_session")
    # Must retain essential affirmative directives
    assert "tiếng Việt" in prompt or "Tiếng Việt" in prompt
    assert "Mermaid" in prompt
    assert "Recharts" in prompt or "chart" in prompt


def test_scoped_tool_guidelines():
    writing_guidelines = build_affirmative_tool_guidelines(["read_space_page", "review_space_page"])
    assert "Living Spaces" in writing_guidelines or "space" in writing_guidelines.lower()
    assert "terminal" not in writing_guidelines.lower()
