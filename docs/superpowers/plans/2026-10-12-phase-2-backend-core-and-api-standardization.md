# Phase 2 Implementation Plan: Backend Core Modularization & API Standardization

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Modularize the monolithic `src/memory/db.py` into clean Domain Repositories behind a 100% backward-compatible `MemoryDBFacade`, establish a standardized `/api/v1/` Gateway Router with unified `ApiResponse` envelopes and exception handlers, and clean up `src/api/main.py`.

**Architecture:** Split database operations into specialized domain repositories (`AgentRepository`, `SessionRepository`, `SpaceRepository`, `KanbanRepository`, `AutomationRepository`, `KnowledgeRepository`) managed by a shared `DatabaseConnectionManager` (WAL mode, busy timeout, transactions). Preserve the existing `MemoryDB` singleton interface via Facade delegation to prevent breaking existing tests. Clean up `main.py` by grouping endpoints under a unified `/api/v1/` router with standard `ApiResponse` envelope formatting and centralized exception handling.

**Tech Stack:** Python 3.9+, SQLite3 (WAL mode), FastAPI, Pydantic v2 / v1 compatible models, Pytest, HTTPX / Starlette TestClient.

## Global Constraints

- Preserve 100% backward compatibility for all existing imports `from src.memory.db import memory_db`.
- SQLite database must use `PRAGMA journal_mode = WAL;`, `PRAGMA busy_timeout = 5000;`, and `PRAGMA foreign_keys = ON;`.
- Use `./venv/bin/pytest` and `./venv/bin/python3` for all test and execution steps.
- Do not break existing chat sessions, living spaces, kanban tasks, or cron routines.
- Remove `_auto_heal_missing_claimed_files` regex anti-pattern from `main.py`.
- No placeholders, TBDs, or skipped steps in implementation.

---

### Task 1: Database Connection Manager & Base Repository

**Files:**
- Create: `src/database/connection.py`
- Create: `src/repositories/base.py`
- Test: `tests/test_database_connection.py`

**Interfaces:**
- Produces:
  - `DatabaseConnectionManager(db_path: Optional[str] = None)`
  - `DatabaseConnectionManager.get_connection() -> sqlite3.Connection`
  - `DatabaseConnectionManager.transaction() -> ContextManager[sqlite3.Connection]`
  - `BaseRepository(conn_mgr: DatabaseConnectionManager)`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_database_connection.py
import os
import sqlite3
import pytest
from src.database.connection import DatabaseConnectionManager
from src.repositories.base import BaseRepository

def test_connection_manager_wal_and_transaction(tmp_path):
    db_file = str(tmp_path / "test_conn.db")
    mgr = DatabaseConnectionManager(db_file)
    conn = mgr.get_connection()
    try:
        # Check WAL mode
        cursor = conn.cursor()
        cursor.execute("PRAGMA journal_mode;")
        mode = cursor.fetchone()[0]
        assert str(mode).lower() == "wal"

        # Check busy timeout
        cursor.execute("PRAGMA busy_timeout;")
        timeout = cursor.fetchone()[0]
        assert int(timeout) >= 5000
    finally:
        conn.close()

    # Test transaction rollback on error
    with pytest.raises(ValueError):
        with mgr.transaction() as t_conn:
            t_conn.execute("CREATE TABLE test_tx (id INTEGER PRIMARY KEY, val TEXT);")
            t_conn.execute("INSERT INTO test_tx (val) VALUES ('persisted');")
            raise ValueError("Forced error to test rollback")

    # Table should not exist or be empty due to rollback
    check_conn = mgr.get_connection()
    try:
        cur = check_conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='test_tx';")
        assert cur.fetchone() is None
    finally:
        check_conn.close()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_database_connection.py -v`  
Expected: FAIL with ModuleNotFoundError: No module named 'src.database.connection'

- [ ] **Step 3: Implement DatabaseConnectionManager and BaseRepository**

Create `src/database/__init__.py` (empty) and `src/database/connection.py`:
```python
# src/database/connection.py
import os
import sqlite3
from typing import Optional
from contextlib import contextmanager

