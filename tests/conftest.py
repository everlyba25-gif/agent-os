"""Shared pytest fixtures and configuration for the agent-os backend tests."""

import os
import shutil
import socket
import sys
import tempfile
from urllib.parse import urlparse

import pytest

# Ensure the project root is importable as a package (src.* layout)
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ.setdefault("LLM_PROVIDER_NAME", "OpenAI")
os.environ.setdefault("LLM_BASE_URL", "https://api.openai.com/v1")
os.environ.setdefault("LLM_MODEL", "gpt-4-turbo")
os.environ.setdefault("LLM_API_KEY", "sk-test-00000000000000000000000000000000")
os.environ.setdefault("LANGUAGE", "vi")

# Force DB_PATH to a temporary test DB path at module load time so import-time initializations never touch the real DB
_TEST_FALLBACK_DB = os.path.join(tempfile.gettempdir(), "test_agent_os_default.db")
os.environ.setdefault("DB_PATH", _TEST_FALLBACK_DB)


@pytest.fixture
def client(isolate_db):
    """Return a TestClient bound to the isolated DB app instance."""
    from fastapi.testclient import TestClient
    from src.api.main import app
    return TestClient(app)


@pytest.fixture
def memory_db_path(isolate_db):
    """Point MemoryDB at an isolated temp database for the duration of a test.

    Delegates to the autouse `isolate_db` fixture so the singleton and the
    yielded instance are always the same object.
    """
    return isolate_db


@pytest.fixture
def temp_project_root(tmp_path, monkeypatch):
    """Redirect the project-level temp directory used by safety helpers to a temp dir."""
    return tmp_path


@pytest.fixture(autouse=True)
def isolate_db(tmp_path, monkeypatch):
    """Force the MemoryDB singleton onto an isolated temp DB for EVERY test.

    src.api.main (and others) create the `memory_db` singleton at import time,
    before any fixture runs. If a test imports main, that singleton would point
    at the real project `memory.db`. This fixture re-points the singleton at a
    fresh temp DB and cleans up afterwards so tests never touch the real DB.
    """
    import src.memory.db as db_module

    db_path = tmp_path / "isolated_memory.db"
    previous = os.environ.get("DB_PATH")
    os.environ["DB_PATH"] = str(db_path)
    fresh = db_module.MemoryDB()
    monkeypatch.setattr(db_module, "memory_db", fresh)

    # Keep any already-imported references across all loaded src.* and tests.* modules in sync.
    for mod_name, mod in list(sys.modules.items()):
        if mod_name.startswith("src.") or mod_name.startswith("tests.") or mod_name.startswith("test_"):
            if hasattr(mod, "memory_db"):
                monkeypatch.setattr(mod, "memory_db", fresh)

    yield fresh
    try:
        fresh.close()
    except Exception:
        pass
    if previous is None:
        os.environ.pop("DB_PATH", None)
    else:
        os.environ["DB_PATH"] = previous


@pytest.fixture(autouse=True)
def clear_provider_cooldowns():
    """Reset the LLM circuit-breaker cooldown state between every test."""
    import src.api.llm as llm_module

    llm_module.provider_cooldowns.clear()
    yield
    llm_module.provider_cooldowns.clear()


@pytest.fixture
def reset_scheduler():
    """Reset the global scheduler singleton between tests."""
    import src.agents.scheduler as scheduler_module

    scheduler_module._scheduler = None
    yield
    scheduler_module._scheduler = None


@pytest.fixture
def fake_llm(monkeypatch):
    """Patch src.api.llm.get_llm to return a fake LLM object (no network)."""

    class FakeLLM:
        def __init__(self, output="Ok"):
            self._output = output

        def bind_tools(self, *args, **kwargs):
            return self

    def _fake_get_llm(index=0):
        return FakeLLM()

    monkeypatch.setattr("src.api.llm.get_llm", _fake_get_llm)
    return FakeLLM


@pytest.fixture
def fake_executor(monkeypatch):
    """Patch create_harnessed_executor to return a fake executor returning a fixed output."""

    class FakeExecutor:
        def __init__(self, output=None):
            self._output = output or {"output": "executed", "intermediate_steps": []}

        def invoke(self, *args, **kwargs):
            return self._output

        async def ainvoke(self, *args, **kwargs):
            return self._output

    captured = {}

    def _fake_create(llm, prompt, config, profile_name=None, **kwargs):
        captured["config"] = config
        captured["profile_name"] = profile_name
        return FakeExecutor()

    # runner.py imports create_harnessed_executor directly, so patch on the runner module
    monkeypatch.setattr("src.agents.runner.create_harnessed_executor", _fake_create)
    return FakeExecutor, captured


def pytest_pyfunc_call(pyfuncitem):
    """Run async test functions with asyncio.run() if no async plugin handled them."""
    import inspect
    import asyncio
    if inspect.iscoroutinefunction(pyfuncitem.obj):
        testargs = {
            arg: pyfuncitem.funcargs[arg]
            for arg in pyfuncitem._fixtureinfo.argnames
            if arg in pyfuncitem.funcargs
        }
        asyncio.run(pyfuncitem.obj(**testargs))
        return True



def _postgres_reachable() -> bool:
    url = urlparse(os.getenv("DATABASE_URL") or "postgresql://localhost:5432")
    try:
        with socket.create_connection((url.hostname or "localhost", url.port or 5432), timeout=1):
            return True
    except OSError:
        return False


def pytest_collection_modifyitems(config, items):
    """Skip tests whose external service or binary is not available."""
    missing = {}
    if not _postgres_reachable():
        missing["requires_postgres"] = "PostgreSQL is not running"
    if not shutil.which("ffmpeg"):
        missing["requires_ffmpeg"] = "ffmpeg is not installed"
    for item in items:
        for marker, reason in missing.items():
            if item.get_closest_marker(marker):
                item.add_marker(pytest.mark.skip(reason=reason))
