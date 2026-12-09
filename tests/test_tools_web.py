"""Tests for src/api/tools/web_tools.py."""

import json
from unittest.mock import MagicMock

import pytest

from src.api.tools import web_tools


def test_extract_query_from_args_flags():
    assert web_tools.extract_query_from_args("-n 5 hello world") == "hello world"


def test_extract_query_from_args_long_flag():
    assert web_tools.extract_query_from_args("--top 3 find x") == "find x"


def test_extract_query_from_args_plain():
    assert web_tools.extract_query_from_args("plain query") == "plain query"


def _mock_urlopen(monkeypatch, payload_bytes):
    resp = MagicMock()
    resp.read.return_value = payload_bytes
    resp.__enter__.return_value = resp
    resp.__exit__.return_value = False
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: resp)
    return resp


def test_execute_web_search_searxng(monkeypatch):
    monkeypatch.setattr("os.getenv", lambda k, d=None: "http://searxng.local" if k == "SEARXNG_URL" else None)
    payload = json.dumps(
        {"results": [{"title": "T", "url": "http://t", "content": "snippet"}]}
    ).encode("utf-8")
    _mock_urlopen(monkeypatch, payload)

    out = web_tools._execute_web_search("hello")
    data = json.loads(out)
    assert data["success"] is True
    assert data["data"][0]["url"] == "http://t"
    assert data["data"][0]["title"] == "T"


def test_execute_web_search_wikipedia_fallback(monkeypatch):
    monkeypatch.setattr("os.getenv", lambda k, d=None: None)
    wiki = json.dumps(
        ["hello", ["Hello (word)"], ["A greeting."], ["http://en.wikipedia.org/wiki/Hello"]]
    ).encode("utf-8")
    _mock_urlopen(monkeypatch, wiki)

    out = web_tools._execute_web_search("hello")
    assert "Wikipedia" in out
    assert "Hello" in out


def test_web_search_returns_search_output(monkeypatch):
    monkeypatch.setattr("os.getenv", lambda k, d=None: None)
    wiki = json.dumps(
        ["hello", ["Hello"], ["A greeting."], ["http://en.wikipedia.org/wiki/Hello"]]
    ).encode("utf-8")
    _mock_urlopen(monkeypatch, wiki)

    out = web_tools.web_search.invoke({"query": "hello"})
    assert "Wikipedia" in out


def test_web_extract(monkeypatch):
    import sys
    monkeypatch.setitem(sys.modules, "crawl4ai", None)
    html = b"<html><head><style>x</style></head><body><p>Extracted text here</p></body></html>"
    _mock_urlopen(monkeypatch, html)

    class _FakeResp:
        headers = {"Content-Type": "text/html"}
        def read(self): return html
        def __enter__(self): return self
        def __exit__(self, *args): pass

    class _FakeOpener:
        def open(self, req, timeout=10): return _FakeResp()

    monkeypatch.setattr("urllib.request.build_opener", lambda *a, **kw: _FakeOpener())

    out = json.loads(web_tools.web_extract.invoke({"urls": ["http://example.com"]}))
    assert "Extracted text here" in out["http://example.com"]
