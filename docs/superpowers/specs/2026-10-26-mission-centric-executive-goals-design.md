# Technical Design Specification: Mission-Centric Executive Goals Management in Team Workspace

**Document Version:** 1.0.0  
**Date:** 2026-10-26  
**Status:** DRAFT - PENDING IMPLEMENTATION  
**Target Systems:** `src/database/migrations/schema.py`, `src/repositories/crew_repo.py`, `src/api/crews_router.py`, `src/agents/collaboration/`, `web/src/components/crews/`

---

## 1. Executive Summary & Problem Statement

### 1.1. The Architectural Gap
Currently, Agent-OS Team Workspace treats a `Crew` as a single, flat session. When an Executive Goal (e.g., *"Tích hợp cổng thanh toán VietQR"*) is submitted:
1. All artifacts (`specs.md`, `diff.patch`, `summary.md`, `todos.json`) are stored at `workspaces/{crew_id}/artifacts/`.
2. When a subsequent goal (e.g., *"Xây dựng Dashboard báo cáo doanh thu"*) is submitted, the Chief of Staff (CoS) overwrites existing artifacts, obliterating the results of the previous goal.
3. Chat messages and A2A logs are combined into an undifferentiated stream, leading to context drift and excessive token consumption.
4. Users cannot re-open an earlier goal, inspect its historical git diff or specifications, add incremental tasks, or iterate on the results.

### 1.2. Proposed Solution: Mission-Centric Model
This specification introduces **Executive Goals (Missions)** as first-class, stateful domain entities under a Crew:
* **Crew (Long-Lived Organization):** The persistent team of specialist agents and tools (e.g., `Core Architecture Squad`).
* **Executive Goal / Mission (Discrete Project Deliverable):** An isolated, versioned mission run with its own:
  - Lifecycle: `draft` ➔ `in_progress` ➔ `paused` ➔ `review` ➔ `completed` ➔ `archived`.
  - Artifact Directory: `workspaces/{crew_id}/goals/{goal_id}/` storing dedicated `specs.md`, `diff.patch`, `todos.json`, and `summary.md`.
  - Message & Approval Scoping: `team_messages` and `action_approvals` associated with `goal_id`.
  - Iteration Loop: Ability for users to revisit any goal, modify specs/todos, add tasks, and steer agents to continue execution.

---

## 2. Domain Model & Database Schema

### 2.1. New Table: `crew_goals`
Add `crew_goals` to `src/database/migrations/schema.py`:

```sql
CREATE TABLE IF NOT EXISTS crew_goals (
    id TEXT PRIMARY KEY,
    crew_id TEXT NOT NULL,
    title TEXT NOT NULL,
    raw_prompt TEXT NOT NULL,
    status TEXT DEFAULT 'in_progress', -- 'draft', 'in_progress', 'paused', 'review', 'completed', 'archived'
    progress_percentage INTEGER DEFAULT 0,
    active_agent_id TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    metadata TEXT DEFAULT '{}',
    FOREIGN KEY (crew_id) REFERENCES crews(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_crew_goals_crew_id ON crew_goals(crew_id);
CREATE INDEX IF NOT EXISTS idx_crew_goals_status ON crew_goals(status);
```

### 2.2. Schema Evolution for Messages & Approvals
Extend `team_messages` and `action_approvals` to track `goal_id`:

```sql
-- Migration check: Add goal_id column if not exists
ALTER TABLE team_messages ADD COLUMN goal_id TEXT;
CREATE INDEX IF NOT EXISTS idx_team_messages_goal_id ON team_messages(goal_id);

ALTER TABLE action_approvals ADD COLUMN goal_id TEXT;
CREATE INDEX IF NOT EXISTS idx_action_approvals_goal_id ON action_approvals(goal_id);
```

### 2.3. Backward Compatibility Fallback
For existing crews or calls where `goal_id` is omitted:
1. If the crew has an active goal (`status IN ('in_progress', 'paused', 'review')`), route to the latest active goal.
2. If no goal exists, automatically create a default goal: `id="goal_initial_{crew_id}"`, `title="General Operations"`.

---

## 3. Storage Hierarchy & 3-Zone Containment

```
workspaces/{crew_id}/
├── repo/                          <-- Persistent Git repository / code clone
├── shared/                        <-- Shared assets across all goals
└── goals/                         <-- ISOLATED GOAL DIRECTORIES
    ├── {goal_id_1}/
    │   ├── specs.md               <-- Architecture specs for Goal 1
    │   ├── todos.json             <-- Task checklist for Goal 1
    │   ├── diff.patch             <-- Git diff generated for Goal 1
    │   ├── summary.md             <-- QA audit report for Goal 1
    │   └── artifacts/             <-- Custom deliverables (chapters, reports)
    └── {goal_id_2}/
        ├── specs.md
        ├── todos.json
        ├── diff.patch
        └── summary.md
```

### 3.1. Legacy Artifact Compatibility
Endpoint `GET /api/v1/crews/{crew_id}/artifacts/{artifact_type}`:
- Accepts optional query param `?goal_id={goal_id}`.
- If omitted, resolves to the currently active goal for `{crew_id}`.
- If no goal exists, falls back to `workspaces/{crew_id}/artifacts/{artifact_type}`.

---

## 4. REST API Specification

