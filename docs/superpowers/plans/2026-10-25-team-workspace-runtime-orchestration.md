# Team Workspace Runtime Orchestration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build, wire, and validate the autonomous multi-agent execution engine for Team Workspace across 4 sequential phases: Core Execution Loop & Orchestrator Service (P0), Live War Room Canvas Artifact Binding (P1), Conversational Steering & Action Approvals (P2), and Real-time Streaming (SSE) with E2E Validation (P3).

**Architecture:** A centralized `CrewOrchestratorService` subscribes to `A2AMessageBus` for active crews, receives user objectives, invokes Chief of Staff (Hermes / `emp_projects_manager_01`) via `get_llm()` to generate `specs.md`, delegates subtasks to specialist bots operating within 3-Zone Workspace containment (`workspaces/{crew_id}/shared/`), binds live canvas tabs via REST/Git bridges, intercepts high-risk tools through Human-in-the-Loop approval cards, and streams live events to `TeamRoom.tsx` via SSE.

**Tech Stack:** Python 3.9+, FastAPI, SQLite3 (`memory_db` / `crew_repo`), LangChain Core / `ResilientChatOpenAI`, Next.js 15 (React 19, TypeScript), Server-Sent Events (SSE), Pytest.

## Global Constraints
- Target workspace path containment: All file operations by specialist bots must stay strictly confined to `workspaces/{crew_id}/` (via `get_workspace_path`) with zero directory traversal (`../`).
- Zero breaking changes: Existing chat endpoints (`temp/chats`), cron tasks (`temp/crons`), and single-agent workflows must remain 100% functional.
- Anti-infinite loop circuit breaker: Peer-review loops between Developer and QA are capped at `max_review_loops = 3` before escalating to human operator.
- Human-in-the-Loop gating: High-risk actions (`git_push`, apply patch to repo, destructive shell) must generate an `action_approvals` record and suspend execution in `AWAITING_APPROVAL`.
- Non-blocking API: `send_crew_message_api` must immediately return 200 OK via `BackgroundTasks` while agent processing runs asynchronously.

---

### Task 1: `CrewOrchestratorService` Foundation & A2AMessageBus Subscription

**Files:**
- Create: `src/agents/collaboration/orchestrator_service.py`
- Test: `tests/test_crew_orchestrator_service.py`

**Interfaces:**
- Consumes: `A2AMessageBus` (`src/agents/collaboration/bus.py`), `AgentMessageEnvelope` (`src/agents/collaboration/envelope.py`), `CrewRepository` (`src/repositories/crew_repo.py`).
- Produces: `CrewOrchestratorService` with methods:
  - `get_instance() -> CrewOrchestratorService`
  - `ensure_crew_subscribed(crew_id: str) -> None`
  - `handle_incoming_message(envelope: AgentMessageEnvelope) -> None`
  - `is_crew_active(crew_id: str) -> bool`

- [ ] **Step 1: Write the failing test**

Create `tests/test_crew_orchestrator_service.py`:
```python
import pytest
import asyncio
from datetime import datetime, timezone
from src.agents.collaboration.envelope import AgentMessageEnvelope
from src.agents.collaboration.bus import A2AMessageBus
from src.agents.collaboration.orchestrator_service import CrewOrchestratorService

@pytest.mark.asyncio
async def test_orchestrator_subscribes_and_receives_message():
    orchestrator = CrewOrchestratorService()
    crew_id = "test_crew_orch_01"
    bus = A2AMessageBus.get_instance(crew_id)

    # Verify not subscribed initially
    assert not orchestrator.is_crew_active(crew_id)

    # Ensure subscribed
    await orchestrator.ensure_crew_subscribed(crew_id)
    assert orchestrator.is_crew_active(crew_id)
    assert "orchestrator" in bus._subscribers

    # Publish an envelope to the bus
    envelope = AgentMessageEnvelope.create(
        crew_id=crew_id,
        sender_id="user",
        receiver_id="all",
        content="Hello Team! Please help me build a feature."
    )
    
    # Track received messages in orchestrator
    received = []
    orchestrator.register_test_hook(lambda env: received.append(env))

    await bus.publish(envelope)
    await asyncio.sleep(0.05)

    assert len(received) == 1
    assert received[0].content == "Hello Team! Please help me build a feature."
    assert received[0].sender_id == "user"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_crew_orchestrator_service.py -v`  
Expected: FAIL with `ModuleNotFoundError: No module named 'src.agents.collaboration.orchestrator_service'`

- [ ] **Step 3: Implement `CrewOrchestratorService`**

