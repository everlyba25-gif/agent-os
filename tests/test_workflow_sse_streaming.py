import pytest
import asyncio
import json
from unittest.mock import MagicMock
from src.api.workflow_sse import WorkflowEventBroadcaster, workflow_broadcaster


@pytest.mark.anyio
async def test_workflow_sse_publish_subscribe():
    broadcaster = WorkflowEventBroadcaster()
    queue = broadcaster.subscribe("run_123")
    
    await broadcaster.publish("run_123", event_type="node_status_change", data={"node_id": "n1", "status": "running"})
    
    msg = await asyncio.wait_for(queue.get(), timeout=1.0)
    assert msg["event"] == "node_status_change"
    assert msg["data"]["node_id"] == "n1"
    
    broadcaster.unsubscribe("run_123", queue)


@pytest.mark.anyio
async def test_workflow_sse_multiple_subscribers():
    broadcaster = WorkflowEventBroadcaster()
    q1 = broadcaster.subscribe("run_multi")
    q2 = broadcaster.subscribe("run_multi")

    await broadcaster.publish("run_multi", event_type="node_status_change", data={"node_id": "n2", "status": "done"})

    m1 = await asyncio.wait_for(q1.get(), timeout=1.0)
    m2 = await asyncio.wait_for(q2.get(), timeout=1.0)

    assert m1["event"] == "node_status_change"
    assert m2["event"] == "node_status_change"
    assert m1["data"]["node_id"] == "n2"
    assert m2["data"]["node_id"] == "n2"

    broadcaster.unsubscribe("run_multi", q1)
    broadcaster.unsubscribe("run_multi", q2)
    assert "run_multi" not in broadcaster.subscribers


@pytest.mark.anyio
async def test_workflow_sse_publish_sync():
    broadcaster = WorkflowEventBroadcaster()
    queue = broadcaster.subscribe("run_sync")

    # Call publish_sync from synchronous context
    broadcaster.publish_sync("run_sync", event_type="tool_start", data={"tool": "web_search"})

    msg = await asyncio.wait_for(queue.get(), timeout=1.0)
    assert msg["event"] == "tool_start"
    assert msg["data"]["tool"] == "web_search"

    broadcaster.unsubscribe("run_sync", queue)


@pytest.mark.anyio
async def test_workflow_sse_endpoint_stream():
    from src.api.workflow_router import stream_workflow_execution

    crew_id = "test_crew"
    run_id = "run_stream_test"

    response = await stream_workflow_execution(crew_id, run_id)
    assert response.status_code == 200
    assert response.media_type == "text/event-stream"

    gen = response.body_iterator

    # Publish events
    await workflow_broadcaster.publish(run_id, "node_status_change", {"node_id": "n1", "status": "running"})
    await workflow_broadcaster.publish(run_id, "workflow_finished", {"crew_id": crew_id, "run_id": run_id, "status": "done"})

    chunk1 = await asyncio.wait_for(gen.__anext__(), timeout=1.0)
    assert "event: node_status_change" in chunk1
    assert '"status": "running"' in chunk1

    chunk2 = await asyncio.wait_for(gen.__anext__(), timeout=1.0)
    assert "event: workflow_finished" in chunk2
    assert '"status": "done"' in chunk2

    # Verify that generator exits after workflow_finished
    with pytest.raises(StopAsyncIteration):
        await gen.__anext__()


@pytest.mark.anyio
async def test_engine_emits_events_to_broadcaster(isolate_db):
    from src.agents.workflows.engine import _execute_dag_workflow

    crew_id = "test_engine_sse"
    run_id = "run_engine_sse_001"

    queue = workflow_broadcaster.subscribe(run_id)

    tasks = [
        {"id": "n1", "type": "input", "prompt": "Initial input message"},
    ]
    edges = []

    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, _execute_dag_workflow, crew_id, tasks, edges, None, None, run_id, False)

    received_events = []
    try:
        while True:
            msg = await asyncio.wait_for(queue.get(), timeout=2.0)
            received_events.append(msg)
            if msg["event"] == "workflow_finished":
                break
    finally:
        workflow_broadcaster.unsubscribe(run_id, queue)

    event_types = [m["event"] for m in received_events]
    assert "node_status_change" in event_types
    assert "workflow_finished" in event_types
    
    # Check node status change content
    node_events = [m for m in received_events if m["event"] == "node_status_change"]
    assert any(m["data"]["node_id"] == "n1" and m["data"]["status"] == "running" for m in node_events)
    assert any(m["data"]["node_id"] == "n1" and m["data"]["status"] == "done" for m in node_events)

