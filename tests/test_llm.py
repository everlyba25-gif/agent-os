"""Tests for src/api/llm.py fallback/circuit-breaker logic and db redaction."""

import os
import time

import pytest

from src.api.llm import (
    FALLBACK_CONFIGS,
    is_provider_cooling_down,
    mark_provider_failed,
    clear_provider_cooldowns,
    get_active_profile_llm_config,
    _merge_content,
    get_llm,
    provider_cooldowns,
    COOLDOWN_DURATION,
)


def test_fallback_configs_loaded_from_env():
    # llm.py loads FALLBACK_CONFIGS from the real .env at import time;
    # conftest only guarantees a primary provider exists, so assert non-empty.
    assert len(FALLBACK_CONFIGS) >= 1
    primary = FALLBACK_CONFIGS[0]
    assert primary["provider"]  # non-empty provider name
    assert primary["api_key"]  # non-empty api key


def test_circuit_breaker_basic_flow():
    clear_provider_cooldowns()
    idx = 0
    assert is_provider_cooling_down(idx) is False
    # A generic error puts it on cooldown
    mark_provider_failed(idx, RuntimeError("transient"))
    assert is_provider_cooling_down(idx) is True
    clear_provider_cooldowns()
    assert is_provider_cooling_down(idx) is False


def test_circuit_breaker_auth_failure_long_cooldown(monkeypatch):
    clear_provider_cooldowns()
    idx = 1
    monkeypatch.setattr("src.api.llm.time.time", lambda: 1000.0)
    mark_provider_failed(idx, RuntimeError("401 Unauthorized"))
    # Immediately after marking, it is cooling down
    assert is_provider_cooling_down(idx) is True


def test_circuit_breaker_expired_entry_self_clears(monkeypatch):
    clear_provider_cooldowns()
    idx = 0
    # Plant an already-expired cooldown entry
    provider_cooldowns[idx] = time.time() - 1000
    assert is_provider_cooling_down(idx) is False
    # Entry should be removed after the expired check
    assert idx not in provider_cooldowns


def test_mark_provider_failed_generic_cooldown():
    clear_provider_cooldowns()
    idx = 2
    mark_provider_failed(idx, Exception("boom"))
    assert is_provider_cooling_down(idx) is True
    # Cooldown should be ~COOLDOWN_DURATION in the future
    assert provider_cooldowns[idx] > time.time() + COOLDOWN_DURATION - 5
    clear_provider_cooldowns()
    assert is_provider_cooling_down(idx) is False


@pytest.mark.parametrize("err", ["401", "Unauthorized", "invalid_api_key"])
def test_mark_provider_failed_auth_long_cooldown(err):
    clear_provider_cooldowns()
    idx = 3
    mark_provider_failed(idx, Exception("failure: " + err))
    assert is_provider_cooling_down(idx) is True
    # Long cooldown: ~30 days out
    assert provider_cooldowns[idx] > time.time() + 86400 * 29


def test_get_active_profile_llm_config_default(monkeypatch):
    monkeypatch.setattr(
        "src.api.llm.memory_db.get_active_profile", lambda: None
    )
    cfg = get_active_profile_llm_config()
    assert "provider" in cfg and "base_url" in cfg and "api_key" in cfg and "model" in cfg


def test_get_active_profile_llm_config_maps_base_url(monkeypatch):
    cases = {
        "OpenRouter": "https://openrouter.ai/api/v1",
        "Anthropic": "https://api.anthropic.com/v1",
        "Gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "Groq": "https://api.groq.com/openai/v1",
        "NVIDIA": "https://integrate.api.nvidia.com/v1",
    }
    for prov, expected_url in cases.items():
        monkeypatch.setattr(
            "src.api.llm.memory_db.get_active_profile",
            lambda p=prov: {"name": "custom", "provider": p, "model": "x", "api_key": "k", "base_url": ""},
        )
        cfg = get_active_profile_llm_config()
        assert cfg["provider"] == prov
        assert cfg["base_url"] == expected_url
        assert cfg["api_key"] == "k"
        assert cfg["model"] == "x"


def test_merge_content_combinations():
    # str + str
    assert _merge_content("a", "b") == "ab"
    # list + list
    assert _merge_content([1, 2], [3]) == [1, 2, 3]
    # str + list
    assert _merge_content("a", [{"x": 1}]) == [{"type": "text", "text": "a"}, {"x": 1}]
    # list + str
    assert _merge_content([{"x": 1}], "b") == [{"x": 1}, {"type": "text", "text": "b"}]


def test_get_llm_invokes_constructor(monkeypatch):
    monkeypatch.setattr("src.api.llm.ResilientChatOpenAI", lambda *a, **k: "FAKE")
    assert get_llm(0) == "FAKE"


def test_redact_sensitive_data():
    from src.memory.db import MemoryDB

    db = MemoryDB()
    text = "key sk-abcdefghijklmnopqrstuvwxyz1234567890 and Bearer abcdef1234567890abcdef12"
    redacted = db.redact_sensitive_data(text)
    assert "sk-abcdefghijklmnopqrstuvwxyz1234567890" not in redacted
    assert "Bearer abcdef1234567890abcdef12" not in redacted
    assert "[REDACTED_API_KEY]" in redacted
    assert "[REDACTED_TOKEN]" in redacted
