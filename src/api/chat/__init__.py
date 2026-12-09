"""
Chat Subsystem Package
========================
Re-exports router and core execution functions for backward compatibility.
"""

from .state_manager import agent_status, current_session_id
from .prompt_cache import get_cached_system_prompt, clear_prompt_cache, sys_prompt_cache
from .callbacks import StatusUpdateCallbackHandler
from .execution import (
    execute_agent_with_fallbacks,
    execute_legacy_agent,
    execute_default_orchestrator,
    clean_thinking,
    format_thinking_content,
    run_agent_in_background,
)
from .router import (
    chat_router,
    ChatRequest,
    ChatResponse,
    CancelRequest,
    RespondRequest,
)

__all__ = [
    "chat_router",
    "agent_status",
    "current_session_id",
    "get_cached_system_prompt",
    "clear_prompt_cache",
    "sys_prompt_cache",
    "StatusUpdateCallbackHandler",
    "execute_agent_with_fallbacks",
    "execute_legacy_agent",
    "execute_default_orchestrator",
    "clean_thinking",
    "format_thinking_content",
    "run_agent_in_background",
    "ChatRequest",
    "ChatResponse",
    "CancelRequest",
    "RespondRequest",
]
