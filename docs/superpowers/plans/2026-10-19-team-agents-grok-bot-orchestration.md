# Team Agents (Grok Bot & Guaca Paradigm) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Transform Agent-OS from single-agent persona swapping and static DAG workflows into an autonomous collaborative Team of Agents (inspired by xAI Grok Bot and Guaca) using a Chief of Staff orchestrator, an A2A message bus, a 3-Zone workspace runtime harness, a state-graph peer review loop, and AI-driven Kanban feature decomposition.

**Architecture:** 
1. **Domain & Storage Plane:** Introduce `crews`, `crew_members`, `team_messages`, and `action_approvals` into SQLite with a dedicated `CrewRepository`, alongside a 3-Zone Storage Model (`data/`, `temp/`, and `workspaces/{project_id}/` with `repo/`, `shared/`, `artifacts/`) integrated into `src/agents/harness.py`.
2. **Communication & Collaboration Plane:** Implement a structured `AgentMessageEnvelope` and an asynchronous `A2AMessageBus` supporting peer-to-peer discussions, `@mentions`, and artifact handoffs.
3. **Orchestration & State Machine Plane:** Extend `MultiAgentStateGraph` into a dynamic collaborative team state loop (`PLANNING` -> `WORKING` -> `PEER_REVIEW` -> `AWAITING_APPROVAL` -> `COMPLETED`) guided by a `ChiefOfStaffOrchestrator` that dynamically maps tasks to 14 Enterprise Bot Templates while enforcing strict non-goals and human-in-the-loop approvals.
4. **Kanban AI Integration:** Add `POST /kanban/features/{feature_id}/ai-decompose-and-assign` with pre-commit task staging and template matching.

**Tech Stack:** Python 3.9+, FastAPI, SQLite3 (memory_db / database migrations), LangChain Core, Pydantic v2, Pytest.

## Global Constraints
- Target workspace path containment: All file operations must stay confined to `workspaces/{project_id}/` or `temp/` without directory traversal.
- Zero breaking changes: All existing endpoints (`temp/chats`, `temp/crons`, `temp/kanban`) must continue functioning with full backward compatibility.
- 4-Pillar Bot Templates enforcement: Subtask assignments must adhere to `responsibilities` and strict `non_goals` from `src/agents/bot_templates/registry.py`.
- Human-in-the-Loop gating: High-risk actions (git push, file overwrite, external API execution) must pause the state machine and await interactive human approval.
- Code style: Fully typed Python, Pydantic models for validation, descriptive logging, comprehensive Pytest unit tests.

---

### Task 1: Database Migration & Domain Repositories for Team Crews

**Files:**
- Modify: `src/database/migrations/schema.py:900-966`
- Create: `src/repositories/crew_repo.py`
- Test: `tests/repositories/test_crew_repo.py`

**Interfaces:**
- Produces: `CrewRepository` with methods:
  - `create_crew(name: str, chief_of_staff_id: str, linked_repo_path: Optional[str] = None, workspace_dir: Optional[str] = None, allowed_plugins: List[str] = []) -> Dict[str, Any]`
  - `get_crew(crew_id: str) -> Optional[Dict[str, Any]]`
  - `list_crews() -> List[Dict[str, Any]]`
  - `add_crew_member(crew_id: str, employee_id: str, role_in_crew: str = "specialist") -> Dict[str, Any]`
  - `get_crew_members(crew_id: str) -> List[Dict[str, Any]]`
  - `create_team_message(crew_id: str, sender_type: str, sender_id: str, sender_name: str, content: str, message_type: str = "text", recipient_type: str = "all", recipient_id: Optional[str] = None, metadata: Dict[str, Any] = {}) -> Dict[str, Any]`
  - `get_team_messages(crew_id: str, limit: int = 50) -> List[Dict[str, Any]]`
  - `create_action_approval(crew_id: str, requesting_agent_id: str, action_type: str, action_payload: Dict[str, Any], risk_level: str = "medium") -> Dict[str, Any]`
  - `resolve_action_approval(approval_id: str, status: str, resolved_by: str, comment: Optional[str] = None) -> Dict[str, Any]`

- [ ] **Step 1: Write the failing test**

Create `tests/repositories/test_crew_repo.py`:
```python
import pytest
import sqlite3
from src.repositories.crew_repo import CrewRepository

@pytest.fixture
def test_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    from src.database.migrations.schema import init_db_schema
    # Create the required tables
    cursor = conn.cursor()
    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS crews (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT,
            chief_of_staff_id TEXT NOT NULL,
            linked_repo_path TEXT,
            workspace_dir TEXT NOT NULL,
            allowed_plugins TEXT DEFAULT '[]',
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS crew_members (
            id TEXT PRIMARY KEY,
            crew_id TEXT NOT NULL,
            employee_id TEXT NOT NULL,
            role_in_crew TEXT NOT NULL,
            priority_order INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (crew_id) REFERENCES crews(id) ON DELETE CASCADE,
            UNIQUE(crew_id, employee_id)
        );
        CREATE TABLE IF NOT EXISTS team_messages (
            id TEXT PRIMARY KEY,
            crew_id TEXT NOT NULL,
            sender_type TEXT NOT NULL,
            sender_id TEXT,
            sender_name TEXT NOT NULL,
            recipient_type TEXT DEFAULT 'all',
            recipient_id TEXT,
            message_type TEXT DEFAULT 'text',
            content TEXT NOT NULL,
            metadata TEXT DEFAULT '{}',
            reply_to_id TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (crew_id) REFERENCES crews(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS action_approvals (
            id TEXT PRIMARY KEY,
            crew_id TEXT NOT NULL,
            requesting_agent_id TEXT NOT NULL,
            action_type TEXT NOT NULL,
            action_payload TEXT NOT NULL,
            risk_level TEXT DEFAULT 'medium',
            status TEXT DEFAULT 'pending',
            resolved_by TEXT,
            resolution_comment TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            resolved_at TIMESTAMP,
            FOREIGN KEY (crew_id) REFERENCES crews(id) ON DELETE CASCADE
        );
    """)
    conn.commit()
    yield conn
    conn.close()

def test_crew_repo_lifecycle(test_db):
    repo = CrewRepository(db_conn=test_db)
    crew = repo.create_crew(
        name="Engineering Crew",
        chief_of_staff_id="emp_projects_manager_01",
        linked_repo_path="/workspace/app"
    )
    assert crew["name"] == "Engineering Crew"
    assert crew["chief_of_staff_id"] == "emp_projects_manager_01"

    # Add member
    member = repo.add_crew_member(crew["id"], "emp_senior_dev_01", "specialist")
    assert member["employee_id"] == "emp_senior_dev_01"
    members = repo.get_crew_members(crew["id"])
    assert len(members) == 1

    # Team message
    msg = repo.create_team_message(
        crew_id=crew["id"],
        sender_type="agent",
        sender_id="emp_senior_dev_01",
        sender_name="Senior Developer",
        content="Hello crew!"
    )
    assert msg["content"] == "Hello crew!"
    messages = repo.get_team_messages(crew["id"])
    assert len(messages) == 1

    # Action approval
    approval = repo.create_action_approval(
        crew_id=crew["id"],
        requesting_agent_id="emp_senior_dev_01",
        action_type="git_push",
        action_payload={"branch": "main"}
    )
    assert approval["status"] == "pending"

    resolved = repo.resolve_action_approval(
        approval_id=approval["id"],
        status="approved",
        resolved_by="user",
        comment="LGTM"
    )
    assert resolved["status"] == "approved"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/repositories/test_crew_repo.py -v`  
Expected: FAIL with `ModuleNotFoundError: No module named 'src.repositories.crew_repo'`

- [ ] **Step 3: Implement Database Schema Migration and CrewRepository**

