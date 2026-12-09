import pytest
import os
import threading
from unittest.mock import MagicMock, patch

from src.utils.text_utils import (
    auto_close_reasoning_tags,
    has_incomplete_scratchpad,
    clean_thinking,
    format_thinking_content,
    parse_llm_json
)
from src.skills.manager import load_preloaded_skills
from src.agents.harness import (
    sandboxed_write_file,
    sandboxed_terminal,
    get_sandboxed_tools,
    cron_write_file,
    kanban_write_file,
    cron_terminal,
    kanban_terminal,
    execution_subfolder
)
from src.agents.runner import (
    execute_runner_with_fallbacks,
    generate_text_with_fallbacks
)
from src.agents.cancellation import (
    register_cancellation_event,
    signal_cancellation,
    is_task_cancelled,
    unregister_cancellation_event,
    active_cron_cancels,
    active_workflow_cancels,
    active_kanban_cancels
)
from src.agents.crons.delivery import _deliver_cron_result


def test_text_utils_reasoning_tags():
    # Incomplete tag test
    unclosed = "Reasoning start: <think>I need to check files"
    assert has_incomplete_scratchpad(unclosed) is True
    repaired = auto_close_reasoning_tags(unclosed)
    assert repaired.endswith("</think>")

    # Clean thinking
    think_text = "Thực thi công cụ `web_search`\n```python\nprint(1)\n```\nHere is my actual conclusion."
    cleaned = clean_thinking(think_text)
    assert "web_search" in cleaned
    assert "Here is my actual conclusion." in cleaned
    assert "print(1)" not in cleaned

    # Format thinking content
    result_dict = {"output": "<think>Thinking through steps</think>Hello world!"}
    formatted = format_thinking_content(result_dict)
    assert "<think>" in formatted
    assert result_dict["output"] == "Hello world!"


def test_text_utils_parse_llm_json():
    # Raw JSON
    assert parse_llm_json('{"key": "value"}') == {"key": "value"}

    # Markdown code fence JSON
    markdown_json = "```json\n{\n  \"action\": \"CREATE\",\n  \"count\": 5\n}\n```"
    assert parse_llm_json(markdown_json) == {"action": "CREATE", "count": 5}

    # Code fence without 'json' tag
    raw_fence = "```\n[1, 2, 3]\n```"
    assert parse_llm_json(raw_fence) == [1, 2, 3]

    # Text surrounding json
    embedded = "Here is the response you asked for:\n{\"status\": \"ok\"}\nHope this helps!"
    assert parse_llm_json(embedded) == {"status": "ok"}

    # Invalid JSON with default fallback
    assert parse_llm_json("not valid json", default={"fallback": True}) == {"fallback": True}


def test_load_preloaded_skills():
    # Empty inputs
    assert load_preloaded_skills("") == ""
    assert load_preloaded_skills(None) == ""

    # Mocking skill cache
    with patch("src.skills.manager.skill_cache.read_skill") as mock_read:
        mock_read.side_effect = lambda s: f"Skill instructions for {s}" if s != "invalid" else "Error: not found"
        loaded = load_preloaded_skills("tts-vietnamese, invalid, research")
        assert "=== Preloaded Skill: tts-vietnamese ===" in loaded
        assert "=== Preloaded Skill: research ===" in loaded
        assert "invalid" not in loaded


def test_unified_sandboxed_tools():
    # Test alias identity
    assert cron_write_file == sandboxed_write_file
    assert kanban_write_file == sandboxed_write_file
    assert cron_terminal == sandboxed_terminal
    assert kanban_terminal == sandboxed_terminal

    # Test get_sandboxed_tools replaces write_file and terminal
    tools = get_sandboxed_tools("kanban/proj_1/task_10")
    tool_names = [t.name for t in tools]
    assert "write_file" in tool_names
    assert "terminal" in tool_names

    write_t = next(t for t in tools if t.name == "write_file")
    assert write_t == sandboxed_write_file

    term_t = next(t for t in tools if t.name == "terminal")
    assert term_t == sandboxed_terminal


def test_sandboxed_terminal_path_guard():
    token = execution_subfolder.set("test_sandbox_task")
    try:
        # Command trying to escape via absolute path
        res = sandboxed_terminal.invoke({"command": "ls /etc/hosts"})
        assert "Error: Access denied" in res or "confined to the local task workspace" in res

        # Command trying to cd outside
        res_cd = sandboxed_terminal.invoke({"command": "cd ../../../ && ls"})
        assert "Error: Access denied" in res_cd
    finally:
        execution_subfolder.reset(token)


def test_cancellation_registry():
    # Register and verify
    evt = register_cancellation_event("cron", 9999)
    assert isinstance(evt, threading.Event)
    assert not is_task_cancelled("cron", 9999)
    assert 9999 in active_cron_cancels

    # Signal
    assert signal_cancellation("cron", 9999) is True
    assert is_task_cancelled("cron", 9999) is True

    # Unregister
    unregister_cancellation_event("cron", 9999)
    assert 9999 not in active_cron_cancels

    # Kanban cancellation
    k_evt = register_cancellation_event("kanban", 8888)
    assert 8888 in active_kanban_cancels
    signal_cancellation("kanban", 8888)
    assert is_task_cancelled("kanban", 8888) is True
    unregister_cancellation_event("kanban", 8888)


def test_generate_text_with_fallbacks_success():
    with patch("src.api.llm.get_llm") as mock_get_llm:
        mock_llm = MagicMock()
        mock_res = MagicMock()
        mock_res.content = "Generated result from fallback chain"
        mock_llm.invoke.return_value = mock_res
        mock_get_llm.return_value = mock_llm

        res = generate_text_with_fallbacks("Analyze this prompt")
        assert res == "Generated result from fallback chain"


def test_cron_delivery_delegation():
    with patch("src.memory.db.memory_db.get_channel_config") as mock_cfg, \
         patch("src.agents.crons.delivery.send_message_to_channel") as mock_send, \
         patch("src.memory.db.memory_db.append_cron_run_log") as mock_log:

        mock_cfg.return_value = {"platform": "Telegram", "webhook_url": "12345", "bot_token": "token"}
        mock_send.return_value = True

        _deliver_cron_result(
            task_id=1,
            title="Daily Digest",
            run_id="run123",
            delivery_content="Daily summary content",
            filename="report.md",
            deliver_to="Telegram"
        )

        mock_send.assert_called_once()
        args, kwargs = mock_send.call_args
        assert args[0]["platform"] == "Telegram"
        assert "Daily Digest" in args[1]
