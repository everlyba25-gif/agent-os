import pytest
from fastapi.testclient import TestClient
from src.api.main import app
from src.agents.harness import get_workspace_path

client = TestClient(app)

def test_get_crew_artifacts_and_git_status():
    crew_id = "test_crew_art_01"

    # Pre-seed specs and diff
    specs_p = get_workspace_path(crew_id, zone="shared", filename="specs.md")
    specs_p.write_text("# Feature Specs\nAPI Spec v1", encoding="utf-8")

    diff_p = get_workspace_path(crew_id, zone="shared", filename="diff.patch")
    diff_p.write_text("--- a/f.py\n+++ b/f.py\n@@ -1 +1 @@\n+test", encoding="utf-8")

    # 1. Fetch specs artifact
    r_specs = client.get(f"/api/v1/crews/{crew_id}/artifacts/specs")
    assert r_specs.status_code == 200
    data = r_specs.json()
    assert data["exists"] is True
    assert "Feature Specs" in data["content"]

    # 2. Fetch diff artifact
    r_diff = client.get(f"/api/v1/crews/{crew_id}/artifacts/diff")
    assert r_diff.status_code == 200
    assert r_diff.json()["exists"] is True
    assert "--- a/f.py" in r_diff.json()["content"]

    # 3. Fetch missing audit artifact (should return exists: False, not 404)
    r_audit = client.get(f"/api/v1/crews/{crew_id}/artifacts/audit")
    assert r_audit.status_code == 200
    assert r_audit.json()["exists"] is False

    # 4. Fetch git status
    r_git = client.get(f"/api/v1/crews/{crew_id}/git-status")
    assert r_git.status_code == 200
    git_data = r_git.json()
    assert "branch" in git_data
    assert "is_clean" in git_data