class DatabaseConnectionManager:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or os.getenv("DB_PATH", "memory.db")

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    @contextmanager
    def transaction(self):
        conn = self.get_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
```

Create `src/repositories/__init__.py` and `src/repositories/base.py`:
```python
# src/repositories/base.py
from typing import Optional
import sqlite3
from src.database.connection import DatabaseConnectionManager

class BaseRepository:
    def __init__(self, conn_mgr: DatabaseConnectionManager):
        self.conn_mgr = conn_mgr

    def get_connection(self) -> sqlite3.Connection:
        return self.conn_mgr.get_connection()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_database_connection.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/database/ src/repositories/ tests/test_database_connection.py
git commit -m "feat(database): add DatabaseConnectionManager and BaseRepository with WAL and transaction support"
```

---

### Task 2: Agent Repository & Session Repository

**Files:**
- Create: `src/repositories/agent_repo.py`
- Create: `src/repositories/session_repo.py`
- Test: `tests/repositories/test_agent_repo.py`
- Test: `tests/repositories/test_session_repo.py`

**Interfaces:**
- Consumes: `BaseRepository`, `DatabaseConnectionManager`
- Produces:
  - `AgentRepository`: `get_profiles()`, `get_profile_by_name()`, `create_profile()`, `delete_profile()`, `get_active_profile()`, `set_active_profile()`, `get_employees()`, `get_employee()`, `save_employee()`, `delete_employee()`
  - `SessionRepository`: `create_session()`, `get_session()`, `list_sessions()`, `delete_session()`, `add_message()`, `get_messages()`, `rename_session()`, `pin_session()`

- [ ] **Step 1: Write the failing tests**

```python
# tests/repositories/test_agent_repo.py
import pytest
from src.database.connection import DatabaseConnectionManager
from src.repositories.agent_repo import AgentRepository

def test_agent_repo_crud_and_activation(tmp_path):
    mgr = DatabaseConnectionManager(str(tmp_path / "agents.db"))
    repo = AgentRepository(mgr)
    repo.init_schema()

    # Create profile
    repo.create_profile(name="TestAgent", provider="Default", model="claude-3-7-sonnet", soul_content="System soul")
    prof = repo.get_profile_by_name("TestAgent")
    assert prof is not None
    assert prof["name"] == "TestAgent"

    # Set active
    repo.set_active_profile("TestAgent")
    active = repo.get_active_profile()
    assert active["name"] == "TestAgent"

    # Save employee
    repo.save_employee({"id": "emp-001", "name": "EmployeeOne", "role_title": "Lead Dev", "department": "Engineering"})
    emp = repo.get_employee("emp-001")
    assert emp is not None
    assert emp["name"] == "EmployeeOne"
    assert emp["role_title"] == "Lead Dev"

    # Delete
    assert repo.delete_profile("TestAgent") is True
    assert repo.delete_employee("emp-001") is True
```

```python
# tests/repositories/test_session_repo.py
import pytest
from src.database.connection import DatabaseConnectionManager
from src.repositories.session_repo import SessionRepository

def test_session_repo_lifecycle(tmp_path):
    mgr = DatabaseConnectionManager(str(tmp_path / "sessions.db"))
    repo = SessionRepository(mgr)
    repo.init_schema()

    # Create session
    repo.create_session("sess-123", title="Session One", profile_name="default")
    sess = repo.get_session("sess-123")
    assert sess is not None
    assert sess["title"] == "Session One"

    # Add message
    repo.add_message("sess-123", role="user", content="Hello world")
    repo.add_message("sess-123", role="assistant", content="Hi there!")
    msgs = repo.get_messages("sess-123")
    assert len(msgs) == 2
    assert msgs[0]["content"] == "Hello world"
    assert msgs[1]["content"] == "Hi there!"

    # Rename & Pin
    repo.rename_session("sess-123", "Renamed Session")
    repo.pin_session("sess-123", is_pinned=True)
    updated = repo.get_session("sess-123")
    assert updated["title"] == "Renamed Session"
    assert updated["is_pinned"] == 1

    # Delete
    repo.delete_session("sess-123")
    assert repo.get_session("sess-123") is None
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `./venv/bin/pytest tests/repositories/test_agent_repo.py tests/repositories/test_session_repo.py -v`  
Expected: FAIL with ModuleNotFoundError: No module named 'src.repositories.agent_repo'

