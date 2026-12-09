from __future__ import annotations
import re
import logging
from typing import Dict, List, Callable, Awaitable, Set, Optional
from .envelope import AgentMessageEnvelope

logger = logging.getLogger(__name__)

class A2AMessageBus:
    """Asynchronous Agent-to-Agent Event and Message Bus."""

    _instances: Dict[str, A2AMessageBus] = {}

    @classmethod
    def get_instance(cls, crew_id: Optional[str] = None) -> A2AMessageBus:
        cid = crew_id or "default"
        if cid not in cls._instances:
            cls._instances[cid] = cls()
        return cls._instances[cid]

    def __init__(self):
        self._subscribers: Dict[str, Set[Callable[[AgentMessageEnvelope], Awaitable[None]]]] = {}

    def subscribe(self, agent_id: str, callback: Callable[[AgentMessageEnvelope], Awaitable[None]]) -> None:
        if agent_id not in self._subscribers:
            self._subscribers[agent_id] = set()
        self._subscribers[agent_id].add(callback)

    def unsubscribe(self, agent_id: str, callback: Optional[Callable] = None) -> None:
        if agent_id in self._subscribers:
            if callback:
                self._subscribers[agent_id].discard(callback)
            else:
                self._subscribers.pop(agent_id, None)

    @staticmethod
    def parse_mentions(text: str) -> List[str]:
        """Extracts @agent_id mentions from text (e.g., @emp_qa_reviewer)."""
        return re.findall(r"@([a-zA-Z0-9_-]+)", text)

    async def publish(self, envelope: AgentMessageEnvelope) -> List[str]:
        dispatched_recipients = []
        # Auto-detect mentions if recipient_type is direct and recipient_ids empty
        if envelope.recipient_type == "direct" and not envelope.recipient_ids:
            envelope.recipient_ids = self.parse_mentions(envelope.content)

        if envelope.recipient_type == "broadcast":
            for agent_id, callbacks in list(self._subscribers.items()):
                # Don't echo to sender
                if agent_id == envelope.sender_id:
                    continue
                for cb in callbacks:
                    try:
                        await cb(envelope)
                        dispatched_recipients.append(agent_id)
                    except Exception as e:
                        logger.error(f"[A2ABus] Error in subscriber callback for {agent_id}: {e}")
        else:
            for recipient_id in envelope.recipient_ids:
                if recipient_id in self._subscribers:
                    for cb in self._subscribers[recipient_id]:
                        try:
                            await cb(envelope)
                            dispatched_recipients.append(recipient_id)
                        except Exception as e:
                            logger.error(f"[A2ABus] Error dispatching direct message to {recipient_id}: {e}")
        return dispatched_recipients

# Global singleton message bus instance
a2a_bus = A2AMessageBus()
