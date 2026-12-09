import os
import pytest
from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)

def test_workspace_fs_list_temp():
    res = client.get("/api/workspace/fs?path=temp")
    assert res.status_code == 200
    data = res.json()
    assert "current_path" in data
    assert "items" in data
    assert isinstance(data["items"], list)
    assert data["current_path"] == "temp"

def test_workspace_fs_traversal_blocked():
    res = client.get("/api/workspace/fs?path=../../etc")
    assert res.status_code == 403

def test_workspace_fs_hidden_files_excluded():
    res = client.get("/api/workspace/fs?path=")
    assert res.status_code == 200
    data = res.json()
    names = [item["name"] for item in data["items"]]
    assert ".git" not in names
    assert ".env" not in names
    assert "venv" not in names

def test_workspace_fs_extension_filter():
    res = client.get("/api/workspace/fs?path=workflows&extensions=.json")
    assert res.status_code == 200
    data = res.json()
    for item in data["items"]:
        if not item["is_dir"]:
            assert item["extension"] == ".json"

def test_workspace_upload_optional():
    test_content = b"Sample upload content"
    res = client.post(
        "/api/workspace/upload?target_dir=temp",
        files={"file": ("test_upload_probe.txt", test_content, "text/plain")}
    )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    assert data["path"].startswith("temp/")
    # Clean up
    if os.path.exists("temp/test_upload_probe.txt"):
        os.remove("temp/test_upload_probe.txt")


def test_workspace_capabilities_default(monkeypatch):
    monkeypatch.delenv("AGENT_OS_FILE_PICKER_MODE", raising=False)
    monkeypatch.delenv("DOCKER_CONTAINER", raising=False)
    res = client.get("/api/workspace/capabilities")
    assert res.status_code == 200
    data = res.json()
    assert "native_picker_supported" in data
    assert "platform" in data
    assert "is_container" in data
    assert "picker_mode" in data
    assert "resolved_mode" in data


def test_workspace_capabilities_override_workspace(monkeypatch):
    monkeypatch.setenv("AGENT_OS_FILE_PICKER_MODE", "workspace")
    res = client.get("/api/workspace/capabilities")
    assert res.status_code == 200
    data = res.json()
    assert data["native_picker_supported"] is False
    assert data["resolved_mode"] == "workspace"


def test_workspace_capabilities_docker_simulation(monkeypatch):
    monkeypatch.setenv("AGENT_OS_FILE_PICKER_MODE", "auto")
    monkeypatch.setenv("DOCKER_CONTAINER", "true")
    res = client.get("/api/workspace/capabilities")
    assert res.status_code == 200
    data = res.json()
    assert data["is_container"] is True
    assert data["native_picker_supported"] is False
    assert data["resolved_mode"] == "workspace"


def test_native_picker_blocked_when_unsupported(monkeypatch):
    monkeypatch.setenv("AGENT_OS_FILE_PICKER_MODE", "workspace")
    res = client.post("/api/workspace/native-picker", json={"mode": "file"})
    assert res.status_code == 400
    assert "Native file picker is not available" in res.json()["detail"]


def test_native_picker_mock_success(monkeypatch):
    from unittest.mock import MagicMock
    import subprocess
    import sys

    monkeypatch.setenv("AGENT_OS_FILE_PICKER_MODE", "native")
    monkeypatch.setattr(sys, "platform", "darwin")

    # Mock subprocess.run
    mock_run = MagicMock()
    mock_run.returncode = 0
    mock_run.stdout = f"{os.path.abspath('temp/document.txt')}\n"
    mock_run.stderr = ""
    monkeypatch.setattr(subprocess, "run", lambda *args, **kwargs: mock_run)

    res = client.post("/api/workspace/native-picker", json={"mode": "file", "initial_path": "temp"})
    assert res.status_code == 200
    data = res.json()
    assert data["canceled"] is False
    assert data["path"].endswith("temp/document.txt")
    assert data["relative_path"] == "temp/document.txt"


def test_native_picker_mock_canceled(monkeypatch):
    from unittest.mock import MagicMock
    import subprocess
    import sys

    monkeypatch.setenv("AGENT_OS_FILE_PICKER_MODE", "native")
    monkeypatch.setattr(sys, "platform", "darwin")

    # Mock user canceled
    mock_run = MagicMock()
    mock_run.returncode = 1
    mock_run.stdout = ""
    mock_run.stderr = "execution error: User canceled. (-128)"
    monkeypatch.setattr(subprocess, "run", lambda *args, **kwargs: mock_run)

    res = client.post("/api/workspace/native-picker", json={"mode": "file"})
    assert res.status_code == 200
    data = res.json()
    assert data["canceled"] is True
    assert data["path"] is None
    assert data["relative_path"] is None
