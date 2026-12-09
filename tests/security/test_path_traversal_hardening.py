import pytest
from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager

def test_resolve_artifact_path_blocks_parent_directory_traversal(tmp_path):
    mgr = GoalWorkspaceManager(base_dir=str(tmp_path))
    
    malicious_inputs = [
        "../../../../etc/passwd",
        "../secret.env",
        "artifacts/../../main.py",
        "..\\..\\windows\\system32"
    ]
    
    for attack in malicious_inputs:
        with pytest.raises(ValueError, match="Access Denied: Path traversal detected"):
            mgr.resolve_artifact_path("crew_test", "goal_test", attack)

def test_resolve_artifact_path_allows_legitimate_artifacts(tmp_path):
    mgr = GoalWorkspaceManager(base_dir=str(tmp_path))
    valid_inputs = ["specs", "summary", "todos", "reconciliation.csv", "scorecard.json", "custom_notes.md"]
    for valid in valid_inputs:
        p = mgr.resolve_artifact_path("crew_test", "goal_test", valid)
        assert "crew_test" in str(p)
        assert "goal_test" in str(p)
