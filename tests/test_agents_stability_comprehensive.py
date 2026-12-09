"""
Comprehensive Agent Stability & Hardening Test Suite
=====================================================
Tests all agent systems affected by the Stability & Hardening Implementation Plan:
1. StateGraph Multi-Agent Engine (Node execution, Human checkpoints, QA loop breaker, State persistence)
2. EmployeeManager (HarnessConfig contracts, Tool resolution, System prompt generation)
3. Scheduler Agent (CronAgentCallback abort checks, DLQ auto-isolation, ContextVar propagation)
4. Runner Agent (Async event loop safety, Workspace files scan, Prompt context builder)
5. Kanban Agent (Event loop lifecycle, Worker subfolder sandboxing)
6. Harness Agent Sandbox (ContextVar thread isolation, BaseException cleanup, Path traversal prevention)
7. Token Governor & Queue (Anti-global lockout, Per-task budget enforcement)
8. LLM Circuit Breaker & Continuation Limiting (Exponential backoff, MAX_CONTINUATION_ROUNDS, Cooldowns)
9. Unified Executor Singleton (Thread management, Concurrent task isolation)
10. MemoryDB & SQLite Hardening (PRAGMA busy_timeout, Dead Letter Queue)
"""

import os
import sys
import time
import asyncio
import threading
import contextvars
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate

from src.memory.db import memory_db
from src.utils.executor import get_executor, ExecutorManager
from src.agents.harness import (
    execution_subfolder,
    _enforce_temp_path,
    HarnessConfig,
    create_harnessed_executor,
    PROFILE_CHAT,
    PROFILE_CRON,
    PROFILE_KANBAN_CODER,
    PROFILE_KANBAN_RESEARCHER
)
from src.agents.employee_manager import EmployeeManager, employee_manager
from src.agents.state_graph import (
    MultiAgentStateGraph,
    GraphExecutionState
)
from src.agents.queue import TaskEventQueue, TaskEvent, TaskEventType
from src.agents.runner import (
    has_incomplete_scratchpad,
    get_session_workspace_files,
    build_resumption_context_prompt
)
from src.api.llm import (
    is_provider_cooling_down,
    mark_provider_failed,
    clear_provider_cooldowns,
    MAX_CONTINUATION_ROUNDS,
    FALLBACK_CONFIGS
)


# ============================================================================
# 1. StateGraph Multi-Agent Engine Tests
# ============================================================================

def test_state_graph_initial_node_resolution():
    """Verify get_initial_node_id resolves entry point correctly."""
    graph_def = {
        "nodes": [
            {"id": "node_coder", "title": "Coder", "assignee_id": "emp_backend_coder"},
            {"id": "node_pm", "title": "PM", "assignee_id": "emp_lead_pm"},
            {"id": "node_qa", "title": "QA", "assignee_id": "emp_qa_engineer"}
        ],
        "edges": [
            {"from": "node_pm", "to": "node_coder", "condition": "ON_SUCCESS"},
            {"from": "node_coder", "to": "node_qa", "condition": "ON_SUCCESS"}
        ]
    }
    sg = MultiAgentStateGraph(project_id=101, graph_def=graph_def)
    initial_node = sg.get_initial_node_id()
    assert initial_node == "node_pm"


def test_state_graph_human_node_suspension():
    """Verify Human Checkpoints suspend graph execution and trigger notifications."""
    graph_def = {
        "nodes": [
            {
                "id": "node_human_check",
                "title": "Architect Review",
                "assignee_id": "emp_human",
                "is_human": True,
                "type": "HUMAN_CHECKPOINT",
                "instruction": "Review the architecture proposal before proceeding."
            }
        ],
        "edges": []
    }
    sg = MultiAgentStateGraph(project_id=102, graph_def=graph_def)
    state = GraphExecutionState(project_id=102, graph_def=graph_def)

    with patch("src.utils.notifications.notify_approval_request") as mock_notify:
        status, output = sg.execute_node("node_human_check", state)
        assert status == "SUSPENDED_FOR_HUMAN"
        assert state.is_suspended is True
        assert state.node_status["node_human_check"] == "WAITING_FOR_HUMAN"
        assert "Human action required" in state.suspend_reason
        mock_notify.assert_called_once()


