"""Runtime configuration for the Agent OS CLI.

Collects command-line overrides and exposes them both as attributes and as
environment-variable overrides that are injected into the launched service
processes (backend + web).
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Optional

try:
    from dotenv import load_dotenv, dotenv_values
    from pathlib import Path

    _env_file = Path(__file__).resolve().parent.parent.parent / ".env"
    load_dotenv(dotenv_path=_env_file, override=True)
    _ENV_VALUES = dotenv_values(dotenv_path=_env_file)
except Exception:
    _ENV_VALUES = {}


def _env_int(name: str, default: int) -> int:
    # Prefer live environment, fall back to parsed .env values
    raw = os.getenv(name) or _ENV_VALUES.get(name)
    if raw:
        try:
            return int(raw)
        except ValueError:
            pass
    return default


def _default_api_port() -> int:
    return _env_int("API_PORT", 8000)


def _default_web_port() -> int:
    return _env_int("WEB_PORT", 3000)


def _default_host() -> str:
    return os.getenv("API_HOST") or _ENV_VALUES.get("API_HOST") or "127.0.0.1"


@dataclass
class RuntimeConfig:
    # Network
    host: str = field(default_factory=_default_host)
    port: int = field(default_factory=_default_api_port)
    web_port: int = field(default_factory=_default_web_port)
    # Database
    db_path: Optional[str] = None
    # LLM
    provider: Optional[str] = None
    model: Optional[str] = None
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    # Misc
    language: Optional[str] = None
    log_level: str = "info"
    # Mode toggles
    api_only: bool = False
    web_only: bool = False
    no_web: bool = False
    foreground: bool = False
    raw: dict = field(default_factory=dict)

    def backend_env(self) -> dict[str, str]:
        """Environment overrides forwarded to the backend process."""
        env: dict[str, str] = {}
        env["API_HOST"] = self.host
        env["API_PORT"] = str(self.port)
        if self.db_path:
            env["DB_PATH"] = self.db_path
        if self.provider:
            env["LLM_PROVIDER_NAME"] = self.provider
        if self.model:
            env["LLM_MODEL"] = self.model
        if self.api_key:
            env["LLM_API_KEY"] = self.api_key
        if self.base_url:
            env["LLM_BASE_URL"] = self.base_url
        if self.language:
            env["LANGUAGE"] = self.language
        return env

    def print_summary(self) -> None:
        print("Agent OS configuration:")
        print(f"  host        : {self.host}")
        print(f"  api_port    : {self.port}")
        print(f"  web_port    : {self.web_port}")
        print(f"  db_path     : {self.db_path or os.getenv('DB_PATH', './memory.db')}")
        print(f"  provider    : {self.provider or os.getenv('LLM_PROVIDER_NAME', 'default')}")
        print(f"  model       : {self.model or os.getenv('LLM_MODEL', 'default')}")
        print(f"  language    : {self.language or os.getenv('LANGUAGE', 'vi')}")
        print(f"  log_level   : {self.log_level}")
        print(f"  no_web      : {self.no_web}")
