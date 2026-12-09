import pytest
from src.memory.db import memory_db
from src.safety.laya_risk_guard import LayaRiskGuard
from src.agents.laya_opportunity_gate import LayaOpportunityGate
from src.agents.sandboxed_tool_runner import execute_sandboxed_tool
from src.agents.laya_telemetry_filter import LayaTelemetryFilter

def test_dots_end_to_end_pipeline():
    # 1. Sprint 1: Laya Risk Guard evaluates destructive tool in autonomous mode
    risk_guard = LayaRiskGuard()
    eval_res = risk_guard.evaluate_action("bash_command", {"command": "rm -rf /tmp/test_dir"}, is_interactive=False)
    assert eval_res["action"] == "REQUIRE_APPROVAL"

    # Interactive mode bypass guarantees chat is never blocked
    chat_eval = risk_guard.evaluate_action("file_writer", {"path": "test.txt", "content": "hi"}, is_interactive=True)
    assert chat_eval["action"] == "ALLOW"

    # 2. Sprint 2: Laya Opportunity Gate evaluates proactive task
    opp_gate = LayaOpportunityGate()
    opp_res = opp_gate.evaluate_candidate(
        {"title": "Refactor database pool", "description": "High memory consumption detected."},
        {"role": "Backend Engineer"}
    )
    assert opp_res["actionable"] is True

    # 3. Sprint 3: Sandbox Tool Runner executes command safely with host fallback
    exec_res = execute_sandboxed_tool(
        tool_name="bash_command",
        tool_args={"command": "echo 'Sprint 3 Sandbox Validated'"},
        workspace_path="/tmp"
    )
    assert exec_res["success"] is True

    # 4. Sprint 4: Telemetry filter digests and reports event
    tel_filter = LayaTelemetryFilter()
    summary = tel_filter.summarize_event("task_finish", "Sprint 3 Sandbox Validated successfully")
    assert summary["importance"] in ["PROGRESS", "MILESTONE"]
