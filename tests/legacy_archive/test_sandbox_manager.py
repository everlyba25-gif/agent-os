import pytest
from unittest.mock import MagicMock, patch
from src.agents.sandbox_manager import DockerSandboxManager

def test_sandbox_manager_fallback_when_docker_unavailable():
    # Simulate docker module present but daemon unavailable
    mock_docker = MagicMock()
    mock_docker.from_env.side_effect = Exception("Docker daemon not running")
    
    with patch.dict("sys.modules", {"docker": mock_docker}):
        mgr = DockerSandboxManager()
        assert mgr.is_docker_available() is False
        res = mgr.run_in_sandbox("echo 'hello from fallback'", workspace_path="/tmp")
        assert res["exit_code"] == 0
        assert "hello from fallback" in res["stdout"]
        assert res["isolated"] is False

def test_sandbox_manager_native_environment():
    # Test fallback in the current environment directly
    mgr = DockerSandboxManager()
    res = mgr.run_in_sandbox("echo 'native fallback ok'", workspace_path="/tmp")
    assert res["exit_code"] == 0
    assert "native fallback ok" in res["stdout"]

def test_sandbox_manager_error_handling():
    mgr = DockerSandboxManager()
    res = mgr.run_in_sandbox("invalid_command_xyz_123", workspace_path="/tmp")
    assert res["exit_code"] != 0
    assert res["isolated"] is False
