"""
Builtin MemoryProvider adapter for Agent OS.
Wraps local MemoryStore (MEMORY.md/USER.md) and MemoryDB.
"""

from typing import Any, Dict, List, Optional
import logging
from src.memory.memory_provider import MemoryProvider
from src.memory.store import memory_store
from src.memory.db import memory_db

logger = logging.getLogger(__name__)


class BuiltinMemoryProvider(MemoryProvider):
    @property
    def name(self) -> str:
        return "builtin"

    def is_available(self) -> bool:
        return True

    def initialize(self, session_id: str, **kwargs) -> None:
        memory_store.load_from_disk()

    def system_prompt_block(self) -> str:
        res = memory_store.read("memory")
        entries = res.get("entries", [])
        if not entries:
            return ""
        return "=== Persistent Core Memory ===\n" + "\n".join(f"- {e}" for e in entries)

    def prefetch(self, query: str, *, session_id: str = "") -> str:
        user_res = memory_store.read("user")
        entries = user_res.get("entries", [])
        if not entries:
            return ""
        return "=== User Preferences ===\n" + "\n".join(f"- {e}" for e in entries)

    def sync_turn(
        self,
        user_content: str,
        assistant_content: str,
        *,
        session_id: str = "",
        messages: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        if not session_id or session_id.startswith(("dag_", "subdag_", "wf_", "cron_")):
            return
        if user_content and assistant_content:
            try:
                # Check recent history in memory_db to prevent duplicate insertions.
                # All primary execution callers (chat router, background executor, kanban)
                # already record the user prompt and assistant response in memory_db.
                history = memory_db.get_session_history(session_id, limit=10)
                clean_user = user_content.strip()
                user_already_logged = any(
                    role == "user" and (
                        content.strip() == clean_user
                        or clean_user.startswith(content.strip())
                        or content.strip().startswith(clean_user)
                    )
                    for _, role, content in history
                )
                if not user_already_logged:
                    memory_db.add_message(session_id, "user", user_content)
                    memory_db.add_message(session_id, "assistant", assistant_content)
            except Exception as e:
                logger.error(f"Failed to sync turn to MemoryDB: {e}")

    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        return []
