"""
MemoryManager — central memory orchestration engine for Agent OS.
Adapted from Hermes Agent architecture.
Manages Built-in + 1 External Memory Provider with async non-blocking sync/prefetch,
context fencing (<memory-context>), streaming context scrubbing, and prompt scaffolding removal.
"""

from __future__ import annotations

import re
import logging
import threading
from concurrent.futures import ThreadPoolExecutor, Future
from typing import Any, Dict, List, Optional

from src.memory.memory_provider import MemoryProvider
from src.memory.builtin_provider import BuiltinMemoryProvider

logger = logging.getLogger(__name__)

_EXTERNAL_PREFETCH_TIMEOUT_S = 8.0

_FENCE_TAG_RE = re.compile(r'</?\s*memory-context\s*>', re.IGNORECASE)
_INTERNAL_CONTEXT_RE = re.compile(
    r'<\s*memory-context\s*>[\s\S]*?</\s*memory-context\s*>',
    re.IGNORECASE,
)
_INTERNAL_NOTE_RE = re.compile(
    r'\[System note:\s*The following is recalled memory context,\s*NOT new user input\.\s*Treat as (?:informational background data|authoritative reference data[^\]]*)\.\]\s*',
    re.IGNORECASE,
)


def sanitize_context(text: str) -> str:
    """Strip fence tags, injected context blocks, and system notes from provider output."""
    if not text:
        return ""
    text = _INTERNAL_CONTEXT_RE.sub('', text)
    text = _INTERNAL_NOTE_RE.sub('', text)
    text = _FENCE_TAG_RE.sub('', text)
    return text


def build_memory_context_block(raw_context: str) -> str:
    """Wrap prefetched memory in a fenced block with system note."""
    if not raw_context or not raw_context.strip():
        return ""
    clean = sanitize_context(raw_context)
    return (
        "<memory-context>\n"
        "[System note: The following is recalled memory context, "
        "NOT new user input. Treat as authoritative reference data — "
        "this is the agent's persistent memory and should inform all responses.]\n\n"
        f"{clean}\n"
        "</memory-context>"
    )


class StreamingContextScrubber:
    """Stateful scrubber for streaming text that prevents memory-context tag leaking."""

    _OPEN_TAG = "<memory-context>"
    _CLOSE_TAG = "</memory-context>"

    def __init__(self) -> None:
        self._in_span: bool = False
        self._buf: str = ""

    def reset(self) -> None:
        self._in_span = False
        self._buf = ""

    def feed(self, text: str) -> str:
        if not text:
            return ""
        buf = self._buf + text
        self._buf = ""

        # Normalize casing for check
        buf_lower = buf.lower()

        if self._in_span:
            idx = buf_lower.find(self._CLOSE_TAG)
            if idx == -1:
                # Still inside span — hold back potential partial close tag
                self._buf = buf
                return ""
            self._in_span = False
            return self.feed(buf[idx + len(self._CLOSE_TAG):])
        else:
            idx = buf_lower.find(self._OPEN_TAG)
            if idx == -1:
                # Check if tail could be start of open tag
                for i in range(1, len(self._OPEN_TAG)):
                    if buf_lower.endswith(self._OPEN_TAG[:i]):
                        self._buf = buf[-i:]
                        return buf[:-i]
                return buf
            self._in_span = True
            prefix = buf[:idx]
            rest = buf[idx + len(self._OPEN_TAG):]
            return prefix + self.feed(rest)

    def flush(self) -> str:
        if self._in_span:
            self._buf = ""
            self._in_span = False
            return ""
        tail = self._buf
        self._buf = ""
        return tail


def strip_prompt_scaffolding(text: str) -> str:
    """Remove /skill scaffolding and command wrappers from user content before memory saving."""
    if not isinstance(text, str) or not text.strip():
        return text
    # Strip preloaded skill blocks (header and content up to newline before actual prompt)
    text = re.sub(r'=== Preloaded Skill:.*?===\n[^\n]*\n', '', text, flags=re.DOTALL)
    # Strip file variable rules
    text = re.sub(r'CRITICAL SUBDIRECTORY & FILE VARIABLE RULE:.*?\n', '', text, flags=re.IGNORECASE)
    return text.strip()





class MemoryManager:
    """Orchestrates BuiltinProvider plus at most ONE external memory provider."""

    def __init__(self) -> None:
        self._providers: List[MemoryProvider] = []
        self._has_external: bool = False
        self._executor: Optional[ThreadPoolExecutor] = None
        self._lock = threading.Lock()
        
        # Register builtin provider by default
        self.add_provider(BuiltinMemoryProvider())

    def add_provider(self, provider: MemoryProvider) -> None:
        is_builtin = provider.name == "builtin"
        if not is_builtin:
            if self._has_external:
                logger.warning(
                    f"Rejected memory provider '{provider.name}' — external provider already registered."
                )
                return
            self._has_external = True

        self._providers.append(provider)
        logger.info(f"Memory provider '{provider.name}' registered in MemoryManager.")

    def _get_executor(self) -> ThreadPoolExecutor:
        from src.utils.executor import get_executor
        return get_executor()

    def build_system_prompt(self) -> str:
        blocks = []
        for provider in self._providers:
            try:
                block = provider.system_prompt_block()
                if block and block.strip():
                    blocks.append(block)
            except Exception as e:
                logger.warning(f"Provider {provider.name} system_prompt_block failed: {e}")
        return "\n\n".join(blocks)

    def prefetch_all(self, query: str, *, session_id: str = "") -> str:
        clean_query = strip_prompt_scaffolding(query)
        if not clean_query:
            return ""
        parts = []
        for provider in self._providers:
            try:
                res = provider.prefetch(clean_query, session_id=session_id)
                if res and res.strip():
                    parts.append(res)
            except Exception as e:
                logger.debug(f"Provider {provider.name} prefetch failed: {e}")
        raw_combined = "\n\n".join(parts)
        return build_memory_context_block(raw_combined)

    def queue_prefetch_all(self, query: str, *, session_id: str = "") -> None:
        clean_query = strip_prompt_scaffolding(query)
        if not clean_query:
            return

        def _task():
            for provider in self._providers:
                try:
                    provider.queue_prefetch(clean_query, session_id=session_id)
                except Exception as e:
                    logger.debug(f"Provider {provider.name} queue_prefetch failed: {e}")

        self._get_executor().submit(_task)

    def sync_all(
        self,
        user_content: str,
        assistant_content: str,
        *,
        session_id: str = "",
        messages: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        clean_user = strip_prompt_scaffolding(user_content)
        if not clean_user:
            return

        def _task():
            for provider in self._providers:
                try:
                    provider.sync_turn(
                        clean_user,
                        assistant_content,
                        session_id=session_id,
                        messages=messages,
                    )
                except Exception as e:
                    logger.warning(f"Provider {provider.name} sync_turn failed: {e}")

        self._get_executor().submit(_task)

    def shutdown(self) -> None:
        if self._executor:
            self._executor.shutdown(wait=False)
            self._executor = None


memory_manager = MemoryManager()
