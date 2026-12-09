"""
Phase 2 End-to-End Regression & Edge Cases Verification Suite
Validates modular database layer, repository integrity, API standardization, and production readiness.
"""
import pytest
from starlette.testclient import TestClient
from src.database.connection import DatabaseConnectionManager
from src.repositories.space_repo import SpaceRepository
from src.repositories.agent_repo import AgentRepository
from src.memory.db import memory_db
from src.api.main import app

@pytest.fixture
def client():
    return TestClient(app)

def test_edge_case_1_transaction_rollback_guarantee(tmp_path):
    """Verifies that an unhandled exception inside @transaction cleanly rolls back state."""
    db_file = str(tmp_path / "rollback_test.db")
    mgr = DatabaseConnectionManager(db_file)
    with mgr.get_connection() as conn:
        conn.execute("CREATE TABLE test_rollback (id INTEGER PRIMARY KEY, val TEXT)")

    try:
        with mgr.transaction() as conn:
            conn.execute("INSERT INTO test_rollback (id, val) VALUES (1, 'initial')")
            raise RuntimeError("Simulated mid-transaction failure")
    except RuntimeError:
        pass

    with mgr.get_connection() as conn:
        row = conn.execute("SELECT COUNT(*) FROM test_rollback").fetchone()
        assert row[0] == 0, "DML should have been rolled back upon exception"

def test_edge_case_2_wal_mode_and_concurrency_config(tmp_path):
    """Verifies SQLite WAL mode and busy timeout are configured for production stability."""
    db_file = str(tmp_path / "wal_test.db")
    mgr = DatabaseConnectionManager(db_file)
    with mgr.get_connection() as conn:
        cursor = conn.cursor()
        mode = cursor.execute("PRAGMA journal_mode").fetchone()[0]
        timeout = cursor.execute("PRAGMA busy_timeout").fetchone()[0]
        assert str(mode).lower() == "wal"
        assert timeout >= 5000

def test_edge_case_3_space_distributed_locking(tmp_path):
    """Verifies Space distributed page locks work cleanly under concurrent acquisition."""
    db_file = str(tmp_path / "space_lock.db")
    mgr = DatabaseConnectionManager(db_file)
    repo = SpaceRepository(mgr)
    repo.init_schema()

    space = repo.create_space("spc-lock-1", "LockSpace", "Test locking")
    page = repo.create_page("pg-lock-1", space["id"], "Architecture Doc", "# Content")
    page_id = page["id"]

    # Agent 1 acquires lock
    locked_1 = repo.acquire_lock(page_id, user_id="agent_alice", lease_seconds=10)
    assert locked_1 is True

    # Agent 2 attempts to acquire lock on the same page -> must be denied
    locked_2 = repo.acquire_lock(page_id, user_id="agent_bob", lease_seconds=10)
    assert locked_2 is False

    # Agent 1 releases lock
    repo.release_lock(page_id, user_id="agent_alice")

    # Agent 2 can now acquire lock
    locked_2_retry = repo.acquire_lock(page_id, user_id="agent_bob", lease_seconds=10)
    assert locked_2_retry is True


def test_edge_case_4_v1_api_not_found_standard_envelope(client):
    """Verifies non-existent resource triggers standard 404 with ApiResponse envelope."""
    response = client.get("/api/v1/agents/non-existent-agent-xyz-999")
    assert response.status_code == 404
    body = response.json()
    assert body["success"] is False
    assert body["data"] is None
    assert body["error"]["code"] == "RESOURCE_NOT_FOUND"
    assert "non-existent-agent-xyz-999" in body["error"]["message"]

def test_edge_case_5_facade_interoperability_full_lifecycle(isolate_db):
    """Verifies that operations performed via legacy facade methods reflect seamlessly in repositories."""
    # 1. Agent profile & employee
    isolate_db.create_profile("FullLifeAgent", provider="Default", model="default", soul_content="Full lifecycle test")
    assert isolate_db.agent_repo.get_profile_by_name("FullLifeAgent") is not None

    isolate_db.save_employee({"id": "emp-full-1", "name": "EmpFull", "department": "QA"})
    assert isolate_db.agent_repo.get_employee("emp-full-1")["name"] == "EmpFull"

    # 2. Session & Messages
    isolate_db.create_chat_session("sess-full-1", profile_name="FullLifeAgent", title="Chat Full Lifecycle")
    sess = isolate_db.session_repo.get_session("sess-full-1")
    assert sess is not None
    assert sess["title"] == "Chat Full Lifecycle"

    msg_id = isolate_db.add_message("sess-full-1", "user", "Hello lifecycle")
    assert msg_id > 0
    msgs = isolate_db.session_repo.get_messages("sess-full-1")
    assert any(m["content"] == "Hello lifecycle" for m in msgs)

    # 3. Kanban tasks
    task_id = isolate_db.add_kanban_task(title="E2E Regression Task", description="Testing kanban facade")
    assert task_id > 0
    isolate_db.update_task_status(task_id, "in_progress")
    tasks = isolate_db.kanban_repo.list_tasks(status="in_progress")
    assert any(t["id"] == task_id for t in tasks)

    # 4. Clean up
    isolate_db.delete_profile("FullLifeAgent")
    isolate_db.delete_employee("emp-full-1")
    isolate_db.delete_session("sess-full-1")
