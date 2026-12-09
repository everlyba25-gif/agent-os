# Design Specification (v2.0): In-Project Laya System 1 & Universal Dynamic AI Decomposition

- **Date:** 2026-11-21
- **Status:** Approved for Implementation
- **Target Repository:** `agent-os`
- **Scope:** `packages/laya/`, `src/agents/`, `src/api/`, `web/`

---

## 1. Executive Summary & New Architectural Requirements

This specification extends the remediation plan to address two strict user mandates:
1. **Universal Generalization:** The intent routing and goal decomposition mechanisms must dynamically support **any squad created in the future**, not just the current squads.
2. **In-Project Self-Contained Laya:** The `laya` package is relocated directly into `packages/laya/` within the project root, severing all external dependencies on `/Users/dmhoang/laya` and ensuring 100% sandbox compatibility.

---

## 2. Component Specifications

### 2.1. In-Project Laya System 1 (`packages/laya/` & `src/agents/laya_engine.py`)
- Self-contained inside `agent-os/packages/laya/`.
- Installed via `./venv/bin/pip install -e ./packages/laya`.
- `LayaEngine` imports `from laya import Router` cleanly within the sandbox environment.

### 2.2. Dynamic Semantic Crew Criteria Registry (`src/agents/collaboration/goal_delegator.py`)
- Removes static dictionary `CAPABILITY_PROFILES`.
- Implements `build_dynamic_laya_crew_criteria()`:
  - Dynamically queries all active crews from database (`memory_db.crew_repo.list_crews()`).
  - Fetches their real members, roles, domain types, and descriptions.
  - Automatically synthesizes semantic choice criteria for Laya ONNX mmBERT.
  - Any future crew created in Team Workspace becomes an immediate routing target with zero code changes.

### 2.3. Universal Chief of Staff AI Decomposition (`src/agents/collaboration/chief_of_staff.py`)
- Eliminates hardcoded `if domain_type == ...` blocks.
- Uses LLM System 2 with dynamic structured prompt containing:
  - Target squad's actual metadata and domain.
  - Target squad's real member bots and their specific responsibilities.
  - User's specific goal prompt.
- Produces 3-5 subtasks assigned strictly to available squad members with domain-appropriate deliverables.

### 2.4. Goal-Scoped Workspace Isolation (`src/agents/collaboration/goal_workspace_manager.py`)
- Strictly isolates deliverables to `workspaces/{crew_id}/goals/{goal_id}/`.
- Completely removes fallback scanning of `shared/` when `goal_id` is passed.

### 2.5. Real-Time Zero-Mock Frontend Card (`web/src/components/chat/TeamTaskReceiptCard.tsx`)
- Removes arbitrary 25% jumping. Progress percentage is tied to verified task completion.
- Deliverables populate dynamically as actual files are produced.
