"""
Unit and integration tests for MemoryManager, BuiltinMemoryProvider, context fencing,
streaming context scrubber, and scaffolding removal.
"""

import pytest
from src.memory.memory_provider import MemoryProvider
from src.memory.builtin_provider import BuiltinMemoryProvider
from src.memory.memory_manager import (
    MemoryManager,
    StreamingContextScrubber,
    sanitize_context,
    build_memory_context_block,
    strip_prompt_scaffolding,
)


class MockExternalMemoryProvider(MemoryProvider):
    @property
    def name(self) -> str:
        return "mock_external"

    def is_available(self) -> bool:
        return True

    def initialize(self, session_id: str, **kwargs) -> None:
        pass

    def system_prompt_block(self) -> str:
        return "=== Mock External Memory System ==="

    def prefetch(self, query: str, *, session_id: str = "") -> str:
        return f"Mock External Fact for query: {query}"


class SecondExternalProvider(MemoryProvider):
    @property
    def name(self) -> str:
        return "second_external"

    def is_available(self) -> bool:
        return True

    def initialize(self, session_id: str, **kwargs) -> None:
        pass


def test_memory_manager_provider_limit():
    mgr = MemoryManager()
    ext1 = MockExternalMemoryProvider()
    ext2 = SecondExternalProvider()

    mgr.add_provider(ext1)
    assert len(mgr._providers) == 2  # Builtin + ext1

    # Second external provider must be rejected
    mgr.add_provider(ext2)
    assert len(mgr._providers) == 2
    assert mgr._providers[1].name == "mock_external"


def test_sanitize_and_fence_context():
    raw = "User prefers Python over JavaScript."
    fenced = build_memory_context_block(raw)

    assert "<memory-context>" in fenced
    assert "[System note:" in fenced
    assert "User prefers Python over JavaScript." in fenced

    # Sanitizing strips the fenced block tags
    clean = sanitize_context(fenced)
    assert "<memory-context>" not in clean
    assert "[System note:" not in clean


def test_streaming_context_scrubber():
    scrubber = StreamingContextScrubber()
    chunks = [
        "Here is response.",
        "<memory",
        "-context>",
        "[System note: Secret context]",
        "Secret data",
        "</memory-context>",
        " Continuation text."
    ]

    out = ""
    for c in chunks:
        out += scrubber.feed(c)
    out += scrubber.flush()

    assert "<memory-context>" not in out
    assert "Secret context" not in out
    assert "Secret data" not in out
    assert "Here is response." in out
    assert "Continuation text." in out


def test_strip_prompt_scaffolding():
    raw = "CRITICAL SUBDIRECTORY & FILE VARIABLE RULE: temp/123\n=== Preloaded Skill: web_search ===\nSkill content\nSearch AI news"
    cleaned = strip_prompt_scaffolding(raw)
    assert cleaned == "Search AI news"


def test_builtin_provider_lifecycle(memory_db_path, monkeypatch):
    from src.memory import builtin_provider
    monkeypatch.setattr(builtin_provider, "memory_db", memory_db_path)

    provider = BuiltinMemoryProvider()
    provider.initialize("sess_test")

    assert provider.name == "builtin"
    assert provider.is_available() is True

    # Test sync_turn
    provider.sync_turn("What is Python?", "Python is a programming language.", session_id="sess_test")
    history = memory_db_path.get_session_history("sess_test")
    assert len(history) == 2
    assert history[0][1] == "user" and history[0][2] == "What is Python?"
    assert history[1][1] == "assistant" and history[1][2] == "Python is a programming language."


def test_builtin_provider_no_duplicate_when_chat_router_pre_inserts(memory_db_path, monkeypatch):
    from src.memory import builtin_provider
    monkeypatch.setattr(builtin_provider, "memory_db", memory_db_path)

    provider = BuiltinMemoryProvider()
    provider.initialize("sess_chat_router")

    # Simulate chat router pre-inserting the user prompt
    prompt = "Tôi muốn viết một cuốn sách..."
    memory_db_path.add_message("sess_chat_router", "user", prompt)

    # Agent runner completes and invokes sync_turn
    provider.sync_turn(prompt, "Chào bạn! Đây là ý tưởng rất hay...", session_id="sess_chat_router")

    history = memory_db_path.get_session_history("sess_chat_router")
    # Must NOT duplicate the user prompt
    user_msgs = [h for h in history if h[1] == "user"]
    assert len(user_msgs) == 1, f"Expected exactly 1 user message, found {len(user_msgs)}"


def test_builtin_provider_sync_turn_idempotent(memory_db_path, monkeypatch):
    from src.memory import builtin_provider
    monkeypatch.setattr(builtin_provider, "memory_db", memory_db_path)

    provider = BuiltinMemoryProvider()
    provider.initialize("sess_idempotent")

    # Call sync_turn twice with the same message
    provider.sync_turn("Hello world", "Hi there!", session_id="sess_idempotent")
    provider.sync_turn("Hello world", "Hi there!", session_id="sess_idempotent")

    history = memory_db_path.get_session_history("sess_idempotent")
    assert len(history) == 2, f"Expected 2 messages, got {len(history)}"