- [ ] **Step 3: Implement AgentRepository and SessionRepository**

Create `src/repositories/agent_repo.py` extracting agent profile and employee logic from `src/memory/db.py`:
- Schema initialization for `agent_profiles`, `ai_employees`, `employee_routines`, `collaboration_patterns`.
- Methods: `create_profile`, `get_profile_by_name`, `get_profiles`, `set_active_profile`, `get_active_profile`, `delete_profile`, `save_employee`, `get_employee`, `get_employees`, `delete_employee`.

Create `src/repositories/session_repo.py` extracting session and chat message logic from `src/memory/db.py`:
- Schema initialization for `sessions`, `messages`.
- Methods: `create_session`, `get_session`, `list_sessions`, `delete_session`, `add_message`, `get_messages`, `rename_session`, `pin_session`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `./venv/bin/pytest tests/repositories/test_agent_repo.py tests/repositories/test_session_repo.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/repositories/agent_repo.py src/repositories/session_repo.py tests/repositories/test_agent_repo.py tests/repositories/test_session_repo.py
git commit -m "feat(repositories): implement AgentRepository and SessionRepository"
```

---

### Task 3: Space Repository & Kanban Repository

**Files:**
- Create: `src/repositories/space_repo.py`
- Create: `src/repositories/kanban_repo.py`
- Test: `tests/repositories/test_space_repo.py`
- Test: `tests/repositories/test_kanban_repo.py`

**Interfaces:**
- Consumes: `BaseRepository`, `DatabaseConnectionManager`
- Produces:
  - `SpaceRepository`: `create_space()`, `get_spaces()`, `create_page()`, `get_page()`, `save_revision()`, `acquire_lock()`, `release_lock()`
  - `KanbanRepository`: `create_project()`, `get_projects()`, `create_task()`, `get_tasks()`, `update_task_status()`, `delete_task()`

- [ ] **Step 1: Write the failing tests**

```python
# tests/repositories/test_space_repo.py
import pytest
from src.database.connection import DatabaseConnectionManager
from src.repositories.space_repo import SpaceRepository

def test_space_repo_crud_and_locks(tmp_path):
    mgr = DatabaseConnectionManager(str(tmp_path / "spaces.db"))
    repo = SpaceRepository(mgr)
    repo.init_schema()

    space = repo.create_space("spc-1", "Product Docs", "Documentation space")
    assert space["id"] == "spc-1"

    page = repo.create_page("pg-1", "spc-1", "Architecture", "# Overview\nContent here")
    assert page["id"] == "pg-1"
    assert page["space_id"] == "spc-1"

    # Revision
    repo.save_revision("pg-1", 1, "# Overview\nContent here", author="user")
    revs = repo.get_revisions("pg-1")
    assert len(revs) == 1

    # Concurrent editing lock
    locked = repo.acquire_lock("pg-1", user_id="user-1", lease_seconds=60)
    assert locked is True
    assert repo.release_lock("pg-1", user_id="user-1") is True
```

