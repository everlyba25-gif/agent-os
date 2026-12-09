import pytest
import asyncio
from datetime import datetime, timezone
from src.agents.collaboration.envelope import AgentMessageEnvelope
from src.agents.collaboration.bus import A2AMessageBus
from src.agents.collaboration.orchestrator_service import CrewOrchestratorService

def test_orchestrator_subscribes_and_receives_message():
    async def _run():
        orchestrator = CrewOrchestratorService()
        crew_id = "test_crew_orch_01"
        bus = A2AMessageBus.get_instance(crew_id)

        # Verify not subscribed initially
        assert not orchestrator.is_crew_active(crew_id)

        # Ensure subscribed
        await orchestrator.ensure_crew_subscribed(crew_id)
        assert orchestrator.is_crew_active(crew_id)
        assert "orchestrator" in bus._subscribers

        # Publish an envelope to the bus
        envelope = AgentMessageEnvelope.create(
            crew_id=crew_id,
            sender_id="user",
            receiver_id="all",
            content="Hello Team! Please help me build a feature."
        )

        # Track received messages in orchestrator
        received = []
        orchestrator.register_test_hook(lambda env: received.append(env))

        await bus.publish(envelope)
        await asyncio.sleep(0.05)

        assert len(received) == 1
        assert received[0].content == "Hello Team! Please help me build a feature."
        assert received[0].sender_id == "user"

    asyncio.run(_run())