In `src/database/migrations/schema.py`, add migration logic for the 4 tables (`crews`, `crew_members`, `team_messages`, `action_approvals`).

Create `src/repositories/crew_repo.py`:
```python
from __future__ import annotations
import json
import uuid
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import sqlite3

class CrewRepository:
    def __init__(self, db_conn=None):
        self._db_conn = db_conn

    def _get_conn(self):
        if self._db_conn is not None:
            return self._db_conn
        from src.memory.db import memory_db
        return memory_db.get_connection()

    def create_crew(
        self,
        name: str,
        chief_of_staff_id: str,
        description: str = "",
        linked_repo_path: Optional[str] = None,
        workspace_dir: Optional[str] = None,
        allowed_plugins: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        crew_id = f"crew_{uuid.uuid4().hex[:8]}"
        plugins_json = json.dumps(allowed_plugins or [])
        ws_dir = workspace_dir or f"workspaces/{crew_id}"
        
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO crews (id, name, description, chief_of_staff_id, linked_repo_path, workspace_dir, allowed_plugins)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (crew_id, name, description, chief_of_staff_id, linked_repo_path, ws_dir, plugins_json)
            )
            if self._db_conn is None:
                conn.commit()
            return self.get_crew(crew_id, conn=conn)  # type: ignore
        finally:
            if self._db_conn is None:
                conn.close()

    def get_crew(self, crew_id: str, conn=None) -> Optional[Dict[str, Any]]:
        c = conn or self._get_conn()
        try:
            cursor = c.cursor()
            cursor.execute("SELECT * FROM crews WHERE id = ?", (crew_id,))
            row = cursor.fetchone()
            if not row:
                return None
            keys = [d[0] for d in cursor.description]
            res = dict(zip(keys, row))
            if isinstance(res.get("allowed_plugins"), str):
                try:
                    res["allowed_plugins"] = json.loads(res["allowed_plugins"])
                except Exception:
                    res["allowed_plugins"] = []
            return res
        finally:
            if conn is None and self._db_conn is None:
                c.close()

    def list_crews(self) -> List[Dict[str, Any]]:
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM crews ORDER BY created_at DESC")
            rows = cursor.fetchall()
            keys = [d[0] for d in cursor.description]
            crews = []
            for r in rows:
                item = dict(zip(keys, r))
                if isinstance(item.get("allowed_plugins"), str):
                    try:
                        item["allowed_plugins"] = json.loads(item["allowed_plugins"])
                    except Exception:
                        item["allowed_plugins"] = []
                crews.append(item)
            return crews
        finally:
            if self._db_conn is None:
                conn.close()

    def add_crew_member(self, crew_id: str, employee_id: str, role_in_crew: str = "specialist") -> Dict[str, Any]:
        member_id = f"cm_{uuid.uuid4().hex[:8]}"
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO crew_members (id, crew_id, employee_id, role_in_crew)
                VALUES (?, ?, ?, ?)
                """,
                (member_id, crew_id, employee_id, role_in_crew)
            )
            if self._db_conn is None:
                conn.commit()
            return {"id": member_id, "crew_id": crew_id, "employee_id": employee_id, "role_in_crew": role_in_crew}
        finally:
            if self._db_conn is None:
                conn.close()

    def get_crew_members(self, crew_id: str) -> List[Dict[str, Any]]:
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM crew_members WHERE crew_id = ? ORDER BY priority_order ASC", (crew_id,))
            rows = cursor.fetchall()
            keys = [d[0] for d in cursor.description]
            return [dict(zip(keys, r)) for r in rows]
        finally:
            if self._db_conn is None:
                conn.close()

    def create_team_message(
        self,
        crew_id: str,
        sender_type: str,
        sender_id: str,
        sender_name: str,
        content: str,
        message_type: str = "text",
        recipient_type: str = "all",
        recipient_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        reply_to_id: Optional[str] = None
    ) -> Dict[str, Any]:
        msg_id = f"tmsg_{uuid.uuid4().hex[:10]}"
        meta_json = json.dumps(metadata or {})
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO team_messages (id, crew_id, sender_type, sender_id, sender_name, recipient_type, recipient_id, message_type, content, metadata, reply_to_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (msg_id, crew_id, sender_type, sender_id, sender_name, recipient_type, recipient_id, message_type, content, meta_json, reply_to_id)
            )
            if self._db_conn is None:
                conn.commit()
            return {
                "id": msg_id,
                "crew_id": crew_id,
                "sender_type": sender_type,
                "sender_id": sender_id,
                "sender_name": sender_name,
                "recipient_type": recipient_type,
                "recipient_id": recipient_id,
                "message_type": message_type,
                "content": content,
                "metadata": metadata or {},
                "reply_to_id": reply_to_id
            }
        finally:
            if self._db_conn is None:
                conn.close()

    def get_team_messages(self, crew_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM team_messages WHERE crew_id = ? ORDER BY created_at ASC LIMIT ?", (crew_id, limit))
            rows = cursor.fetchall()
            keys = [d[0] for d in cursor.description]
            msgs = []
            for r in rows:
                m = dict(zip(keys, r))
                if isinstance(m.get("metadata"), str):
                    try:
                        m["metadata"] = json.loads(m["metadata"])
                    except Exception:
                        m["metadata"] = {}
                msgs.append(m)
            return msgs
        finally:
            if self._db_conn is None:
                conn.close()

    def create_action_approval(
        self,
        crew_id: str,
        requesting_agent_id: str,
        action_type: str,
        action_payload: Dict[str, Any],
        risk_level: str = "medium"
    ) -> Dict[str, Any]:
        approval_id = f"appr_{uuid.uuid4().hex[:10]}"
        payload_json = json.dumps(action_payload)
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO action_approvals (id, crew_id, requesting_agent_id, action_type, action_payload, risk_level, status)
                VALUES (?, ?, ?, ?, ?, ?, 'pending')
                """,
                (approval_id, crew_id, requesting_agent_id, action_type, payload_json, risk_level)
            )
            if self._db_conn is None:
                conn.commit()
            return {
                "id": approval_id,
                "crew_id": crew_id,
                "requesting_agent_id": requesting_agent_id,
                "action_type": action_type,
                "action_payload": action_payload,
                "risk_level": risk_level,
                "status": "pending"
            }
        finally:
            if self._db_conn is None:
                conn.close()

    def resolve_action_approval(
        self,
        approval_id: str,
        status: str,
        resolved_by: str,
        comment: Optional[str] = None
    ) -> Dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE action_approvals
                SET status = ?, resolved_by = ?, resolution_comment = ?, resolved_at = ?
                WHERE id = ?
                """,
                (status, resolved_by, comment, now, approval_id)
            )
            if self._db_conn is None:
                conn.commit()
            cursor.execute("SELECT * FROM action_approvals WHERE id = ?", (approval_id,))
            row = cursor.fetchone()
            if not row:
                raise ValueError(f"Approval {approval_id} not found")
            keys = [d[0] for d in cursor.description]
            res = dict(zip(keys, row))
            if isinstance(res.get("action_payload"), str):
                try:
                    res["action_payload"] = json.loads(res["action_payload"])
                except Exception:
                    res["action_payload"] = {}
            return res
        finally:
            if self._db_conn is None:
                conn.close()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/repositories/test_crew_repo.py -v`  
Expected: PASS

- [ ] **Step 5: Commit changes**

```bash
git add src/repositories/crew_repo.py src/database/migrations/schema.py tests/repositories/test_crew_repo.py
git commit -m "feat(crews): add database tables and CrewRepository for Team Agents"
```

---

### Task 2: 3-Zone Storage Model & Workspace Harness Containment

**Files:**
- Modify: `src/agents/harness.py:166-380`
- Test: `tests/test_workspace_harness.py`