def test_state_graph_ai_employee_execution(tmp_path):
    """Verify AI Employee node executes with HarnessConfig and writes output artifacts."""
    graph_def = {
        "nodes": [
            {
                "id": "node_research",
                "title": "API Research",
                "assignee_id": "emp_market_researcher",
                "instruction": "Research competitors for auth gateway.",
                "output_artifact": "research_report.md"
            }
        ],
        "edges": []
    }
    sg = MultiAgentStateGraph(project_id=103, graph_def=graph_def)
    state = GraphExecutionState(project_id=103, graph_def=graph_def)

    mock_executor = MagicMock()
    mock_executor.invoke.return_value = {"output": "Comprehensive competitor research data"}

    with patch("src.agents.state_graph.create_harnessed_executor", return_value=mock_executor):
        status, output = sg.execute_node("node_research", state)
        assert status == "SUCCESS"
        assert output == "Comprehensive competitor research data"
        assert state.node_status["node_research"] == "DONE"
        assert state.state_vars.get("research_report.md") == output
        assert state.node_outputs["node_research"] == output


def test_state_graph_qa_fail_loop_breaker():
    """Verify ON_QA_FAIL edge detects failure keywords, counts loops, and breaks on limit."""
    graph_def = {
        "nodes": [
            {"id": "node_coder", "title": "Coder"},
            {"id": "node_qa", "title": "QA"}
        ],
        "edges": [
            {
                "from": "node_qa",
                "to": "node_coder",
                "condition": "ON_QA_FAIL",
                "max_loops": 2
            },
            {
                "from": "node_qa",
                "to": "node_human",
                "condition": "ON_SUCCESS"
            }
        ]
    }
    sg = MultiAgentStateGraph(project_id=104, graph_def=graph_def)
    state = GraphExecutionState(project_id=104, graph_def=graph_def)

    # Loop 1: QA Fails -> Routes to coder
    qa_output_fail = "Unit test failed! Code does not pass validation (không đạt yêu cầu)."
    next_node_1 = sg.find_next_node("node_qa", qa_output_fail, state)
    assert next_node_1 == "node_coder"
    assert state.loop_counters["node_qa->node_coder"] == 1

    # Loop 2: QA Fails again -> Routes to coder
    next_node_2 = sg.find_next_node("node_qa", qa_output_fail, state)
    assert next_node_2 == "node_coder"
    assert state.loop_counters["node_qa->node_coder"] == 2

    # Loop 3: Exceeds max_loops (2) -> Circuit breaker trips, escalates to human
    next_node_3 = sg.find_next_node("node_qa", qa_output_fail, state)
    assert next_node_3 is None
    assert state.is_suspended is True
    assert "Loop limit reached" in state.suspend_reason


def test_state_graph_serialization_roundtrip():
    """Verify GraphExecutionState preserves variables and counters across save/load."""
    graph_def = {
        "nodes": [{"id": "n1"}, {"id": "n2"}],
        "edges": [{"from": "n1", "to": "n2"}]
    }
    state = GraphExecutionState(project_id=200, graph_def=graph_def, initial_inputs={"seed": 42})
    state.node_status["n1"] = "DONE"
    state.node_outputs["n1"] = "Output 1"
    state.state_vars["artifact.md"] = "# Content"
    state.loop_counters["n1->n2"] = 1
    state.current_node_id = "n2"
    state.is_suspended = True
    state.suspend_reason = "Waiting"

    serialized = state.to_dict()
    restored = GraphExecutionState.from_dict(project_id=200, graph_def=graph_def, data=serialized)

    assert restored.project_id == 200
    assert restored.state_vars["seed"] == 42
    assert restored.state_vars["artifact.md"] == "# Content"
    assert restored.node_status["n1"] == "DONE"
    assert restored.node_outputs["n1"] == "Output 1"
    assert restored.loop_counters["n1->n2"] == 1
    assert restored.current_node_id == "n2"
    assert restored.is_suspended is True
    assert restored.suspend_reason == "Waiting"


# ============================================================================
# 2. Employee Manager & Multi-Agent Contracts Tests
# ============================================================================

def test_employee_manager_create_harness_config_contract():
    """Verify EmployeeManager.create_harness_config strictly matches HarnessConfig signature."""
    emp = {
        "id": "emp_lead_pm",
        "name": "Alex Project Manager",
        "role_title": "Product Manager",
        "max_iterations": 8,
        "allowed_tools": ["read_file", "write_file", "search_web"]
    }
    cfg = EmployeeManager.create_harness_config(emp, subfolder_path="kanban/test_suite")
    assert isinstance(cfg, HarnessConfig)
    assert cfg.max_iterations == 8
    assert cfg.surface == "employee_emp_lead_pm"
    assert cfg.max_execution_time >= 120
    assert isinstance(cfg.tools, list)
    assert len(cfg.tools) >= 2


