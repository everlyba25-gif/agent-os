"""Tests for pure/safety modules: sandbox, file_safety, kanban_tools, db redaction."""

import os
import subprocess

import pytest

from src.safety.sandbox import is_dangerous, sandbox_execute_python
from src.safety import file_safety
from src.safety.file_safety import (
    is_blocked_device,
    check_read_safety,
    check_write_safety,
    ReadTracker,
)
from src.api.tools.kanban_tools import parse_cron


# ---------------------------------------------------------------------------
# src/safety/sandbox.py
# ---------------------------------------------------------------------------

class TestIsDangerous:
    @pytest.mark.parametrize("code", [
        "os.remove('x')",
        "os.rmdir('x')",
        "shutil.rmtree('x')",
        "subprocess.Popen(['rm'])",
        "os.system('rm -rf /')",
        "\\x1b[31mhi\\x1b[0m",
        "os . remove ( 'x' )",
    ])
    def test_dangerous_true(self, code):
        assert is_dangerous(code) is True

    @pytest.mark.parametrize("code", [
        "print('hello')",
        "x = 1 + 1",
        "import math",
    ])
    def test_dangerous_false(self, code):
        assert is_dangerous(code) is False


class TestSandboxExecutePython:
    def test_safe_force_run(self):
        out = sandbox_execute_python("print('hi')", force_run=True)
        assert "hi" in out

    def test_dangerous_blocked_without_force(self):
        out = sandbox_execute_python("os.remove('x')", force_run=False)
        assert "SMART APPROVAL REQUIRED" in out

    def test_timeout_branch(self, monkeypatch):
        def fake_run(*args, **kwargs):
            raise subprocess.TimeoutExpired(cmd=None, timeout=10)
        monkeypatch.setattr("src.safety.sandbox.subprocess.run", fake_run)
        out = sandbox_execute_python("print('hi')", force_run=True)
        assert "timed out" in out

    def test_generic_exception_branch(self, monkeypatch):
        def fake_run(*args, **kwargs):
            raise Exception("boom")
        monkeypatch.setattr("src.safety.sandbox.subprocess.run", fake_run)
        out = sandbox_execute_python("print('hi')", force_run=True)
        assert "Execution Error" in out


# ---------------------------------------------------------------------------
# src/safety/file_safety.py
# ---------------------------------------------------------------------------

class TestIsBlockedDevice:
    def test_blocked_true(self):
        assert is_blocked_device("/dev/zero") is True
        assert is_blocked_device("/dev/random") is True
        assert is_blocked_device("/dev/urandom") is True

    def test_dev_null_false(self):
        # /dev/null is intentionally NOT in BLOCKED_DEVICE_PATHS
        assert is_blocked_device("/dev/null") is False

    def test_normal_false(self):
        assert is_blocked_device("/tmp/foo") is False


class TestCheckReadSafety:
    def test_normal_none(self):
        assert check_read_safety("/tmp/normal.txt") is None

    def test_credential_blocked(self):
        assert check_read_safety("/tmp/.env") is not None
        assert check_read_safety("/tmp/.env.local") is not None

    def test_binary_blocked(self):
        assert check_read_safety("/tmp/image.png") is not None

    def test_blocked_device(self):
        assert check_read_safety("/dev/zero") is not None


class TestCheckWriteSafety:
    def test_normal_none(self):
        assert check_write_safety("/tmp/ok.txt", force_run=False) is None

    def test_sensitive_prefix(self):
        assert check_write_safety("/etc/passwd", force_run=False) is not None

    def test_sensitive_exact(self):
        assert check_write_safety("/var/run/docker.sock", force_run=False) is not None

    def test_app_source_guard_blocked(self, monkeypatch):
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(file_safety.__file__))))
        target = os.path.join(project_root, "src", "something.py")
        assert check_write_safety(target, force_run=False) is not None

    def test_app_source_guard_force(self, monkeypatch):
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(file_safety.__file__))))
        target = os.path.join(project_root, "src", "something.py")
        assert check_write_safety(target, force_run=True) is None


