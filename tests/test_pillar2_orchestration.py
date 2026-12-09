"""
Tests for Pillar 2: Multi-Agent Orchestration & AI Engine
Validates:
  1. LLMClient multi-provider fallback, retries & circuit breaking
  2. LLMClient native structured output with Pydantic
  3. Event-Driven Task Queue & Token Governor
  4. Batch DB updates in Abort Cascade
  5. Automated Quality Gatekeeper pre-review validation
  6. Autonomous Agent Clarification tool
"""

import os
import uuid
import json
import time
import pytest
from pydantic import BaseModel, Field
from unittest.mock import MagicMock, patch

import src.memory.db as db_module
from src.api.llm_client import LLMClient, LLMResult
from src.agents.queue import TaskEventQueue, TaskEvent, TaskEventType, task_event_queue
from src.safety.gatekeeper import run_quality_gate, GateResult
from src.api.tools.kanban_tools import request_clarification


# ─── 1. LLMClient Fallback & Structured Output Tests ──────────────────────────

class ProjectPlanSchema(BaseModel):
    project_name: str
    milestones: list[str] = Field(default_factory=list)
    estimated_days: int = 1


def test_llm_client_provider_fallback():
    """Verifies that LLMClient falls back to secondary provider if primary fails."""
    mock_configs = [
        {"provider": "FaultyPrimary", "base_url": "https://invalid-url-1.com", "api_key": "bad-key", "model": "bad-model"},
        {"provider": "WorkingSecondary", "base_url": "https://working-url.com", "api_key": "good-key", "model": "good-model"},
    ]
    client = LLMClient(fallback_configs=mock_configs)

    def mock_build(config, timeout=30.0, streaming=False):
        mock_chat = MagicMock()
        if config["provider"] == "FaultyPrimary":
            async def failing_ainvoke(*args, **kwargs):
                raise ConnectionError("Primary provider connection timeout")
            mock_chat.ainvoke = failing_ainvoke
        else:
            async def successful_ainvoke(*args, **kwargs):
                mock_ai_msg = MagicMock()
                mock_ai_msg.content = "Fallback provider response"
                mock_ai_msg.tool_calls = []
                return mock_ai_msg
            mock_chat.ainvoke = successful_ainvoke
        return mock_chat

    with patch.object(client, "_build_langchain_chat", side_effect=mock_build):
        result = client.invoke_sync(["Hello"])
        assert result.success is True
        assert result.content == "Fallback provider response"
        assert result.provider == "WorkingSecondary"
        # Primary provider should be put in cooldown
        assert client.is_provider_cooling_down("FaultyPrimary") is True


def test_llm_client_structured_output():
    """Verifies that LLMClient properly returns structured data parsed into Pydantic model."""
    client = LLMClient()
    expected_data = ProjectPlanSchema(
        project_name="AI Taxi System",
        milestones=["Requirement Spec", "Architecture", "Implementation"],
        estimated_days=14
    )

    def mock_build(config, timeout=30.0, streaming=False):
        mock_chat = MagicMock()
        mock_structured = MagicMock()
        async def mock_ainvoke(*args, **kwargs):
            return expected_data
        mock_structured.ainvoke = mock_ainvoke
        mock_chat.with_structured_output.return_value = mock_structured
        return mock_chat

    with patch.object(client, "_build_langchain_chat", side_effect=mock_build):
        result = client.invoke_sync(
            messages=["Generate plan for AI Taxi"],
            response_model=ProjectPlanSchema
        )
        assert result.success is True
        assert isinstance(result.parsed, ProjectPlanSchema)
        assert result.parsed.project_name == "AI Taxi System"
        assert len(result.parsed.milestones) == 3


# ─── 2. Event-Driven Queue & Concurrency Governor Tests ───────────────────────

def test_task_event_queue_publish_and_handle():
    """Verifies that TaskEventQueue dispatches events to registered handlers."""
    queue = TaskEventQueue(max_concurrent=3)
    handled_events = []

    def handler(event: TaskEvent):
        handled_events.append(event)

    queue.register_handler(handler)
    event = TaskEvent(
        event_type=TaskEventType.TASK_READY,
        task_id=42,
        project_id=1,
        payload={"action": "start"}
    )
    queue.publish(event)

    assert len(handled_events) == 1
    assert handled_events[0].task_id == 42
    assert handled_events[0].event_type == TaskEventType.TASK_READY


