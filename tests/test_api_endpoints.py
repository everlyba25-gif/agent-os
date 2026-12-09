"""Tests for FastAPI endpoints in src.api.main."""

import os
import sys

os.makedirs("temp/infographic", exist_ok=True)
os.makedirs("temp", exist_ok=True)

import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import src.api.main as main
from src.api.main import app
from fastapi.testclient import TestClient


@pytest.fixture
def client(memory_db_path, monkeypatch):
    monkeypatch.setattr(main, "memory_db", memory_db_path)

    async def _fake_execute(*a, **k):
        return {"output": "Hi there", "intermediate_steps": []}

    import src.api.chat.router as chat_router_mod
    monkeypatch.setattr(chat_router_mod, "execute_agent_with_fallbacks", _fake_execute)
    monkeypatch.setattr(main, "execute_agent_with_fallbacks", _fake_execute)
    return TestClient(app)


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] in ("ok", "healthy")
    assert "provider" in body


def test_list_profiles(client):
    r = client.get("/api/profiles")
    assert r.status_code == 200
    body = r.json()
    assert "profiles" in body
    assert isinstance(body["profiles"], list)
    assert any(p["name"] == "default" for p in body["profiles"])


def test_create_profile_success(client):
    r = client.post("/api/profiles", json={
        "name": "test1", "provider": "OpenRouter", "model": "m",
        "soul_content": "", "color": "#388bfd", "api_key": "", "base_url": ""
    })
    assert r.status_code == 200
    assert r.json() == {"ok": True}
    profiles = client.get("/api/profiles").json()["profiles"]
    assert any(p["name"] == "test1" for p in profiles)


def test_create_profile_invalid_name(client):
    r = client.post("/api/profiles", json={
        "name": "bad name!", "provider": "OpenRouter", "model": "m",
        "soul_content": "", "color": "#388bfd", "api_key": "", "base_url": ""
    })
    assert r.status_code == 400


def test_create_profile_duplicate(client):
    client.post("/api/profiles", json={
        "name": "dup1", "provider": "OpenRouter", "model": "m",
        "soul_content": "", "color": "#388bfd", "api_key": "", "base_url": ""
    })
    r = client.post("/api/profiles", json={
        "name": "dup1", "provider": "OpenRouter", "model": "m",
        "soul_content": "", "color": "#388bfd", "api_key": "", "base_url": ""
    })
    assert r.status_code == 400


def test_delete_default_profile_forbidden(client):
    r = client.delete("/api/profiles/default")
    assert r.status_code == 400


def test_activate_profile(client):
    client.post("/api/profiles", json={
        "name": "active1", "provider": "OpenRouter", "model": "m",
        "soul_content": "", "color": "#388bfd", "api_key": "", "base_url": ""
    })
    r = client.post("/api/profiles/active1/active")
    assert r.status_code == 200
    assert r.json() == {"ok": True}


def test_chat_history_empty(client):
    r = client.get("/chat/history", params={"session_id": "s1"})
    assert r.status_code == 200
    assert r.json() == {"history": []}


def test_chat_sessions(client):
    r = client.get("/chat/sessions")
    assert r.status_code == 200
    assert "sessions" in r.json()


def test_kanban_tasks(client):
    r = client.get("/kanban/tasks")
    assert r.status_code == 200
    assert "tasks" in r.json()
    assert isinstance(r.json()["tasks"], list)


def test_cron_list_empty(client):
    r = client.get("/cron")
    assert r.status_code == 200
    assert r.json() == {"tasks": []}


def test_cron_create_and_delete(client, monkeypatch):
    import src.agents.scheduler as scheduler_mod
    monkeypatch.setattr(scheduler_mod, "load_cron_tasks", lambda: None)
    r = client.post("/cron", json={
        "cron_expression": "0 9 * * *", "title": "t",
        "description": "", "deliver_to": "Local"
    })
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert "id" in body
    cron_id = body["id"]
    assert any(t["id"] == cron_id for t in client.get("/cron").json()["tasks"])
    r = client.delete(f"/cron/{cron_id}")
    assert r.status_code == 200


def test_agent_runs(client):
    r = client.get("/agent-runs")
    assert r.status_code == 200
    assert "runs" in r.json()


def test_chat_sessions_all(client):
    r = client.get("/chat/sessions/all")
    assert r.status_code == 200
    assert "sessions" in r.json()


def test_memory_add(memory_db_path, monkeypatch, client):
    from src.memory.store import memory_store
    monkeypatch.setattr(memory_store, "add", lambda target, content: {"success": True})
    r = client.post("/memory/entries/memory/add", json={"content": "x"})
    assert r.status_code == 200
    assert r.json() == {"success": True}


def test_memory_add_invalid_target(memory_db_path, monkeypatch, client):
    from src.memory.store import memory_store
    monkeypatch.setattr(memory_store, "add", lambda target, content: {"success": True})
    r = client.post("/memory/entries/foo/add", json={"content": "x"})
    assert r.status_code == 400


def test_analytics(client):
    r = client.get("/analytics")
    assert r.status_code == 200
    body = r.json()
    assert "total_sessions" in body
    assert "chart_data" in body
    assert "tool_usage" in body


def test_chat_endpoint(client):
    r = client.post("/chat", json={"session_id": "s", "message": "hi"})
    assert r.status_code == 200
    body = r.json()
    assert "Hi there" in body["response"]


def test_chat_status(client):
    r = client.get("/chat/status", params={"session_id": "s"})
    assert r.status_code == 200


def test_chat_cancel(client):
    r = client.post("/chat/cancel", json={"session_id": "s"})
    assert r.status_code == 200
    assert r.json() == {"status": "cancelled"}


def test_monitor_logs(client):
    r = client.get("/monitor/logs")
    assert r.status_code == 200
    assert "logs" in r.json()