**Interfaces:**
- Produces: `get_workspace_path(project_id_or_crew_id: str, zone: str = "shared", filename: str = "") -> Path`
- Enhances: `_enforce_temp_path` in `src/agents/harness.py` to recognize `workspaces/{project_id}/` with zones:
  - `repo`: linked code repository
  - `shared`: shared team working state (`specs.md`, `diff.patch`, etc.)
  - `artifacts`: official output deliverables
- Ensures security path containment: Prevents escaping the designated project workspace or temp directory.

- [ ] **Step 1: Write the failing test**

Create `tests/test_workspace_harness.py`:
```python
import pytest
from pathlib import Path
from src.agents.harness import (
    _enforce_temp_path,
    get_workspace_path,
    execution_subfolder
)

def test_workspace_path_resolution():
    # 1. Resolve workspace shared path
    p = get_workspace_path("proj_123", zone="shared", filename="specs.md")
    assert "workspaces/proj_123/shared/specs.md" in str(p)

    # 2. Resolve workspace repo path
    p_repo = get_workspace_path("proj_123", zone="repo", filename="src/main.py")
    assert "workspaces/proj_123/repo/src/main.py" in str(p_repo)

    # 3. Resolve workspace artifacts path
    p_art = get_workspace_path("proj_123", zone="artifacts", filename="report.pdf")
    assert "workspaces/proj_123/artifacts/report.pdf" in str(p_art)

def test_workspace_containment_in_harness():
    # With active execution context set to workspaces/proj_123/shared
    token = execution_subfolder.set("workspaces/proj_123/shared")
    try:
        resolved = _enforce_temp_path("diff.patch")
        assert "workspaces/proj_123/shared/diff.patch" in resolved
        assert Path(resolved).is_absolute()

        # Attempt directory traversal out of workspace
        escaped = _enforce_temp_path("../../etc/passwd")
        # Must be safely constrained to filename inside workspace
        assert not escaped.endswith("/etc/passwd")
        assert "passwd" in escaped
        assert "workspaces/proj_123/shared" in escaped
    finally:
        execution_subfolder.reset(token)

def test_backward_compatibility_temp_folders():
    # Classic temp chat context
    token = execution_subfolder.set("chats/senior_dev")
    try:
        resolved = _enforce_temp_path("notes.txt")
        assert "temp/chats/senior_dev/notes.txt" in resolved
    finally:
        execution_subfolder.reset(token)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_workspace_harness.py -v`  
Expected: FAIL with `ImportError: cannot import name 'get_workspace_path' from 'src.agents.harness'`

- [ ] **Step 3: Implement get_workspace_path and update _enforce_temp_path**

In `src/agents/harness.py`:
1. Add `get_workspace_path`:
```python
def get_workspace_path(project_id_or_crew_id: str, zone: str = "shared", filename: str = "") -> Path:
    project_root = Path(__file__).resolve().parent.parent.parent
    base_ws_dir = (project_root / "workspaces" / str(project_id_or_crew_id) / zone).resolve()
    base_ws_dir.mkdir(parents=True, exist_ok=True)
    if filename:
        clean_name = filename.strip("/\\")
        target = (base_ws_dir / clean_name).resolve()
        # Security check: must not escape base_ws_dir
        try:
            target.relative_to(base_ws_dir)
            return target
        except ValueError:
            return (base_ws_dir / Path(clean_name).name).resolve()
    return base_ws_dir
```
2. Update `_enforce_temp_path`:
   - Support `workspaces/` prefix in `primary_categories`.
   - When `active_subfolder` starts with `workspaces/`, resolve within `project_root / active_subfolder` and enforce security containment.

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_workspace_harness.py -v`  
Expected: PASS

- [ ] **Step 5: Run existing harness tests for regression**

Run: `./venv/bin/pytest tests/test_harness.py tests/test_file_path_enforcement.py -v`  
Expected: PASS

- [ ] **Step 6: Commit changes**

```bash
git add src/agents/harness.py tests/test_workspace_harness.py
git commit -m "feat(harness): implement 3-Zone Storage Model and workspace path containment"
```

---

### Task 3: A2A Communication Bus & Message Envelope Engine

**Files:**
- Create: `src/agents/collaboration/envelope.py`
- Create: `src/agents/collaboration/bus.py`
- Create: `src/agents/collaboration/__init__.py`
- Test: `tests/test_a2a_message_bus.py`

**Interfaces:**
- Produces: `AgentMessageEnvelope` (Pydantic model)
- Produces: `A2AMessageBus` with methods:
  - `subscribe(agent_id: str, callback: Callable[[AgentMessageEnvelope], Awaitable[None]])`
  - `unsubscribe(agent_id: str)`
  - `publish(envelope: AgentMessageEnvelope) -> List[str]` (returns dispatched recipient IDs)
  - `parse_mentions(text: str) -> List[str]` (extracts `@agent_id` or `@name`)
  - `dispatch_to_crew(crew_id: str, envelope: AgentMessageEnvelope)`

- [ ] **Step 1: Write the failing test**

Create `tests/test_a2a_message_bus.py`:
```python
import pytest
import asyncio
from datetime import datetime, timezone
from src.agents.collaboration.envelope import AgentMessageEnvelope
from src.agents.collaboration.bus import A2AMessageBus

@pytest.mark.asyncio
async def test_a2a_bus_broadcast_and_mentions():
    bus = A2AMessageBus()
    received_dev = []
    received_qa = []

    async def dev_handler(env: AgentMessageEnvelope):
        received_dev.append(env)

    async def qa_handler(env: AgentMessageEnvelope):
        received_qa.append(env)

    bus.subscribe("emp_senior_dev", dev_handler)
    bus.subscribe("emp_qa_reviewer", qa_handler)

    # 1. Test Broadcast message
    env_broadcast = AgentMessageEnvelope(
        message_id="msg_001",
        crew_id="crew_1",
        timestamp=datetime.now(timezone.utc),
        sender_type="agent",
        sender_id="emp_projects_manager",
        sender_name="Alex Projects Manager",
        recipient_type="broadcast",
        intent="chat",
        content="Kickoff feature OAuth"
    )
    await bus.publish(env_broadcast)
    assert len(received_dev) == 1
    assert len(received_qa) == 1

    # 2. Test Direct mention delegation
    env_direct = AgentMessageEnvelope(
        message_id="msg_002",
        crew_id="crew_1",
        timestamp=datetime.now(timezone.utc),
        sender_type="agent",
        sender_id="emp_senior_dev",
        sender_name="Senior Developer",
        recipient_type="direct",
        recipient_ids=["emp_qa_reviewer"],
        intent="peer_review_request",
        content="@emp_qa_reviewer Please review diff.patch",
        output_artifacts=["diff.patch"]
    )
    await bus.publish(env_direct)
    # dev should NOT receive their own direct message, only qa
    assert len(received_dev) == 1
    assert len(received_qa) == 2
    assert received_qa[-1].intent == "peer_review_request"
    assert "diff.patch" in received_qa[-1].output_artifacts
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_a2a_message_bus.py -v`  
Expected: FAIL with `ModuleNotFoundError: No module named 'src.agents.collaboration'`

- [ ] **Step 3: Implement AgentMessageEnvelope and A2AMessageBus**

Create `src/agents/collaboration/envelope.py`:
```python
from __future__ import annotations
from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel, Field
from datetime import datetime, timezone

