"""Background service management for Agent OS.

Implements a Hermes-style service model: each component (backend API, web UI)
is launched with ``nohup`` into its own process group, tracked via a PID file,
and stopped with SIGTERM. Configuration overrides are passed through
environment variables when launching the process.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from src.cli.config import RuntimeConfig

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
VAR_DIR = PROJECT_ROOT / "var"
PID_DIR = VAR_DIR / "run"
LOG_DIR = VAR_DIR / "log"


def _ensure_dirs() -> None:
    PID_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)


def backend_pid_file() -> Path:
    return PID_DIR / "agent-os-backend.pid"


def web_pid_file() -> Path:
    return PID_DIR / "agent-os-web.pid"


def backend_log_file() -> Path:
    return LOG_DIR / "backend.log"


def web_log_file() -> Path:
    return LOG_DIR / "web.log"


def searxng_log_file() -> Path:
    return PROJECT_ROOT / "searxng_local" / "searxng.out"


def backend_meta_file() -> Path:
    return PID_DIR / "agent-os-backend.meta"


def web_meta_file() -> Path:
    return PID_DIR / "agent-os-web.meta"


def _read_pid(path: Path) -> Optional[int]:
    if not path.exists():
        return None
    try:
        raw = path.read_text().strip()
        return int(raw) if raw else None
    except (ValueError, OSError):
        return None


def _is_running(pid: Optional[int]) -> bool:
    if pid is None:
        return False
    try:
        os.kill(pid, 0)
        return True
    except (ProcessLookupError, PermissionError):
        return False


def _launch(cmd: list[str], log_file: Path, env: dict[str, str], cwd: str = None) -> int:
    """Launch ``cmd`` detached (new session), return the child PID."""
    merged = dict(os.environ)
    merged.update(env)
    log_fd = open(log_file, "w")
    proc = subprocess.Popen(
        cmd,
        stdout=log_fd,
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
        start_new_session=True,
        cwd=cwd or str(PROJECT_ROOT),
        env=merged,
    )
    return proc.pid


def _stop_by_pid(path: Path, label: str) -> bool:
    pid = _read_pid(path)
    if not _is_running(pid):
        if path.exists():
            path.unlink()
        print(f"  {label}: not running")
        return False
    try:
        os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    for _ in range(40):
        if not _is_running(pid):
            break
        time.sleep(0.25)
    else:
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    if path.exists():
        path.unlink()
    print(f"  {label}: stopped")
    return True


class ServiceManager:
    def __init__(self, config: "RuntimeConfig"):
        _ensure_dirs()
        self.config = config

    def start_backend(self) -> None:
        pid = _read_pid(backend_pid_file())
        if _is_running(pid):
            print(f"  backend: already running (PID {pid})")
            return
        overrides = self.config.backend_env()
        cmd = [sys.executable, "-m", "uvicorn", "src.api.main:app"]
        if overrides:
            cmd = ["env"] + [f"{k}={v}" for k, v in overrides.items()] + cmd
        cmd += [
            "--host",
            self.config.host,
            "--port",
            str(self.config.port),
            "--log-level",
            self.config.log_level,
        ]
        pid = _launch(cmd, backend_log_file(), overrides)
        backend_pid_file().write_text(str(pid))
        backend_meta_file().write_text(f"{self.config.host}:{self.config.port}")
        import socket
        for _ in range(40):
            try:
                with socket.create_connection((self.config.host, self.config.port), timeout=0.3):
                    break
            except (OSError, ConnectionRefusedError):
                time.sleep(0.3)
        print(f"  backend: started (PID {pid}) -> {self.config.host}:{self.config.port}")

    def stop_backend(self) -> None:
        _stop_by_pid(backend_pid_file(), "backend")

    def backend_status(self) -> str:
        pid = _read_pid(backend_pid_file())
        return "running" if _is_running(pid) else "stopped"

    def backend_addr(self) -> str:
        try:
            return backend_meta_file().read_text().strip()
        except (OSError, ValueError):
            return f"{self.config.host}:{self.config.port}"

    def start_web(self) -> None:
        web_dir = PROJECT_ROOT / "web"
        if not (web_dir / "package.json").exists():
            print("  web: 'web/package.json' not found, skipping")
            return
        pid = _read_pid(web_pid_file())
        if _is_running(pid):
            print(f"  web: already running (PID {pid})")
            return
        if not (web_dir / "node_modules").exists():
            print("  web: node_modules missing, run `npm install` in web/ first")
            return
        cmd = ["npm", "run", "dev"]
        env = {
            "PORT": str(self.config.web_port),
            "NEXT_PUBLIC_API_PORT": str(self.config.port),
            "NEXT_PUBLIC_API_HOST": self.config.host,
            "BROWSER": "none",
        }
        pid = _launch(cmd, web_log_file(), env, cwd=str(web_dir))
        web_pid_file().write_text(str(pid))
        web_meta_file().write_text(str(self.config.web_port))
        print(f"  web: started (PID {pid}) -> http://localhost:{self.config.web_port}")

    def stop_web(self) -> None:
        _stop_by_pid(web_pid_file(), "web")

    def web_status(self) -> str:
        pid = _read_pid(web_pid_file())
        return "running" if _is_running(pid) else "stopped"

    def web_addr(self) -> str:
        try:
            return web_meta_file().read_text().strip()
        except (OSError, ValueError):
            return str(self.config.web_port)

    def start(self) -> None:
        print("Starting Agent OS services...")
        self.start_backend()
        if not self.config.no_web:
            self.start_web()

    def stop(self) -> None:
        print("Stopping Agent OS services...")
        self.stop_backend()
        if not self.config.no_web:
            self.stop_web()

    def restart(self) -> None:
        self.stop()
        time.sleep(1)
        self.start()

    def status(self) -> None:
        print("Agent OS service status:")
        print(f"  backend : {self.backend_status()} (http://{self.backend_addr()})")
        if not self.config.no_web:
            print(f"  web     : {self.web_status()} (http://localhost:{self.web_addr()})")
