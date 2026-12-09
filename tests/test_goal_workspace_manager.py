import tempfile
import shutil
from pathlib import Path
import pytest
from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager

def test_goal_workspace_manager_artifact_isolation():
    tmp_dir = tempfile.mkdtemp()
    try:
        manager = GoalWorkspaceManager(base_dir=tmp_dir)
        
        # Write specs for Goal 1
        path1 = manager.write_artifact(crew_id="crew_1", goal_id="goal_vietqr", artifact_type="specs", content="# VietQR Specs")
        assert path1.exists()
        
        # Write specs for Goal 2
        path2 = manager.write_artifact(crew_id="crew_1", goal_id="goal_dashboard", artifact_type="specs", content="# Dashboard Specs")
        assert path2.exists()
        
        # Verify isolation
        vietqr_specs = manager.read_artifact(crew_id="crew_1", goal_id="goal_vietqr", artifact_type="specs")
        dashboard_specs = manager.read_artifact(crew_id="crew_1", goal_id="goal_dashboard", artifact_type="specs")
        
        assert vietqr_specs == "# VietQR Specs"
        assert dashboard_specs == "# Dashboard Specs"
        
        # Test appending todo
        todos = manager.append_todo(
            crew_id="crew_1",
            goal_id="goal_vietqr",
            todo_item={"id": "t1", "title": "Setup VietQR Webhook", "status": "pending"}
        )
        assert len(todos) == 1
        assert todos[0]["title"] == "Setup VietQR Webhook"
        
        # Append second todo
        todos_2 = manager.append_todo(
            crew_id="crew_1",
            goal_id="goal_vietqr",
            todo_item={"id": "t2", "title": "Write QR unit test", "status": "in_progress"}
        )
        assert len(todos_2) == 2
        assert todos_2[1]["id"] == "t2"
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

def test_artifact_role_classification(tmp_path):
    mgr = GoalWorkspaceManager(base_dir=str(tmp_path))
    crew_id = "crew_research"
    goal_id = "goal_test_001"
    
    # Write intermediate, audit, and final artifacts
    mgr.write_artifact(crew_id, goal_id, "market_survey.md", "# Market Survey Content")
    mgr.write_artifact(crew_id, goal_id, "pricing_feature_matrix.md", "# Pricing Matrix Content")
    mgr.write_artifact(crew_id, goal_id, "review_report.md", "# QA Review Passed")
    mgr.write_artifact(crew_id, goal_id, "final_report.md", "# Master Final Report")
    
    categorized = mgr.get_categorized_artifacts(crew_id, goal_id)
    assert categorized["primary"] is not None
    assert categorized["primary"]["name"] == "final_report.md"
    assert categorized["primary"]["role"] == "primary"
    
    supporting_names = [a["name"] for a in categorized["supporting"]]
    assert "market_survey.md" in supporting_names
    assert "pricing_feature_matrix.md" in supporting_names
    
    audit_names = [a["name"] for a in categorized["audit"]]
    assert "review_report.md" in audit_names

    # Check list_goal_artifacts also returns role
    artifacts = mgr.list_goal_artifacts(crew_id, goal_id)
    roles_map = {a["name"]: a["role"] for a in artifacts}
    assert roles_map["final_report.md"] == "primary"
    assert roles_map["review_report.md"] == "audit"
    assert roles_map["market_survey.md"] == "supporting"

def test_artifact_role_fallback_classification(tmp_path):
    mgr = GoalWorkspaceManager(base_dir=str(tmp_path))
    crew_id = "crew_dev"
    goal_id = "goal_code_001"

    # When no final_report.md exists, test fallback logic
    mgr.write_artifact(crew_id, goal_id, "specs.md", "# Specs")
    mgr.write_artifact(crew_id, goal_id, "diff.patch", "--- a/file\n+++ b/file")
    mgr.write_artifact(crew_id, goal_id, "qa_audit.md", "# QA Audit")

    categorized = mgr.get_categorized_artifacts(crew_id, goal_id)
    assert categorized["primary"] is not None
    assert categorized["primary"]["name"] == "diff.patch"
    assert categorized["primary"]["role"] == "primary"
    assert any(a["name"] == "qa_audit.md" for a in categorized["audit"])
    assert any(a["name"] == "specs.md" for a in categorized["supporting"])

def test_artifact_role_fallback_first_supporting(tmp_path):
    mgr = GoalWorkspaceManager(base_dir=str(tmp_path))
    crew_id = "crew_dev"
    goal_id = "goal_misc_001"

    # Only arbitrary supporting and audit artifacts
    mgr.write_artifact(crew_id, goal_id, "notes.md", "# Notes")
    mgr.write_artifact(crew_id, goal_id, "qa_audit.md", "# QA Audit")

    categorized = mgr.get_categorized_artifacts(crew_id, goal_id)
    assert categorized["primary"] is not None
    assert categorized["primary"]["name"] == "notes.md"
    assert categorized["primary"]["role"] == "primary"
    assert len(categorized["audit"]) == 1
    assert categorized["audit"][0]["name"] == "qa_audit.md"


