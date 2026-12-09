# Mission-Centric Executive Goals Management Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Transform Agent-OS Team Workspace from a flat, single-session chat into a mission-centric workspace where each Executive Goal is an independent, versioned, revisitable entity with dedicated artifacts (`specs.md`, `diff.patch`, `todos.json`, `summary.md`), conversation thread scoping, and human-in-the-loop incremental refinement.

**Architecture:** Introduce `crew_goals` table and link `team_messages` and `action_approvals` to `goal_id`. Store artifacts in `workspaces/{crew_id}/goals/{goal_id}/`. Update `ChiefOfStaffOrchestrator` to read and modify scoped artifacts incrementally without overwriting historical goals. Add `GoalSelector.tsx` and interactive task appending to `TeamRoom.tsx` and `WarRoomCanvas.tsx`.

**Tech Stack:** Python 3.9, FastAPI, SQLite3, Pytest, React 18, TypeScript, TailwindCSS, Server-Sent Events (SSE).

## Global Constraints
- Zero breaking changes to existing `crews`, `crew_members`, and `team_messages` tables.
- Fallback gracefully to default goal if `goal_id` is omitted in API requests.
- All async test methods must be wrapped in `asyncio.run(_run())` for Python 3.9 test compatibility.
- Isolate database access dynamically via `src.memory.db.memory_db` inside test bodies.

---

### Task 1: Database Migration for `crew_goals` and `goal_id` Columns

**Files:**
- Modify: `src/database/migrations/schema.py:924-970`
- Test: `tests/test_crew_goals_schema.py`

**Interfaces:**
- Produces: `crew_goals` table schema with indexes, `goal_id` column added to `team_messages` and `action_approvals`.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_crew_goals_schema.py
import sqlite3
import pytest
from src.database.migrations.schema import run_migrations

def test_crew_goals_table_and_columns_exist():
    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()
    run_migrations(cursor)
    
    # Verify crew_goals table exists
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='crew_goals'")
    assert cursor.fetchone() is not None, "crew_goals table was not created"
    
    # Verify columns in crew_goals
    cursor.execute("PRAGMA table_info(crew_goals)")
    cols = {row[1] for row in cursor.fetchall()}
    for expected in ["id", "crew_id", "title", "raw_prompt", "status", "progress_percentage", "active_agent_id", "created_at", "updated_at", "completed_at", "metadata"]:
        assert expected in cols, f"Column {expected} missing in crew_goals"
        
    # Verify goal_id exists in team_messages and action_approvals
    cursor.execute("PRAGMA table_info(team_messages)")
    msg_cols = {row[1] for row in cursor.fetchall()}
    assert "goal_id" in msg_cols, "goal_id missing in team_messages"

    cursor.execute("PRAGMA table_info(action_approvals)")
    app_cols = {row[1] for row in cursor.fetchall()}
    assert "goal_id" in app_cols, "goal_id missing in action_approvals"
    conn.close()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_crew_goals_schema.py -v`  
Expected: FAIL with `"crew_goals table was not created"`

- [ ] **Step 3: Implement minimal schema migration**

In `src/database/migrations/schema.py`, add migration block for `crew_goals` and alter `team_messages` / `action_approvals` to include `goal_id`.

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_crew_goals_schema.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/database/migrations/schema.py tests/test_crew_goals_schema.py
git commit -m "feat(database): add crew_goals table and goal_id column migration"
```

---

### Task 2: `CrewGoalRepository` Implementation

**Files:**
- Create: `src/repositories/crew_goal_repo.py`
- Modify: `src/repositories/__init__.py`
- Test: `tests/test_crew_goal_repository.py`

**Interfaces:**
- Produces: `CrewGoalRepository` with `create_goal()`, `get_goal()`, `list_goals_for_crew()`, `update_goal_status()`, `ensure_active_goal()`.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_crew_goal_repository.py
import sqlite3
import pytest
from src.database.migrations.schema import run_migrations
from src.repositories.crew_goal_repo import CrewGoalRepository