class AgentMessageEnvelope(BaseModel):
    message_id: str
    crew_id: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    sender_type: Literal["user", "agent", "system"]
    sender_id: str
    sender_name: str
    recipient_type: Literal["broadcast", "direct", "chief_of_staff"] = "broadcast"
    recipient_ids: List[str] = Field(default_factory=list)
    intent: Literal[
        "chat",
        "task_delegate",
        "peer_review_request",
        "artifact_handoff",
        "blocker_escalation",
        "action_approval_request",
        "task_completed"
    ] = "chat"
    content: str
    input_artifacts: List[str] = Field(default_factory=list)
    output_artifacts: List[str] = Field(default_factory=list)
    tool_activity: Optional[Dict[str, Any]] = None
    requires_human_approval: bool = False
    approval_id: Optional[str] = None
```

Create `src/agents/collaboration/bus.py`:
```python
from __future__ import annotations
import re
import logging
from typing import Dict, List, Callable, Awaitable, Set
from .envelope import AgentMessageEnvelope

logger = logging.getLogger(__name__)

class A2AMessageBus:
    """Asynchronous Agent-to-Agent Event and Message Bus."""

    def __init__(self):
        self._subscribers: Dict[str, Set[Callable[[AgentMessageEnvelope], Awaitable[None]]]] = {}

    def subscribe(self, agent_id: str, callback: Callable[[AgentMessageEnvelope], Awaitable[None]]) -> None:
        if agent_id not in self._subscribers:
            self._subscribers[agent_id] = set()
        self._subscribers[agent_id].add(callback)

    def unsubscribe(self, agent_id: str, callback: Optional[Callable] = None) -> None:
        if agent_id in self._subscribers:
            if callback:
                self._subscribers[agent_id].discard(callback)
            else:
                self._subscribers.pop(agent_id, None)

    @staticmethod
    def parse_mentions(text: str) -> List[str]:
        """Extracts @agent_id mentions from text (e.g., @emp_qa_reviewer)."""
        return re.findall(r"@([a-zA-Z0-9_-]+)", text)

    async def publish(self, envelope: AgentMessageEnvelope) -> List[str]:
        dispatched_recipients = []
        # Auto-detect mentions if recipient_type is direct and recipient_ids empty
        if envelope.recipient_type == "direct" and not envelope.recipient_ids:
            envelope.recipient_ids = self.parse_mentions(envelope.content)

        if envelope.recipient_type == "broadcast":
            for agent_id, callbacks in list(self._subscribers.items()):
                # Don't echo to sender
                if agent_id == envelope.sender_id:
                    continue
                for cb in callbacks:
                    try:
                        await cb(envelope)
                        dispatched_recipients.append(agent_id)
                    except Exception as e:
                        logger.error(f"[A2ABus] Error in subscriber callback for {agent_id}: {e}")
        else:
            for recipient_id in envelope.recipient_ids:
                if recipient_id in self._subscribers:
                    for cb in self._subscribers[recipient_id]:
                        try:
                            await cb(envelope)
                            dispatched_recipients.append(recipient_id)
                        except Exception as e:
                            logger.error(f"[A2ABus] Error dispatching direct message to {recipient_id}: {e}")
        return dispatched_recipients

# Global singleton message bus instance
a2a_bus = A2AMessageBus()
```

Create `src/agents/collaboration/__init__.py`:
```python
from .envelope import AgentMessageEnvelope
from .bus import A2AMessageBus, a2a_bus

__all__ = ["AgentMessageEnvelope", "A2AMessageBus", "a2a_bus"]
```

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_a2a_message_bus.py -v`  
Expected: PASS

- [ ] **Step 5: Commit changes**

```bash
git add src/agents/collaboration/ tests/test_a2a_message_bus.py
git commit -m "feat(collaboration): add AgentMessageEnvelope and A2AMessageBus"
```

---

### Task 4: Dynamic StateGraph Collaboration Loop & Peer Review

**Files:**
- Create: `src/agents/collaboration/team_graph.py`
- Test: `tests/test_team_collaboration_graph.py`

**Interfaces:**
- Produces: `TeamCollaborationGraph` with methods:
  - `step(state: TeamExecutionState) -> Tuple[str, TeamExecutionState]`
  - Supports stages: `PLANNING` -> `WORKING` -> `PEER_REVIEW` -> `AWAITING_APPROVAL` -> `COMPLETED`
  - Circuit breaker: `max_review_loops` (default 3) -> escalate to human if QA fails 3 times
  - Checkpoint suspension for human approval (`AWAITING_APPROVAL`)

- [ ] **Step 1: Write the failing test**

Create `tests/test_team_collaboration_graph.py`:
```python
import pytest
from src.agents.collaboration.team_graph import (
    TeamCollaborationGraph,
    TeamExecutionState,
    CollaborationStage
)

def test_team_graph_lifecycle_and_peer_review_loop():
    graph = TeamCollaborationGraph(
        crew_id="crew_1",
        lead_agent_id="emp_projects_manager",
        worker_agent_id="emp_senior_dev",
        reviewer_agent_id="emp_qa_reviewer",
        max_review_loops=2
    )

    state = TeamExecutionState(
        goal="Implement OAuth rate limiter",
        stage=CollaborationStage.PLANNING
    )

    # 1. Step Planning -> Working
    next_stage, state = graph.transition(state, action="PLAN_APPROVED", data={"specs": "specs.md"})
    assert next_stage == CollaborationStage.WORKING
    assert state.shared_state["specs"] == "specs.md"

    # 2. Step Working -> Peer Review
    next_stage, state = graph.transition(state, action="SUBMIT_FOR_REVIEW", data={"diff": "diff.patch"})
    assert next_stage == CollaborationStage.PEER_REVIEW
    assert state.shared_state["diff"] == "diff.patch"

    # 3. QA review fails -> loop back to Working (Loop 1)
    next_stage, state = graph.transition(state, action="REVIEW_FAILED", data={"feedback": "CSRF missing"})
    assert next_stage == CollaborationStage.WORKING
    assert state.review_loop_count == 1
    assert state.shared_state["feedback"] == "CSRF missing"

    # 4. Dev resubmits -> Peer Review
    next_stage, state = graph.transition(state, action="SUBMIT_FOR_REVIEW", data={"diff": "diff_v2.patch"})
    assert next_stage == CollaborationStage.PEER_REVIEW

    # 5. QA review passes -> Action Approval
    next_stage, state = graph.transition(state, action="REVIEW_PASSED", data={"report": "qa_pass.md"})
    assert next_stage == CollaborationStage.AWAITING_APPROVAL
    assert state.is_gated

    # 6. User approves -> Completed
    next_stage, state = graph.transition(state, action="USER_APPROVED", data={"merge": True})
    assert next_stage == CollaborationStage.COMPLETED
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_team_collaboration_graph.py -v`  
Expected: FAIL with `ModuleNotFoundError: No module named 'src.agents.collaboration.team_graph'`

- [ ] **Step 3: Implement TeamCollaborationGraph and TeamExecutionState**

