import os
import shutil
import pytest
from pathlib import Path
from src.safety.checkpoint import create_checkpoint, rollback_checkpoint

def test_checkpoint_creates_isolated_backup_without_git():
    test_dir = Path("temp/test_checkpoint_dir")
    test_dir.mkdir(parents=True, exist_ok=True)
    test_file = test_dir / "sample.txt"
    test_file.write_text("Original content v1", encoding="utf-8")

    # Tạo checkpoint cho file cụ thể
    msg = create_checkpoint(str(test_file), message="Test Backup")
    assert "successfully" in msg.lower() or "created" in msg.lower()

    # Sửa file
    test_file.write_text("Modified content v2", encoding="utf-8")

    # Rollback file
    rb_msg = rollback_checkpoint(str(test_file))
    assert "successfully" in rb_msg.lower() or "restored" in rb_msg.lower()
    assert test_file.read_text(encoding="utf-8") == "Original content v1"

    # Dọn dẹp
    shutil.rmtree(test_dir, ignore_errors=True)

def test_checkpoint_never_runs_git_reset_hard(monkeypatch):
    import subprocess
    def forbid_git_reset(*args, **kwargs):
        cmd = args[0] if args else kwargs.get("args", [])
        if isinstance(cmd, list) and "reset" in cmd and "--hard" in cmd:
            raise RuntimeError("CRITICAL: git reset --hard was invoked!")
        return subprocess.CompletedProcess(args=cmd, returncode=0, stdout=b"", stderr=b"")

    monkeypatch.setattr(subprocess, "run", forbid_git_reset)
    # Rollback mà không truyền file không được nổ git reset --hard
    rollback_checkpoint()