def test_crew_goal_repository_crud():
    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()
    run_migrations(cursor)
    
    # Insert crew for foreign key
    cursor.execute("INSERT INTO crews (id, name, chief_of_staff_id, workspace_dir) VALUES ('c1', 'Squad 1', 'cos1', '/tmp/squad1')")
    conn.commit()
    
    repo = CrewGoalRepository(conn)
    goal = repo.create_goal(crew_id='c1', title='VietQR Integration', raw_prompt='Build QR feature', metadata={'priority': 'high'})
    assert goal['id'].startswith('goal_')
    assert goal['title'] == 'VietQR Integration'
    assert goal['status'] == 'in_progress'
    
    # List goals
    goals = repo.list_goals_for_crew('c1')
    assert len(goals) == 1
    assert goals[0]['id'] == goal['id']
    
    # Update status
    repo.update_goal_status(goal['id'], 'completed', progress_percentage=100)
    fetched = repo.get_goal(goal['id'])
    assert fetched['status'] == 'completed'
    assert fetched['progress_percentage'] == 100
    conn.close()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_crew_goal_repository.py -v`  
Expected: FAIL with `ModuleNotFoundError: No module named 'src.repositories.crew_goal_repo'`

- [ ] **Step 3: Implement `CrewGoalRepository`**

Create `src/repositories/crew_goal_repo.py` with standard parameter binding and dataclass/dict conversions.

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_crew_goal_repository.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/repositories/crew_goal_repo.py src/repositories/__init__.py tests/test_crew_goal_repository.py
git commit -m "feat(repo): implement CrewGoalRepository for mission management"
```

---

### Task 3: 3-Zone Goal Workspace & Scoped Artifact Storage

**Files:**
- Create: `src/agents/collaboration/goal_workspace_manager.py`
- Test: `tests/test_goal_workspace_manager.py`

**Interfaces:**
- Produces: `GoalWorkspaceManager` with `get_goal_dir(crew_id, goal_id)`, `read_artifact(crew_id, goal_id, artifact_type)`, `write_artifact(crew_id, goal_id, artifact_type, content)`.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_goal_workspace_manager.py
import tempfile
import shutil
from pathlib import Path
from src.agents.collaboration/goal_workspace_manager import GoalWorkspaceManager

def test_goal_workspace_manager_artifact_isolation():
    tmp_dir = tempfile.mkdtemp()
    try:
        manager = GoalWorkspaceManager(base_dir=tmp_dir)
        
        # Write specs for Goal 1
        manager.write_artifact(crew_id="crew_1", goal_id="goal_vietqr", artifact_type="specs", content="# VietQR Specs")
        # Write specs for Goal 2
        manager.write_artifact(crew_id="crew_1", goal_id="goal_dashboard", artifact_type="specs", content="# Dashboard Specs")
        
        # Verify isolation
        vietqr_specs = manager.read_artifact(crew_id="crew_1", goal_id="goal_vietqr", artifact_type="specs")
        dashboard_specs = manager.read_artifact(crew_id="crew_1", goal_id="goal_dashboard", artifact_type="specs")
        
        assert vietqr_specs == "# VietQR Specs"
        assert dashboard_specs == "# Dashboard Specs"
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_goal_workspace_manager.py -v`  
Expected: FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Implement `GoalWorkspaceManager`**

Ensure `workspaces/{crew_id}/goals/{goal_id}/` is created and supports `specs.md`, `diff.patch`, `todos.json`, and `summary.md`.

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_goal_workspace_manager.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/agents/collaboration/goal_workspace_manager.py tests/test_goal_workspace_manager.py
git commit -m "feat(workspace): implement GoalWorkspaceManager for isolated mission artifacts"
```

---

### Task 4: Goal REST APIs (CRUD, Scoped Artifacts & Todo Append)

**Files:**
- Modify: `src/api/crews_router.py`
- Test: `tests/api/test_crew_goals_api.py`

**Interfaces:**
- Produces: `POST /api/v1/crews/{crew_id}/goals`, `GET /api/v1/crews/{crew_id}/goals`, `GET /api/v1/crews/{crew_id}/goals/{goal_id}/artifacts/{type}`, `POST /api/v1/crews/{crew_id}/goals/{goal_id}/todos`, `PUT /api/v1/crews/{crew_id}/goals/{goal_id}/artifacts/{type}`.

- [ ] **Step 1: Write the failing test**

```python
# tests/api/test_crew_goals_api.py
import pytest
from starlette.testclient import TestClient
from src.api.main import app

def test_crew_goals_api_lifecycle():
    client = TestClient(app)
    # Ensure crew exists
    client.post("/api/v1/crews/", json={"name": "Goal Squad", "description": "Goal API Test"})
    crews = client.get("/api/v1/crews/").json()
    crew_id = crews[0]["id"]
    
    # Create goal
    res = client.post(f"/api/v1/crews/{crew_id}/goals", json={
        "title": "API Test Goal",
        "raw_prompt": "Build API goal functionality"
    })
    assert res.status_code == 200
    goal_data = res.json()
    assert goal_data["title"] == "API Test Goal"
    goal_id = goal_data["id"]
    
    # List goals
    res_list = client.get(f"/api/v1/crews/{crew_id}/goals")
    assert res_list.status_code == 200
    assert any(g["id"] == goal_id for g in res_list.json())
    
    # Append todo
    res_todo = client.post(f"/api/v1/crews/{crew_id}/goals/{goal_id}/todos", json={
        "title": "New Incremental Task",
        "assigned_to": "backend-dev"
    })
    assert res_todo.status_code == 200
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/api/test_crew_goals_api.py -v`  
Expected: FAIL with 404 or 405 on `/goals` endpoint