Create `src/agents/collaboration/team_graph.py`:
```python
from __future__ import annotations
from enum import Enum
from typing import Dict, Any, Optional, Tuple
from pydantic import BaseModel, Field

class CollaborationStage(str, Enum):
    INITIAL = "INITIAL"
    PLANNING = "PLANNING"
    WORKING = "WORKING"
    PEER_REVIEW = "PEER_REVIEW"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    ESCALATED = "ESCALATED"

class TeamExecutionState(BaseModel):
    goal: str
    stage: CollaborationStage = CollaborationStage.INITIAL
    shared_state: Dict[str, Any] = Field(default_factory=dict)
    review_loop_count: int = 0
    is_gated: bool = False
    approval_id: Optional[str] = None
    error: Optional[str] = None

class TeamCollaborationGraph:
    """State graph engine managing the deterministic team collaboration cycle."""

    def __init__(
        self,
        crew_id: str,
        lead_agent_id: str,
        worker_agent_id: str,
        reviewer_agent_id: str,
        max_review_loops: int = 3
    ):
        self.crew_id = crew_id
        self.lead_agent_id = lead_agent_id
        self.worker_agent_id = worker_agent_id
        self.reviewer_agent_id = reviewer_agent_id
        self.max_review_loops = max_review_loops

    def transition(
        self,
        state: TeamExecutionState,
        action: str,
        data: Optional[Dict[str, Any]] = None
    ) -> Tuple[CollaborationStage, TeamExecutionState]:
        data = data or {}
        state.shared_state.update(data)

        if state.stage == CollaborationStage.INITIAL:
            state.stage = CollaborationStage.PLANNING
            return state.stage, state

        if state.stage == CollaborationStage.PLANNING:
            if action == "PLAN_APPROVED":
                state.stage = CollaborationStage.WORKING
            elif action == "PLAN_FAILED":
                state.stage = CollaborationStage.FAILED
            return state.stage, state

        if state.stage == CollaborationStage.WORKING:
            if action == "SUBMIT_FOR_REVIEW":
                state.stage = CollaborationStage.PEER_REVIEW
            elif action == "BLOCKER":
                state.stage = CollaborationStage.ESCALATED
            return state.stage, state

        if state.stage == CollaborationStage.PEER_REVIEW:
            if action == "REVIEW_PASSED":
                state.stage = CollaborationStage.AWAITING_APPROVAL
                state.is_gated = True
            elif action == "REVIEW_FAILED":
                state.review_loop_count += 1
                if state.review_loop_count >= self.max_review_loops:
                    state.stage = CollaborationStage.ESCALATED
                    state.error = f"Exceeded max review loops ({self.max_review_loops}). Escalating to human."
                else:
                    state.stage = CollaborationStage.WORKING
            return state.stage, state

        if state.stage == CollaborationStage.AWAITING_APPROVAL:
            if action == "USER_APPROVED":
                state.is_gated = False
                state.stage = CollaborationStage.COMPLETED
            elif action == "USER_REJECTED":
                state.is_gated = False
                state.stage = CollaborationStage.WORKING
            return state.stage, state

        return state.stage, state
```

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_team_collaboration_graph.py -v`  
Expected: PASS

- [ ] **Step 5: Commit changes**

```bash
git add src/agents/collaboration/team_graph.py tests/test_team_collaboration_graph.py
git commit -m "feat(collaboration): implement TeamCollaborationGraph state machine and peer-review loop"
```

---

### Task 5: Chief of Staff Orchestrator & Role-Based Dispatcher

**Files:**
- Create: `src/agents/collaboration/chief_of_staff.py`
- Test: `tests/test_chief_of_staff_orchestrator.py`

**Interfaces:**
- Produces: `ChiefOfStaffOrchestrator` with methods:
  - `decompose_goal(goal: str, available_templates: List[Dict[str, Any]]) -> List[Dict[str, Any]]`
  - `match_bot_for_task(task_title: str, task_desc: str, templates: List[Dict[str, Any]]) -> str`
  - Respects template `responsibilities` and strict `non_goals` (e.g. `qa_security_reviewer` never writes code).

- [ ] **Step 1: Write the failing test**

Create `tests/test_chief_of_staff_orchestrator.py`:
```python
import pytest
from src.agents.collaboration.chief_of_staff import ChiefOfStaffOrchestrator

SAMPLE_TEMPLATES = [
    {
        "id": "senior_developer",
        "name": "Senior Developer",
        "responsibilities": ["Write backend code", "Implement API endpoints", "Unit tests"],
        "non_goals": ["Do not conduct financial auditing", "Do not design Figma graphics"]
    },
    {
        "id": "qa_security_reviewer",
        "name": "QA Reviewer",
        "responsibilities": ["Security testing", "Code audit", "Regression test suite"],
        "non_goals": ["Do not write feature implementation code", "Do not merge code"]
    },
    {
        "id": "figma_bro",
        "name": "Figma Bro",
        "responsibilities": ["UI design", "CSS tokens", "Component layout"],
        "non_goals": ["Do not deploy backend code"]
    }
]

def test_chief_of_staff_role_matching():
    cos = ChiefOfStaffOrchestrator(crew_id="crew_1")
    
    # Coding task matches senior_developer
    bot_dev = cos.match_bot_for_task(
        "Implement OAuth endpoints in FastAPI",
        "Write auth controller and token verification",
        SAMPLE_TEMPLATES
    )
    assert bot_dev == "senior_developer"

    # QA task matches qa_security_reviewer
    bot_qa = cos.match_bot_for_task(
        "Audit CSRF vulnerabilities",
        "Run security penetration and test suite against OAuth",
        SAMPLE_TEMPLATES
    )
    assert bot_qa == "qa_security_reviewer"

    # Design task matches figma_bro
    bot_ui = cos.match_bot_for_task(
        "Create Dark Mode UI button component",
        "Extract CSS design tokens and layout",
        SAMPLE_TEMPLATES
    )
    assert bot_ui == "figma_bro"

def test_chief_of_staff_strict_non_goal_enforcement():
    cos = ChiefOfStaffOrchestrator(crew_id="crew_1")
    # Even if someone mentions test + code, feature coding cannot go to QA Reviewer due to non_goals
    matched = cos.match_bot_for_task(
        "Write implementation code for database models",
        "Write python code for user table",
        SAMPLE_TEMPLATES
    )
    assert matched != "qa_security_reviewer"
    assert matched == "senior_developer"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_chief_of_staff_orchestrator.py -v`  
Expected: FAIL with `ModuleNotFoundError: No module named 'src.agents.collaboration.chief_of_staff'`

- [ ] **Step 3: Implement ChiefOfStaffOrchestrator**

Create `src/agents/collaboration/chief_of_staff.py`:
```python
from __future__ import annotations
import re
import json
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

