"""Tests for src/api/tools/skill_tools.py."""

import os
import subprocess

import pytest

from src.api.tools import skill_tools

from src.api.tools import skill_tools


def test_read_skill(monkeypatch):
    from src.skills.manager import skill_manager

    monkeypatch.setattr(skill_manager, "read_skill", lambda name, fp=None: "content")
    assert skill_tools.read_skill.invoke({"skill_name": "x"}) == "content"


def test_skill_manage_draft(monkeypatch):
    from src.skills.manager import skill_manager

    monkeypatch.setattr(skill_manager, "draft_skill", lambda name, content: "drafted")
    assert skill_tools.skill_manage.invoke({"action": "draft", "skill_name": "x"}) == "drafted"


def test_skill_manage_unsupported():
    assert "Unsupported" in skill_tools.skill_manage.invoke({"action": "nope", "skill_name": "x"})


def test_run_skill_missing_dir(monkeypatch):
    monkeypatch.setattr(skill_tools.os.path, "exists", lambda p: False)
    out = skill_tools.run_skill.invoke({"skill_name": "nope", "action": "run"})
    assert "does not exist" in out


def test_run_skill_executes(monkeypatch):
    project_root = os.path.abspath(os.path.join(os.path.dirname(skill_tools.__file__), "..", ".."))
    skill_dir = os.path.join(project_root, "skills", "demo")

    monkeypatch.setattr(skill_tools.os.path, "exists", lambda p: True)
    monkeypatch.setattr(skill_tools, "check_prerequisites", lambda p: ([], []))
    monkeypatch.setattr(skill_tools, "_resolve_script", lambda d, a: os.path.join(skill_dir, "run.py"))
    monkeypatch.setattr(skill_tools, "_redirect_home_paths_to_temp", lambda a, r: a)
    monkeypatch.setattr(skill_tools.shutil, "which", lambda c: "/usr/bin/x")

    cp = subprocess.CompletedProcess(args="x", returncode=0, stdout="out", stderr="")
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: cp)

    out = skill_tools.run_skill.invoke({"skill_name": "demo", "action": "run", "action_args": ""})
    assert "out" in out
    assert "Exit Code: 0" in out


def test_redirect_home_paths_to_temp():
    project_root = "/proj"
    args = 'search --path ~/Documents/file.txt'
    out = skill_tools._redirect_home_paths_to_temp(args, project_root)
    assert "temp" in out
    assert "~" not in out


def test_is_search_result_empty():
    assert skill_tools._is_search_result_empty("search", 0, "[]", "") is True
    assert skill_tools._is_search_result_empty("search", 1, "no results", "") is True
    assert skill_tools._is_search_result_empty("run", 0, "real output", "") is False
    assert skill_tools._is_search_result_empty("search", 0, "real output here", "") is False


def test_markdown_exporter_auto_aligns_output_directory(monkeypatch):
    captured_cmd = []

    def fake_run(cmd, **kwargs):
        captured_cmd.extend(cmd)
        return subprocess.CompletedProcess(args=cmd, returncode=0, stdout="success", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr(skill_tools.shutil, "which", lambda c: "/usr/local/bin/markdown-exporter")
    monkeypatch.setattr(skill_tools.os.path, "exists", lambda p: True)

    # Call with input in subfolder and bare output filename
    out = skill_tools.run_skill.invoke({
        "skill_name": "markdown-exporter",
        "action": "export",
        "action_args": "--input trong-sinh-nu-doc-vu/book.md --output book.pdf"
    })

    assert "Exit Code: 0" in out
    # Verify that captured_cmd automatically aligned book.pdf to trong-sinh-nu-doc-vu/book.pdf
    assert "trong-sinh-nu-doc-vu/book.md" in captured_cmd
    assert "trong-sinh-nu-doc-vu/book.pdf" in captured_cmd