- [ ] **Step 3: Implement Goal REST endpoints in `crews_router.py`**

Wire the endpoints to `CrewGoalRepository` and `GoalWorkspaceManager`.

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/api/test_crew_goals_api.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/api/crews_router.py tests/api/test_crew_goals_api.py
git commit -m "feat(api): add REST endpoints for goal lifecycle and scoped artifacts"
```

---

### Task 5: Chief of Staff Incremental Planning & Goal Scoping

**Files:**
- Modify: `src/agents/collaboration/chief_of_staff.py`
- Modify: `src/agents/collaboration/orchestrator_service.py`
- Test: `tests/test_chief_of_staff_goal_scoping.py`

**Interfaces:**
- Consumes: `goal_id` in `AgentMessageEnvelope`
- Produces: Updates to `workspaces/{crew_id}/goals/{goal_id}/specs.md` and `todos.json` without modifying sibling goals.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_chief_of_staff_goal_scoping.py
import asyncio
from unittest.mock import AsyncMock, patch
from src.agents.collaboration.chief_of_staff import ChiefOfStaffOrchestrator
from src.agents.collaboration.envelope import AgentMessageEnvelope
from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager

def test_chief_of_staff_scopes_to_active_goal():
    async def _run():
        cos = ChiefOfStaffOrchestrator(employee_id="cos1", name="Hermes", role="Director")
        workspace_manager = GoalWorkspaceManager(base_dir="/tmp/test_cos_goals")
        
        envelope = AgentMessageEnvelope.create(
            sender_id="user",
            recipient_id="cos1",
            content="Create Goal A Feature",
            metadata={"goal_id": "goal_test_a", "crew_id": "crew_1"}
        )
        
        mock_llm = AsyncMock()
        mock_llm.ainvoke.return_value.content = "## Architecture Specs\nPlan for Goal A"
        
        with patch("src.api.llm.get_llm", return_value=mock_llm):
            res = await cos.execute_turn(envelope, workspace_manager=workspace_manager)
            assert res is not None
            
        specs = workspace_manager.read_artifact("crew_1", "goal_test_a", "specs")
        assert "Goal A" in specs
    asyncio.run(_run())
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_chief_of_staff_goal_scoping.py -v`  
Expected: FAIL with `unexpected keyword argument 'workspace_manager'` or missing goal scoping

- [ ] **Step 3: Implement goal scoping in CoS execution turn**

Update `ChiefOfStaffOrchestrator.execute_turn` to accept `workspace_manager` and write directly into the scoped goal directory.

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_chief_of_staff_goal_scoping.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/agents/collaboration/chief_of_staff.py src/agents/collaboration/orchestrator_service.py tests/test_chief_of_staff_goal_scoping.py
git commit -m "feat(collaboration): add goal scoping and incremental planning to Chief of Staff"
```

---

### Task 6: Specialist Execution Scoping & Diff Patch Isolation

**Files:**
- Modify: `src/api/crews_router.py` (background specialist runner)
- Test: `tests/test_specialist_goal_diff_isolation.py`

**Interfaces:**
- Produces: Writes `diff.patch` and `summary.md` directly into `workspaces/{crew_id}/goals/{goal_id}/`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_specialist_goal_diff_isolation.py
import os
import shutil
import tempfile
from pathlib import Path
from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager

def test_specialist_diff_saved_in_goal_directory():
    tmp_dir = tempfile.mkdtemp()
    try:
        manager = GoalWorkspaceManager(base_dir=tmp_dir)
        manager.write_artifact("crew_1", "goal_a", "diff", "+ new line for Goal A")
        manager.write_artifact("crew_1", "goal_b", "diff", "+ new line for Goal B")
        
        diff_a = manager.read_artifact("crew_1", "goal_a", "diff")
        diff_b = manager.read_artifact("crew_1", "goal_b", "diff")
        
        assert "Goal A" in diff_a
        assert "Goal B" in diff_b
        assert diff_a != diff_b
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
```

