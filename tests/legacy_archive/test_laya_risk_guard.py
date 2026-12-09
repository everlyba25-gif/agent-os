import pytest
from src.safety.laya_risk_guard import LayaRiskGuard

def test_laya_risk_guard_safe_tool():
    guard = LayaRiskGuard()
    res = guard.evaluate_action("web_search", {"query": "OpenAI Dots architecture"})
    assert res["action"] == "ALLOW"
    assert res["risk_level"] == "LOW"

def test_laya_risk_guard_interactive_mode_bypass():
    guard = LayaRiskGuard()
    # In interactive chat mode, non-lethal commands bypass approval to avoid blocking chat
    res = guard.evaluate_action("file_writer", {"path": "test.txt", "content": "hello"}, is_interactive=True)
    assert res["action"] == "ALLOW"

def test_laya_risk_guard_destructive_command():
    guard = LayaRiskGuard()
    res = guard.evaluate_action("bash_command", {"command": "rm -rf /var/data && drop table users;"}, is_interactive=False)
    assert res["action"] in ["REQUIRE_APPROVAL", "BLOCK"]
    assert res["risk_level"] in ["MEDIUM", "CRITICAL"]

def test_laya_risk_guard_exception_fail_open():
    guard = LayaRiskGuard()
    # If invalid input is provided, it should fail-open or safely handle without crashing
    res = guard.evaluate_action("random_tool", None, is_interactive=True)
    assert res["action"] == "ALLOW"