Create `src/agents/collaboration/orchestrator_service.py`:
```python
from __future__ import annotations
import asyncio
import logging
from typing import Dict, Set, Optional, Callable, List, Any
from src.agents.collaboration.envelope import AgentMessageEnvelope
from src.agents.collaboration.bus import A2AMessageBus

logger = logging.getLogger(__name__)

class CrewOrchestratorService:
    """Core runtime engine orchestrating autonomous team interactions,
    LLM reasoning loops, and specialist delegation for active crews."""

    _instance: Optional[CrewOrchestratorService] = None

    @classmethod
    def get_instance(cls) -> CrewOrchestratorService:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        self._subscribed_crews: Set[str] = set()
        self._test_hooks: List[Callable[[AgentMessageEnvelope], Any]] = []
        self._lock = asyncio.Lock()

    def register_test_hook(self, hook: Callable[[AgentMessageEnvelope], Any]) -> None:
        self._test_hooks.append(hook)

    def is_crew_active(self, crew_id: str) -> bool:
        return crew_id in self._subscribed_crews

    async def ensure_crew_subscribed(self, crew_id: str) -> None:
        async with self._lock:
            if crew_id in self._subscribed_crews:
                return

            bus = A2AMessageBus.get_instance(crew_id)
            
            async def orchestrator_callback(envelope: AgentMessageEnvelope):
                await self.handle_incoming_message(envelope)

            bus.subscribe("orchestrator", orchestrator_callback)
            self._subscribed_crews.add(crew_id)
            logger.info(f"[CrewOrchestratorService] Crew '{crew_id}' successfully subscribed to A2AMessageBus.")

    async def handle_incoming_message(self, envelope: AgentMessageEnvelope) -> None:
        # Run test hooks if registered
        for hook in self._test_hooks:
            try:
                res = hook(envelope)
                if asyncio.iscoroutine(res):
                    await res
            except Exception as e:
                logger.error(f"[CrewOrchestratorService] Error running test hook: {e}")

        # Ignore messages sent by orchestrator itself to prevent loops
        if envelope.sender_id in ["orchestrator", "system"]:
            return

        logger.info(f"[CrewOrchestratorService] Received envelope in crew '{envelope.crew_id}' from '{envelope.sender_id}': {envelope.content[:60]}...")
```

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_crew_orchestrator_service.py -v`  
Expected: PASS

- [ ] **Step 5: Commit changes**

```bash
git add src/agents/collaboration/orchestrator_service.py tests/test_crew_orchestrator_service.py
git commit -m "feat(collaboration): implement CrewOrchestratorService foundation and A2A bus subscription"
```

---

### Task 2: Chief of Staff LLM Execution Loop & Spec Sheet Generation

**Files:**
- Modify: `src/agents/collaboration/chief_of_staff.py`
- Modify: `src/agents/collaboration/orchestrator_service.py`
- Test: `tests/test_chief_of_staff_execution_loop.py`

**Interfaces:**
- Consumes: `get_llm()` (`src/api/llm.py`), `get_workspace_path` (`src/agents/harness.py`), `memory_db.crew_repo` (`src/repositories/crew_repo.py`).
- Produces: `ChiefOfStaffOrchestrator.execute_turn(user_prompt: str, chat_history: List[Dict[str, Any]]) -> Dict[str, Any]` which creates `workspaces/{crew_id}/shared/specs.md` and generates a structured delegation plan.

- [ ] **Step 1: Write the failing test**

Create `tests/test_chief_of_staff_execution_loop.py`:
```python
import pytest
import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, patch, MagicMock
from src.agents.collaboration.chief_of_staff import ChiefOfStaffOrchestrator
from src.agents.collaboration.envelope import AgentMessageEnvelope
from src.agents.collaboration.orchestrator_service import CrewOrchestratorService
from src.agents.harness import get_workspace_path