- [ ] **Step 2: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_specialist_goal_diff_isolation.py -v`  
Expected: PASS

- [ ] **Step 3: Wire router background task runner with `goal_id` parameter**

Ensure `execute_specialist_worker_task` accepts `goal_id` and saves diffs to goal-scoped storage.

- [ ] **Step 4: Run test to verify integration**

Run: `./venv/bin/pytest tests/test_specialist_worker_execution.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/api/crews_router.py tests/test_specialist_goal_diff_isolation.py
git commit -m "feat(specialist): isolate git diff and summary artifacts per goal"
```

---

### Task 7: Frontend Mission Selector (`GoalSelector.tsx`) & Active Goal State

**Files:**
- Create: `web/src/components/crews/GoalSelector.tsx`
- Modify: `web/src/components/crews/TeamRoom.tsx`
- Test: TypeScript typecheck via `cd web && npx tsc --noEmit`

**Interfaces:**
- Consumes: `goals: CrewGoal[]`, `activeGoalId: string`, `onSelectGoal(goalId: string)`
- Produces: Visual tab bar / dropdown displaying goals with status badges and `+ New Mission` button.

- [ ] **Step 1: Create `GoalSelector.tsx` component**

Include status badges, progress indicator, and modal trigger to start a new mission.

- [ ] **Step 2: Integrate `GoalSelector` into `TeamRoom.tsx` header**

Add `activeGoalId` state to `TeamRoom.tsx`. When active goal changes, fetch scoped artifacts.

- [ ] **Step 3: Run TypeScript compiler check**

Run: `cd web && npx tsc --noEmit`  
Expected: 0 errors

- [ ] **Step 4: Commit**

```bash
git add web/src/components/crews/GoalSelector.tsx web/src/components/crews/TeamRoom.tsx
git commit -m "feat(ui): add GoalSelector component and active goal state management in TeamRoom"
```

---

### Task 8: Editable Canvas & Add Task UI in `WarRoomCanvas.tsx`

**Files:**
- Modify: `web/src/components/crews/WarRoomCanvas.tsx`
- Test: TypeScript typecheck via `cd web && npx tsc --noEmit`

**Interfaces:**
- Produces: "Edit Specs" button (enables inline markdown editing and `PUT /artifacts/specs`), "+ Add Task" button (modal to append task to `todos.json`).

- [ ] **Step 1: Add Edit Specs toggle in `WarRoomCanvas.tsx`**

Allow users to edit `specs.md` and save modifications back to `/api/v1/crews/{crew_id}/goals/{goal_id}/artifacts/specs`.

- [ ] **Step 2: Add quick task append modal in `WarRoomCanvas.tsx`**

Allow users to quickly append a task to the goal's `todos.json`.

- [ ] **Step 3: Run TypeScript compiler check**

Run: `cd web && npx tsc --noEmit`  
Expected: 0 errors

- [ ] **Step 4: Commit**

```bash
git add web/src/components/crews/WarRoomCanvas.tsx
git commit -m "feat(ui): add inline specs editor and task append controls to WarRoomCanvas"
```

---

### Task 9: Comprehensive Multi-Goal Lifecycle & Isolation Test Suite

**Files:**
- Create: `tests/e2e/test_multi_goal_lifecycle_e2e.py`
- Test: `./venv/bin/pytest tests/e2e/test_multi_goal_lifecycle_e2e.py -v`

**Interfaces:**
- Validates the entire flow:
  1. Create Crew.
  2. Create Goal 1 (VietQR) ➔ Verify `goals/goal_1/specs.md` generated.
  3. Create Goal 2 (Dashboard) ➔ Verify `goals/goal_2/specs.md` generated.
  4. Verify Goal 1 specs remain untouched (Zero Collision).
  5. Append Task to Goal 1 ➔ Verify Goal 1 `todos.json` updated without affecting Goal 2.

- [ ] **Step 1: Write E2E multi-goal integration test**

Implement full assertions testing isolation across multiple goals.

- [ ] **Step 2: Run test to verify it passes**

Run: `./venv/bin/pytest tests/e2e/test_multi_goal_lifecycle_e2e.py -v`  
Expected: PASS [100%]

- [ ] **Step 3: Run full regression test suite**

Run: `./venv/bin/pytest tests/test_crew_goals_schema.py tests/test_crew_goal_repository.py tests/test_goal_workspace_manager.py tests/api/test_crew_goals_api.py tests/test_chief_of_staff_goal_scoping.py tests/test_specialist_goal_diff_isolation.py tests/e2e/test_multi_goal_lifecycle_e2e.py -v`  
Expected: All tests PASS.

- [ ] **Step 4: Commit**

```bash
git add tests/e2e/test_multi_goal_lifecycle_e2e.py
git commit -m "test(e2e): add comprehensive multi-goal lifecycle and artifact isolation test suite"
```