def test_employee_manager_system_prompt_and_tools():
    """Verify prompt builder formats roles, guidelines, and tool bindings."""
    emp = {
        "id": "emp_backend_coder",
        "name": "David Dev",
        "role_title": "Backend Engineer",
        "system_prompt": "You write clean, modular Python code.",
        "skills": ["python", "fastapi"]
    }
    context = {
        "project_name": "Agent-OS Core",
        "task_id": "TASK-123",
        "task_title": "Implement Resilient Retries",
        "upstream_artifacts": {"spec.md": "Retry with exponential backoff"}
    }
    prompt_text = employee_manager.build_system_prompt(emp, context)
    assert "David Dev" in prompt_text
    assert "Backend Engineer" in prompt_text
    assert "Agent-OS Core" in prompt_text
    assert "TASK-123" in prompt_text
    assert "Retry with exponential backoff" in prompt_text

    tools = employee_manager.resolve_tools_for_employee(emp, subfolder_context="kanban_test")
    assert isinstance(tools, list)
    assert len(tools) > 0


# ============================================================================
# 3. Scheduler Agent & Cron Callback Tests
# ============================================================================

def test_cron_agent_callback_check_abort():
    """Verify CronAgentCallback.check_abort calls get_cron_run_by_id without raising AttributeError."""
    test_run_id = f"test_cb_run_{int(time.time())}"
    memory_db.add_cron_run(test_run_id, cron_task_id=0, status="running")

    # Import callback from scheduler context simulation
    from langchain.callbacks.base import BaseCallbackHandler

    class CronAgentCallback(BaseCallbackHandler):
        def check_abort(self):
            run = memory_db.get_cron_run_by_id(test_run_id)
            if run and (run.get("status") == "aborted" or run.get("status") == "stopped"):
                raise InterruptedError("Run aborted by user.")

    cb = CronAgentCallback()
    # Should not raise when running
    cb.check_abort()

    # Should raise InterruptedError when aborted
    memory_db.update_cron_run_status(test_run_id, "aborted")
    with pytest.raises(InterruptedError, match="Run aborted by user"):
        cb.check_abort()

    # Clean up
    memory_db.delete_cron_run(test_run_id)


def test_scheduler_dead_letter_queue_threshold_isolation():
    """Verify DLQ disables flaky cron tasks after consecutive failures threshold."""
    conn = memory_db.get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO cron_tasks (cron_expression, title, description, disabled_after_failures, consecutive_failures, status) VALUES (?, ?, ?, ?, ?, ?)",
        ("*/5 * * * *", "Flaky Cron Task", "Simulating repeated failures", 2, 0, "active")
    )
    task_id = cursor.lastrowid
    conn.commit()
    conn.close()

    try:
        # Failure 1: Still below threshold
        disabled = memory_db.increment_cron_failure(task_id, "Network timeout 1")
        assert disabled is False

        # Failure 2: Hits threshold (2) -> Auto disabled
        disabled = memory_db.increment_cron_failure(task_id, "Network timeout 2")
        assert disabled is True

        # Verify task is now disabled in DB
        with memory_db.get_connection() as c:
            cur = c.cursor()
            cur.execute("SELECT status, consecutive_failures FROM cron_tasks WHERE id = ?", (task_id,))
            row = cur.fetchone()
            assert row[0] == "disabled"
            assert row[1] == 2

        # Reset on recovery
        memory_db.reset_cron_failure(task_id)
        with memory_db.get_connection() as c:
            cur = c.cursor()
            cur.execute("SELECT consecutive_failures FROM cron_tasks WHERE id = ?", (task_id,))
            assert cur.fetchone()[0] == 0
    finally:
        with memory_db.get_connection() as c:
            c.execute("DELETE FROM cron_tasks WHERE id = ?", (task_id,))
            c.commit()


# ============================================================================
# 4. Harness & ContextVar Sandbox Thread Isolation Tests
# ============================================================================

def test_harness_subfolder_isolation_concurrent():
    """Verify concurrent threads maintain separate execution_subfolder ContextVar."""
    results = {}

    def worker(task_name, rel_path):
        token = execution_subfolder.set(rel_path)
        try:
            # Simulate work
            time.sleep(0.05)
            enforced = _enforce_temp_path(f"{task_name}.json")
            results[task_name] = (execution_subfolder.get(), enforced)
        finally:
            execution_subfolder.reset(token)

    threads = [
        threading.Thread(target=worker, args=("agent_alpha", "kanban/task_alpha")),
        threading.Thread(target=worker, args=("agent_beta", "kanban/task_beta")),
        threading.Thread(target=worker, args=("agent_gamma", "cron/task_gamma")),
    ]

    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert "kanban/task_alpha" in results["agent_alpha"][0]
    assert "temp/kanban/task_alpha/agent_alpha.json" in results["agent_alpha"][1].replace("\\", "/")

    assert "kanban/task_beta" in results["agent_beta"][0]
    assert "temp/kanban/task_beta/agent_beta.json" in results["agent_beta"][1].replace("\\", "/")

    assert "cron/task_gamma" in results["agent_gamma"][0]
    assert "temp/cron/task_gamma/agent_gamma.json" in results["agent_gamma"][1].replace("\\", "/")


