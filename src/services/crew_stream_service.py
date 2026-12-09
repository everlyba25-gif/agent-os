"""SSE event streaming service for Crew A2A message bus."""

from __future__ import annotations

import asyncio
from typing import Optional

from fastapi import Request
from fastapi.responses import StreamingResponse

from src.agents.collaboration.bus import A2AMessageBus
from src.agents.collaboration.envelope import AgentMessageEnvelope


def create_crew_sse_response(
    crew_id: str, request: Request, limit: Optional[int] = None
) -> StreamingResponse:
    """Creates a StreamingResponse subscribing to the crew's A2A message bus."""
    bus = A2AMessageBus.get_instance(crew_id)
    queue: asyncio.Queue = asyncio.Queue(maxsize=100)
    sub_id = f"sse_{id(request)}"

    async def sse_listener(envelope: AgentMessageEnvelope):
        await queue.put(
            {
                "event": "message",
                "data": envelope.model_dump_json() if hasattr(envelope, "model_dump_json") else envelope.json(),
            }
        )

    bus.subscribe(sub_id, sse_listener)

    async def event_generator():
        sent_count = 0
        try:
            yield f'event: connected\ndata: {{"crew_id": "{crew_id}"}}\n\n'
            sent_count += 1
            if limit is not None and sent_count >= limit:
                return

            while True:
                if await request.is_disconnected():
                    break
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=2.0)
                    yield f"event: {event['event']}\ndata: {event['data']}\n\n"
                    sent_count += 1
                    if limit is not None and sent_count >= limit:
                        break
                except asyncio.TimeoutError:
                    yield ": ping\n\n"
        finally:
            bus.unsubscribe(sub_id)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
