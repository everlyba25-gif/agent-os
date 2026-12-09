"""Tests for src/safety/sandbox.py"""

from src.safety.sandbox import is_dangerous


def test_is_dangerous_detects_removal():
    assert is_dangerous("import os; os.remove('file.txt')") is True
    assert is_dangerous("shutil.rmtree('/tmp/x')") is True
    assert is_dangerous("os.system('rm -rf /')") is True


def test_is_dangerous_whitespace_bypass():
    # Bypass attempt with spaces between tokens
    assert is_dangerous("os . remove ( 'x' )") is True


def test_is_dangerous_safe_code():
    assert is_dangerous("print('hello world')") is False
    assert is_dangerous("x = 1 + 2") is False


def test_is_dangerous_ansi_injection():
    assert is_dangerous("code\\x1b[31m") is True
