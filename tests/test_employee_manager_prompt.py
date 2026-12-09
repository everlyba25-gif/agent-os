import pytest
from src.agents.employee_manager import employee_manager

def test_build_system_prompt_includes_boundaries_and_non_goals():
    emp = {
        "name": "Projects Manager",
        "role_title": "Project Coordinator",
        "department": "Management",
        "responsibilities": ["Track milestones", "Coordinate specialist bots"],
        "non_goals": ["Never write production code directly", "Never do specialist work"],
        "working_state_files": ["projects/active_projects.json"],
        "soul_markdown": "Deliver organized, unblocked workflow coordination."
    }
    prompt = employee_manager.build_system_prompt(emp)
    assert "STRICT ROLE BOUNDARIES" in prompt
    assert "CORE RESPONSIBILITIES" in prompt
    assert "Track milestones" in prompt
    assert "EXPLICIT NON-GOALS" in prompt
    assert "Never do specialist work" in prompt
    assert "WORKING STATE AS SOURCE OF TRUTH" in prompt
    assert "projects/active_projects.json" in prompt

def test_build_system_prompt_backward_compatible():
    # If legacy employee doesn't have responsibilities/non_goals, it still compiles gracefully
    emp = {
        "name": "Legacy Bot",
        "role_title": "Generalist",
        "department": "Operations",
        "soul_markdown": "Be helpful."
    }
    prompt = employee_manager.build_system_prompt(emp)
    assert "Legacy Bot" in prompt
    assert "Be helpful." in prompt