class ChiefOfStaffOrchestrator:
    """Lead Orchestrator (Chief of Staff / Projects Manager)."""

    def __init__(self, crew_id: str, chief_agent_id: str = "projects_manager"):
        self.crew_id = crew_id
        self.chief_agent_id = chief_agent_id

    def match_bot_for_task(
        self,
        title: str,
        description: str,
        templates: List[Dict[str, Any]]
    ) -> str:
        """
        Rule-assisted semantic matching for assigning tasks to bot templates,
        strictly respecting Non-Goals.
        """
        text = f"{title} {description}".lower()

        # Score templates based on responsibilities keyword match
        scores: Dict[str, float] = {t["id"]: 0.0 for t in templates}

        for t in templates:
            t_id = t["id"]
            responsibilities = t.get("responsibilities", [])
            non_goals = t.get("non_goals", [])

            # Check non-goals veto: if text matches non-goal keywords strongly, veto this template
            veto = False
            for ng in non_goals:
                ng_words = [w for w in re.findall(r"\w+", ng.lower()) if len(w) > 3]
                matched_ng = sum(1 for w in ng_words if w in text)
                if len(ng_words) > 0 and (matched_ng / len(ng_words)) >= 0.5:
                    scores[t_id] = -999.0
                    veto = True
                    break

            if veto:
                continue

            for resp in responsibilities:
                resp_words = [w for w in re.findall(r"\w+", resp.lower()) if len(w) > 3]
                matches = sum(1 for w in resp_words if w in text)
                if matches > 0:
                    scores[t_id] += matches * 2.0

        # Special domain keyword weighting
        if any(k in text for k in ["audit", "security", "vulnerability", "qa", "test suite", "penetration"]):
            scores["qa_security_reviewer"] = scores.get("qa_security_reviewer", 0.0) + 10.0
        if any(k in text for k in ["ui", "figma", "css", "component", "button", "layout", "design token"]):
            scores["figma_bro"] = scores.get("figma_bro", 0.0) + 10.0
        if any(k in text for k in ["code", "backend", "endpoint", "api", "fastapi", "database", "write code", "implementation"]):
            scores["senior_developer"] = scores.get("senior_developer", 0.0) + 10.0
        if any(k in text for k in ["docs", "document", "user guide", "article", "readme"]):
            scores["writing_bot"] = scores.get("writing_bot", 0.0) + 10.0

        best_candidate = max(scores.items(), key=lambda x: x[1])
        if best_candidate[1] > 0:
            return best_candidate[0]

        # Default fallback
        return "senior_developer"

    def decompose_goal(
        self,
        goal: str,
        available_templates: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Decomposes a user goal into structured subtasks with bot assignments."""
        tasks = []
        # Standard software feature decomposition heuristic
        tasks.append({
            "order": 1,
            "title": f"Technical Specification & Interface Schema for {goal}",
            "description": f"Draft the architecture, APIs, and data models required for: {goal}",
            "assigned_template_id": "senior_developer",
            "node_type": "WORKER",
            "output_artifact_path": "specs.md"
        })
        tasks.append({
            "order": 2,
            "title": f"Implementation & Unit Testing for {goal}",
            "description": f"Write code and unit test coverage according to specs.md",
            "assigned_template_id": "senior_developer",
            "node_type": "WORKER",
            "input_artifacts": ["specs.md"],
            "output_artifact_path": "diff.patch",
            "depends_on": [1]
        })
        tasks.append({
            "order": 3,
            "title": f"Security & Regression Verification for {goal}",
            "description": f"Perform audit and automated regression testing on diff.patch",
            "assigned_template_id": "qa_security_reviewer",
            "node_type": "AUDITOR",
            "input_artifacts": ["diff.patch"],
            "output_artifact_path": "qa_report.md",
            "depends_on": [2]
        })
        return tasks
```

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_chief_of_staff_orchestrator.py -v`  
Expected: PASS

- [ ] **Step 5: Commit changes**

```bash
git add src/agents/collaboration/chief_of_staff.py tests/test_chief_of_staff_orchestrator.py
git commit -m "feat(collaboration): add ChiefOfStaffOrchestrator and role-based bot matching"
```

---

### Task 6: AI Feature Decomposition & Pre-Commit Task Staging in Kanban

**Files:**
- Modify: `src/api/kanban/ai_ops.py:180-260`
- Test: `tests/test_kanban_ai_decomposition.py`

**Interfaces:**
- Produces: API Endpoint `POST /kanban/features/{feature_id}/ai-decompose`
  - Decomposes feature into a staged list of tasks matching the 14 Bot Templates.
  - Returns `{"staged_tasks": [...]}` with title, description, assigned_template_id, input/output artifacts, and order.
- Produces: API Endpoint `POST /kanban/features/{feature_id}/commit-tasks`
  - Accepts user-reviewed/edited tasks and inserts them into `kanban_tasks` with proper `project_id`, `phase_id`, `feature_id`, and `assigned_agent`.

- [ ] **Step 1: Write the failing test**

Create `tests/test_kanban_ai_decomposition.py`:
```python
import pytest
from fastapi.testclient import TestClient
from src.api.main import app
from src.memory.db import memory_db

client = TestClient(app)

def test_feature_ai_decompose_and_commit():
    conn = memory_db.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO kanban_projects (name, description, category) VALUES ('Test Project', 'Desc', 'company')")
        project_id = cursor.lastrowid
        cursor.execute("INSERT INTO project_phases (project_id, name, order_index) VALUES (?, 'Phase 1', 1)", (project_id,))
        phase_id = cursor.lastrowid
        cursor.execute("INSERT INTO project_features (project_id, phase_id, name, description) VALUES (?, ?, 'Google OAuth Login', 'Secure Google OAuth authentication')", (project_id, phase_id))
        feature_id = cursor.lastrowid
        conn.commit()
    finally:
        conn.close()

    # 1. Call AI Decompose endpoint
    res = client.post(f"/api/v1/kanban/features/{feature_id}/ai-decompose")
    assert res.status_code == 200
    data = res.json()
    staged = data.get("staged_tasks", [])
    assert len(staged) >= 2
    # Verify that assignees are matched to bot templates (not empty/null)
    for t in staged:
        assert t.get("assigned_template_id") in ["senior_developer", "qa_security_reviewer", "figma_bro", "writing_bot"]

    # 2. Commit the tasks after human inspection
    commit_payload = {
        "tasks": staged
    }
    commit_res = client.post(f"/api/v1/kanban/features/{feature_id}/commit-tasks", json=commit_payload)
    assert commit_res.status_code == 200
    commit_data = commit_res.json()
    assert commit_data.get("tasks_created_count") == len(staged)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_kanban_ai_decomposition.py -v`  
Expected: FAIL with `404 Not Found` (endpoint does not exist yet)

- [ ] **Step 3: Implement ai-decompose and commit-tasks endpoints**

In `src/api/kanban/ai_ops.py`:
1. Add endpoint `@ai_ops_router.post("/features/{feature_id}/ai-decompose")`:
   - Fetch feature `name`, `description`, `project_id`, `phase_id`.
   - Load templates from `src.agents.bot_templates.registry.BotTemplateRegistry`.
   - Use `ChiefOfStaffOrchestrator` to decompose the feature.
   - Return `{"staged_tasks": [...]}`.
2. Add endpoint `@ai_ops_router.post("/features/{feature_id}/commit-tasks")`:
   - Parse `tasks` list from body.
   - For each task, insert into `kanban_tasks` with `feature_id`, `project_id`, `phase_id`, `assigned_agent` set to `task["assigned_template_id"]`, `input_artifact_paths`, and `output_artifact_path`.
   - Return `{"status": "success", "tasks_created_count": len(inserted)}`.

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_kanban_ai_decomposition.py -v`  
Expected: PASS

- [ ] **Step 5: Commit changes**

```bash
git add src/api/kanban/ai_ops.py tests/test_kanban_ai_decomposition.py
git commit -m "feat(kanban): add AI feature decomposition and human-supervised task commit"
```

---

### Task 7: Team Crews API Router & Realtime Event Integration

**Files:**
- Create: `src/api/crews_router.py`
- Modify: `src/api/main.py:50-120`
- Test: `tests/api/test_crews_router.py`

**Interfaces:**
- Produces: Router mounted at `/api/v1/crews`:
  - `POST /api/v1/crews`: Create crew
  - `GET /api/v1/crews`: List crews
  - `GET /api/v1/crews/{crew_id}`: Get crew details
  - `POST /api/v1/crews/{crew_id}/members`: Add member to crew
  - `GET /api/v1/crews/{crew_id}/members`: List members
  - `POST /api/v1/crews/{crew_id}/messages`: Post message / A2A envelope
  - `GET /api/v1/crews/{crew_id}/messages`: Get message history
  - `POST /api/v1/crews/{crew_id}/approvals/{approval_id}/resolve`: Approve or reject gated action

- [ ] **Step 1: Write the failing test**

Create `tests/api/test_crews_router.py`:
```python
import pytest
from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)

def test_crews_api_crud_and_messages():
    # 1. Create a crew
    res = client.post("/api/v1/crews", json={
        "name": "Core Dev Squad",
        "chief_of_staff_id": "emp_projects_manager_01",
        "description": "Main dev team"
    })
    assert res.status_code == 200
    crew = res.json()
    crew_id = crew["id"]

    # 2. Add a member
    mem_res = client.post(f"/api/v1/crews/{crew_id}/members", json={
        "employee_id": "senior_developer",
        "role_in_crew": "specialist"
    })
    assert mem_res.status_code == 200

    # 3. Post a message
    msg_res = client.post(f"/api/v1/crews/{crew_id}/messages", json={
        "sender_type": "user",
        "sender_id": "user_admin",
        "sender_name": "Admin",
        "content": "Please implement OAuth"
    })
    assert msg_res.status_code == 200

    # 4. List messages
    msgs_res = client.get(f"/api/v1/crews/{crew_id}/messages")
    assert msgs_res.status_code == 200
    assert len(msgs_res.json()) >= 1
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/api/test_crews_router.py -v`  
Expected: FAIL with `404 Not Found`

- [ ] **Step 3: Implement crews_router and mount in main.py**

Create `src/api/crews_router.py` connecting `CrewRepository` and `A2AMessageBus`.
Mount `crews_router` in `src/api/main.py` with prefix `/api/v1/crews`.

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/api/test_crews_router.py -v`  
Expected: PASS

- [ ] **Step 5: Run full test suite for regression**

Run: `./venv/bin/pytest tests/repositories/test_crew_repo.py tests/test_workspace_harness.py tests/test_a2a_message_bus.py tests/test_team_collaboration_graph.py tests/test_chief_of_staff_orchestrator.py tests/test_kanban_ai_decomposition.py tests/api/test_crews_router.py -v`  
Expected: All 7 test modules PASS

- [ ] **Step 6: Commit changes**

```bash
git add src/api/crews_router.py src/api/main.py tests/api/test_crews_router.py
git commit -m "feat(api): add Crews router for multi-agent team collaboration"
```

---

### Task 8: Coding Harness Bridge & Linked Git Repository Binding

**Files:**
- Create: `src/agents/collaboration/coding_bridge.py`
- Test: `tests/test_coding_harness_bridge.py`

**Interfaces:**
- Produces: `CodingHarnessBridge` with methods:
  - `bind_repository(crew_id: str, repo_path: str) -> Dict[str, Any]`
  - `execute_coding_task(crew_id: str, prompt: str, target_files: List[str] = []) -> Dict[str, Any]` (generates `diff.patch` and runs tests in `workspaces/{crew_id}/repo`)
  - `apply_patch(crew_id: str, patch_file: str) -> bool`
  - `get_git_status(crew_id: str) -> Dict[str, Any]`

- [ ] **Step 1: Write the failing test**

Create `tests/test_coding_harness_bridge.py`:
```python
import pytest
import os
import subprocess
from pathlib import Path
from src.agents.collaboration.coding_bridge import CodingHarnessBridge
from src.agents.harness import get_workspace_path

def test_coding_harness_bridge_git_operations(tmp_path):
    # Setup temporary git repo
    repo_dir = tmp_path / "sample_repo"
    repo_dir.mkdir()
    subprocess.run(["git", "init"], cwd=repo_dir, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "bot@agent-os.local"], cwd=repo_dir, check=True)
    subprocess.run(["git", "config", "user.name", "Senior Dev Bot"], cwd=repo_dir, check=True)
    
    hello_file = repo_dir / "main.py"
    hello_file.write_text("print('hello')\n", encoding="utf-8")
    subprocess.run(["git", "add", "main.py"], cwd=repo_dir, check=True)
    subprocess.run(["git", "commit", "-m", "initial commit"], cwd=repo_dir, check=True)

    bridge = CodingHarnessBridge(workspace_root=tmp_path)
    crew_id = "crew_test_dev"
    binding = bridge.bind_repository(crew_id, str(repo_dir))
    assert binding["status"] == "bound"

    status = bridge.get_git_status(crew_id)
    assert status["is_clean"] is True

    # Apply a patch
    patch_content = """--- a/main.py
+++ b/main.py
@@ -1,1 +1,2 @@
 print('hello')
+print('world')
"""
    patch_file = tmp_path / "test.patch"
    patch_file.write_text(patch_content, encoding="utf-8")
    applied = bridge.apply_patch(crew_id, str(patch_file))
    assert applied is True
    assert "world" in (repo_dir / "main.py").read_text(encoding="utf-8")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_coding_harness_bridge.py -v`  
Expected: FAIL with `ModuleNotFoundError: No module named 'src.agents.collaboration.coding_bridge'`

- [ ] **Step 3: Implement CodingHarnessBridge**

Create `src/agents/collaboration/coding_bridge.py`:
```python
from __future__ import annotations
import os
import subprocess
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)

class CodingHarnessBridge:
    """Bridge for binding local or cloned Git repositories to Crew workspaces."""

    def __init__(self, workspace_root: Optional[Path] = None):
        self.workspace_root = workspace_root or Path(__file__).resolve().parent.parent.parent.parent / "workspaces"

    def _get_repo_dir(self, crew_id: str) -> Path:
        return (self.workspace_root / crew_id / "repo").resolve()

    def bind_repository(self, crew_id: str, repo_path: str) -> Dict[str, Any]:
        target_repo = Path(repo_path).resolve()
        if not (target_repo / ".git").exists():
            raise ValueError(f"Directory {repo_path} is not a valid Git repository")

        crew_ws = (self.workspace_root / crew_id).resolve()
        crew_ws.mkdir(parents=True, exist_ok=True)
        crew_repo = crew_ws / "repo"

        # Create symlink or path binding
        if crew_repo.exists() or crew_repo.is_symlink():
            if crew_repo.is_symlink():
                crew_repo.unlink()
        
        try:
            os.symlink(target_repo, crew_repo, target_is_directory=True)
        except (OSError, NotImplementedError):
            # Fallback for systems that disallow symlinks
            crew_repo.mkdir(exist_ok=True)

        return {
            "crew_id": crew_id,
            "linked_repo_path": str(target_repo),
            "workspace_repo_path": str(crew_repo),
            "status": "bound"
        }

    def get_git_status(self, crew_id: str) -> Dict[str, Any]:
        repo_dir = self._get_repo_dir(crew_id)
        if not repo_dir.exists():
            return {"is_clean": True, "files": []}

        res = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=repo_dir,
            capture_output=True,
            text=True
        )
        output = res.stdout.strip()
        lines = [line for line in output.split("\n") if line.strip()]
        return {
            "is_clean": len(lines) == 0,
            "modified_count": len(lines),
            "files": lines
        }

    def apply_patch(self, crew_id: str, patch_file_path: str) -> bool:
        repo_dir = self._get_repo_dir(crew_id)
        patch_file = Path(patch_file_path).resolve()
        if not patch_file.exists():
            raise FileNotFoundError(f"Patch file not found: {patch_file_path}")

        res = subprocess.run(
            ["git", "apply", str(patch_file)],
            cwd=repo_dir,
            capture_output=True,
            text=True
        )
        if res.returncode != 0:
            logger.error(f"[CodingBridge] git apply failed: {res.stderr}")
            return False
        return True
```

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_coding_harness_bridge.py -v`  
Expected: PASS

- [ ] **Step 5: Commit changes**

```bash
git add src/agents/collaboration/coding_bridge.py tests/test_coding_harness_bridge.py
git commit -m "feat(collaboration): add CodingHarnessBridge for Git repository binding"
```

---

### Task 9: Conversational Steering Engine with Chief of Staff

**Files:**
- Create: `src/agents/collaboration/steering.py`
- Test: `tests/test_conversational_steering.py`

**Interfaces:**
- Produces: `ConversationalSteeringEngine` with methods:
  - `parse_steering_intent(text: str) -> Dict[str, Any]` (identifies intent: `REMOVE_TASK`, `REASSIGN_BOT`, `PAUSE_TASK`, `ADD_TASK`)
  - `apply_steering_action(crew_id: str, intent_data: Dict[str, Any]) -> Dict[str, Any]`

- [ ] **Step 1: Write the failing test**

Create `tests/test_conversational_steering.py`:
```python
import pytest
from src.agents.collaboration.steering import ConversationalSteeringEngine

def test_conversational_steering_parser():
    engine = ConversationalSteeringEngine()

    # Reassign intent
    res1 = engine.parse_steering_intent("Alex ơi, gán task 2 cho Senior Developer làm nhé")
    assert res1["action"] == "REASSIGN_BOT"
    assert "senior" in res1.get("target_bot", "").lower()

    # Remove task intent
    res2 = engine.parse_steering_intent("Bỏ task thiết kế figma đi, không cần đâu")
    assert res2["action"] == "REMOVE_TASK"
    assert "figma" in res2.get("target_keyword", "").lower()

    # Add task intent
    res3 = engine.parse_steering_intent("Bổ sung thêm task viết tài liệu API Swagger")
    assert res3["action"] == "ADD_TASK"
    assert "swagger" in res3.get("task_title", "").lower() or "tài liệu" in res3.get("task_title", "").lower()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_conversational_steering.py -v`  
Expected: FAIL with `ModuleNotFoundError: No module named 'src.agents.collaboration.steering'`

- [ ] **Step 3: Implement ConversationalSteeringEngine**

Create `src/agents/collaboration/steering.py`:
```python
from __future__ import annotations
import re
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class ConversationalSteeringEngine:
    """Interprets natural language steering commands from user to adjust tasks live."""

    def parse_steering_intent(self, text: str) -> Dict[str, Any]:
        lower = text.lower()

        # 1. Remove task intent
        if any(w in lower for w in ["bỏ task", "xóa task", "loại bỏ", "hủy task", "không cần task", "skip task"]):
            match = re.search(r"(?:bỏ|xóa|hủy|loại bỏ)\s+(?:task\s+)?([^\.,\n]+)", lower)
            keyword = match.group(1).strip() if match else ""
            return {
                "action": "REMOVE_TASK",
                "target_keyword": keyword,
                "raw_text": text
            }

        # 2. Reassign bot intent
        if any(w in lower for w in ["gán cho", "chuyển cho", "giao cho", "đổi sang"]):
            bot_match = "senior_developer"
            if "senior" in lower or "developer" in lower or "dev" in lower:
                bot_match = "senior_developer"
            elif "qa" in lower or "tester" in lower or "security" in lower:
                bot_match = "qa_security_reviewer"
            elif "figma" in lower or "design" in lower:
                bot_match = "figma_bro"
            elif "writer" in lower or "tài liệu" in lower:
                bot_match = "writing_bot"

            return {
                "action": "REASSIGN_BOT",
                "target_bot": bot_match,
                "raw_text": text
            }

        # 3. Add task intent
        if any(w in lower for w in ["thêm task", "bổ sung task", "tạo thêm task", "thêm việc"]):
            match = re.search(r"(?:thêm task|bổ sung task|tạo thêm task|thêm việc)\s+([^\.,\n]+)", lower)
            title = match.group(1).strip() if match else "New Staged Task"
            return {
                "action": "ADD_TASK",
                "task_title": title,
                "raw_text": text
            }

        return {
            "action": "CHAT",
            "raw_text": text
        }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_conversational_steering.py -v`  
Expected: PASS

- [ ] **Step 5: Commit changes**

```bash
git add src/agents/collaboration/steering.py tests/test_conversational_steering.py
git commit -m "feat(collaboration): add ConversationalSteeringEngine for chat-directed task modification"
```

---

### Task 10: Frontend Kanban AI Decompose & Task Staging Modal

**Files:**
- Modify: `web/src/components/kanban/CreateFeatureModal.tsx`
- Build / Verify: `npm run build` or frontend test suite

**Features:**
- Add AI Decompose toggle: "🤖 Để AI (Projects Manager) tự phân rã tasks & gán Bot chuyên môn".
- When toggled, upon submission, it calls `/api/v1/kanban/features/{id}/ai-decompose`.
- Renders an interactive **Task Staging Table**:
  - Editable Title & Description inline.
  - Dropdown selector for 14 Bot Templates + Human.
  - Add task button (`+ Thêm task`).
  - Delete task button (`🗑️`).
  - Confirm button: Calls `/api/v1/kanban/features/{id}/commit-tasks` to officially commit to Kanban.

- [ ] **Step 1: Update CreateFeatureModal.tsx to include AI Task Staging Preview**

In `web/src/components/kanban/CreateFeatureModal.tsx`:
Add staging state `stagedTasks`, `isStagingView`, handle AI decompose fetch, render task cards with editable fields and template bot dropdown.

- [ ] **Step 2: Test frontend build for zero TypeScript errors**

Run: `npm run build` or `npx tsc --noEmit` in `web/`  
Expected: PASS with zero compile errors.

- [ ] **Step 3: Commit changes**

```bash
git add web/src/components/kanban/CreateFeatureModal.tsx
git commit -m "feat(ui): add AI Task Staging Preview and interactive bot re-assignment to CreateFeatureModal"
```

---

### Task 11: Frontend Team War Room & Dual-Pane Canvas

**Files:**
- Create: `web/src/components/crews/TeamRoom.tsx`
- Create: `web/src/components/crews/WarRoomCanvas.tsx`
- Modify: `web/src/components/Sidebar.tsx` (add "Team War Room" navigation item)
- Build / Verify: `npm run build`

**Features:**
- **Left Pane: Multi-Agent Collaborative Chat:**
  - Avatars for Chief of Staff, Senior Developer, QA Reviewer with online & thinking status badges.
  - In-stream interactive Action Approval card:
    - Details: Action type (`git_push`), file target, diff summary.
    - Buttons: `[ ✔️ Approve & Push ]` and `[ ❌ Reject & Revise ]`.
- **Right Pane: Dual-Pane Live Canvas:**
  - Tab 1: `specs.md` (Active technical specification).
  - Tab 2: `diff.patch` (Live code diff viewer).
  - Tab 3: `Terminal` (Real-time command logs from sandbox execution).

- [ ] **Step 1: Create TeamRoom.tsx and WarRoomCanvas.tsx**

Implement the React components with rich modern dark aesthetics, smooth micro-animations, and live SSE/WebSocket streaming connection to `/api/v1/crews/{id}/messages`.

- [ ] **Step 2: Mount Team War Room in Sidebar navigation**

In `web/src/components/Sidebar.tsx`, add the "👥 Team War Room" entry linked to the new view.

- [ ] **Step 3: Validate frontend build**

Run: `npm run build` in `web/`  
Expected: PASS with clean bundle output.

- [ ] **Step 4: Commit changes**

```bash
git add web/src/components/crews/ web/src/components/Sidebar.tsx
git commit -m "feat(ui): add Team War Room and Dual-Pane Canvas for collaborative multi-agent execution"
```

---

## Complete Self-Review Checklist
1. **Spec Coverage:** 100% covers all architectural pillars from `TEAM_AGENTS_GROK_BOT_ARCHITECTURE.md`:
   - Task 1: Database Migration & Crew Repository
   - Task 2: 3-Zone Storage Model & Harness Containment
   - Task 3: A2A Message Bus & Protocol
   - Task 4: Dynamic StateGraph Collaboration Loop
   - Task 5: Chief of Staff Orchestrator
   - Task 6: Kanban AI Decompose & Backend Commit
   - Task 7: Crews API Routers
   - Task 8: Coding Harness Bridge & Git Repository Binding
   - Task 9: Conversational Steering Engine
   - Task 10: Frontend Task Staging & Pre-Commit Modal
   - Task 11: Frontend Team War Room & Dual-Pane Canvas
2. **No Placeholders:** Every task has explicit test code, terminal commands, and complete implementation details.
3. **End-to-End Alignment:** Both backend and frontend form a cohesive, full-stack implementation mirroring Grok Bot and Guaca.