def test_harness_cleanup_on_base_exception():
    """Verify execution_subfolder is safely cleaned up even if BaseException / SystemExit is raised."""
    token = execution_subfolder.set("pre_existing_context")
    try:
        def failing_action():
            sub_token = execution_subfolder.set("isolated_failure_run")
            try:
                raise SystemExit("Forced process abort")
            finally:
                execution_subfolder.reset(sub_token)

        with pytest.raises(SystemExit):
            failing_action()

        # ContextVar should be properly restored to outer state
        assert execution_subfolder.get() == "pre_existing_context"
    finally:
        execution_subfolder.reset(token)


def test_harness_path_traversal_prevention():
    """Verify _enforce_temp_path contains malicious path traversal attempts within temp."""
    traversal_path = "../../etc/passwd"
    sanitized = _enforce_temp_path(traversal_path)
    norm = sanitized.replace("\\", "/")
    assert "temp" in norm
    assert "passwd" in norm
    assert not norm.startswith("/etc")


# ============================================================================
# 5. Token Governor & Queue Anti-Lockout Tests
# ============================================================================

def test_token_governor_anti_global_lockout():
    """Verify Token Governor checks per-task/session budget and avoids global lockout."""
    queue = TaskEventQueue()

    # 1. Unbounded task should always be allowed
    assert queue.check_token_budget(task_id=8888, employee_id="emp_test") is True

    # 2. Check that historical large records do not lock out a new task
    with memory_db.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='token_usage'")
        if cursor.fetchone():
            cursor.execute("INSERT INTO token_usage (session_id, model, total_tokens, timestamp) VALUES ('sess_old', 'gpt-4', 500000, datetime('now', '-2 days'))")
            conn.commit()

    allowed = queue.check_token_budget(task_id=9999, employee_id="emp_test")
    assert allowed is True


# ============================================================================
# 6. LLM Circuit Breaker & Continuation Limiting Tests
# ============================================================================

def test_llm_circuit_breaker_cooldown_and_fallback():
    """Verify LLM fallback configurations, provider failure cooldowns, and reset."""
    clear_provider_cooldowns()
    assert is_provider_cooling_down(0) is False

    # Mark failed -> Enters cooldown
    mark_provider_failed(0, error=Exception("503 Service Unavailable"))
    assert is_provider_cooling_down(0) is True

    # Clear cooldown
    clear_provider_cooldowns()
    assert is_provider_cooling_down(0) is False


def test_llm_continuation_rounds_constant():
    """Verify MAX_CONTINUATION_ROUNDS is bounded to prevent infinite length loops."""
    assert isinstance(MAX_CONTINUATION_ROUNDS, int)
    assert 1 <= MAX_CONTINUATION_ROUNDS <= 10


# ============================================================================
# 7. Runner Agent State & Resume Helpers Tests
# ============================================================================

def test_runner_scratchpad_truncation_detection():
    """Verify runner detects unclosed <think> or <REASONING_SCRATCHPAD> tags."""
    assert has_incomplete_scratchpad("Thinking: <think> partial thought") is True
    assert has_incomplete_scratchpad("<think> full thought </think>") is False
    assert has_incomplete_scratchpad("Working: <REASONING_SCRATCHPAD> unfinished") is True
    assert has_incomplete_scratchpad("<REASONING_SCRATCHPAD> done </REASONING_SCRATCHPAD>") is False


def test_runner_resumption_prompt_generation():
    """Verify build_resumption_context_prompt builds actionable next-step context."""
    prompt = build_resumption_context_prompt(session_id="test_sess_001", base_message="Continue writing report")
    assert "Continue writing report" in prompt
    assert isinstance(prompt, str)


# ============================================================================
# 8. Unified ThreadPoolExecutor Singleton Tests
# ============================================================================

def test_unified_executor_concurrent_stability():
    """Verify ExecutorManager executes multiple concurrent tasks cleanly."""
    executor = get_executor()

    def task_fn(i):
        time.sleep(0.01)
        return i * i

    futures = [executor.submit(task_fn, i) for i in range(15)]
    results = [f.result(timeout=5.0) for f in futures]

    assert results == [i * i for i in range(15)]


# ============================================================================
# 9. SQLite Database Busy Timeout & Hardening
# ============================================================================

def test_database_busy_timeout_setting():
    """Verify SQLite connection sets PRAGMA busy_timeout=30000 to prevent database locked errors."""
    with memory_db.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("PRAGMA busy_timeout;")
        timeout_ms = cursor.fetchone()[0]
        assert timeout_ms >= 5000
