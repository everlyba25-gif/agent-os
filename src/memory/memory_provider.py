"""
Abstract base class for pluggable memory providers in Agent OS.
Inspired by Hermes Agent architecture.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class MemoryProvider(ABC):
    """Abstract base class for memory providers in Agent OS."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Short identifier for this provider (e.g. 'builtin', 'mem0', 'honcho')."""

    @abstractmethod
    def is_available(self) -> bool:
        """Return True if configured and ready for initialization."""

    @abstractmethod
    def initialize(self, session_id: str, **kwargs) -> None:
        """Initialize session resources, database handles, or connections."""

    def system_prompt_block(self) -> str:
        """Return static system prompt instructions contributed by this provider."""
        return ""

    def prefetch(self, query: str, *, session_id: str = "") -> str:
        """Recall relevant context for the upcoming turn."""
        return ""

    def queue_prefetch(self, query: str, *, session_id: str = "") -> None:
        """Queue background recall for the next turn."""
        pass

    def sync_turn(
        self,
        user_content: str,
        assistant_content: str,
        *,
        session_id: str = "",
        messages: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        """Persist turn interaction asynchronously after completion."""
        pass

    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        """Return tool definitions exposed by this provider."""
        return []

    def handle_tool_call(self, tool_name: str, tool_args: Dict[str, Any]) -> Any:
        """Execute custom tool call belonging to this provider."""
        raise NotImplementedError(f"Tool {tool_name} not implemented by {self.name}")

    def shutdown() -> None:
        """Clean resource teardown on process exit."""
        pass
