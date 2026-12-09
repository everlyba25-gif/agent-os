"""Tests for the Agent OS CLI service manager (start/stop/status lifecycle)."""

import os
import signal
import subprocess
import sys
import time

import pytest

from src.cli import service


def _free_port() -> int:
    import socket

    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def test_pid_file_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "PID_DIR", tmp_path)
    monkeypatch.setattr(service, "LOG_DIR", tmp_path)
    pf = service.backend_pid_file()
    assert service._read_pid(pf) is None
    pf.write_text("12345")
    assert service._read_pid(pf) == 12345


def test_is_running(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "PID_DIR", tmp_path)
    monkeypatch.setattr(service, "LOG_DIR", tmp_path)
    # A definitely-dead pid
    assert service._is_running(999999) is False
    # Current process pid should be alive
    assert service._is_running(os.getpid()) is True


def test_start_stop_backend(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "PID_DIR", tmp_path)
    monkeypatch.setattr(service, "LOG_DIR", tmp_path)

    from src.cli.config import RuntimeConfig

    cfg = RuntimeConfig(host="127.0.0.1", port=_free_port(), log_level="info", no_web=True)
    mgr = service.ServiceManager(cfg)

    mgr.start_backend()
    try:
        assert mgr.backend_status() == "running"
        pid = service._read_pid(service.backend_pid_file())
        assert pid is not None and service._is_running(pid)
    finally:
        mgr.stop_backend()
        assert mgr.backend_status() == "stopped"
        assert not service.backend_pid_file().exists()


def test_status_reports_meta_addr(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "PID_DIR", tmp_path)
    monkeypatch.setattr(service, "LOG_DIR", tmp_path)

    from src.cli.config import RuntimeConfig

    port = _free_port()
    cfg = RuntimeConfig(host="127.0.0.1", port=port, no_web=True)
    mgr = service.ServiceManager(cfg)

    mgr.start_backend()
    try:
        assert mgr.backend_addr() == f"127.0.0.1:{port}"
    finally:
        mgr.stop_backend()
