import time
import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.safety.file_safety import ReadTracker
from src.safety.tenant import set_current_tenant, current_tenant_id
from src.agents.workflows.dag_scheduler import stop_workflow_execution


def test_read_tracker_isolates_sessions_and_tenants(tmp_path):
    tracker = ReadTracker(max_scopes=10, ttl_seconds=60.0)
    f = tmp_path / "shared.txt"
    f.write_text("hello world", encoding="utf-8")

    # Session A reads 3 times -> gets unchanged/blocked
    assert tracker.track(str(f), 1, 50, tenant_id="t1", session_id="sA")["status"] == "proceed"
    assert tracker.track(str(f), 1, 50, tenant_id="t1", session_id="sA")["status"] == "unchanged"
    assert tracker.track(str(f), 1, 50, tenant_id="t1", session_id="sA")["status"] == "blocked"

    # Session B in same tenant is completely isolated -> proceeds
    assert tracker.track(str(f), 1, 50, tenant_id="t1", session_id="sB")["status"] == "proceed"

    # Session A in different tenant is also isolated -> proceeds
    assert tracker.track(str(f), 1, 50, tenant_id="t2", session_id="sA")["status"] == "proceed"


def test_read_tracker_lru_and_ttl_eviction(tmp_path):
    tracker = ReadTracker(max_scopes=2, ttl_seconds=1.0, max_entries_per_scope=2)
    f1 = tmp_path / "f1.txt"
    f2 = tmp_path / "f2.txt"
    f3 = tmp_path / "f3.txt"
    for p in (f1, f2, f3):
        p.write_text("data", encoding="utf-8")

    # Fill 2 scopes
    tracker.track(str(f1), 1, 10, tenant_id="t", session_id="s1")
    tracker.track(str(f1), 1, 10, tenant_id="t", session_id="s2")
    assert len(tracker._scopes) == 2

    # Adding s3 evicts LRU (s1)
    tracker.track(str(f1), 1, 10, tenant_id="t", session_id="s3")
    assert len(tracker._scopes) == 2
    assert ("t", "s1") not in tracker._scopes
    assert ("t", "s2") in tracker._scopes
    assert ("t", "s3") in tracker._scopes

    # Per-scope dedup entry cap (max_entries_per_scope=2)
    tracker.track(str(f2), 1, 10, tenant_id="t", session_id="s3")
    tracker.track(str(f3), 1, 10, tenant_id="t", session_id="s3")
    assert len(tracker._scopes[("t", "s3")].dedup) == 2


def test_trace_middleware_sets_headers_via_pure_asgi():
    client = TestClient(app)
    res = client.get("/health", headers={"X-Trace-ID": "trace-phase2-abc"})
    assert res.status_code == 200
    assert res.headers.get("X-Trace-ID") == "trace-phase2-abc"
    assert res.headers.get("X-Request-ID") == "trace-phase2-abc"


def test_dag_scheduler_stop_releases_db_connections(isolate_db):
    ok = stop_workflow_execution("nonexistent_crew_phase2")
    assert ok is True
    pool = isolate_db.conn_mgr._get_pool()
    assert pool.active_count == 0
