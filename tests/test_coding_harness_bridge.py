import pytest
import os
import shutil
import tempfile
import subprocess
from pathlib import Path
from src.agents.collaboration.coding_bridge import CodingHarnessBridge

@pytest.fixture
def test_repo_and_crew(tmp_path):
    crew_id = "test_crew_bridge_101"
    crew_ws = tmp_path / "workspaces" / crew_id
    repo_dir = crew_ws / "repo"
    repo_dir.mkdir(parents=True, exist_ok=True)

    # Initialize a git repo in repo_dir
    subprocess.run(["git", "init"], cwd=repo_dir, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Test Agent"], cwd=repo_dir, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "agent@test.local"], cwd=repo_dir, check=True, capture_output=True)

    # Initial commit
    init_file = repo_dir / "README.md"
    init_file.write_text("# Test Project\n")
    subprocess.run(["git", "add", "README.md"], cwd=repo_dir, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "Initial commit"], cwd=repo_dir, check=True, capture_output=True)

    yield {
        "crew_id": crew_id,
        "crew_ws": crew_ws,
        "repo_dir": repo_dir
    }

def test_coding_harness_bridge_git_operations(test_repo_and_crew):
    info = test_repo_and_crew
    bridge = CodingHarnessBridge(workspace_root=info["crew_ws"].parent)

    # 1. Get git status on clean repo
    status = bridge.get_git_status(info["crew_id"])
    assert status["is_clean"] is True
    assert status["branch"] in ["main", "master"]

    # 2. Modify a file and check dirty status
    test_file = info["repo_dir"] / "src.py"
    test_file.write_text("print('hello world')\n")
    
    status_dirty = bridge.get_git_status(info["crew_id"])
    assert status_dirty["is_clean"] is False
    assert "src.py" in status_dirty["untracked_files"] or "src.py" in status_dirty["modified_files"]

    # 3. Commit changes
    commit_res = bridge.commit_changes(
        crew_id=info["crew_id"],
        message="feat: add src.py",
        author="Senior Developer Bot"
    )
    assert commit_res["success"] is True
    assert bridge.get_git_status(info["crew_id"])["is_clean"] is True

    # 4. Apply a patch safely
    patch = (
        "--- a/src.py\n"
        "+++ b/src.py\n"
        "@@ -1,1 +1,2 @@\n"
        " print('hello world')\n"
        "+print('second line')\n"
    )
    apply_res = bridge.apply_patch(crew_id=info["crew_id"], patch_content=patch)
    assert apply_res["success"] is True
    assert "second line" in test_file.read_text()

    # 5. Prevent directory traversal patch
    evil_patch = (
        "--- a/../../evil.txt\n"
        "+++ b/../../evil.txt\n"
        "@@ -0,0 +1,1 @@\n"
        "+evil\n"
    )
    evil_res = bridge.apply_patch(crew_id=info["crew_id"], patch_content=evil_patch)
    assert evil_res["success"] is False
    assert "traversal" in evil_res["error"].lower() or "invalid" in evil_res["error"].lower()
