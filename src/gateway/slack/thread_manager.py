"""
src/gateway/slack/thread_manager.py - OpenDots-style Slack Thread Subscription & Context Manager.
Allows users to converse with agents across multi-turn threads without repetitively typing @bot.
"""

import logging
from typing import Optional, Dict, Any, List
from src.memory.db import memory_db

logger = logging.getLogger("agentos.gateway.slack.threads")


class SlackThreadManager:
    """
    Manages active Slack thread subscriptions.
    When a user mentions the bot in a thread, the thread is subscribed.
    Subsequent replies in that thread route seamlessly to the Agent.
    """

    def __init__(self, db=None):
        self.db = db or memory_db

    def subscribe(
        self,
        channel_id: str,
        thread_ts: str,
        session_id: str,
        assigned_employee: Optional[str] = None
    ) -> Dict[str, Any]:
        """Subscribes to a Slack thread, binding it to an Agent-OS session."""
        logger.info(f"[SlackThreadManager] Subscribing to thread {channel_id}:{thread_ts} (session: {session_id}, employee: {assigned_employee})")
        return self.db.subscribe_slack_thread(channel_id, thread_ts, session_id, assigned_employee)

    def is_subscribed(self, channel_id: str, thread_ts: str) -> bool:
        """Checks if a thread is actively subscribed."""
        sub = self.db.get_subscribed_slack_thread(channel_id, thread_ts)
        return sub is not None

    def get_subscription(self, channel_id: str, thread_ts: str) -> Optional[Dict[str, Any]]:
        """Retrieves subscription details for a thread."""
        return self.db.get_subscribed_slack_thread(channel_id, thread_ts)

    def unsubscribe(self, channel_id: str, thread_ts: str) -> bool:
        """Unsubscribes from a thread so the bot stops listening to subsequent replies."""
        logger.info(f"[SlackThreadManager] Unsubscribing from thread {channel_id}:{thread_ts}")
        return self.db.unsubscribe_slack_thread(channel_id, thread_ts)

    def list_subscriptions(self, channel_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Lists active thread subscriptions."""
        return self.db.list_subscribed_slack_threads(channel_id)


slack_thread_manager = SlackThreadManager()