def test_token_governor_budget_check():
    """Verifies that Token Governor enforces token_budget_per_task on AI employees."""
    db = db_module.memory_db
    conn = db.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COALESCE(SUM(token_count), 0) FROM system_metrics")
    base_tokens = cursor.fetchone()[0] or 0
    conn.close()

    budget_limit = base_tokens + 500

    db.save_employee({
        "id": "emp_budget_tester",
        "name": "Budget Bot",
        "role_title": "Tester",
        "token_budget_per_task": budget_limit
    })
    task_id = db.add_kanban_task(title="Budget Task")

    queue = TaskEventQueue()
    # base_tokens <= base_tokens + 500 -> allowed
    assert queue.check_token_budget(task_id, "emp_budget_tester") is True

    # Add 600 tokens -> total is base_tokens + 600 > budget_limit
    conn = db.get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO system_metrics (token_count, request_count, api_latency) VALUES (600, 1, 0.05)")
    conn.commit()
    conn.close()

    # Budget exceeded
    assert queue.check_token_budget(task_id, "emp_budget_tester") is False


# ─── 3. Batch DB Writes in Abort Cascade Test ─────────────────────────────────

def test_batch_update_workflow_node_status():
    """Verifies that batch_update_workflow_node_status updates all nodes in a single DB query."""
    db = db_module.memory_db
    crew_id = f"crew_{uuid.uuid4().hex[:6]}"
    nodes_to_abort = [
        ("node_step_1", "aborted", "Ancestor failed"),
        ("node_step_2", "aborted", "Ancestor failed"),
        ("node_step_3", "aborted", "Ancestor failed"),
    ]

    db.batch_update_workflow_node_status(crew_id, nodes_to_abort)

    results = db.get_workflow_results(crew_id)
    assert len(results) == 3
    assert all(r["status"] == "aborted" for r in results)


# ─── 4. Automated Quality Gatekeeper Tests ────────────────────────────────────

def test_quality_gatekeeper_validation(tmp_path):
    """Verifies that run_quality_gate validates Python AST, existence, and rejects syntax errors."""
    # 1. Valid Python file
    valid_file = tmp_path / "valid_code.py"
    valid_file.write_text("def hello():\n    return 'world'\n")
    task_valid = {"id": 1, "output_artifact_path": str(valid_file)}
    res_valid = run_quality_gate(task_valid)
    assert res_valid.passed is True

    # 2. Syntax Error in Python file
    invalid_file = tmp_path / "syntax_error.py"
    invalid_file.write_text("def broken_func(\n    invalid code without closing paren\n")
    task_invalid = {"id": 2, "output_artifact_path": str(invalid_file)}
    res_invalid = run_quality_gate(task_invalid)
    assert res_invalid.passed is False
    assert res_invalid.error_type == "SYNTAX_ERROR"

    # 3. Missing file
    task_missing = {"id": 3, "output_artifact_path": str(tmp_path / "non_existent.py")}
    res_missing = run_quality_gate(task_missing)
    assert res_missing.passed is False
    assert res_missing.error_type == "ARTIFACT_MISSING"

    # 4. Dangerous script
    dangerous_file = tmp_path / "dangerous.py"
    dangerous_file.write_text("import os\nos.system('rm -rf /')\n")
    task_dangerous = {"id": 4, "output_artifact_path": str(dangerous_file)}
    res_dangerous = run_quality_gate(task_dangerous)
    assert res_dangerous.passed is False
    assert res_dangerous.error_type == "SECURITY_RISK"


# ─── 5. Autonomous Agent Clarification Tool Test ──────────────────────────────

def test_agent_request_clarification_tool():
    """Verifies that request_clarification creates a task activity log and blocks task."""
    db = db_module.memory_db
    task_id = db.add_kanban_task(title="Clarification Task")
    db.update_task_status(task_id, "running")

    res = request_clarification.invoke({
        "task_id": task_id,
        "question": "Which database schema should we use for user authentication?",
        "target_agent": "emp_lead_pm"
    })

    assert f"Task #{task_id}" in str(res)

    # Verify task status is now blocked
    task = db.get_task_by_id(task_id)
    assert task is not None
    assert task["status"] == "blocked"
    assert "Needs clarification" in (task.get("result") or "")

    # Verify activity log was recorded
    activities = db.get_task_activities(task_id)
    assert len(activities) > 0
    assert activities[0]["activity_type"] == "CLARIFICATION"
    assert "@emp_lead_pm" in activities[0]["content"]