### 4.1. Goal Management Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/crews/{crew_id}/goals` | Create a new executive goal and trigger CoS planning |
| `GET` | `/api/v1/crews/{crew_id}/goals` | List all goals for the crew with status, progress, timestamps |
| `GET` | `/api/v1/crews/{crew_id}/goals/{goal_id}` | Retrieve goal details, active agent, metadata |
| `PATCH` | `/api/v1/crews/{crew_id}/goals/{goal_id}` | Update status (`pause`, `resume`, `complete`, `archive`) or title |
| `GET` | `/api/v1/crews/{crew_id}/goals/{goal_id}/artifacts/{type}` | Fetch `specs`, `diff`, `todos`, `summary` for this goal |
| `PUT` | `/api/v1/crews/{crew_id}/goals/{goal_id}/artifacts/{type}` | Update an artifact directly from user UI (e.g. edited specs) |
| `POST` | `/api/v1/crews/{crew_id}/goals/{goal_id}/todos` | Append manual or suggested tasks to the goal's `todos.json` |
| `POST` | `/api/v1/crews/{crew_id}/goals/{goal_id}/resume` | Resume execution on an existing goal with new instructions |

### 4.2. Request / Response Contracts

#### `POST /api/v1/crews/{crew_id}/goals`
Request Body:
```json
{
  "title": "Tích hợp cổng thanh toán VietQR",
  "raw_prompt": "Xây dựng tính năng thanh toán tự động VietQR Pro...",
  "metadata": { "priority": "high", "tags": ["finance", "payment"] }
}
```
Response:
```json
{
  "goal_id": "goal_20261026_9b1a2c",
  "crew_id": "crew_default",
  "title": "Tích hợp cổng thanh toán VietQR",
  "status": "in_progress",
  "created_at": "2026-10-26T13:30:00Z"
}
```

#### `POST /api/v1/crews/{crew_id}/goals/{goal_id}/resume`
Request Body:
```json
{
  "prompt": "Bổ sung tính năng hoàn tiền tự động và viết test case cho trường hợp này",
  "additional_tasks": [
    { "id": "task_refund_01", "title": "Backend API hoàn tiền", "assigned_to": "backend-dev" }
  ]
}
```

---

## 5. Chief of Staff & Specialist Orchestration Loop

### 5.1. Context Scoping
When CoS runs `execute_turn(envelope)`:
1. CoS inspects `envelope.metadata.get("goal_id")` or resolves active goal.
2. Injects existing `goals/{goal_id}/specs.md` and `goals/{goal_id}/todos.json` into prompt context.
3. If new tasks are requested, CoS performs an **incremental plan update**:
   - Updates `todos.json` with new tasks while preserving existing completed tasks.
   - Appends section `## Incremental Revision: {Timestamp}` to `specs.md`.
4. Dispatches specialist tasks with `goal_id` tagged in A2A envelope.

### 5.2. Specialist Execution
Specialist agents write changes to `workspaces/{crew_id}/repo/` and commit/diff against the specific goal sandbox:
- `diff.patch` is generated and saved to `workspaces/{crew_id}/goals/{goal_id}/diff.patch`.
- Test results and audit metrics are saved to `workspaces/{crew_id}/goals/{goal_id}/summary.md`.

---

## 6. Frontend War Room UI Design

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ [Crew Dropdown: Core Squad ▼]  [Active Goal: VietQR Checkout ▼]  [+ New Mission]       │
├────────────────────────────────────────┬───────────────────────────────────────────────┤
│ MISSIONS TABS / DRAWER:                │ WAR ROOM CANVAS (SCOPED TO ACTIVE GOAL):      │
│ • 🟢 VietQR Checkout (8/8 Done)        │ [📑 Specs] [🔍 Diff] [📋 Todos] [🛡️ Audit]    │
│ • 🟡 Financial Dashboard (2/5 Running) │ ───────────────────────────────────────────── │
│ • ⚪ OWASP Security Audit (Draft)       │ Content of `goals/{goal_id}/specs.md`         │
├────────────────────────────────────────┼───────────────────────────────────────────────┤
│ CHAT STREAM (Filtered by Goal / All):  │ [✏️ Edit Specs]  [+ Add Task]  [Download Diff] │
│ CoS: @backend-dev proceed with Task 3  │                                               │
│ Dev: diff generated in goal sandbox    │                                               │
└────────────────────────────────────────┴───────────────────────────────────────────────┘
```

1. **Mission Selector (`GoalSelector.tsx`):**
   - Displays all goals for the active crew.
   - Status indicators (Green for completed, Yellow for in progress, Grey for draft).
   - Click to switch active goal without page reload.
2. **Interactive Canvas Toolbar:**
   - **[✏️ Edit Specs]**: Opens inline markdown editor for `specs.md`.
   - **[+ Add Task]**: Quick modal to add a task to `todos.json`.
   - **[Re-run / Resume]**: Re-engages team to continue or refine results.
3. **SSE Stream Scoping:**
   - Client passes `?goal_id=...` to `/stream` or filters events client-side based on `event.goal_id`.

---

## 7. Verification & Test Strategy
1. **Repository & Schema Tests:**
   - Migration tests for `crew_goals` table and `goal_id` column addition.
   - CRUD operations for goals (`create_goal`, `list_goals_by_crew`, `update_goal_status`).
2. **API Endpoint Tests:**
   - `POST /api/v1/crews/{crew_id}/goals` creates goal and directory structure.
   - `GET /api/v1/crews/{crew_id}/goals/{goal_id}/artifacts/{type}` fetches scoped artifacts.
   - `PUT /api/v1/crews/{crew_id}/goals/{goal_id}/artifacts/specs` updates specs.
   - `POST /api/v1/crews/{crew_id}/goals/{goal_id}/todos` appends tasks.
3. **Orchestrator Multi-Goal Isolation Test:**
   - Create Goal A (VietQR) ➔ verify artifacts generated in `goals/goal_A/`.
   - Create Goal B (Dashboard) ➔ verify Goal A artifacts remain completely untouched.
   - Resume Goal A with additional prompt ➔ verify Goal A receives new tasks while Goal B remains intact.
4. **End-to-End User Flow Test:**
   - Verify UI data binding and full lifecycle from goal creation to re-opening and editing.
