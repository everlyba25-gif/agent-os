import asyncio
from src.api.llm import mark_provider_failed, is_provider_cooling_down, clear_provider_cooldowns

def test_cancelled_error_does_not_trigger_cooldown():
    clear_provider_cooldowns()
    cancelled_ex = asyncio.CancelledError("Client disconnected")
    mark_provider_failed(0, cancelled_ex)
    
    # Không được coi là lỗi của nhà cung cấp LLM
    assert not is_provider_cooling_down(0)

def test_real_server_error_triggers_cooldown():
    clear_provider_cooldowns()
    conn_ex = ConnectionError("502 Bad Gateway from provider")
    mark_provider_failed(0, conn_ex)
    assert is_provider_cooling_down(0)
    clear_provider_cooldowns()
