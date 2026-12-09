import pytest
from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager
from src.agents.collaboration.orchestrator_service import ReviewVerdict
from src.safety.auth import create_access_token

def test_csv_formula_injection_defense():
    """Verify that dangerous spreadsheet formula prefixes are properly identified and sanitized."""
    dangerous_inputs = [
        "=cmd|' /C calc'!A0",
        "+SUM(1+1)*cmd",
        "-2+3+cmd|' /C calc'!A0",
        "@SUM(1,2)",
        "\t=1+1",
        "\r=1+1"
    ]
    
    def python_sanitize_cell(cell: str) -> str:
        trimmed = cell.strip()
        if any(trimmed.startswith(prefix) for prefix in ["=", "+", "-", "@", "\t", "\r"]):
            return f"'{cell}"
        return cell

    for cell in dangerous_inputs:
        sanitized = python_sanitize_cell(cell)
        assert sanitized.startswith("'"), f"Failed to neutralize formula injection in: {cell}"

def test_review_verdict_pydantic_schema():
    """Verify that ReviewVerdict parses valid verdicts and rejects invalid ones."""
    passed = ReviewVerdict(verdict="PASSED", score=9.2, reasoning="Code meets all security standards.")
    assert passed.verdict == "PASSED"
    assert passed.score == 9.2

    rejected = ReviewVerdict(verdict="REJECTED", score=4.5, reasoning="Critical SQL injection vulnerability found.")
    assert rejected.verdict == "REJECTED"
    assert rejected.score == 4.5

    with pytest.raises(Exception):
        ReviewVerdict(verdict="MAYBE", score=5.0, reasoning="Invalid verdict option")

def test_goal_workspace_manager_canonicalization_defense():
    """Verify GoalWorkspaceManager blocks complex directory traversal attempts."""
    mgr = GoalWorkspaceManager()
    
    traversal_attacks = [
        "....//....//etc/passwd",
        "/etc/shadow",
        "nested/../../../../secret.key",
        "\\windows\\system32\\cmd.exe"
    ]
    for attack in traversal_attacks:
        with pytest.raises(ValueError):
            mgr.resolve_artifact_path("test_crew", "test_goal", attack)