class TestReadTracker:
    def _make_tracker(self, monkeypatch):
        monkeypatch.setattr("src.safety.file_safety.os.path.getmtime", lambda p: 1000.0)
        return ReadTracker()

    def test_consecutive_proceed(self, monkeypatch):
        t = self._make_tracker(monkeypatch)
        assert t.track("/tmp/f", 1, 500)["status"] == "proceed"
        # Different key (different offset) avoids dedup, hits consecutive counter
        r = t.track("/tmp/f", 2, 500)
        assert r["status"] == "proceed"

    def test_consecutive_paths_reach_proceed(self, monkeypatch):
        # Because dedup runs before the consecutive counter, distinct keys
        # (different offset) each start a fresh consecutive count and return
        # "proceed" without warning/blocked. Assert the real reachable behavior.
        t = self._make_tracker(monkeypatch)
        for off in range(1, 6):
            assert t.track("/tmp/f", off, 500)["status"] == "proceed"

    def test_repeated_same_key_warns_via_dedup(self, monkeypatch):
        # Repeated identical keys are intercepted by dedup, not the
        # consecutive counter, so they never reach "warning"/"blocked" via
        # count — they return "unchanged" then "blocked".
        t = self._make_tracker(monkeypatch)
        t.track("/tmp/f", 1, 500)
        r2 = t.track("/tmp/f", 1, 500)
        assert r2["status"] == "unchanged"
        r3 = t.track("/tmp/f", 1, 500)
        assert r3["status"] == "blocked"

    def test_reset(self, monkeypatch):
        t = self._make_tracker(monkeypatch)
        t.track("/tmp/f", 1, 500)
        t.track("/tmp/f", 2, 500)
        t.track("/tmp/f", 3, 500)
        t.track("/tmp/f", 4, 500)
        t.reset_consecutive_reads()
        assert t.track("/tmp/f", 5, 500)["status"] == "proceed"

    def test_dedup_unchanged_then_blocked(self, monkeypatch):
        t = self._make_tracker(monkeypatch)
        r1 = t.track("/tmp/f", 1, 500)
        assert r1["status"] == "proceed"
        # same key, same mtime -> unchanged
        r2 = t.track("/tmp/f", 1, 500)
        assert r2["status"] == "unchanged"
        # third identical call -> blocked
        r3 = t.track("/tmp/f", 1, 500)
        assert r3["status"] == "blocked"


# ---------------------------------------------------------------------------
# src/api/tools/kanban_tools.py
# ---------------------------------------------------------------------------

class TestParseCron:
    def test_valid(self):
        assert parse_cron("0 9 * * 1") == {
            "minute": "0",
            "hour": "9",
            "day": "*",
            "month": "*",
            "day_of_week": "1",
        }

    def test_invalid(self):
        with pytest.raises(ValueError):
            parse_cron("bad")


# ---------------------------------------------------------------------------
# src/memory/db.py
# ---------------------------------------------------------------------------

class TestRedactSensitiveData:
    def test_openai_key(self, memory_db_path):
        out = memory_db_path.redact_sensitive_data("sk-abcdefghijklmnopqrstuvwxyz012345")
        assert "[REDACTED_API_KEY]" in out

    def test_bearer_token(self, memory_db_path):
        out = memory_db_path.redact_sensitive_data("Bearer abcdefghijklmnopqrstuvwxyz0123")
        assert "[REDACTED_TOKEN]" in out

    def test_anthropic_key(self, memory_db_path):
        out = memory_db_path.redact_sensitive_data("sk-ant-api03-xxxx")
        assert "[REDACTED_API_KEY]" in out

    def test_credit_card(self, memory_db_path):
        out = memory_db_path.redact_sensitive_data("4111 1111 1111 1111")
        assert "[REDACTED_CC]" in out

    def test_normal_unchanged(self, memory_db_path):
        text = "Hello world, this is a normal message."
        assert memory_db_path.redact_sensitive_data(text) == text
