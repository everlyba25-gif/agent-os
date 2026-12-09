import pytest
from src.agents.workflows.engine import resolve_agent_profile_for_node
from src.agents.employee_manager import employee_manager

def test_resolve_agent_profile_with_employee():
    task = {"id": "n1", "type": "agent", "assignee_id": "emp_developer"}
    profile = resolve_agent_profile_for_node(task)
    assert profile == "emp_developer"

def test_resolve_agent_profile_default():
    task = {"id": "n2", "type": "agent"}
    profile = resolve_agent_profile_for_node(task)
    assert profile == "dag_agent"

def test_resolve_agent_profile_assigned_agent():
    task = {"id": "n3", "type": "agent", "assigned_agent": "emp_qa"}
    profile = resolve_agent_profile_for_node(task)
    assert profile == "emp_qa"

def test_employee_prompt_and_tools_inheritance():
    emp = employee_manager.get_employee("emp_developer")
    assert emp is not None
    assert emp["id"] == "emp_developer"
    
    prompt = employee_manager.build_system_prompt(emp, task_context={"project_name": "test_wf", "task_id": "n1", "task_title": "Code Task"})
    assert "David" in prompt or "Senior Fullstack Developer" in prompt or "IDENTITY" in prompt
    
    tools = employee_manager.resolve_tools_for_employee(emp, subfolder_context="workflow_test")
    tool_names = [t.name for t in tools]
    assert "read_file" in tool_names
    assert "write_file" in tool_names
