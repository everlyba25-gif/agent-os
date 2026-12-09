import pytest
import asyncio
from datetime import datetime, timezone
from src.agents.collaboration.envelope import AgentMessageEnvelope
from src.agents.collaboration.bus import A2AMessageBus

def test_a2a_bus_broadcast_and_mentions():
    async def _run():
        bus = A2AMessageBus()
        received_dev = []
        received_qa = []

        async def dev_handler(env: AgentMessageEnvelope):
            received_dev.append(env)

        async def qa_handler(env: AgentMessageEnvelope):
            received_qa.append(env)

        bus.subscribe("emp_senior_dev", dev_handler)
        bus.subscribe("emp_qa_reviewer", qa_handler)

        # 1. Test Broadcast message
        env_broadcast = AgentMessageEnvelope(
            message_id="msg_001",
            crew_id="crew_1",
            timestamp=datetime.now(timezone.utc),
            sender_type="agent",
            sender_id="emp_projects_manager",
            sender_name="Alex Projects Manager",
            recipient_type="broadcast",
            intent="chat",
            content="Kickoff feature OAuth"
        )
        await bus.publish(env_broadcast)
        assert len(received_dev) == 1
        assert len(received_qa) == 1

        # 2. Test Direct mention delegation
        env_direct = AgentMessageEnvelope(
            message_id="msg_002",
            crew_id="crew_1",
            timestamp=datetime.now(timezone.utc),
            sender_type="agent",
            sender_id="emp_senior_dev",
            sender_name="Senior Developer",
            recipient_type="direct",
            recipient_ids=["emp_qa_reviewer"],
            intent="peer_review_request",
            content="@emp_qa_reviewer Please review diff.patch",
            output_artifacts=["diff.patch"]
        )
        await bus.publish(env_direct)
        # dev should NOT receive their own direct message, only qa
        assert len(received_dev) == 1
        assert len(received_qa) == 2
        assert received_qa[-1].intent == "peer_review_request"
        assert "diff.patch" in received_qa[-1].output_artifacts

    asyncio.run(_run())
