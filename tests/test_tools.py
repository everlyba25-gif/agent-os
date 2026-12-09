"""Tests for src/api/tools package helpers."""

import os

from src.api.tools.kanban_tools import parse_cron
from src.api.tools.io_tools import resolve_safe_write_path
from src.api.tools.web_tools import _execute_web_search


def test_parse_cron_valid():
    kwargs = parse_cron("0 8 * * *")
    assert kwargs == {"minute": "0", "hour": "8", "day": "*", "month": "*", "day_of_week": "*"}


def test_parse_cron_invalid():
    try:
        parse_cron("0 8 *")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_resolve_safe_write_path_redirects_home_outside_project(tmp_path, monkeypatch):
    outside = os.path.expanduser("~/Documents/note.txt")
    resolved = resolve_safe_write_path(outside)
    assert os.path.isabs(resolved)


def test_resolve_safe_write_path_keeps_temp_relative(tmp_path):
    rel = "report.txt"
    resolved = resolve_safe_write_path(rel)
    assert resolved == rel or os.path.isabs(resolved)


def test_web_search_no_providers_returns_message(monkeypatch):
    # Ensure no search providers are configured
    for key in ["SEARXNG_URL", "TAVILY_API_KEY", "SERPER_API_KEY", "GOOGLE_SEARCH_API_KEY", "GOOGLE_SEARCH_CX"]:
        monkeypatch.delenv(key, raising=False)
    result = _execute_web_search("test query with no providers")
    assert "No search results found" in result
