"""Tests for src/agents/orchestrator.py pure helper functions and path variables."""

from src.agents.orchestrator import (
    get_tools_for_role,
    get_role_prompt,
    get_system_prompt_for_type,
    build_upstream_context,
)
from src.utils.path_utils import normalize_file_path_variables
from src.agents.harness import cron_terminal, _enforce_temp_path, execution_subfolder


def _names(tools):
    return [t.name for t in tools]


def test_get_tools_for_role_input():
    tools = get_tools_for_role("input")
    assert isinstance(tools, list)
    assert tools == []


def test_get_tools_for_role_router():
    tools = get_tools_for_role("router")
    assert isinstance(tools, list)
    names = _names(tools)
    assert "memory" in names
    assert "read_file" in names


def test_get_tools_for_role_tool():
    tools = get_tools_for_role("tool")
    names = _names(tools)
    for expected in ("web_search", "web_extract", "read_file", "memory"):
        assert expected in names


def test_get_tools_for_role_output():
    tools = get_tools_for_role("output")
    names = _names(tools)
    for expected in ("write_file", "update_memory", "memory", "read_file"):
        assert expected in names


def test_get_tools_for_role_agent_returns_isolated_tools():
    from src.api.tools import AGENT_TOOLS

    tools = get_tools_for_role("agent")
    names = _names(tools)
    expected_names = [t.name for t in AGENT_TOOLS if t.name != "run_workflow"]
    assert len(tools) == len(expected_names)
    assert set(names) == set(expected_names)
    assert "write_file" in names
    assert "terminal" in names


def test_get_role_prompt_nonempty_and_distinct():
    researcher = get_role_prompt("researcher")
    coder = get_role_prompt("coder")
    fallback = get_role_prompt("something_else")
    assert isinstance(researcher, str) and researcher
    assert isinstance(coder, str) and coder
    assert isinstance(fallback, str) and fallback
    assert researcher != coder
    assert researcher != fallback


def test_get_system_prompt_for_type_contains_label():
    for node_type in ("router", "tool", "output", "agent"):
        prompt = get_system_prompt_for_type(node_type, "MY_TASK_LABEL")
        assert isinstance(prompt, str) and prompt
        assert "MY_TASK_LABEL" in prompt
    # input prompt is static (no label interpolation) but must be non-empty
    input_prompt = get_system_prompt_for_type("input", "MY_TASK_LABEL")
    assert isinstance(input_prompt, str) and input_prompt


def test_build_upstream_context_includes_output():
    tid = "t1"
    adj_in = {tid: [{"from": "p1"}]}
    node_results = {"p1": "hello"}
    tasks_by_id = {}
    ctx = build_upstream_context(tid, adj_in, node_results, tasks_by_id)
    assert "hello" in ctx


def test_build_upstream_context_no_incoming_empty():
    tid = "t1"
    adj_in = {tid: []}
    node_results = {}
    tasks_by_id = {}
    ctx = build_upstream_context(tid, adj_in, node_results, tasks_by_id)
    assert ctx == ""


def test_normalize_file_path_variables_dynamic_placeholders():
    # Test {{timestamp}}, {{date}}, {{run_id}}
    res = normalize_file_path_variables("output_{{timestamp}}_{{date}}_{{run_id}}.mp4")
    assert "{{" not in res
    assert "}}" not in res
    assert "output_" in res
    assert ".mp4" in res


def test_normalize_file_path_variables_custom_job_prefix():
    # Test fallback default value
    res_default = normalize_file_path_variables("{{job_prefix|dubbing}}_input.mp4", {})
    assert res_default == "dubbing_input.mp4"

    # Test explicit variable override
    res_custom = normalize_file_path_variables("{{job_prefix|dubbing}}_input.mp4", {"job_prefix": "lecture_01"})
    assert res_custom == "lecture_01_input.mp4"


def test_cron_terminal_sandbox_path_guard():
    # Test that dangerous path escape commands are blocked
    blocked_res = cron_terminal.invoke({"command": "find /Users/dmhoang/Downloads -name '*.mp4'"})
    assert "Access denied" in blocked_res
    assert "strictly confined" in blocked_res

    blocked_res_ls = cron_terminal.invoke({"command": "ls -la /Users/dmhoang/Downloads/"})
    assert "Access denied" in blocked_res_ls


def test_run_scoped_workspace_enforce_temp_path():
    token = execution_subfolder.set("workflows/workflow_video-dubbing-online/runs/20260902_150000_abc123")
    try:
        resolved = _enforce_temp_path("dubbing_input.mp4")
        assert "workflows/workflow_video-dubbing-online/runs/20260902_150000_abc123/dubbing_input.mp4" in resolved
    finally:
        execution_subfolder.reset(token)