```python
# tests/repositories/test_kanban_repo.py
import pytest
from src.database.connection import DatabaseConnectionManager
from src.repositories.kanban_repo import KanbanRepository

def test_kanban_repo_projects_and_tasks(tmp_path):
    mgr = DatabaseConnectionManager(str(tmp_path / "kanban.db"))
    repo = KanbanRepository(mgr)
    repo.init_schema()

    proj = repo.create_project(name="AgentOS Refactoring", description="Refactoring plan")
    proj_id = proj["id"]

    task = repo.create_task(project_id=proj_id, title="Implement Repositories", description="Task 3", status="todo")
    assert task["title"] == "Implement Repositories"
    task_id = task["id"]

    repo.update_task_status(task_id, status="done")
    updated = repo.get_task(task_id)
    assert updated["status"] == "done"

    assert repo.delete_task(task_id) is True
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `./venv/bin/pytest tests/repositories/test_space_repo.py tests/repositories/test_kanban_repo.py -v`  
Expected: FAIL with ModuleNotFoundError: No module named 'src.repositories.space_repo'

- [ ] **Step 3: Implement SpaceRepository and KanbanRepository**

Create `src/repositories/space_repo.py`:
- Extract space, space_pages, space_page_revisions, space_page_locks from `src/memory/db.py`.

Create `src/repositories/kanban_repo.py`:
- Extract kanban_projects, kanban_categories, kanban_tasks from `src/memory/db.py`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `./venv/bin/pytest tests/repositories/test_space_repo.py tests/repositories/test_kanban_repo.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/repositories/space_repo.py src/repositories/kanban_repo.py tests/repositories/test_space_repo.py tests/repositories/test_kanban_repo.py
git commit -m "feat(repositories): implement SpaceRepository and KanbanRepository"
```

---

### Task 4: Automation Repository & Knowledge Repository

**Files:**
- Create: `src/repositories/automation_repo.py`
- Create: `src/repositories/knowledge_repo.py`
- Test: `tests/repositories/test_automation_repo.py`
- Test: `tests/repositories/test_knowledge_repo.py`

**Interfaces:**
- Consumes: `BaseRepository`, `DatabaseConnectionManager`
- Produces:
  - `AutomationRepository`: `list_cron_tasks()`, `save_cron_task()`, `record_cron_run()`, `get_workflows()`, `save_workflow()`
  - `KnowledgeRepository`: `save_knowledge()`, `query_knowledge()`, `save_smart_note()`, `get_smart_notes()`, `delete_smart_note()`

- [ ] **Step 1: Write the failing tests**

```python
# tests/repositories/test_automation_repo.py
import pytest
from src.database.connection import DatabaseConnectionManager
from src.repositories.automation_repo import AutomationRepository

def test_automation_repo_cron_and_workflows(tmp_path):
    mgr = DatabaseConnectionManager(str(tmp_path / "automations.db"))
    repo = AutomationRepository(mgr)
    repo.init_schema()

    cron = repo.save_cron_task({"name": "Morning Summary", "cron_expression": "0 9 * * *", "action": "summarize"})
    cron_id = cron["id"]

    repo.record_cron_run(cron_task_id=cron_id, status="success", result="Completed 5 items")
    runs = repo.get_cron_runs(cron_id)
    assert len(runs) == 1
    assert runs[0]["status"] == "success"

    wf = repo.save_workflow({"id": "wf-1", "name": "News Pipeline", "steps": []})
    assert wf["id"] == "wf-1"
```

```python
# tests/repositories/test_knowledge_repo.py
import pytest
from src.database.connection import DatabaseConnectionManager
from src.repositories.knowledge_repo import KnowledgeRepository

def test_knowledge_repo_notes_and_facts(tmp_path):
    mgr = DatabaseConnectionManager(str(tmp_path / "knowledge.db"))
    repo = KnowledgeRepository(mgr)
    repo.init_schema()

    note = repo.save_smart_note("note-1", title="Release Guidelines", content="Always test before release")
    assert note["id"] == "note-1"
    fetched = repo.get_smart_note("note-1")
    assert fetched["title"] == "Release Guidelines"

    repo.save_knowledge(key="system_role", value="AI Assistant Operating System", category="core")
    knowledge = repo.query_knowledge(category="core")
    assert any(k["key"] == "system_role" for k in knowledge)

    assert repo.delete_smart_note("note-1") is True
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `./venv/bin/pytest tests/repositories/test_automation_repo.py tests/repositories/test_knowledge_repo.py -v`  
Expected: FAIL with ModuleNotFoundError: No module named 'src.repositories.automation_repo'

