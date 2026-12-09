"""
Prompt Caching Module for Chatbot Agents
==========================================
Provides bounded LRU caching for system prompts to maintain byte-stable prefix caching
without leaking memory over long server uptimes.
"""

import collections
import threading
from typing import Optional, Tuple, Dict, Any

MAX_CACHE_SIZE = 500
_cache_lock = threading.RLock()
# LRU cache: session_id -> {"key": tuple, "prompt": str}
sys_prompt_cache = collections.OrderedDict()


def _get_db():
    import src.memory.db as db_mod
    return db_mod.memory_db


def get_cached_system_prompt(
    session_id: str,
    platform: Optional[str] = None,
    model: Optional[str] = None,
    profile_override: Optional[str] = None
) -> str:
    """
    Retrieves or compiles the tiered system prompt for the given session.
    Bounded by MAX_CACHE_SIZE using an LRU eviction strategy.
    """
    memory_db = _get_db()
    if profile_override:
        active = memory_db.get_profile_by_name(profile_override)
    else:
        active = memory_db.get_active_profile()

    soul_override = active.get("soul_content", "") if active else ""
    profile_name = active.get("name", "") if active else ""
    cache_key = (session_id, profile_name, soul_override, platform, model)

    with _cache_lock:
        if session_id in sys_prompt_cache:
            entry = sys_prompt_cache[session_id]
            if entry.get("key") == cache_key:
                # Move to end (most recently used)
                sys_prompt_cache.move_to_end(session_id)
                return entry["prompt"]

        from src.api.prompt_builder import build_system_prompt as build_tiered_prompt
        prompt_str = build_tiered_prompt(
            session_id, platform=platform, model=model, soul_override=soul_override
        )

        sys_prompt_cache[session_id] = {
            "key": cache_key,
            "prompt": prompt_str
        }
        sys_prompt_cache.move_to_end(session_id)

        # Evict oldest if cache exceeded
        if len(sys_prompt_cache) > MAX_CACHE_SIZE:
            sys_prompt_cache.popitem(last=False)

        return prompt_str


def clear_prompt_cache(session_id: Optional[str] = None):
    """Clears system prompt cache for a specific session or globally."""
    with _cache_lock:
        if session_id:
            sys_prompt_cache.pop(session_id, None)
        else:
            sys_prompt_cache.clear()
