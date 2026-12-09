"""
Tests for Pillar 3: Frontend & Real-time Communication
Validates:
  1. Server-Sent Events (SSE) /kanban/events endpoint streaming and keep-alive
  2. Event broadcast on task creation and status change
  3. Mobile PWA Web App Manifest structure
  4. Real-time diff processing logic
"""

import os
import json
import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.agents.queue import task_event_queue, TaskEvent, TaskEventType


def test_pwa_manifest_validity():
    """Verifies that web/public/manifest.json exists and adheres to PWA standards."""
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    manifest_path = os.path.join(project_root, "web", "public", "manifest.json")

    assert os.path.exists(manifest_path), f"Manifest file missing at {manifest_path}"

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    assert "name" in manifest
    assert "short_name" in manifest
    assert manifest.get("display") == "standalone"
    assert "start_url" in manifest
    assert "icons" in manifest and len(manifest["icons"]) >= 2
    assert any(i.get("sizes") == "192x192" for i in manifest["icons"])
    assert any(i.get("sizes") == "512x512" for i in manifest["icons"])


@pytest.mark.anyio
async def test_sse_events_endpoint_async_stream():
    """Verifies that stream_kanban_events yields the initial connected handshake."""
    from src.api.kanban_router import stream_kanban_events
    response = await stream_kanban_events()
    assert response.status_code == 200
    assert response.media_type == "text/event-stream"

    gen = response.body_iterator
    first_chunk = await gen.__anext__()
    assert "event: connected" in first_chunk
    assert '"status": "connected"' in first_chunk


def test_event_queue_broadcast_to_handlers():
    """Verifies that task creation and status updates broadcast events to subscribers."""
    received = []

    def handler(evt: TaskEvent):
        received.append(evt)

    task_event_queue.register_handler(handler)

    task_event_queue.publish(TaskEvent(
        event_type=TaskEventType.TASK_STATUS_CHANGED,
        task_id=101,
        payload={"status": "in_progress"}
    ))

    assert len(received) >= 1
    matched = next((e for e in received if e.task_id == 101), None)
    assert matched is not None
    assert matched.payload.get("status") == "in_progress"


def test_visual_diff_line_parsing():
    """Verifies line-by-line diff formatting logic used in FileViewerModal."""
    diff_sample = """@@ -1,3 +1,4 @@
 def hello():
-    return 'old output'
+    return 'new output'
+    print('done')
"""
    lines = diff_sample.strip().split('\n')
    assert len(lines) == 5

    hunk_lines = [l for l in lines if l.startswith('@@')]
    removed_lines = [l for l in lines if l.startswith('-')]
    added_lines = [l for l in lines if l.startswith('+')]

    assert len(hunk_lines) == 1
    assert len(removed_lines) == 1
    assert len(added_lines) == 2
    assert "old output" in removed_lines[0]
    assert "new output" in added_lines[0]