- [ ] **Step 3: Implement AutomationRepository and KnowledgeRepository**

Create `src/repositories/automation_repo.py` extracting cron and workflow methods.  
Create `src/repositories/knowledge_repo.py` extracting knowledge and smart note methods.

- [ ] **Step 4: Run tests to verify they pass**

Run: `./venv/bin/pytest tests/repositories/test_automation_repo.py tests/repositories/test_knowledge_repo.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/repositories/automation_repo.py src/repositories/knowledge_repo.py tests/repositories/test_automation_repo.py tests/repositories/test_knowledge_repo.py
git commit -m "feat(repositories): implement AutomationRepository and KnowledgeRepository"
```

---

### Task 5: Refactor `src/memory/db.py` to `MemoryDBFacade` (100% Backward Compatibility)

**Files:**
- Modify: `src/memory/db.py`
- Test: `tests/test_memory_db_facade_parity.py`

**Interfaces:**
- Consumes: All 6 Domain Repositories (`AgentRepository`, `SessionRepository`, `SpaceRepository`, `KanbanRepository`, `AutomationRepository`, `KnowledgeRepository`)
- Produces: `MemoryDB` class and singleton `memory_db` with identical signature to existing `MemoryDB`.

- [ ] **Step 1: Write parity verification test**

```python
# tests/test_memory_db_facade_parity.py
import pytest
from src.memory.db import memory_db

def test_memory_db_facade_delegation_integrity(isolate_db):
    # Test profile delegation
    isolate_db.create_profile("FacadeTestAgent", provider="Default", model="default", soul_content="Test Soul")
    p = isolate_db.get_profile_by_name("FacadeTestAgent")
    assert p is not None
    assert p["name"] == "FacadeTestAgent"

    isolate_db.set_active_profile("FacadeTestAgent")
    active = isolate_db.get_active_profile()
    assert active["name"] == "FacadeTestAgent"

    # Test employee delegation
    isolate_db.save_employee({"id": "emp-facade-1", "name": "FacadeEmployee", "department": "Operations"})
    emp = isolate_db.get_employee("emp-facade-1")
    assert emp is not None
    assert emp["name"] == "FacadeEmployee"

    # Test session delegation
    isolate_db.create_session("sess-facade-1", title="Facade Chat")
    s = isolate_db.get_session("sess-facade-1")
    assert s is not None
    assert s["title"] == "Facade Chat"

    # Cleanup
    isolate_db.delete_profile("FacadeTestAgent")
    isolate_db.delete_employee("emp-facade-1")
    isolate_db.delete_session("sess-facade-1")
    isolate_db.set_active_profile("default")
```

- [ ] **Step 2: Run test to verify it passes with current `memory_db`**

Run: `./venv/bin/pytest tests/test_memory_db_facade_parity.py -v`  
Expected: PASS

- [ ] **Step 3: Refactor `src/memory/db.py`**

Refactor `src/memory/db.py` so that `MemoryDB`:
1. Initializes `self.conn_mgr = DatabaseConnectionManager(db_path)`
2. Instantiates domain repositories:
   - `self.agent_repo = AgentRepository(self.conn_mgr)`
   - `self.session_repo = SessionRepository(self.conn_mgr)`
   - `self.space_repo = SpaceRepository(self.conn_mgr)`
   - `self.kanban_repo = KanbanRepository(self.conn_mgr)`
   - `self.automation_repo = AutomationRepository(self.conn_mgr)`
   - `self.knowledge_repo = KnowledgeRepository(self.conn_mgr)`
3. Delegates public methods cleanly to their respective repositories.

- [ ] **Step 4: Run parity and regression tests**

Run: `./venv/bin/pytest tests/test_memory_db_facade_parity.py tests/test_workforce_api.py tests/test_phase1_e2e.py -v`  
Expected: PASS (all tests pass)

- [ ] **Step 5: Commit**

```bash
git add src/memory/db.py tests/test_memory_db_facade_parity.py
git commit -m "refactor(memory_db): migrate MemoryDB to Facade delegating to Domain Repositories"
```

---

### Task 6: Standardized API Response Models & Exception Interceptor

**Files:**
- Create: `src/api/common/response.py`
- Create: `src/api/common/exceptions.py`
- Test: `tests/test_api_response_envelope.py`

**Interfaces:**
- Produces:
  - `ApiResponse[T]` (Pydantic model with `success`, `data`, `error`, `meta`)
  - `ApiError`, `ApiMeta`
  - `AgentOSException`, `ResourceNotFoundError`, `ResourceConflictError`, `ValidationFailedError`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_api_response_envelope.py
import pytest
from src.api.common.response import ApiResponse
from src.api.common.exceptions import (
    AgentOSException,
    ResourceNotFoundError,
    ResourceConflictError
)

def test_api_response_envelope_ok():
    payload = {"message": "Hello World"}
    resp = ApiResponse.ok(payload)
    assert resp.success is True
    assert resp.data == payload
    assert resp.error is None
    assert resp.meta.version == "v1"
    assert resp.meta.timestamp > 0

def test_api_response_envelope_fail():
    resp = ApiResponse.fail(code="TEST_ERROR", message="Something broke", details={"key": "val"})
    assert resp.success is False
    assert resp.data is None
    assert resp.error is not None
    assert resp.error.code == "TEST_ERROR"
    assert resp.error.message == "Something broke"
    assert resp.error.details == {"key": "val"}

def test_agent_os_exceptions():
    err = ResourceNotFoundError("Agent", "Agent-404")
    assert err.status_code == 404
    assert err.code == "RESOURCE_NOT_FOUND"
    assert "Agent 'Agent-404' không tồn tại" in err.message
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_api_response_envelope.py -v`  
Expected: FAIL with ModuleNotFoundError: No module named 'src.api.common.response'

- [ ] **Step 3: Implement response envelope and exception classes**

Create `src/api/common/__init__.py` (empty), `src/api/common/response.py`, and `src/api/common/exceptions.py` as specified in Section 5 of the design spec.

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_api_response_envelope.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/api/common/ tests/test_api_response_envelope.py
git commit -m "feat(api): implement ApiResponse envelope and domain exception hierarchy"
```

---

### Task 7: Unified API Gateway Router (`/api/v1/`) & Cleanup `src/api/main.py`

**Files:**
- Create: `src/api/v1/__init__.py`
- Modify: `src/api/main.py`
- Test: `tests/test_v1_gateway_routing.py`

**Interfaces:**
- Consumes: `ApiResponse`, `AgentOSException`, all domain routers (`workforce_router`, `chat_router`, `spaces_router`, `kanban_router`, `settings_router`)
- Produces:
  - Unified `/api/v1/` route prefix with OpenAPI docs.
  - Exception handler capturing `AgentOSException` and formatting as `ApiResponse.fail(...)`.
  - Legacy backward-compatibility routes for old frontend clients.
  - Removal of `_auto_heal_missing_claimed_files`.

- [ ] **Step 1: Write routing and exception handling test**

```python
# tests/test_v1_gateway_routing.py
import pytest
from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)

def test_v1_workforce_agents_route():
    res = client.get("/api/v1/workforce/agents")
    assert res.status_code == 200
    data = res.json()
    assert "agents" in data or "data" in data

def test_legacy_backward_compatibility():
    # Legacy /api/workforce/agents or root /api/v1/... should both resolve
    res_v1 = client.get("/api/v1/workforce/agents")
    res_legacy = client.get("/api/workforce/agents")
    assert res_v1.status_code == 200
    assert res_legacy.status_code == 200
```

- [ ] **Step 2: Run test to verify current state**

Run: `./venv/bin/pytest tests/test_v1_gateway_routing.py -v`  
Expected: PASS or verify existing routes

- [ ] **Step 3: Refactor `src/api/main.py` and mount `api_v1_router`**

1. Create `src/api/v1/__init__.py`:
   - Define `api_v1_router = APIRouter(prefix="/api/v1")`
   - Mount `workforce_router`, `spaces_router`, `kanban_router`, `chat_router`, `settings_router`.
2. In `src/api/main.py`:
   - Mount `app.include_router(api_v1_router)`
   - Mount legacy aliases for backward compatibility.
   - Register exception handler for `AgentOSException`.
   - Remove `_auto_heal_missing_claimed_files`.

- [ ] **Step 4: Run routing and regression tests**

Run: `./venv/bin/pytest tests/test_v1_gateway_routing.py tests/test_workforce_api.py tests/test_phase1_e2e.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/api/v1/ src/api/main.py tests/test_v1_gateway_routing.py
git commit -m "feat(api): unify API routing under /api/v1 gateway and cleanup main.py entrypoint"
```

---

### Task 8: End-to-End Regression Verification & Migration Audit

**Files:**
- Create: `tests/test_phase2_e2e_regression.py`
- Test: Full backend & frontend test suites

**Verification Checklist:**
- [ ] Run full Phase 2 regression test:
  ```bash
  ./venv/bin/pytest tests/test_phase2_e2e_regression.py tests/test_workforce_api.py tests/test_phase1_e2e.py tests/test_memory_db_facade_parity.py -v
  ```
- [ ] Run web frontend unit tests:
  ```bash
  npm --prefix web run test
  ```
- [ ] Verify no unhandled exceptions in `var/log/backend.log`.
- [ ] Verify zero breaking changes to existing Chat or Kanban tasks.

- [ ] **Step 1: Write E2E regression test**

```python
# tests/test_phase2_e2e_regression.py
import pytest
from src.memory.db import memory_db
from fastapi.testclient import TestClient
from src.api.main import app

def test_full_phase2_backend_cohesion(client, isolate_db):
    # 1. Verify repositories are initialized on isolate_db
    assert hasattr(isolate_db, 'agent_repo') or hasattr(isolate_db, 'agents')
    assert hasattr(isolate_db, 'session_repo') or hasattr(isolate_db, 'sessions')

    # 2. Workforce Agent lifecycle via V1 API
    payload = {
        "name": "Phase2-Auditor",
        "role_title": "Security Lead",
        "department": "Engineering",
        "soul_markdown": "Audit backend security."
    }
    create_res = client.post("/api/v1/workforce/agents", json=payload)
    assert create_res.status_code == 200
    agent = create_res.json().get("agent") or create_res.json().get("data", {}).get("agent")
    agent_id = agent["id"]

    # 3. Activation
    act_res = client.post(f"/api/v1/workforce/agents/{agent_id}/activate")
    assert act_res.status_code == 200
    assert isolate_db.get_active_profile()["name"] == "Phase2-Auditor"

    # 4. Cleanup
    del_res = client.delete(f"/api/v1/workforce/agents/{agent_id}")
    assert del_res.status_code == 200
    isolate_db.set_active_profile("default")
```

- [ ] **Step 2: Run all backend tests and frontend tests**

Run: `./venv/bin/pytest tests/test_phase2_e2e_regression.py -v`  
Expected: PASS

Run: `npm --prefix web run test`  
Expected: 28/28 tests PASS

- [ ] **Step 3: Commit**

```bash
git add tests/test_phase2_e2e_regression.py
git commit -m "test(regression): add Phase 2 end-to-end backend cohesion and migration audit test"
```
