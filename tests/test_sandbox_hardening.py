import pytest
from src.safety.sandbox import validate_safe_command, safe_terminal_execute, is_dangerous


def test_validate_safe_command_blocks_privilege_escalation():
    """Verify that privilege escalation commands like sudo, su, doas are blocked."""
    cmds = [
        "sudo rm -rf /tmp/test",
        "sudo apt-get update",
        "su root",
        "su - admin",
        "doas reboot",
    ]
    for cmd in cmds:
        allowed, reason = validate_safe_command(cmd)
        assert not allowed, f"Command should be blocked: {cmd}"
        assert "BLOCKED" in reason or "PROHIBITED" in reason


def test_validate_safe_command_blocks_system_power_commands():
    """Verify that system shutdown and reboot commands are blocked."""
    cmds = [
        "reboot",
        "shutdown -h now",
        "init 0",
        "init 6",
        "poweroff",
    ]
    for cmd in cmds:
        allowed, reason = validate_safe_command(cmd)
        assert not allowed, f"System command should be blocked: {cmd}"


def test_validate_safe_command_allows_legitimate_developer_commands():
    """Verify that normal engineering commands are permitted."""
    allowed_cmds = [
        "git status",
        "ls -la",
        "pytest tests/ -v",
        "python3 -c 'print(1+1)'",
        "echo 'hello world'",
        "cat package.json",
    ]
    for cmd in allowed_cmds:
        allowed, reason = validate_safe_command(cmd)
        assert allowed, f"Legitimate command was unexpectedly blocked: {cmd}, reason: {reason}"


def test_safe_terminal_execute_enforces_timeout():
    """Verify that long-running commands are terminated at timeout threshold."""
    result = safe_terminal_execute("sleep 5", timeout=1)
    assert "timed out after 1 seconds" in result.lower()


def test_safe_terminal_execute_handles_successful_execution():
    """Verify standard execution returns exit code 0."""
    result = safe_terminal_execute("echo 'agent-os-sandbox-ok'")
    assert "agent-os-sandbox-ok" in result
    assert "Exit Code: 0" in result
