import pytest
from src.agents.runner import check_tool_approval_required
from src.memory.db import memory_db

def test_approval_interceptor_autonomous_blocked():
    session_id = "test_sess_intercept"
    agent_id = "emp_dev"
    tool_name = "bash_command"
    tool_input = {"command": "rm -rf /Users/dmhoang/important_data"}

    # Autonomous execution -> Intercepted
    is_intercepted, approval_id, reason = check_tool_approval_required(
        session_id=session_id,
        agent_id=agent_id,
        tool_name=tool_name,
        tool_input=tool_input,
        is_autonomous=True
    )
    assert is_intercepted is True
    assert isinstance(approval_id, int)
    assert approval_id > 0

def test_approval_interceptor_chat_passes():
    session_id = "test_sess_chat"
    agent_id = "emp_dev"
    tool_name = "file_writer"
    tool_input = {"path": "scratch/note.txt", "content": "meeting notes"}

    # Regular interactive chat -> Not intercepted
    is_intercepted, approval_id, reason = check_tool_approval_required(
        session_id=session_id,
        agent_id=agent_id,
        tool_name=tool_name,
        tool_input=tool_input,
        is_autonomous=False
    )
    assert is_intercepted is False
    assert approval_id is None
