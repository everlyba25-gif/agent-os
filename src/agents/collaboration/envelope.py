from __future__ import annotations
from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel, Field
from datetime import datetime, timezone

class AgentMessageEnvelope(BaseModel):
    """Structured envelope for Agent-to-Agent communication."""
    message_id: str
    crew_id: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    sender_type: Literal["user", "agent", "system"]
    sender_id: str
    sender_name: str
    recipient_type: Literal["broadcast", "direct", "chief_of_staff"] = "broadcast"
    recipient_ids: List[str] = Field(default_factory=list)
    intent: Literal[
        "chat",
        "task_delegate",
        "peer_review_request",
        "artifact_handoff",
        "blocker_escalation",
        "action_approval_request",
        "task_completed"
    ] = "chat"
    content: str
    input_artifacts: List[str] = Field(default_factory=list)
    output_artifacts: List[str] = Field(default_factory=list)
    tool_activity: Optional[Dict[str, Any]] = None
    requires_human_approval: bool = False
    approval_id: Optional[str] = None
    mentions: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    reply_to_id: Optional[str] = None

    @classmethod
    def create(
        cls,
        crew_id: str,
        sender_id: str,
        content: str,
        receiver_id: str = "all",
        sender_type: Literal["user", "agent", "system"] = "agent",
        sender_name: Optional[str] = None,
        message_type: str = "chat",
        metadata: Optional[Dict[str, Any]] = None,
        reply_to_id: Optional[str] = None
    ) -> AgentMessageEnvelope:
        import uuid
        import re
        msg_id = f"msg_{uuid.uuid4().hex[:10]}"
        recipient_type = "broadcast" if receiver_id in ["all", "broadcast"] else "direct"
        recipient_ids = [receiver_id] if recipient_type == "direct" else []
        mentions = re.findall(r"@([a-zA-Z0-9_-]+)", content)
        if mentions and not recipient_ids:
            recipient_ids = mentions
        if sender_id == "user" and sender_type == "agent":
            sender_type = "user"

        return cls(
            message_id=msg_id,
            crew_id=crew_id,
            sender_type=sender_type,
            sender_id=sender_id,
            sender_name=sender_name or sender_id,
            recipient_type=recipient_type,
            recipient_ids=recipient_ids,
            intent="chat",
            content=content,
            mentions=mentions,
            metadata=metadata or {},
            reply_to_id=reply_to_id,
        )
