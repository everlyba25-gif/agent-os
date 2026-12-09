"""
Tests for ReadTracker isolation and per-request reset.
Ensures that files read in previous turns are not permanently BLOCKED in subsequent turns.
"""

import os
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from src.safety.file_safety import ReadTracker, global_read_tracker


def test_reset_consecutive_reads_clears_all_state(tmp_path):
    tracker = ReadTracker()
    test_file = tmp_path / "chapter1.md"
    test_file.write_text("Nội dung chương 1")

    # Read twice
    r1 = tracker.track(str(test_file), 1, 100)
    assert r1["status"] == "proceed"
    r2 = tracker.track(str(test_file), 1, 100)
    assert r2["status"] in ("proceed", "unchanged")

    # Reset (simulating start of a new chat request)
    tracker.reset_consecutive_reads()
    assert tracker.last_key is None
    assert tracker.consecutive == 0
    assert len(tracker.dedup) == 0
    assert len(tracker.dedup_hits) == 0

    # Read again in new request should proceed cleanly, NOT be BLOCKED
    r3 = tracker.track(str(test_file), 1, 100)
    assert r3["status"] == "proceed"


@pytest.mark.anyio
async def test_execute_agent_resets_global_read_tracker():
    """Verify that execute_agent_with_fallbacks resets global_read_tracker on invocation."""
    from src.api.chat.execution import execute_agent_with_fallbacks

    # Set some dummy state in global_read_tracker
    global_read_tracker.last_key = ("read", "dummy", 1, 100)
    global_read_tracker.consecutive = 5
    global_read_tracker.dedup[("dummy", 1, 100)] = 12345
    global_read_tracker.dedup_hits[("dummy", 1, 100)] = 4

    # Mock runner and DB to avoid actual LLM calls
    with patch("src.api.chat.execution._get_db") as mock_db, \
         patch("src.api.chat.execution.get_llm") as mock_llm, \
         patch("src.api.chat.execution.execute_harnessed_agent_runner_async") as mock_runner:

        mock_db.return_value.get_active_profile.return_value = {"name": "Book-Writer"}
        mock_runner.return_value = {
            "output": "Test response",
            "steps": [],
            "status": "success",
            "model": "test-model"
        }

        await execute_agent_with_fallbacks(
            session_id="test_session_read_tracker",
            message="tiếp tục",
            chat_history=[]
        )

        # After execution starts, tracker state must be cleared
        assert global_read_tracker.consecutive == 0
        assert global_read_tracker.last_key is None
        assert len(tracker_dedup := global_read_tracker.dedup) == 0
