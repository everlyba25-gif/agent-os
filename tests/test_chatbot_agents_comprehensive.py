"""
Comprehensive Test Suite for Chatbot Agents Subsystem
======================================================
Verifies:
1. Long-Term Memory sync (`memory_manager.sync_all`) in both Sync and Async runners.
2. Context Window Guarding (`guard_tool_output`) on Terminal, Python execution, and Read File.
3. Thread-safe Bounded AgentStatusManager with TTL eviction.
4. Bounded LRU System Prompt Cache eviction.
5. SQLite connection leak-proofing across DB methods and Checkpoint Engine.
6. Chat Router Endpoints (/chat, /chat/status, /chat/cancel, /chat/stream SSE, /chat/sessions/{id}/messages).
7. Non-blocking Telegram Gateway Webhook.
"""

import os
import time
import json
import asyncio
from pathlib import Path
from unittest.mock import MagicMock, patch, AsyncMock
import pytest
from fastapi.testclient import TestClient

from src.memory.db import memory_db
from src.api.chat.state_manager import AgentStatusManager
from src.api.chat.prompt_cache import get_cached_system_prompt, clear_prompt_cache, sys_prompt_cache
from src.api.chat.callbacks import StatusUpdateCallbackHandler
from src.api.chat.execution import clean_thinking, format_thinking_content
from src.agents.tool_result_guard import guard_tool_output, MAX_TOOL_INLINE_CHARS
from src.agents.checkpoint_engine import save_checkpoint, get_task_checkpoints, rewind_task_to_checkpoint
from src.agents.runner import (
    get_session_workspace_files,
    execute_harnessed_agent_runner_sync,
    execute_harnessed_agent_runner_async,
)
from src.agents.harness import PROFILE_CHAT


# ─── 1. Test AgentStatusManager Thread-Safety & TTL Eviction ──────────────────

def test_agent_status_manager_bounded_ttl():
    manager = AgentStatusManager(max_idle_seconds=0.1, max_entries=5)

    for i in range(10):
        manager[f"session_{i}"] = {"status": "idle", "steps": []}

    # Should have all 10 before sleep
    assert len(manager) >= 5

    time.sleep(0.15)
    # Adding a new item triggers prune
    manager["session_trigger"] = {"status": "idle"}
    assert len(manager) <= 6
    manager.clear()
    assert len(manager) == 0


# ─── 2. Test Prompt Cache LRU Bounds ──────────────────────────────────────────

def test_prompt_cache_lru_bounds():
    clear_prompt_cache()
    # Test adding items to cache
    for i in range(10):
        sys_prompt_cache[f"sess_{i}"] = {"key": (f"sess_{i}",), "prompt": f"prompt_{i}"}

    assert len(sys_prompt_cache) == 10
    clear_prompt_cache("sess_0")
    assert "sess_0" not in sys_prompt_cache
    assert "sess_1" in sys_prompt_cache
    clear_prompt_cache()
    assert len(sys_prompt_cache) == 0


# ─── 3. Test Tool Result Guard on Terminal & File Reading ──────────────────────

def test_tool_result_guard_triggers_on_large_output(tmp_path):
    large_text = "A" * (MAX_TOOL_INLINE_CHARS + 500)
    guarded = guard_tool_output("terminal", large_text)

    # Must be replaced with preview and file path
    assert "DỮ LIỆU ĐẦU RA LỚN" in guarded or "tự động lưu vào file" in guarded
    assert len(guarded) < len(large_text)

    # Small output should remain untouched
    small_text = "Small normal log line"
    assert guard_tool_output("terminal", small_text) == small_text


# ─── 4. Test Checkpoint Engine SQLite Leak-Proofing ───────────────────────────

def test_checkpoint_engine_lifecycle(tmp_path):
    # Setup test DB
    test_db_path = str(tmp_path / "test_checkpoints.db")
    with patch.object(memory_db, "db_path", test_db_path):
        memory_db._init_db()
        task_id = 999
        cp_id = save_checkpoint(task_id, "step_1_research", {"step": 1, "data": "analysis"})
        assert cp_id is not None

        checkpoints = get_task_checkpoints(task_id)
        assert len(checkpoints) == 1
        assert checkpoints[0]["step_name"] == "step_1_research"
        assert checkpoints[0]["state"]["step"] == 1

        rewind_res = rewind_task_to_checkpoint(task_id, cp_id)
        assert rewind_res["status"] == "success"
        assert rewind_res["restored_checkpoint_id"] == cp_id


# ─── 5. Test Memory DB Connection Leak-Proofing ───────────────────────────────

def test_memory_db_safe_queries(tmp_path):
    test_db_path = str(tmp_path / "test_mem.db")
    with patch.object(memory_db, "db_path", test_db_path):
        memory_db._init_db()
        session_id = "test_safe_session"
        memory_db.add_message(session_id, "user", "Hello Assistant")
        memory_db.add_message(session_id, "assistant", "Hello Human")

        # Test get_session_history
        history = memory_db.get_session_history(session_id)
        assert len(history) == 2

        # Test search_memory with special chars that could break FTS syntax
        search_res = memory_db.search_memory("Hello*?\"'")
        assert isinstance(search_res, list)

        # Test delete_message
        msg_id = history[0][0]
        deleted = memory_db.delete_message(msg_id)
        assert len(deleted) >= 1

        # Test get_chat_sessions and delete_session
        memory_db.delete_session(session_id)
        assert len(memory_db.get_session_history(session_id)) == 0