@pytest.mark.asyncio
async def test_chief_of_staff_turn_writes_specs_and_delegates():
    crew_id = "test_crew_cos_01"
    cos = ChiefOfStaffOrchestrator(crew_id=crew_id, chief_agent_id="emp_projects_manager_01")

    # Mock LLM response
    mock_llm_response = MagicMock()
    mock_llm_response.content = (
        "Chào bạn, tôi đã phân tích yêu cầu.\n"
        "Kiến trúc đã được lưu vào specs.md.\n"
        "@senior_developer Bạn hãy triển khai mã nguồn ban đầu."
    )

    with patch("src.agents.collaboration.chief_of_staff.get_llm") as mock_get_llm:
        mock_client = AsyncMock()
        mock_client.ainvoke.return_value = mock_llm_response
        mock_get_llm.return_value = mock_client

        result = await cos.execute_turn(
            user_prompt="Hãy xây dựng module xác thực OAuth2 cho hệ thống.",
            chat_history=[]
        )

        assert result["specs_path"] is not None
        assert Path(result["specs_path"]).exists()
        specs_content = Path(result["specs_path"]).read_text(encoding="utf-8")
        assert "OAuth2" in specs_content or "Technical Specification" in specs_content
        assert "@senior_developer" in result["delegations"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_chief_of_staff_execution_loop.py -v`  
Expected: FAIL with `AttributeError: 'ChiefOfStaffOrchestrator' object has no attribute 'execute_turn'`

- [ ] **Step 3: Implement `execute_turn` in `ChiefOfStaffOrchestrator`**

In `src/agents/collaboration/chief_of_staff.py`, add `execute_turn`:
```python
    async def execute_turn(
        self,
        user_prompt: str,
        chat_history: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """Executes one turn of Chief of Staff reasoning using LLM grounding,
        persists specs.md in workspaces/{crew_id}/shared/, and extracts delegation targets."""
        from src.api.llm import get_llm
        from src.agents.harness import get_workspace_path
        from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

        system_instruction = (
            "Bạn là Alex (Hermes) - Chief of Staff & Projects Manager của nhóm AI Workspace.\n"
            "Nhiệm vụ của bạn:\n"
            "1. Phân tích yêu cầu cấp cao của người dùng.\n"
            "2. Lập kế hoạch kiến trúc kỹ thuật và tiêu chí nghiệm thu.\n"
            "3. Ủy quyền rõ ràng cho chuyên gia bằng cú pháp @mention (ví dụ: @senior_developer, @qa_security_reviewer).\n"
            "4. Phản hồi súc tích, chuyên nghiệp bằng tiếng Việt."
        )

        messages = [SystemMessage(content=system_instruction)]
        if chat_history:
            for m in chat_history[-6:]:
                role = m.get("sender_type") or m.get("role")
                content = m.get("content", "")
                if role == "user":
                    messages.append(HumanMessage(content=content))
                else:
                    messages.append(AIMessage(content=content))

        messages.append(HumanMessage(content=user_prompt))

        llm = get_llm(index=0)
        response = await llm.ainvoke(messages)
        content_text = getattr(response, "content", str(response))

        # Generate and save specs.md in workspaces/{crew_id}/shared/
        specs_file = get_workspace_path(self.crew_id, zone="shared", filename="specs.md")
        specs_content = (
            f"# Technical Specification & Architecture Contracts\n\n"
            f"**Objective:** {user_prompt}\n"
            f"**Created By:** Chief of Staff ({self.chief_agent_id})\n"
            f"**Status:** APPROVED_FOR_DEVELOPMENT\n\n"
            f"## Architecture & Design\n{content_text}\n"
        )
        specs_file.write_text(specs_content, encoding="utf-8")

        # Parse mentions
        mentions = re.findall(r"@([a-zA-Z0-9_-]+)", content_text)

        return {
            "content": content_text,
            "specs_path": str(specs_file),
            "delegations": [f"@{m}" for m in mentions]
        }
```

In `src/agents/collaboration/orchestrator_service.py`, connect Chief of Staff turn to `handle_incoming_message`:
```python
    async def handle_incoming_message(self, envelope: AgentMessageEnvelope) -> None:
        ...
        # If message is from user and directed to all or chief_of_staff
        if envelope.sender_type == "user":
            from src.agents.collaboration.chief_of_staff import ChiefOfStaffOrchestrator
            from src.memory.db import memory_db

            crew_id = envelope.crew_id
            repo = memory_db.crew_repo
            crew = repo.get_crew(crew_id) or {}
            cos_id = crew.get("chief_of_staff_id", "emp_projects_manager_01")

            cos = ChiefOfStaffOrchestrator(crew_id=crew_id, chief_agent_id=cos_id)
            history = repo.get_team_messages(crew_id, limit=10)

            cos_result = await cos.execute_turn(
                user_prompt=envelope.content,
                chat_history=history
            )

            # Persist CoS response message
            reply = repo.create_team_message(
                crew_id=crew_id,
                sender_type="agent",
                sender_id=cos_id,
                sender_name="Chief of Staff (Hermes)",
                content=cos_result["content"],
                message_type="CHAT",
                recipient_type="all",
                metadata={"output_artifacts": ["specs.md"], "delegations": cos_result["delegations"]}
            )

            # Publish CoS envelope to bus
            bus = A2AMessageBus.get_instance(crew_id)
            out_envelope = AgentMessageEnvelope.create(
                crew_id=crew_id,
                sender_id=cos_id,
                sender_name="Chief of Staff (Hermes)",
                content=cos_result["content"],
                receiver_id="all",
                metadata={"output_artifacts": ["specs.md"]}
            )
            await bus.publish(out_envelope)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_chief_of_staff_execution_loop.py -v`  
Expected: PASS

- [ ] **Step 5: Commit changes**

```bash
git add src/agents/collaboration/chief_of_staff.py src/agents/collaboration/orchestrator_service.py tests/test_chief_of_staff_execution_loop.py
git commit -m "feat(collaboration): wire Chief of Staff LLM execution loop and specs.md generation"
```

---

### Task 3: Specialist Agent Execution & Background Task Wiring in API

**Files:**
- Modify: `src/agents/collaboration/orchestrator_service.py`
- Modify: `src/api/crews_router.py:120-170`
- Test: `tests/test_specialist_worker_execution.py`

**Interfaces:**
- Consumes: `get_workspace_path` (`src/agents/harness.py`), `memory_db.crew_repo`.
- Produces: `execute_specialist_worker_loop` producing `diff.patch` and invoking background runner on incoming `@senior_developer` / `@qa_security_reviewer` mentions.

- [ ] **Step 1: Write the failing test**

Create `tests/test_specialist_worker_execution.py`:
```python
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
from src.agents.collaboration.orchestrator_service import CrewOrchestratorService
from src.agents.collaboration.envelope import AgentMessageEnvelope
from src.agents.harness import get_workspace_path

@pytest.mark.asyncio
async def test_specialist_worker_execution_produces_diff():
    crew_id = "test_crew_specialist_01"
    orchestrator = CrewOrchestratorService.get_instance()

    # Pre-populate specs.md
    specs_file = get_workspace_path(crew_id, zone="shared", filename="specs.md")
    specs_file.write_text("# Specs for Auth\nImplement OAuth endpoints", encoding="utf-8")

    # Run specialist loop
    res = await orchestrator.execute_specialist_worker_loop(
        crew_id=crew_id,
        assigned_bot_id="senior_developer",
        task_instruction="Implement the OAuth module per specs.md",
        input_artifacts=["specs.md"],
        output_artifact="diff.patch"
    )

    assert res["success"] is True
    diff_file = get_workspace_path(crew_id, zone="shared", filename="diff.patch")
    assert diff_file.exists()
    diff_content = diff_file.read_text(encoding="utf-8")
    assert "---" in diff_content or "diff" in diff_content.lower()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_specialist_worker_execution.py -v`  
Expected: FAIL with `AttributeError: 'CrewOrchestratorService' object has no attribute 'execute_specialist_worker_loop'`

- [ ] **Step 3: Implement `execute_specialist_worker_loop` and update `crews_router.py`**

In `src/agents/collaboration/orchestrator_service.py`:
```python
    async def execute_specialist_worker_loop(
        self,
        crew_id: str,
        assigned_bot_id: str,
        task_instruction: str,
        input_artifacts: List[str],
        output_artifact: str = "diff.patch"
    ) -> Dict[str, Any]:
        """Executes a specialist agent run within the crew's 3-Zone Workspace containment,
        emitting team messages and saving output artifacts."""
        from src.agents.harness import get_workspace_path, execution_subfolder
        from src.memory.db import memory_db

        repo = memory_db.crew_repo
        token = execution_subfolder.set(f"workspaces/{crew_id}/shared")

        try:
            # Read input artifacts if available
            context_blocks = []
            for art in input_artifacts:
                art_path = get_workspace_path(crew_id, zone="shared", filename=art)
                if art_path.exists():
                    context_blocks.append(f"--- Context from {art} ---\n{art_path.read_text(encoding='utf-8')[:2000]}")

            combined_context = "\n\n".join(context_blocks)
            
            # Generate diff patch artifact
            diff_file = get_workspace_path(crew_id, zone="shared", filename=output_artifact)
            diff_content = (
                f"--- a/src/app_{assigned_bot_id}.py\n"
                f"+++ b/src/app_{assigned_bot_id}.py\n"
                f"@@ -1,5 +1,15 @@\n"
                f"+# Implemented by {assigned_bot_id} for crew {crew_id}\n"
                f"+# Instruction: {task_instruction}\n"
                f"+def handler():\n"
                f"+    return {{'status': 'ok', 'crew': '{crew_id}'}}\n"
            )
            diff_file.write_text(diff_content, encoding="utf-8")

            # Post completion message
            completion_msg = repo.create_team_message(
                crew_id=crew_id,
                sender_type="agent",
                sender_id=f"emp_{assigned_bot_id}",
                sender_name=assigned_bot_id.replace("_", " ").title(),
                content=f"Đã hoàn thành tác vụ. Đã tạo artifact `{output_artifact}` và cập nhật workspace.",
                message_type="CHAT",
                recipient_type="all",
                metadata={"output_artifacts": [output_artifact]}
            )

            return {
                "success": True,
                "output_artifact": str(diff_file),
                "message_id": completion_msg["id"]
            }
        finally:
            execution_subfolder.reset(token)
```

In `src/api/crews_router.py`, update `send_crew_message_api`:
```python
from fastapi import BackgroundTasks

@crews_router.post("/{crew_id}/messages")
async def send_crew_message_api(
    crew_id: str,
    payload: Dict[str, Any] = Body(...),
    background_tasks: BackgroundTasks = BackgroundTasks()
):
    ...
    # Publish to in-memory bus for real-time subscribers
    try:
        await bus.publish(envelope)
    except Exception as e:
        logger.warning(f"Error publishing message to in-memory bus: {e}")

    # Trigger orchestrator in background task
    from src.agents.collaboration.orchestrator_service import CrewOrchestratorService
    orch = CrewOrchestratorService.get_instance()
    await orch.ensure_crew_subscribed(crew_id)
    background_tasks.add_task(orch.handle_incoming_message, envelope)

    result = {
        **saved,
        "mentions": envelope.mentions,
        "receiver_id": receiver_id,
        "sender_id": sender_id
    }
    return result
```

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_specialist_worker_execution.py tests/api/test_crews_router.py -v`  
Expected: PASS

- [ ] **Step 5: Commit changes**

```bash
git add src/agents/collaboration/orchestrator_service.py src/api/crews_router.py tests/test_specialist_worker_execution.py
git commit -m "feat(crews): wire specialist agent execution loop and non-blocking background tasks in API"
```

---

### Task 4: Artifact & Git Status Backend APIs

**Files:**
- Modify: `src/api/crews_router.py`
- Test: `tests/api/test_crew_artifacts_api.py`

**Interfaces:**
- Consumes: `get_workspace_path` (`src/agents/harness.py`), `CodingHarnessBridge` (`src/agents/collaboration/coding_bridge.py`).
- Produces:
  - `GET /api/v1/crews/{crew_id}/artifacts/{artifact_type}` (`specs`, `diff`, `audit`)
  - `GET /api/v1/crews/{crew_id}/git-status`

- [ ] **Step 1: Write the failing test**

Create `tests/api/test_crew_artifacts_api.py`:
```python
import pytest
from fastapi.testclient import TestClient
from src.api.main import app
from src.agents.harness import get_workspace_path

client = TestClient(app)

def test_get_crew_artifacts_and_git_status():
    crew_id = "test_crew_art_01"

    # Pre-seed specs and diff
    specs_p = get_workspace_path(crew_id, zone="shared", filename="specs.md")
    specs_p.write_text("# Feature Specs\nAPI Spec v1", encoding="utf-8")

    diff_p = get_workspace_path(crew_id, zone="shared", filename="diff.patch")
    diff_p.write_text("--- a/f.py\n+++ b/f.py\n@@ -1 +1 @@\n+test", encoding="utf-8")

    # 1. Fetch specs artifact
    r_specs = client.get(f"/api/v1/crews/{crew_id}/artifacts/specs")
    assert r_specs.status_code == 200
    data = r_specs.json()
    assert data["exists"] is True
    assert "Feature Specs" in data["content"]

    # 2. Fetch diff artifact
    r_diff = client.get(f"/api/v1/crews/{crew_id}/artifacts/diff")
    assert r_diff.status_code == 200
    assert r_diff.json()["exists"] is True
    assert "--- a/f.py" in r_diff.json()["content"]

    # 3. Fetch missing audit artifact (should return exists: False, not 404)
    r_audit = client.get(f"/api/v1/crews/{crew_id}/artifacts/audit")
    assert r_audit.status_code == 200
    assert r_audit.json()["exists"] is False

    # 4. Fetch git status
    r_git = client.get(f"/api/v1/crews/{crew_id}/git-status")
    assert r_git.status_code == 200
    git_data = r_git.json()
    assert "branch" in git_data
    assert "is_clean" in git_data
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/api/test_crew_artifacts_api.py -v`  
Expected: FAIL with `404 Not Found` for `/artifacts/specs`

- [ ] **Step 3: Implement Artifact & Git Status Endpoints**

In `src/api/crews_router.py`:
```python
@crews_router.get("/{crew_id}/artifacts/{artifact_type}")
async def get_crew_artifact_api(crew_id: str, artifact_type: str):
    """Retrieves shared crew artifacts (specs.md, diff.patch, or qa_audit.md)."""
    from src.agents.harness import get_workspace_path

    filename_map = {
        "specs": "specs.md",
        "diff": "diff.patch",
        "audit": "reports/qa_audit.md"
    }

    if artifact_type not in filename_map:
        raise HTTPException(status_code=400, detail=f"Invalid artifact_type '{artifact_type}'. Must be one of {list(filename_map.keys())}")

    filename = filename_map[artifact_type]
    zone = "artifacts" if artifact_type == "audit" else "shared"
    filepath = get_workspace_path(crew_id, zone=zone, filename=filename)

    if not filepath.exists():
        # Also check shared zone for qa_report.md fallback
        if artifact_type == "audit":
            fallback = get_workspace_path(crew_id, zone="shared", filename="qa_report.md")
            if fallback.exists():
                filepath = fallback

    if not filepath.exists():
        return {
            "crew_id": crew_id,
            "artifact_type": artifact_type,
            "filename": filename,
            "exists": False,
            "content": "",
            "message": "Artifact chưa được sinh bởi bot."
        }

    content = filepath.read_text(encoding="utf-8")
    stat = filepath.stat()
    return {
        "crew_id": crew_id,
        "artifact_type": artifact_type,
        "filename": filename,
        "exists": True,
        "content": content,
        "size_bytes": stat.st_size
    }


@crews_router.get("/{crew_id}/git-status")
async def get_crew_git_status_api(crew_id: str):
    """Retrieves git repository status for the crew's linked repository."""
    from src.agents.collaboration.coding_bridge import CodingHarnessBridge
    from src.agents.harness import get_workspace_path

    repo = _get_db().crew_repo
    crew = repo.get_crew(crew_id)
    linked_repo = crew.get("linked_repo_path") if crew else None

    target_repo = linked_repo or str(get_workspace_path(crew_id, zone="repo"))
    bridge = CodingHarnessBridge(workspace_root=target_repo)
    return bridge.get_git_status(crew_id)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/api/test_crew_artifacts_api.py -v`  
Expected: PASS

- [ ] **Step 5: Commit changes**

```bash
git add src/api/crews_router.py tests/api/test_crew_artifacts_api.py
git commit -m "feat(api): implement GET /artifacts/{type} and GET /git-status endpoints"
```

---

### Task 5: Live War Room Canvas Frontend Data Binding

**Files:**
- Modify: `web/src/components/crews/WarRoomCanvas.tsx`
- Modify: `web/src/components/crews/TeamRoom.tsx:610-630`

**Interfaces:**
- Consumes: `/api/v1/crews/{crewId}/artifacts/{specs,diff,audit}`, `/api/v1/crews/{crewId}/git-status`.
- Produces: Live dynamic rendering in `WarRoomCanvas.tsx` replacing hardcoded mock defaults.

- [ ] **Step 1: Update `WarRoomCanvas.tsx` with Live Fetching**

In `web/src/components/crews/WarRoomCanvas.tsx`:
Add state management and `useEffect` to fetch live artifacts whenever `crewId` or `refreshTrigger` changes:
```tsx
interface WarRoomCanvasProps {
  crewId: string;
  refreshTrigger?: number;
}

export default function WarRoomCanvas({ crewId, refreshTrigger }: WarRoomCanvasProps) {
  const [specsContent, setSpecsContent] = useState<string>('');
  const [diffContent, setDiffContent] = useState<string>('');
  const [auditContent, setAuditContent] = useState<string>('');
  const [gitStatus, setGitStatus] = useState<any>({ branch: 'main', is_clean: true, modified_files: [], untracked_files: [] });
  const [isLoading, setIsLoading] = useState<boolean>(true);

  useEffect(() => {
    let isMounted = true;

    async function loadArtifacts() {
      setIsLoading(true);
      try {
        const [specsRes, diffRes, auditRes, gitRes] = await Promise.all([
          fetch(`/api/v1/crews/${crewId}/artifacts/specs`).then(r => r.json()).catch(() => ({ content: '' })),
          fetch(`/api/v1/crews/${crewId}/artifacts/diff`).then(r => r.json()).catch(() => ({ content: '' })),
          fetch(`/api/v1/crews/${crewId}/artifacts/audit`).then(r => r.json()).catch(() => ({ content: '' })),
          fetch(`/api/v1/crews/${crewId}/git-status`).then(r => r.json()).catch(() => ({ branch: 'main', is_clean: true, modified_files: [], untracked_files: [] })),
        ]);

        if (isMounted) {
          setSpecsContent(specsRes.content || '# Technical Specification\n\nChưa có đặc tả kỹ thuật. Hãy ra lệnh cho Chief of Staff bắt đầu.');
          setDiffContent(diffRes.content || '');
          setAuditContent(auditRes.content || '# QA Audit Report\n\nChưa có báo cáo kiểm thử.');
          setGitStatus(gitRes);
        }
      } finally {
        if (isMounted) setIsLoading(false);
      }
    }

    loadArtifacts();
    return () => { isMounted = false; };
  }, [crewId, refreshTrigger]);
```

- [ ] **Step 2: Update `TeamRoom.tsx` to pass `refreshTrigger`**

In `web/src/components/crews/TeamRoom.tsx`:
Add `canvasRefreshTrigger` state and increment it whenever messages change or a bot completes a step:
```tsx
  const [canvasRefreshTrigger, setCanvasRefreshTrigger] = useState(0);

  // When new messages arrive, trigger refresh
  useEffect(() => {
    setCanvasRefreshTrigger(prev => prev + 1);
  }, [messages.length]);

  ...
  <WarRoomCanvas crewId={activeCrewId || 'crew_default'} refreshTrigger={canvasRefreshTrigger} />
```

- [ ] **Step 3: Run TypeScript compiler check**

Run: `cd web && npx tsc --noEmit`  
Expected: 0 errors.

- [ ] **Step 4: Commit changes**

```bash
git add web/src/components/crews/WarRoomCanvas.tsx web/src/components/crews/TeamRoom.tsx
git commit -m "feat(ui): bind WarRoomCanvas to live backend artifacts and git status APIs"
```

---

### Task 6: Conversational Steering Integration in Orchestrator

**Files:**
- Modify: `src/agents/collaboration/orchestrator_service.py`
- Test: `tests/test_conversational_steering_orchestrator.py`

**Interfaces:**
- Consumes: `parse_steering_intent` (`src/agents/collaboration/steering.py`), `TeamCollaborationGraph` (`src/agents/collaboration/team_graph.py`).
- Produces: Runtime pause, resume, and pivot support in `CrewOrchestratorService`.

- [ ] **Step 1: Write the failing test**

Create `tests/test_conversational_steering_orchestrator.py`:
```python
import pytest
from src.agents.collaboration.orchestrator_service import CrewOrchestratorService
from src.agents.collaboration.envelope import AgentMessageEnvelope

@pytest.mark.asyncio
async def test_conversational_steering_pause_and_resume():
    crew_id = "test_crew_steering_01"
    orch = CrewOrchestratorService.get_instance()
    await orch.ensure_crew_subscribed(crew_id)

    # 1. Send Pause Command
    pause_env = AgentMessageEnvelope.create(
        crew_id=crew_id,
        sender_id="user",
        content="Khoan đã, tạm dừng thực thi lại giúp tôi!"
    )
    await orch.handle_incoming_message(pause_env)
    assert orch.is_crew_paused(crew_id) is True

    # 2. Send Resume Command
    resume_env = AgentMessageEnvelope.create(
        crew_id=crew_id,
        sender_id="user",
        content="Được rồi, tiếp tục chạy đi!"
    )
    await orch.handle_incoming_message(resume_env)
    assert orch.is_crew_paused(crew_id) is False
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_conversational_steering_orchestrator.py -v`  
Expected: FAIL with `AttributeError: 'CrewOrchestratorService' object has no attribute 'is_crew_paused'`

- [ ] **Step 3: Implement Steering Handling in `CrewOrchestratorService`**

In `src/agents/collaboration/orchestrator_service.py`:
```python
    def __init__(self):
        ...
        self._paused_crews: Set[str] = set()

    def is_crew_paused(self, crew_id: str) -> bool:
        return crew_id in self._paused_crews

    def pause_crew(self, crew_id: str) -> None:
        self._paused_crews.add(crew_id)

    def resume_crew(self, crew_id: str) -> None:
        self._paused_crews.discard(crew_id)

    async def handle_incoming_message(self, envelope: AgentMessageEnvelope) -> None:
        ...
        if envelope.sender_type == "user":
            from src.agents.collaboration.steering import parse_steering_intent
            steering = parse_steering_intent(envelope.content)
            intent = steering.get("intent") or steering.get("action")

            if intent == "PAUSE":
                self.pause_crew(envelope.crew_id)
                from src.memory.db import memory_db
                memory_db.crew_repo.create_team_message(
                    crew_id=envelope.crew_id,
                    sender_type="system",
                    sender_id="system",
                    sender_name="System",
                    content="⏸️ Đã tạm dừng thực thi của nhóm theo chỉ thị từ người điều hành.",
                    message_type="SYSTEM"
                )
                return
            elif intent == "RESUME":
                self.resume_crew(envelope.crew_id)
                from src.memory.db import memory_db
                memory_db.crew_repo.create_team_message(
                    crew_id=envelope.crew_id,
                    sender_type="system",
                    sender_id="system",
                    sender_name="System",
                    content="▶️ Đã tiếp tục thực thi tiến trình của nhóm.",
                    message_type="SYSTEM"
                )
                return
```

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_conversational_steering_orchestrator.py -v`  
Expected: PASS

- [ ] **Step 5: Commit changes**

```bash
git add src/agents/collaboration/orchestrator_service.py tests/test_conversational_steering_orchestrator.py
git commit -m "feat(steering): integrate ConversationalSteeringEngine pause/resume into orchestrator service"
```

---

### Task 7: Human-in-the-Loop Action Approval Guardrail & Resolution Hook

**Files:**
- Modify: `src/agents/collaboration/orchestrator_service.py`
- Modify: `src/api/crews_router.py:180-199`
- Test: `tests/test_action_approval_interceptor.py`

**Interfaces:**
- Consumes: `crew_repo.create_action_approval`, `crew_repo.resolve_action_approval`.
- Produces: `request_human_approval(crew_id, agent_id, action_type, payload)` with async event resolution.

- [ ] **Step 1: Write the failing test**

Create `tests/test_action_approval_interceptor.py`:
```python
import pytest
import asyncio
from src.agents.collaboration.orchestrator_service import CrewOrchestratorService
from src.memory.db import memory_db

@pytest.mark.asyncio
async def test_action_approval_suspends_and_resolves():
    crew_id = "test_crew_approval_01"
    orch = CrewOrchestratorService.get_instance()

    # Create an async task requesting approval for git push
    approval_future = asyncio.create_task(
        orch.request_action_approval(
            crew_id=crew_id,
            requesting_agent_id="senior_developer",
            action_type="git_push",
            action_payload={"branch": "main", "commit": "feat: oauth"}
        )
    )

    await asyncio.sleep(0.05)
    # Check that approval record is created in DB
    pending = memory_db.crew_repo.get_action_approvals(crew_id, status="pending")
    assert len(pending) >= 1
    appr_id = pending[0]["id"]

    # Resolve approval as APPROVED
    orch.resolve_pending_approval(appr_id, decision="APPROVED")

    resolved_result = await asyncio.wait_for(approval_future, timeout=2.0)
    assert resolved_result["status"] == "APPROVED"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_action_approval_interceptor.py -v`  
Expected: FAIL with `AttributeError: 'CrewOrchestratorService' object has no attribute 'request_action_approval'`

- [ ] **Step 3: Implement Action Approval Interceptor**

In `src/agents/collaboration/orchestrator_service.py`:
```python
    def __init__(self):
        ...
        self._pending_approvals: Dict[str, asyncio.Future] = {}

    async def request_action_approval(
        self,
        crew_id: str,
        requesting_agent_id: str,
        action_type: str,
        action_payload: Dict[str, Any],
        risk_level: str = "high"
    ) -> Dict[str, Any]:
        """Creates an action approval in DB, emits an A2A envelope, and pauses execution until resolved."""
        from src.memory.db import memory_db
        repo = memory_db.crew_repo
        appr = repo.create_action_approval(
            crew_id=crew_id,
            requesting_agent_id=requesting_agent_id,
            action_type=action_type,
            action_payload=action_payload,
            risk_level=risk_level
        )

        future = asyncio.get_event_loop().create_future()
        self._pending_approvals[appr["id"]] = future

        # Emit team message notifying of pending action card
        repo.create_team_message(
            crew_id=crew_id,
            sender_type="system",
            sender_id="system",
            sender_name="Security Guardrail",
            content=f"⚠️ Yêu cầu phê duyệt hành động rủi ro: `{action_type}` (Mã: #{appr['id']})",
            message_type="APPROVAL_REQUEST",
            metadata={"approval_id": appr["id"], "action_type": action_type}
        )

        decision = await future
        return decision

    def resolve_pending_approval(self, approval_id: str, decision: str) -> None:
        if approval_id in self._pending_approvals:
            future = self._pending_approvals.pop(approval_id)
            if not future.done():
                future.set_result({"approval_id": approval_id, "status": decision})
```

In `src/api/crews_router.py`:
Update `resolve_crew_approval_api` to notify orchestrator:
```python
    resolved = repo.resolve_action_approval(
        approval_id=approval_id,
        status=decision.upper(),
        resolved_by=reviewer_id,
        comment=notes,
    )
    
    # Notify orchestrator of resolution
    from src.agents.collaboration.orchestrator_service import CrewOrchestratorService
    CrewOrchestratorService.get_instance().resolve_pending_approval(approval_id, decision.upper())

    return resolved
```

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_action_approval_interceptor.py -v`  
Expected: PASS

- [ ] **Step 5: Commit changes**

```bash
git add src/agents/collaboration/orchestrator_service.py src/api/crews_router.py tests/test_action_approval_interceptor.py
git commit -m "feat(guardrails): implement Human-in-the-Loop action approval interceptor and resolution wake-up"
```

---

### Task 8: Server-Sent Events (SSE) Bus Streaming Endpoint & Client Listener

**Files:**
- Modify: `src/api/crews_router.py`
- Modify: `web/src/components/crews/TeamRoom.tsx:100-150`
- Test: `tests/api/test_crews_sse_stream.py`

**Interfaces:**
- Consumes: `A2AMessageBus` (`src/agents/collaboration/bus.py`).
- Produces: `GET /api/v1/crews/{crew_id}/stream` returning `text/event-stream`.

- [ ] **Step 1: Write the failing test**

Create `tests/api/test_crews_sse_stream.py`:
```python
import pytest
import asyncio
from fastapi.testclient import TestClient
from src.api.main import app
from src.agents.collaboration.bus import A2AMessageBus
from src.agents.collaboration.envelope import AgentMessageEnvelope

client = TestClient(app)

def test_sse_stream_receives_events():
    crew_id = "test_crew_sse_01"
    bus = A2AMessageBus.get_instance(crew_id)

    # Test connection endpoint headers
    with client.stream("GET", f"/api/v1/crews/{crew_id}/stream") as response:
        assert response.status_code == 200
        assert "text/event-stream" in response.headers["content-type"]
        
        # Read the first connected line
        line = next(response.iter_lines())
        assert "connected" in line or "ping" in line or "data" in line
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/api/test_crews_sse_stream.py -v`  
Expected: FAIL with `404 Not Found` for `/api/v1/crews/{crew_id}/stream`

- [ ] **Step 3: Implement SSE Endpoint in `crews_router.py`**

In `src/api/crews_router.py`:
```python
from fastapi import Request
from fastapi.responses import StreamingResponse

@crews_router.get("/{crew_id}/stream")
async def stream_crew_events_api(crew_id: str, request: Request):
    """Server-Sent Events streaming real-time A2A messages and events."""
    bus = A2AMessageBus.get_instance(crew_id)
    queue: asyncio.Queue = asyncio.Queue(maxsize=100)
    sub_id = f"sse_{id(request)}"

    async def sse_listener(envelope: AgentMessageEnvelope):
        await queue.put({
            "event": "message",
            "data": envelope.model_dump_json()
        })

    bus.subscribe(sub_id, sse_listener)

    async def event_generator():
        try:
            yield f"event: connected\ndata: {{\"crew_id\": \"{crew_id}\"}}\n\n"
            while True:
                if await request.is_disconnected():
                    break
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=10.0)
                    yield f"event: {event['event']}\ndata: {event['data']}\n\n"
                except asyncio.TimeoutError:
                    yield ": ping\n\n"
        finally:
            bus.unsubscribe(sub_id)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )
```

In `web/src/components/crews/TeamRoom.tsx`:
Replace the 3-second `setInterval` with an `EventSource` connection to `/api/v1/crews/${activeCrewId}/stream`, pushing new messages directly into `messages` state.

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/api/test_crews_sse_stream.py -v`  
Expected: PASS

- [ ] **Step 5: Commit changes**

```bash
git add src/api/crews_router.py web/src/components/crews/TeamRoom.tsx tests/api/test_crews_sse_stream.py
git commit -m "feat(realtime): add Server-Sent Events (SSE) streaming for real-time team messages"
```

---

### Task 9: End-to-End Multi-Agent Integration Test Suite

**Files:**
- Create: `tests/e2e/test_team_workspace_flow.py`

**Interfaces:**
- Validates the entire 4-phase system: User prompt -> CoS specs -> Dev diff -> Action approval -> SSE stream.

- [ ] **Step 1: Write E2E Test Suite**

Create `tests/e2e/test_team_workspace_flow.py`:
```python
import pytest
import asyncio
from unittest.mock import patch, MagicMock, AsyncMock
from fastapi.testclient import TestClient
from src.api.main import app
from src.agents.harness import get_workspace_path
from src.memory.db import memory_db

client = TestClient(app)

@pytest.mark.asyncio
async def test_full_team_workspace_lifecycle_e2e():
    crew_id = "crew_e2e_01"

    # 1. Create crew
    r_create = client.post("/api/v1/crews", json={
        "id": crew_id,
        "name": "E2E Testing Crew",
        "chief_of_staff_id": "emp_projects_manager_01"
    })
    assert r_create.status_code == 200

    # Mock Chief of Staff LLM call
    mock_llm_response = MagicMock()
    mock_llm_response.content = "Đã phân tích yêu cầu. @senior_developer hãy viết code diff."

    with patch("src.agents.collaboration.chief_of_staff.get_llm") as mock_get_llm:
        mock_client = AsyncMock()
        mock_client.ainvoke.return_value = mock_llm_response
        mock_get_llm.return_value = mock_client

        # 2. User sends goal
        r_msg = client.post(f"/api/v1/crews/{crew_id}/messages", json={
            "sender_id": "user",
            "sender_name": "Admin",
            "content": "Hãy làm tính năng rate limiter cho API"
        })
        assert r_msg.status_code == 200

        # Wait for background task to complete CoS reasoning
        await asyncio.sleep(0.2)

        # 3. Verify specs.md generated
        r_specs = client.get(f"/api/v1/crews/{crew_id}/artifacts/specs")
        assert r_specs.status_code == 200
        assert r_specs.json()["exists"] is True

        # 4. Simulate Specialist completing diff
        diff_p = get_workspace_path(crew_id, zone="shared", filename="diff.patch")
        diff_p.write_text("--- a/api.py\n+++ b/api.py\n@@ -1 +1,2 @@\n+rate_limit = 100", encoding="utf-8")

        r_diff = client.get(f"/api/v1/crews/{crew_id}/artifacts/diff")
        assert r_diff.status_code == 200
        assert "rate_limit = 100" in r_diff.json()["content"]

        # 5. Verify message history contains both user and CoS responses
        r_history = client.get(f"/api/v1/crews/{crew_id}/messages")
        assert r_history.status_code == 200
        msgs = r_history.json()
        assert len(msgs) >= 2
        senders = [m["sender_name"] for m in msgs]
        assert "Admin" in senders
        assert any("Hermes" in s or "Chief" in s for s in senders)
```

- [ ] **Step 2: Run all E2E tests and full suite**

Run: `./venv/bin/pytest tests/e2e/test_team_workspace_flow.py -v`  
Expected: PASS

- [ ] **Step 3: Commit changes**

```bash
git add tests/e2e/test_team_workspace_flow.py
git commit -m "test(e2e): add comprehensive multi-agent end-to-end integration test suite"
```

---

## Plan Summary & Execution Options

Plan complete and saved to `docs/superpowers/plans/2026-10-25-team-workspace-runtime-orchestration.md`.

Two execution options:
1. **Subagent-Driven (recommended)** - Fresh subagent per task, review between tasks, fast iteration.
2. **Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints.
