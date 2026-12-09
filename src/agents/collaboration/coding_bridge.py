from __future__ import annotations
import os
import re
import tempfile
import subprocess
import logging
from pathlib import Path
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)

class CodingHarnessBridge:
    """Safe Git and Filesystem Coding Bridge isolated to crew workspaces."""

    def __init__(self, workspace_root: Optional[Path | str] = None):
        if workspace_root:
            self.workspace_root = Path(workspace_root).resolve()
        else:
            self.workspace_root = (Path(os.getcwd()) / "workspaces").resolve()

    def get_crew_workspace(self, crew_id: str) -> Path:
        ws = (self.workspace_root / crew_id).resolve()
        # Enforce containment inside workspace_root
        try:
            ws.relative_to(self.workspace_root)
        except ValueError:
            raise ValueError(f"Invalid crew workspace path for {crew_id}")
        return ws

    def get_repo_path(self, crew_id: str) -> Path:
        repo_dir = self.get_crew_workspace(crew_id) / "repo"
        repo_dir.mkdir(parents=True, exist_ok=True)
        return repo_dir

    def get_git_status(self, crew_id: str) -> Dict[str, Any]:
        """Retrieves branch name, untracked, and modified file lists."""
        repo_dir = self.get_repo_path(crew_id)
        if not (repo_dir / ".git").exists():
            return {
                "is_git_repo": False,
                "is_clean": True,
                "branch": "none",
                "modified_files": [],
                "untracked_files": []
            }

        proc = subprocess.run(
            ["git", "status", "--porcelain", "-b"],
            cwd=repo_dir,
            capture_output=True,
            text=True
        )
        if proc.returncode != 0:
            return {
                "is_git_repo": True,
                "is_clean": False,
                "branch": "unknown",
                "error": proc.stderr.strip()
            }

        lines = proc.stdout.splitlines()
        branch = "main"
        modified_files = []
        untracked_files = []

        for line in lines:
            if line.startswith("##"):
                branch_match = re.search(r"##\s+([^\.\s]+)", line)
                if branch_match:
                    branch = branch_match.group(1)
            elif line.startswith("??"):
                untracked_files.append(line[3:].strip())
            elif line.strip():
                modified_files.append(line[3:].strip())

        is_clean = len(modified_files) == 0 and len(untracked_files) == 0
        return {
            "is_git_repo": True,
            "is_clean": is_clean,
            "branch": branch,
            "modified_files": modified_files,
            "untracked_files": untracked_files
        }

    def get_git_diff(self, crew_id: str) -> str:
        """Retrieves working directory diff against HEAD."""
        repo_dir = self.get_repo_path(crew_id)
        proc = subprocess.run(
            ["git", "diff", "HEAD"],
            cwd=repo_dir,
            capture_output=True,
            text=True
        )
        return proc.stdout

    def commit_changes(self, crew_id: str, message: str, author: str = "Agent-OS Bot") -> Dict[str, Any]:
        """Stages all changes and commits them with author metadata."""
        repo_dir = self.get_repo_path(crew_id)
        add_proc = subprocess.run(["git", "add", "."], cwd=repo_dir, capture_output=True, text=True)
        if add_proc.returncode != 0:
            return {"success": False, "error": add_proc.stderr}

        commit_proc = subprocess.run(
            ["git", "commit", "-m", message, f"--author={author} <agent@agent-os.local>"],
            cwd=repo_dir,
            capture_output=True,
            text=True
        )
        if commit_proc.returncode != 0:
            return {"success": False, "error": commit_proc.stderr}

        return {"success": True, "output": commit_proc.stdout.strip()}

    def apply_patch(self, crew_id: str, patch_content: str) -> Dict[str, Any]:
        """Safely applies a unified diff patch verifying strict path containment."""
        repo_dir = self.get_repo_path(crew_id)

        # 1. Traversal security check
        file_headers = re.findall(r"(?:---|\+\+\+)\s+[ab]/(.+)", patch_content)
        for rel_file in file_headers:
            clean_rel = rel_file.strip().split("\t")[0]
            if ".." in clean_rel or clean_rel.startswith("/") or clean_rel.startswith("\\"):
                return {
                    "success": False,
                    "error": f"Invalid patch: directory traversal detected ({clean_rel})"
                }
            target_path = (repo_dir / clean_rel).resolve()
            try:
                target_path.relative_to(repo_dir)
            except ValueError:
                return {
                    "success": False,
                    "error": f"Invalid patch: file path escapes repo ({clean_rel})"
                }

        # 2. Write patch to temporary file and execute git apply
        with tempfile.NamedTemporaryFile("w", suffix=".patch", delete=False) as tmp:
            tmp.write(patch_content)
            tmp_path = tmp.name

        try:
            apply_proc = subprocess.run(
                ["git", "apply", "--whitespace=fix", tmp_path],
                cwd=repo_dir,
                capture_output=True,
                text=True
            )
            if apply_proc.returncode != 0:
                return {
                    "success": False,
                    "error": apply_proc.stderr.strip() or "Patch application failed"
                }
            return {"success": True}
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
