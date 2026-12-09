"""Tests for src/utils/telegram_format.py"""

from src.utils.telegram_format import format_message, _escape_mdv2


def test_escape_mdv2_escapes_special_chars():
    out = _escape_mdv2("hello.world*test")
    assert "\\." in out
    assert "\\*" in out


def test_format_message_preserves_plain_text():
    assert format_message("plain text") == "plain text"


def test_format_message_converts_headers():
    out = format_message("# Heading")
    assert "*Heading*" in out


def test_format_message_handles_code_blocks():
    out = format_message("```\nprint('x')\n```")
    assert "```" in out


def test_format_message_wraps_tables():
    md = "| A | B |\n| - | - |\n| 1 | 2 |"
    out = format_message(md)
    assert "A" in out and "B" in out
