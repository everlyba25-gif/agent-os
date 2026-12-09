import os
import pytest
from starlette.testclient import TestClient
from src.utils.file_tail import read_last_lines
from src.api.main import app


def test_read_last_lines_empty_file(tmp_path):
    log_file = tmp_path / "empty.log"
    log_file.write_text("", encoding="utf-8")
    lines = read_last_lines(str(log_file), n=100)
    assert lines == []


def test_read_last_lines_fewer_than_n(tmp_path):
    log_file = tmp_path / "small.log"
    content = "\n".join([f"Line {i}" for i in range(10)]) + "\n"
    log_file.write_text(content, encoding="utf-8")
    lines = read_last_lines(str(log_file), n=100)
    assert len(lines) == 10
    assert lines[0].strip() == "Line 0"
    assert lines[-1].strip() == "Line 9"


def test_read_last_lines_large_file(tmp_path):
    log_file = tmp_path / "large.log"
    # Generate 5,000 lines
    with open(log_file, "w", encoding="utf-8") as f:
        for i in range(5000):
            f.write(f"Log event {i}: Sample output with utf-8 chars: Tiếng Việt có dấu {i}\n")

    lines = read_last_lines(str(log_file), n=100)
    assert len(lines) == 100
    assert "Log event 4999:" in lines[-1]
    assert "Log event 4900:" in lines[0]


def test_monitor_logs_endpoint_returns_last_lines(tmp_path, monkeypatch):
    client = TestClient(app)
    mock_log = tmp_path / "agent-os.log"
    with open(mock_log, "w", encoding="utf-8") as f:
        for i in range(250):
            f.write(f"Server log record {i}\n")

    import src.api.main as main_mod
    monkeypatch.setattr(main_mod, "LOG_FILE", str(mock_log))

    response = client.get("/monitor/logs")
    assert response.status_code == 200
    data = response.json()
    assert "logs" in data
    assert len(data["logs"]) == 100
    assert "Server log record 249" in data["logs"][-1]
