from __future__ import annotations
import json
import asyncio
import logging
from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from src.agents.queue import task_event_queue, TaskEvent

logger = logging.getLogger(__name__)

events_router = APIRouter()


@events_router.get("/events")
async def stream_kanban_events():
    """
    Server-Sent Events (SSE) endpoint providing real-time task, workflow,
    and activity updates directly to connected frontend clients.
    Guarantees clean handler unregistration to prevent memory leaks.
    """
    async def event_generator():
        client_queue = asyncio.Queue()

        def handle_event(event: TaskEvent):
            try:
                client_queue.put_nowait(event)
            except Exception as _exc:
                logger.debug(f"Suppressed exception in events.py: {_exc}")

        task_event_queue.register_handler(handle_event)
        
        # Initial connection handshake
        yield "event: connected\ndata: {\"status\": \"connected\"}\n\n"

        try:
            while True:
                try:
                    event = await asyncio.wait_for(client_queue.get(), timeout=15.0)
                    data_json = json.dumps(event.model_dump(), ensure_ascii=False)
                    yield f"event: {event.event_type.value}\ndata: {data_json}\n\n"
                    client_queue.task_done()
                except asyncio.TimeoutError:
                    yield ": ping\n\n"
        except asyncio.CancelledError:
            pass
        finally:
            # Prevent zombie handlers and queues from leaking memory
            task_event_queue.unregister_handler(handle_event)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )
