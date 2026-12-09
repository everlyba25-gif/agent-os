# Phase 2: Backend Core Modularization, DB Facade & API Standardization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Refactor the monolithic 3,600+ line `src/memory/db.py` into 6 domain repositories and a centralized schema migration module, convert `src/memory/db.py` into a thin delegating Facade (<450 lines) with 100% backward compatibility, and clean up `src/api/main.py` into a standardized V1 gateway entrypoint.

**Architecture:** Domain logic is split across 6 repositories under `src/repositories/` (`agent_repo`, `session_repo`, `space_repo`, `kanban_repo`, `automation_repo`, `knowledge_repo`) coordinated by `DatabaseConnectionManager`. Database DDL and migrations are extracted into `src/database/migrations/schema.py`. `MemoryDB` in `src/memory/db.py` serves as a thin facade delegating to the repositories, preserving all existing method signatures. `src/api/main.py` aggregates routers under `/api/v1` with standard response envelopes and global exception handling while preserving legacy routes.

**Tech Stack:** Python 3.9+, FastAPI, SQLite3 (WAL mode), Pydantic v2, Pytest, Vitest.

## Global Constraints

- Preserve 100% backward compatibility for all existing callers of `from src.memory.db import memory_db` and all method calls on `memory_db`.
- Preserve existing SQLite data in `memory.db` without data loss or corruption.
- Keep all execution & safety fields recently added (`llm_timeout`, `auto_resume`, `max_auto_resumes`, `is_chat_enabled`).
- `src/memory/db.py` must not exceed 450 lines of code after refactoring.
- Maintain zero regressions across all backend pytest suites and frontend vitest suites.

---

### Task 1: Extract Centralized Schema DDL & Migrations

**Files:**
- Create: `src/database/migrations/__init__.py`
- Create: `src/database/migrations/schema.py`
- Test: `tests/test_database_schema_migration.py`

**Interfaces:**
- Produces: `init_all_tables(conn: sqlite3.Connection)` - executes all `CREATE TABLE IF NOT EXISTS` and migration `ALTER TABLE` statements for all 18+ tables.
- Produces: `seed_builtin_workflows(conn: sqlite3.Connection)` - seeds default system workflows if not present.

- [ ] **Step 1: Write test for schema initialization and table creation**

```python
# tests/test_database_schema_migration.py
import sqlite3
from src.database.migrations.schema import init_all_tables, seed_builtin_workflows

def test_init_all_tables_creates_required_schema(tmp_path):
    db_file = str(tmp_path / "test_schema.db")
    conn = sqlite3.connect(db_file)
    init_all_tables(conn)
    seed_builtin_workflows(conn)
    
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = {row[0] for row in cursor.fetchall()}
    
    expected_tables = {
        "agent_profiles", "ai_employees", "employee_routines",
        "chat_session_metadata", "sessions", "token_usage",
        "spaces", "space_pages", "space_page_revisions", "space_page_locks", "page_reviews",
        "kanban_projects", "kanban_categories", "kanban_tasks",
        "cron_tasks", "cron_runs", "workflows", "workflow_nodes",
        "knowledge_graph_nodes", "smart_notes", "collaboration_patterns"
    }
    for tbl in expected_tables:
        assert tbl in tables, f"Missing table: {tbl}"
    
    # Check execution & chat columns in agent_profiles
    cursor.execute("PRAGMA table_info(agent_profiles)")
    cols = {r[1] for r in cursor.fetchall()}
    for col in ["is_chat_enabled", "llm_timeout", "auto_resume", "max_auto_resumes"]:
        assert col in cols
        
    conn.close()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_database_schema_migration.py -v`
Expected: FAIL (module not found)

- [ ] **Step 3: Implement `src/database/migrations/schema.py`**

Extract the ~750 lines of SQL schema creation and migrations from `src/memory/db.py` `_init_db()` and `_seed_builtin_workflows()` into `src/database/migrations/schema.py`. Ensure all tables, indices, and `PRAGMA table_info` alter checks are executed cleanly.

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_database_schema_migration.py -v`
Expected: PASS

- [ ] **Step 5: Commit Task 1**

```bash
git add src/database/migrations/ tests/test_database_schema_migration.py
git commit -m "feat(database): extract centralized schema DDL and migrations into schema.py"
```

---

### Task 2: Complete Domain Repositories Implementation

**Files:**
- Modify: `src/repositories/agent_repo.py`
- Modify: `src/repositories/session_repo.py`
- Modify: `src/repositories/space_repo.py`
- Modify: `src/repositories/kanban_repo.py`
- Modify: `src/repositories/automation_repo.py`
- Modify: `src/repositories/knowledge_repo.py`
- Test: `tests/repositories/test_domain_repositories.py`

**Interfaces:**
- Consumes: `DatabaseConnectionManager` from `src.database.connection`.
- Produces: Full domain methods on `AgentRepository`, `SessionRepository`, `SpaceRepository`, `KanbanRepository`, `AutomationRepository`, and `KnowledgeRepository`.

- [ ] **Step 1: Write integration tests for all 6 domain repositories**

```python
# tests/repositories/test_domain_repositories.py
import pytest
from src.database.connection import DatabaseConnectionManager
from src.database.migrations.schema import init_all_tables
from src.repositories.agent_repo import AgentRepository
from src.repositories.session_repo import SessionRepository
from src.repositories.space_repo import SpaceRepository
from src.repositories.kanban_repo import KanbanRepository
from src.repositories.automation_repo import AutomationRepository
from src.repositories.knowledge_repo import KnowledgeRepository

@pytest.fixture
def conn_mgr(tmp_path):
    db_file = str(tmp_path / "repo_test.db")
    mgr = DatabaseConnectionManager(db_file)
    conn = mgr.get_connection()
    init_all_tables(conn)
    conn.close()
    return mgr

def test_agent_repo_full_crud(conn_mgr):
    repo = AgentRepository(conn_mgr)
    repo.create_profile(
        name="TestBot", provider="OpenAI", model="gpt-4o",
        llm_timeout=30, auto_resume=True, max_auto_resumes=3, is_chat_enabled=True
    )
    profiles = repo.get_profiles(include_tests=True)
    p = next((x for x in profiles if x["name"] == "TestBot"), None)
    assert p is not None
    assert p["llm_timeout"] == 30
    assert p["is_chat_enabled"] == 1 or p["is_chat_enabled"] is True

    repo.toggle_profile_chat("TestBot", False)
    assert repo.get_profile("TestBot")["is_chat_enabled"] == 0

def test_session_repo_full_crud(conn_mgr):
    repo = SessionRepository(conn_mgr)
    session = repo.create_session("sess-1", title="Title 1", profile_name="default")
    assert session["session_id"] == "sess-1"
    
    msg_id = repo.add_message("sess-1", role="user", content="Hello world")
    assert msg_id is not None
    history = repo.get_session_history("sess-1")
    assert len(history) == 1
    assert history[0]["content"] == "Hello world"

def test_space_repo_full_crud(conn_mgr):
    repo = SpaceRepository(conn_mgr)
    space = repo.create_space("space-1", name="Engineering Space")
    assert space["name"] == "Engineering Space"
    page = repo.create_page("p-1", space_id="space-1", title="Doc 1", content="Hello doc")
    assert page["title"] == "Doc 1"

def test_kanban_repo_full_crud(conn_mgr):
    repo = KanbanRepository(conn_mgr)
    proj = repo.create_project("Project Alpha", "Description")
    assert proj["title"] == "Project Alpha"
    task_id = repo.add_task(title="Task 1", project_id=proj["id"], status="todo")
    assert task_id is not None
    tasks = repo.get_tasks_by_status("todo")
    assert any(t["id"] == task_id for t in tasks)

def test_automation_repo_full_crud(conn_mgr):
    repo = AutomationRepository(conn_mgr)
    task_id = repo.add_cron_task(name="Daily Sync", schedule="0 9 * * *", command="echo 1")
    assert task_id is not None
    tasks = repo.get_all_cron_tasks()
    assert any(t["id"] == task_id for t in tasks)

def test_knowledge_repo_full_crud(conn_mgr):
    repo = KnowledgeRepository(conn_mgr)
    node_id = repo.save_knowledge("Python", "Programming language", category="tech")
    assert node_id is not None
```

- [ ] **Step 2: Run test to verify initial failures / missing methods**

Run: `./venv/bin/pytest tests/repositories/test_domain_repositories.py -v`

- [ ] **Step 3: Complete domain implementations in `src/repositories/`**

1. Move and complete all agent/employee/routine methods in `src/repositories/agent_repo.py`:
   - `get_profiles()`, `get_active_profile()`, `set_active_profile()`, `create_profile()`, `update_profile()`, `delete_profile()`, `toggle_profile_chat()`
   - `get_employees()`, `get_employee()`, `save_employee()`, `delete_employee()`
   - `get_employee_routines()`, `get_employee_routine()`, `create_employee_routine()`, `update_employee_routine()`, `delete_employee_routine()`
   - `get_collaboration_patterns()`, `get_collaboration_pattern()`, `save_collaboration_pattern()`, `delete_collaboration_pattern()`
2. Move and complete all session/message/run methods in `src/repositories/session_repo.py`:
   - `create_session()`, `create_chat_session()`, `get_session()`, `get_chat_sessions()`, `get_all_sessions()`, `update_session_metadata()`, `delete_session()`, `pin_session()`
   - `add_message()`, `get_session_history()`, `delete_message()`, `search_memory()`, `save_agent_run()`, `get_agent_runs()`
3. Move and complete all space methods in `src/repositories/space_repo.py`:
   - `create_space()`, `get_spaces()`, `get_space()`, `update_space()`, `delete_space()`
   - `create_page()`, `get_page()`, `get_space_pages()`, `update_page()`, `delete_page()`
   - `save_revision()`, `get_revisions()`, `acquire_lock()`, `release_lock()`, `check_lock()`, `get_page_reviews()`, `create_page_review()`, `update_page_review()`
4. Move and complete all kanban methods in `src/repositories/kanban_repo.py`:
   - `get_projects()`, `get_project()`, `create_project()`, `update_project()`, `delete_project()`
   - `get_categories()`, `create_category()`, `update_category()`, `delete_category()`
   - `add_task()`, `update_task_status()`, `get_tasks_by_status()`, `get_task()`, `update_task()`, `delete_task()`
5. Move and complete all automation/cron/workflow methods in `src/repositories/automation_repo.py`:
   - `add_cron_task()`, `update_cron_task()`, `get_cron_task()`, `get_all_cron_tasks()`, `update_cron_task_status()`, `delete_cron_task()`, `increment_cron_task_runs()`, `recover_zombie_runs()`
   - `add_cron_run()`, `append_cron_run_log()`, `update_cron_run_status()`, `cancel_running_cron_runs()`, `delete_cron_run()`, `get_cron_runs()`, `get_cron_run_by_id()`
   - `get_workflow()`, `get_all_workflows()`, `save_workflow()`, `delete_workflow()`, `update_workflow_node_status()`, `batch_update_workflow_node_status()`, `get_workflow_results()`
6. Move and complete all knowledge graph and smart notes methods in `src/repositories/knowledge_repo.py`:
   - `save_knowledge()`, `query_knowledge()`, `search_memory()`
   - `get_smart_notes()`, `create_smart_note()`, `update_smart_note()`, `delete_smart_note()`

- [ ] **Step 4: Run test to verify all repository unit tests pass**

Run: `./venv/bin/pytest tests/repositories/test_domain_repositories.py -v`
Expected: PASS (all 6 domain tests pass)

- [ ] **Step 5: Commit Task 2**

```bash
git add src/repositories/ tests/repositories/
git commit -m "feat(repositories): implement full domain methods across all 6 repositories"
```

---

### Task 3: Refactor `src/memory/db.py` into a Thin Facade (<450 lines)

**Files:**
- Modify: `src/memory/db.py`
- Test: `tests/test_memory_db_facade_parity.py`

**Interfaces:**
- Consumes: All 6 domain repositories and `init_all_tables`.
- Produces: `MemoryDB` facade class and `memory_db` singleton with 100% method compatibility.
- Line limit constraint: Length of `src/memory/db.py` must be <= 450 lines.

- [ ] **Step 1: Write Facade Parity and Line Count Test**

```python
# tests/test_memory_db_facade_parity.py
import inspect
from src.memory.db import MemoryDB, memory_db

def test_memory_db_facade_line_count():
    with open("src/memory/db.py", "r", encoding="utf-8") as f:
        lines = f.readlines()
    assert len(lines) <= 450, f"db.py must be <= 450 lines, currently {len(lines)}"

def test_memory_db_facade_has_all_expected_methods():
    expected_methods = [
        "get_connection", "connection_scope", "close",
        "get_profiles", "get_active_profile", "set_active_profile", "create_profile", "update_profile", "delete_profile", "toggle_profile_chat",
        "get_employees", "get_employee", "save_employee", "delete_employee",
        "create_session", "create_chat_session", "get_session", "get_chat_sessions", "get_all_sessions", "update_session_metadata", "delete_session",
        "add_message", "get_session_history", "delete_message",
        "create_space", "get_spaces", "get_space", "create_space_page", "get_space_pages",
        "add_kanban_task", "update_task_status", "get_tasks_by_status",
        "add_cron_task", "update_cron_task", "get_cron_task", "get_all_cron_tasks", "add_cron_run",
        "get_workflow", "save_workflow", "delete_workflow"
    ]
    for method_name in expected_methods:
        assert hasattr(memory_db, method_name), f"Missing method on facade: {method_name}"
        assert callable(getattr(memory_db, method_name)), f"Method {method_name} must be callable"

def test_memory_db_facade_delegates_profiles_correctly():
    profiles = memory_db.get_profiles(include_tests=True)
    assert isinstance(profiles, list)
    active = memory_db.get_active_profile()
    assert active is None or isinstance(active, dict)
```

- [ ] **Step 2: Run test to verify it fails on line count**

Run: `./venv/bin/pytest tests/test_memory_db_facade_parity.py -v`
Expected: FAIL (`db.py must be <= 450 lines, currently 3631`)

- [ ] **Step 3: Refactor `src/memory/db.py` into pure delegating Facade**

Replace the 3,600+ lines in `src/memory/db.py` with:
1. `__init__`: initializes pool, `DatabaseConnectionManager`, `init_all_tables()`, and references to all 6 repositories (`self.agents`, `self.sessions`, `self.spaces`, `self.kanban`, `self.automations`, `self.knowledge`).
2. Delegation methods: every method delegates directly to `self.<repo>.<method>(...)`.
3. Keep `get_connection()` and `connection_scope()` for raw SQL callers.
4. Export `memory_db = MemoryDB()`.

- [ ] **Step 4: Verify line count and run parity tests**

Run: `./venv/bin/pytest tests/test_memory_db_facade_parity.py -v`
Expected: PASS (db.py <= 450 lines, all methods present and delegating)

- [ ] **Step 5: Run existing backend regression tests against new Facade**

Run: `./venv/bin/pytest tests/test_workforce_api.py tests/test_chatbot_agents_comprehensive.py tests/test_kanban.py tests/test_spaces_db.py -v`
Expected: PASS (all tests pass identically)

- [ ] **Step 6: Commit Task 3**

```bash
git add src/memory/db.py tests/test_memory_db_facade_parity.py
git commit -m "refactor(memory): transform db.py into thin delegating facade under 450 lines"
```

---

### Task 4: Standardize API Entrypoint & V1 Gateway Routing

**Files:**
- Modify: `src/api/main.py`
- Modify: `src/api/common/response.py`
- Modify: `src/api/common/exceptions.py`
- Test: `tests/api/test_v1_gateway_routing.py`

**Interfaces:**
- Produces: Clean `main.py` entrypoint (<200 lines).
- Produces: Aggregated `/api/v1` router mount.
- Produces: Global exception handlers returning `ApiResponse.fail(...)`.
- Preserves: Backward compatibility for legacy routes (`/api/profiles`, `/api/chat`, etc.) forwarding to V1.

- [ ] **Step 1: Write tests for V1 gateway routing and response envelopes**

```python
# tests/api/test_v1_gateway_routing.py
import pytest
from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)

def test_v1_workforce_agents_endpoint():
    res = client.get("/api/v1/workforce/agents")
    assert res.status_code == 200
    data = res.json()
    assert "agents" in data or "data" in data

def test_legacy_profiles_backward_compatibility():
    res = client.get("/api/profiles?include_tests=true")
    assert res.status_code == 200
    data = res.json()
    assert "profiles" in data

def test_global_exception_handler_returns_standard_error():
    res = client.get("/api/v1/workforce/agents/non-existent-agent-id-999999")
    # Should return 404 with structured error
    assert res.status_code in [404, 400]
```

- [ ] **Step 2: Run test to verify existing behavior vs. V1 endpoints**

Run: `./venv/bin/pytest tests/api/test_v1_gateway_routing.py -v`

- [ ] **Step 3: Refactor `src/api/main.py`**

1. Register routers under `/api/v1`:
   - `/api/v1/workforce` -> `workforce_router`
   - `/api/v1/chat` -> `chat_router`
   - `/api/v1/spaces` -> `spaces_router`
   - `/api/v1/kanban` -> `kanban_router`
   - `/api/v1/settings` -> `settings_router`
2. Remove dead / patch functions such as `_auto_heal_missing_claimed_files`.
3. Register global exception handlers for `AgentOSException` and `HTTPException`.
4. Add backward compatibility routes for legacy endpoints forwarding or delegating to the corresponding repositories/routers.

- [ ] **Step 4: Run test to verify V1 gateway and legacy compatibility pass**

Run: `./venv/bin/pytest tests/api/test_v1_gateway_routing.py -v`
Expected: PASS

- [ ] **Step 5: Commit Task 4**

```bash
git add src/api/main.py src/api/common/ tests/api/test_v1_gateway_routing.py
git commit -m "feat(api): standardize V1 gateway routing, global error handler, and clean main.py"
```

---

### Task 5: Full Regression Testing, Service Restart & Operational Verification

**Files:**
- Test: `tests/test_workforce_api.py`
- Test: `tests/test_chatbot_agents_comprehensive.py`
- Test: `tests/test_spaces_api.py`
- Test: `tests/test_kanban.py`
- Test: `tests/test_workflows_and_cron_comprehensive.py`
- Test: `web/tests/` (vitest)

- [ ] **Step 1: Run comprehensive backend test suite**

Run: `./venv/bin/pytest tests/test_database_schema_migration.py tests/repositories/test_domain_repositories.py tests/test_memory_db_facade_parity.py tests/api/test_v1_gateway_routing.py tests/test_workforce_api.py tests/test_chatbot_agents_comprehensive.py tests/test_kanban.py tests/test_spaces_api.py -v`
Expected: 100% PASS

- [ ] **Step 2: Run comprehensive frontend test suite**

Run: `npm --prefix web run test`
Expected: 100% PASS (all 16 suites pass)

- [ ] **Step 3: Restart services and verify live operational logs**

Run: `PYTHONPATH=. ./venv/bin/python src/cli/main.py restart`
Expected: backend starts on 8050, web starts on 5020, zero startup tracebacks.

- [ ] **Step 4: Test live API endpoints via curl**

Verify:
```bash
curl -s http://127.0.0.1:8050/api/v1/workforce/agents | grep -q "agents"
curl -s http://127.0.0.1:8050/api/profiles | grep -q "profiles"
```

- [ ] **Step 5: Commit final changes**

```bash
git add .
git commit -m "chore(refactor): complete Phase 2 backend core modularization and db facade"
```
