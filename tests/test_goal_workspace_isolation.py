import pytest
from pathlib import Path
from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager

def test_goal_artifacts_strict_isolation(tmp_path, monkeypatch):
    mgr = GoalWorkspaceManager()
    monkeypatch.setattr(mgr, "base_dir", tmp_path / "workspaces")

    crew_id = "crew_research"
    goal_id = "goal_fresh_new_01"

    # Tạo sẵn các file rác cũ trong shared/
    shared_dir = tmp_path / "workspaces" / crew_id / "shared"
    shared_dir.mkdir(parents=True, exist_ok=True)
    (shared_dir / "old_qa_audit.md").write_text("old 2024 report", encoding="utf-8")
    (shared_dir / "qa_audit.md").write_text("old 2024 report", encoding="utf-8")
    (shared_dir / "diff.patch").write_text("old patch", encoding="utf-8")

    # 1. Khi truy vấn goal mới tạo chưa có file
    artifacts = mgr.list_goal_artifacts(crew_id, goal_id)
    assert len(artifacts) == 0, f"Expected 0 artifacts for fresh goal, got {len(artifacts)}: {[a['name'] for a in artifacts]}"

    # 2. Khi đọc file chưa sinh của goal mới, tuyệt đối không được đọc file cũ trong shared/
    content = mgr.read_artifact(crew_id, goal_id, "qa_audit.md")
    assert content is None, f"Expected None for ungenerated goal artifact, got: {content}"
