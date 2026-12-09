import pytest
from pathlib import Path
from src.agents.harness import (
    _enforce_temp_path,
    get_workspace_path,
    execution_subfolder
)

def test_workspace_path_resolution():
    # 1. Resolve workspace shared path
    p = get_workspace_path("proj_123", zone="shared", filename="specs.md")
    assert "workspaces/proj_123/shared/specs.md" in str(p)

    # 2. Resolve workspace repo path
    p_repo = get_workspace_path("proj_123", zone="repo", filename="src/main.py")
    assert "workspaces/proj_123/repo/src/main.py" in str(p_repo)

    # 3. Resolve workspace artifacts path
    p_art = get_workspace_path("proj_123", zone="artifacts", filename="report.pdf")
    assert "workspaces/proj_123/artifacts/report.pdf" in str(p_art)

def test_workspace_containment_in_harness():
    # With active execution context set to workspaces/proj_123/shared
    token = execution_subfolder.set("workspaces/proj_123/shared")
    try:
        resolved = _enforce_temp_path("diff.patch")
        assert "workspaces/proj_123/shared/diff.patch" in resolved
        assert Path(resolved).is_absolute()

        # Attempt directory traversal out of workspace
        escaped = _enforce_temp_path("../../etc/passwd")
        # Must be safely constrained to filename inside workspace
        assert not escaped.endswith("/etc/passwd")
        assert "passwd" in escaped
        assert "workspaces/proj_123/shared" in escaped
    finally:
        execution_subfolder.reset(token)

def test_backward_compatibility_temp_folders():
    # Classic temp chat context
    token = execution_subfolder.set("chats/senior_dev")
    try:
        resolved = _enforce_temp_path("notes.txt")
        assert "temp/chats/senior_dev/notes.txt" in resolved
    finally:
        execution_subfolder.reset(token)