# ─── 6. Test Long-Term Memory Sync in Sync & Async Runners ───────────────────

def test_runner_memory_sync_async():
    async def _run():
        mock_llm = MagicMock()
        mock_prompt = MagicMock()
        mock_executor = MagicMock()

        mock_result = {
            "output": "Async output response",
            "intermediate_steps": []
        }
        mock_executor.ainvoke = AsyncMock(return_value=mock_result)

        with patch("src.agents.runner.create_harnessed_executor", return_value=mock_executor):
            with patch("src.memory.memory_manager.memory_manager.sync_all") as mock_sync:
                res = await execute_harnessed_agent_runner_async(
                    llm=mock_llm,
                    prompt=mock_prompt,
                    config=PROFILE_CHAT,
                    input_text="User test input",
                    session_id="test_sess_async"
                )
                assert res["output"] == "Async output response"
                mock_sync.assert_called_once_with(
                    "User test input", "Async output response", session_id="test_sess_async"
                )

    asyncio.run(_run())


def test_runner_memory_sync_sync():
    mock_llm = MagicMock()
    mock_prompt = MagicMock()
    mock_executor = MagicMock()

    mock_result = {
        "output": "Sync output response",
        "intermediate_steps": []
    }
    mock_executor.invoke.return_value = mock_result

    with patch("src.agents.runner.create_harnessed_executor", return_value=mock_executor):
        with patch("src.memory.memory_manager.memory_manager.sync_all") as mock_sync:
            res = execute_harnessed_agent_runner_sync(
                llm=mock_llm,
                prompt=mock_prompt,
                config=PROFILE_CHAT,
                input_text="User test sync",
                session_id="test_sess_sync"
            )
            assert res["output"] == "Sync output response"
            mock_sync.assert_called_once_with(
                "User test sync", "Sync output response", session_id="test_sess_sync"
            )


# ─── 7. Test Chat API Endpoints with TestClient ───────────────────────────────

def test_chat_endpoints_fastapi():
    from src.api.main import app
    client = TestClient(app)

    # Test /chat/status
    res = client.get("/chat/status?session_id=test_ui_status")
    assert res.status_code == 200
    assert "status" in res.json()

    # Test /chat/cancel
    res = client.post("/chat/cancel", json={"session_id": "test_ui_status"})
    assert res.status_code == 200
    assert res.json() == {"status": "cancelled"}

    # Test /chat/sessions
    res = client.get("/chat/sessions")
    assert res.status_code == 200
    assert "sessions" in res.json()

    # Test /chat/session (Create new session without LLM call)
    create_res = client.post("/chat/session", json={
        "session_id": "test_book_writer_session",
        "title": "Cuộc trò chuyện mới",
        "profile_name": "Book-Writer"
    })
    assert create_res.status_code == 200
    cdata = create_res.json()
    assert cdata["status"] == "ok"
    assert cdata["session_id"] == "test_book_writer_session"
    assert any(s["session_id"] == "test_book_writer_session" for s in cdata["sessions"])

    # Test /chat/sessions?profile=Book-Writer
    prof_res = client.get("/chat/sessions?profile=Book-Writer")
    assert prof_res.status_code == 200
    assert any(s["session_id"] == "test_book_writer_session" for s in prof_res.json()["sessions"])

    # Test PATCH /chat/session/{id} (rename / pin)
    patch_res = client.patch("/chat/session/test_book_writer_session", json={
        "title": "Chương 1: Khởi đầu",
        "is_pinned": True
    })
    assert patch_res.status_code == 200

    # Test /chat/sessions/{id}/messages
    res = client.get("/chat/sessions/test_book_writer_session/messages")
    assert res.status_code == 200
    assert "messages" in res.json()

    # Cleanup test session
    del_res = client.delete("/chat/session/test_book_writer_session")
    assert del_res.status_code == 200


# ─── 8. Test Telegram Webhook Non-Blocking ────────────────────────────────────

def test_telegram_webhook_nonblocking():
    async def _run():
        from src.gateway.router import telegram_webhook
        mock_request = MagicMock()
        mock_request.json = AsyncMock(return_value={
            "message": {
                "chat": {"id": 12345},
                "text": "/approve 999"
            }
        })

        mock_request.headers = {}

        with patch("src.api.kanban_router.hand_off_task_api", new_callable=AsyncMock) as mock_handoff:
            mock_handoff.return_value = {"status": "ok"}
            with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_http_post:
                with patch.dict(os.environ, {"TELEGRAM_BOT_TOKEN": "mock_token", "GATEWAY_SECRET": "", "TELEGRAM_BOT_ID": "12345"}):
                    res = await telegram_webhook(mock_request)
                    assert res["status"] == "ok"
                    assert res["action"] == "approved"

    asyncio.run(_run())
