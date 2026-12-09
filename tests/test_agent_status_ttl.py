import time
import threading
from src.api.chat.state_manager import AgentStatusManager


def test_agent_status_strict_lru_cap():
    """Ensure that the manager NEVER exceeds max_entries even when all items are newly created."""
    manager = AgentStatusManager(max_idle_seconds=3600, max_entries=5)

    # Insert 15 items rapidly
    for i in range(15):
        manager[f"session_{i}"] = {"status": "thinking", "steps": []}

    # Size must strictly be <= 5
    assert len(manager) <= 5
    # The oldest keys (session_0 to session_9) must have been evicted by LRU
    assert "session_0" not in manager
    assert "session_1" not in manager
    # The most recent key must be retained
    assert "session_14" in manager


def test_agent_status_ttl_expiration():
    """Ensure that items idle longer than max_idle_seconds are evicted."""
    manager = AgentStatusManager(max_idle_seconds=0.1, max_entries=100)

    manager["sess_old"] = {"status": "idle", "steps": []}
    time.sleep(0.15)
    manager["sess_new"] = {"status": "thinking", "steps": []}

    # Explicit cleanup or trigger on access
    evicted = manager.cleanup_stale_sessions()
    assert evicted >= 1
    assert "sess_old" not in manager
    assert "sess_new" in manager


def test_agent_status_concurrency_stress():
    """Verify thread-safety when multiple threads concurrently set, get and mutate status."""
    manager = AgentStatusManager(max_idle_seconds=10, max_entries=20)
    errors = []

    def worker(worker_id):
        try:
            for i in range(50):
                key = f"worker_{worker_id}_sess_{i}"
                manager[key] = {"status": "thinking", "steps": [f"step_{i}"]}
                _ = manager.get(key)
                if key in manager:
                    manager[key]["status"] = "idle"
        except Exception as e:
            errors.append(e)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(errors) == 0
    assert len(manager) <= 20
