"""
Unit & Integration Tests for AI Company Multi-Agent Workforce
============================================================
"""

import json
import pytest
from src.memory.db import memory_db
from src.agents.employee_manager import employee_manager
from src.agents.state_graph import MultiAgentStateGraph, GraphExecutionState
from src.api.main import app


def test_ai_employees_database():
    """Verify default employees are seeded and accessible."""
    employees = memory_db.get_employees()
    assert len(employees) >= 5
    emp_ids = [e["id"] for e in employees]
    assert "emp_human" in emp_ids
    assert "emp_lead_pm" in emp_ids
    assert "emp_researcher" in emp_ids
    assert "emp_developer" in emp_ids
    assert "emp_qa" in emp_ids


def test_collaboration_patterns_database():
    """Verify default collaboration patterns are seeded."""
    patterns = memory_db.get_patterns()
    assert len(patterns) >= 2
    pat_ids = [p["id"] for p in patterns]
    assert "pat_feature_dev" in pat_ids
    assert "pat_research_content" in pat_ids


def test_employee_manager_resolution():
    """Verify tool scoping and prompt generation for an employee."""
    elena = employee_manager.get_employee("emp_researcher")
    assert elena is not None
    assert elena["name"] == "Senior Researcher"

    # Resolve tools
    tools = employee_manager.resolve_tools_for_employee(elena, subfolder_context="kanban_1")
    tool_names = [t.name for t in tools]
    assert "web_search" in tool_names or "read_file" in tool_names

    # Build prompt
    prompt = employee_manager.build_system_prompt(elena, {"project_name": "Test Project", "task_id": "1", "task_title": "Research"})
    assert "Senior Researcher" in prompt
    assert "SOUL" in prompt


def test_state_graph_human_node_suspension():
    """Verify that StateGraph pauses when encountering a Human task."""
    test_graph_def = {
        "nodes": [
            {
                "id": "node_human",
                "title": "User Review",
                "assignee_id": "emp_human",
                "is_human": True,
                "instruction": "Review the plan"
            }
        ],
        "edges": []
    }

    graph = MultiAgentStateGraph(project_id=999, graph_def=test_graph_def)
    state = graph.run()
    assert state.is_suspended is True
    assert "Human action required" in (state.suspend_reason or "")


def test_api_employees_and_patterns_endpoints(client):
    """Verify REST API responses for employees and patterns."""
    # List employees
    res_emp = client.get("/employees")
    assert res_emp.status_code == 200
    data_emp = res_emp.json()
    assert "employees" in data_emp
    assert len(data_emp["employees"]) >= 5

    # Org chart
    res_org = client.get("/employees/org-chart")
    assert res_org.status_code == 200
    data_org = res_org.json()
    assert "org_chart" in data_org

    # Patterns
    res_pat = client.get("/patterns")
    assert res_pat.status_code == 200
    data_pat = res_pat.json()
    assert "patterns" in data_pat
    assert len(data_pat["patterns"]) >= 2


def test_approval_notifications_and_direct_approve(client):
    """Verify approval notifications and 1-click / Telegram approve endpoints."""
    from src.utils.notifications import notify_approval_request
    
    # Test notification builder
    notified = notify_approval_request(
        task_id=101,
        project_name="AI Company Prototype",
        task_title="Review AI Architecture",
        assignee_name="Elena - Researcher",
        instruction="Please approve the system blueprint.",
        artifact_preview="# Architecture Specs\n- Microservices\n- StateGraph"
    )
    # Broadcast succeeds without error
    assert isinstance(notified, int)

    # Test Task creation and Direct 1-Click Approve endpoint
    create_res = client.post("/kanban/tasks", json={
        "title": "Approval Integration Test Task",
        "description": "Needs user signoff",
        "assignee_id": "emp_human",
        "is_human_task": True
    })
    assert create_res.status_code == 200
    task_id = create_res.json()["id"]

    # Call approve endpoint
    app_res = client.post(f"/kanban/tasks/{task_id}/approve", json={
        "notes": "Approved in automated test suite",
        "refined_content": "# Approved Deliverable Content"
    })
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "success"
    assert app_res.json()["new_status"] == "done"

    # Test Telegram /approve webhook command
    import os
    allowed_tg = (os.getenv("TELEGRAM_BOT_ID") or "12345678").split(",")[0].strip() or "12345678"
    gateway_secret = os.getenv("GATEWAY_SECRET", "")
    headers = {"X-Telegram-Bot-Api-Secret-Token": gateway_secret} if gateway_secret else {}
    tg_res = client.post(
        "/webhook/telegram",
        headers=headers,
        json={
            "message": {
                "chat": {"id": allowed_tg},
                "text": f"/approve {task_id}"
            }
        }
    )
    assert tg_res.status_code == 200
    assert tg_res.json()["status"] == "ok"
