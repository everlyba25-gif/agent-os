"""Tests for src/api/tools/io_tools.py."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from src.api.tools import io_tools
from src.safety.file_safety import global_read_tracker


class _FakeTracker:
    def __init__(self, result):
        self._result = result
        self.calls = []

    def track(self, file_path, offset, limit):
        self.calls.append((file_path, offset, limit))
        return self._result

    def reset_consecutive_reads(self):
        pass


def test_resolve_safe_write_path_home(monkeypatch):
    result = io_tools.resolve_safe_write_path("~/.bashrc")
    assert "temp" in result.lower()


def test_resolve_safe_write_path_outside_project():
    result = io_tools.resolve_safe_write_path("/tmp/x.txt")
    assert result == "/tmp/x.txt"


def test_resolve_safe_write_path_in_project(tmp_path):
    project_root = Path(io_tools.__file__).resolve().parent.parent.parent
    in_proj = project_root / "src" / "x.py"
    result = io_tools.resolve_safe_write_path(str(in_proj))
    assert result == str(in_proj)


def test_read_file_success(tmp_path, monkeypatch):
    f = tmp_path / "data.txt"
    f.write_text("line one\nline two\n", encoding="utf-8")

    monkeypatch.setattr(io_tools, "check_read_safety", lambda p: None)
    monkeypatch.setattr(
        io_tools,
        "global_read_tracker",
        _FakeTracker({"status": "proceed"}),
    )

    out = io_tools.read_file.invoke({"file_path": str(f)})
    assert "line one" in out
    assert "line two" in out


def test_read_file_blocked(tmp_path, monkeypatch):
    f = tmp_path / "data.txt"
    f.write_text("secret\n", encoding="utf-8")

    monkeypatch.setattr(io_tools, "check_read_safety", lambda p: None)
    monkeypatch.setattr(
        io_tools,
        "global_read_tracker",
        _FakeTracker({"status": "blocked", "message": "rate limited"}),
    )

    out = json.loads(io_tools.read_file.invoke({"file_path": str(f)}))
    assert out["error"] == "rate limited"


def test_write_file_success(tmp_path, monkeypatch):
    target = tmp_path / "out.txt"

    monkeypatch.setattr(io_tools, "check_write_safety", lambda p, force_run=False: None)
    monkeypatch.setattr(io_tools, "create_checkpoint", lambda *a, **kw: "ok")

    out = io_tools.write_file.invoke({"file_path": str(target), "content": "hello"})
    assert "Successfully wrote" in out
    assert target.read_text(encoding="utf-8") == "hello"


def test_terminal_success(monkeypatch):
    cp = subprocess.CompletedProcess(args="echo hello", returncode=0, stdout="hello", stderr="")
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: cp)

    out = io_tools.terminal.invoke({"command": "echo hello"})
    assert "hello" in out
    assert "Exit Code: 0" in out


def test_terminal_checkpoint_for_rm(monkeypatch):
    cp = subprocess.CompletedProcess(args="rm x", returncode=0, stdout="", stderr="")
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: cp)
    called = {}
    monkeypatch.setattr(io_tools, "create_checkpoint", lambda m: called.setdefault("c", m))

    io_tools.terminal.invoke({"command": "rm -rf x"})
    assert "c" in called


def test_update_memory_invalid_layer():
    out = io_tools.update_memory.invoke({"layer": "FOO", "new_content": "x"})
    assert "Invalid layer" in out


def test_memory_read(monkeypatch):
    from src.memory.store import memory_store

    monkeypatch.setattr(memory_store, "read", lambda t: {"entries": []})

    out = json.loads(io_tools.memory.invoke({"action": "read", "target": "memory"}))
    assert out["entries"] == []


def test_memory_add(monkeypatch):
    from src.memory.store import memory_store

    monkeypatch.setattr(memory_store, "add", lambda t, c: {"success": True})

    out = json.loads(
        io_tools.memory.invoke({"action": "add", "target": "memory", "content": "x"})
    )
    assert out["success"] is True


def test_memory_invalid_target():
    out = json.loads(io_tools.memory.invoke({"action": "read", "target": "bogus"}))
    assert out["success"] is False


def test_memory_unknown_action():
    out = json.loads(io_tools.memory.invoke({"action": "frobnicate", "target": "memory"}))
    assert out["success"] is False
