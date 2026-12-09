"""Tests for src/agents/harness.py helpers and executor factory."""

import os
from unittest.mock import MagicMock

from src.agents.harness import (
    _enforce_temp_path,
    HarnessConfig,
    PROFILE_CHAT,
    PROFILE_CRON,
    PROFILE_KANBAN_RESEARCHER,
    PROFILE_KANBAN_CODER,
    create_harnessed_executor,
)


def test_enforce_temp_path_relative_filename():
    resolved = _enforce_temp_path("file.txt")
    assert "temp" in resolved.replace("\\", "/")
    assert resolved.endswith("file.txt")


def test_enforce_temp_path_absolute_forced_into_temp():
    resolved = _enforce_temp_path("/abs/path/file.txt")
    assert "temp" in resolved.replace("\\", "/")
    assert resolved.endswith("file.txt")
    assert "/abs/path" not in resolved.replace("\\", "/")


def test_enforce_temp_path_already_in_temp_kept():
    resolved = _enforce_temp_path("temp/x.txt")
    assert "temp" in resolved.replace("\\", "/")
    assert resolved.endswith("x.txt")


def test_enforce_temp_path_with_subfolder():
    from src.agents.harness import execution_subfolder
    token = execution_subfolder.set("bug-hunter")
    try:
        resolved = _enforce_temp_path("report.md")
        norm = resolved.replace("\\", "/")
        assert "temp/bug-hunter/report.md" in norm

        # Test stripping leading ./temp/
        resolved_prefix = _enforce_temp_path("./temp/report.md")
        norm_prefix = resolved_prefix.replace("\\", "/")
        assert "temp/bug-hunter/report.md" in norm_prefix
    finally:
        execution_subfolder.reset(token)


def test_harness_config_dataclass():
    cfg = HarnessConfig(tools=[], max_iterations=5, max_execution_time=10, surface="chat")
    assert cfg.tools == []
    assert cfg.max_iterations == 5
    assert cfg.max_execution_time == 10
    assert cfg.surface == "chat"


def test_profiles_fields():
    for profile in (PROFILE_CHAT, PROFILE_CRON, PROFILE_KANBAN_RESEARCHER, PROFILE_KANBAN_CODER):
        assert isinstance(profile.surface, str) and profile.surface
        assert isinstance(profile.max_iterations, int)
        assert isinstance(profile.max_execution_time, int)
        assert isinstance(profile.tools, list)


def test_profiles_specific_values():
    assert PROFILE_CHAT.surface == "chat"
    assert PROFILE_CHAT.max_iterations >= 25
    assert PROFILE_CHAT.max_execution_time >= 300

    assert PROFILE_CRON.surface == "cron"
    assert PROFILE_CRON.max_iterations == 8
    assert PROFILE_CRON.max_execution_time == 300

    assert PROFILE_KANBAN_RESEARCHER.surface == "kanban_researcher"
    assert PROFILE_KANBAN_RESEARCHER.max_iterations >= 6
    assert PROFILE_KANBAN_RESEARCHER.max_execution_time >= 120

    assert PROFILE_KANBAN_CODER.surface == "kanban_coder"
    assert PROFILE_KANBAN_CODER.max_iterations >= 6
    assert PROFILE_KANBAN_CODER.max_execution_time >= 120


def test_create_harnessed_executor(monkeypatch):
    monkeypatch.setattr(
        "src.agents.harness.create_tool_calling_agent", lambda *a, **k: MagicMock()
    )
    monkeypatch.setattr(
        "src.agents.harness.AgentExecutor", lambda *a, **k: MagicMock()
    )
    executor = create_harnessed_executor("llm", "prompt", PROFILE_CHAT)
    assert executor is not None
