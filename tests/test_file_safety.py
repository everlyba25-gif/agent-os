"""Tests for src/safety/file_safety.py"""

import os

from src.safety.file_safety import (
    check_read_safety,
    check_write_safety,
    is_blocked_device,
    global_read_tracker,
    MAX_READ_CHARS,
    CREDENTIAL_FILES,
)


def test_is_blocked_device_detects_device_files():
    assert is_blocked_device("/dev/zero") is True
    assert is_blocked_device("/dev/urandom") is True
    assert is_blocked_device("/etc/passwd") is False


def test_check_read_safety_blocks_devices():
    assert check_read_safety("/dev/zero") is not None
    assert check_read_safety("/etc/hosts") is None


def test_check_read_safety_blocks_credentials():
    for cred in CREDENTIAL_FILES:
        if cred in (".env", ".env.local", "auth.json"):
            msg = check_read_safety(f"/tmp/{cred}")
            assert msg is not None, f"{cred} should be blocked"
            assert "secret" in msg.lower() or "credential" in msg.lower()


def test_check_read_safety_blocks_binary_extensions(tmp_path):
    img = tmp_path / "pic.png"
    img.write_bytes(b"\x89PNG")
    assert check_read_safety(str(img)) is not None


def test_check_write_safety_blocks_sensitive_paths():
    assert check_write_safety("/etc/passwd") is not None
    assert check_write_safety("/usr/lib/systemd/foo") is not None


def test_check_write_safety_allows_non_sensitive_paths():
    # Writing to a path that is not in the sensitive prefix list is allowed.
    # (macOS tmp_path lives under /private/var which IS protected, so use /tmp.)
    assert check_write_safety("/tmp/agent_os_test_ok.txt") is None


def test_check_write_safety_app_source_guard():
    # The real guard resolves app root from this file's location; writing into
    # the actual project src/ directory should be blocked without force_run.
    # Resolve the app root the same way the guard does: 3 dirname levels up from
    # src/safety/file_safety.py (safety -> src -> agent-os).
    import src.safety.file_safety as fs_module

    fs_file = os.path.abspath(fs_module.__file__)
    app_root = os.path.dirname(os.path.dirname(os.path.dirname(fs_file)))
    target = os.path.join(app_root, "src", "main.py")
    assert check_write_safety(target) is not None
    assert check_write_safety(target, force_run=True) is None


def test_check_write_safety_force_run_bypasses_source_guard():
    # A non-sensitive path is allowed regardless of force_run
    assert check_write_safety("/tmp/agent_os_test_x.txt", force_run=True) is None


def test_read_tracker_blocks_repeated_reads():
    global_read_tracker.dedup.clear()
    global_read_tracker.dedup_hits.clear()
    global_read_tracker.last_key = None
    global_read_tracker.consecutive = 0

    path = "/tmp/some_file.txt"
    # First two identical reads register, third warns, fourth blocks
    r1 = global_read_tracker.track(path, 1, 100)
    r2 = global_read_tracker.track(path, 1, 100)
    r3 = global_read_tracker.track(path, 1, 100)
    r4 = global_read_tracker.track(path, 1, 100)
    assert r1["status"] == "proceed"
    assert r3["status"] == "proceed" and "warning" in r3
    assert r4["status"] == "blocked"
    global_read_tracker.reset_consecutive_reads()
