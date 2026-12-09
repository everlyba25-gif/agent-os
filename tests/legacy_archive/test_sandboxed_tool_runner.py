import pytest
from src.agents.sandboxed_tool_runner import execute_sandboxed_tool

def test_execute_sandboxed_tool_dispatch():
    res = execute_sandboxed_tool(
        tool_name="bash_command",
        tool_args={"command": "echo 'Sandboxed Execution OK'"},
        workspace_path="/tmp"
    )
    assert res["success"] is True
    assert "Sandboxed Execution OK" in res["output"]

def test_execute_sandboxed_tool_missing_command():
    res = execute_sandboxed_tool(
        tool_name="bash_command",
        tool_args={},
        workspace_path="/tmp"
    )
    assert res["success"] is False
    assert "No command specified" in res["error"]
