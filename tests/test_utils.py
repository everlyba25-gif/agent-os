"""Tests for utility modules: telegram_format, i18n, prompt_builder."""

import os

import pytest

from src.utils.telegram_format import format_message, _escape_mdv2
from src.api.prompt_builder import build_system_prompt


def test_escape_mdv2_basic():
    assert _escape_mdv2("a.b(c)") == r"a\.b\(c\)"


def test_bold_to_mdv2():
    assert format_message("**bold**") == "*bold*"


def test_italic_to_mdv2():
    assert format_message("*italic*") == "_italic_"


def test_strike_to_mdv2():
    assert format_message("~~strike~~") == "~strike~"


def test_inline_code_preserved():
    assert format_message("`code`") == "`code`"


def test_fenced_code_preserved():
    assert format_message("```\ncode\n```") == "```\ncode\n```"


def test_header_to_mdv2():
    assert format_message("# Title") == "*Title*"


def test_table_to_bullets():
    table = "| a | b |\n|---|---|\n| 1 | 2 |"
    out = format_message(table)
    assert "•" in out
    assert "a" in out and "b" in out
    assert "\n|" not in out.replace(" |", "") or "| a | b |" not in out


def test_empty_string():
    assert format_message("") == ""


def test_escape_special_chars():
    out = format_message("Hello. World (test)")
    assert "\\." in out
    assert "\\(" in out
    assert "\\)" in out


ENV_BACKUP = {}


@pytest.fixture
def vi_env(monkeypatch):
    monkeypatch.setenv("LANGUAGE", "vi")


def test_translator_identity_vi(vi_env):
    from src.i18n import get_translator
    _ = get_translator()
    assert _("hello") == "hello"


def test_prompt_builder_soul_override():
    out = build_system_prompt(session_id="s1", soul_override="I am soul")
    assert "I am soul" in out
    assert "s1" in out


def test_prompt_builder_gpt_hint():
    out = build_system_prompt(session_id="s", model="gpt-4")
    assert "Model Guidelines" in out


def test_prompt_builder_gemini_hint():
    out = build_system_prompt(session_id="s", model="gemini-1.5-pro")
    assert "Model Guidelines (Gemini)" in out


def test_prompt_builder_telegram_hint():
    out = build_system_prompt(session_id="s", platform="telegram")
    assert "Telegram" in out
