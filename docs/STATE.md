# STATE — /goal team-agents (FEATURE BUILD)

> Living tracker for implementing **Team Agents (Grok Bot & Guaca Paradigm) Collaborative Platform** into Agent-OS.
> Status: **PASS (100% COMPLETE)** — All makers and checkers executed and verified.

---

## Goal (The Feature)

Transform Agent-OS from single-agent persona swapping and static DAG workflows into an autonomous collaborative Team of Agents (inspired by xAI Grok Bot and Guaca) using:
1. **Chief of Staff (CoS)** lead orchestrator dynamically delegating to 14 Enterprise Bot Templates while strictly enforcing non-goals.
2. **A2A Communication Bus** supporting peer-to-peer discussions, `@mentions`, and artifact handoffs.
3. **3-Zone Storage Model** (`data/`, `temp/`, and `workspaces/{project_id}/` with `repo/`, `shared/`, `artifacts/`) integrated into `src/agents/harness.py`.
4. **Dynamic StateGraph Collaboration Loop** (`PLANNING` -> `WORKING` -> `PEER_REVIEW` -> `AWAITING_APPROVAL` -> `COMPLETED`) with max review loop circuit breaker and interactive approval gating.
5. **AI Kanban Feature Decomposition** with interactive pre-commit task staging and template matching.
6. **Pluggable Coding Harness Bridge** for binding live Git repositories and applying diff patches.
7. **Conversational Steering Engine** allowing users to adjust tasks and bots via natural chat.
8. **Team War Room & Dual-Pane Canvas** UI in React with live stream, action approval cards, specs, diffs, and sandboxed terminal.

---

## Plan — Build Tasks (Each → A Maker)

- [x] **T1 Database Migration & Domain Repositories for Team Crews** — Create SQLite tables `crews`, `crew_members`, `team_messages`, `action_approvals` in `src/database/migrations/schema.py` and implement `CrewRepository` in `src/repositories/crew_repo.py`. *(maker-1-domain-storage)*
- [x] **T2 3-Zone Storage Model & Workspace Harness Containment** — Enhance `src/agents/harness.py` with `get_workspace_path` and `_enforce_temp_path` security path containment for `workspaces/{project_id}/` (`repo`, `shared`, `artifacts`), maintaining 100% backward compatibility with legacy temp chats. *(maker-1-domain-storage)*
- [x] **T3 A2A Communication Bus & Message Envelope Engine** — Implement `AgentMessageEnvelope` in `src/agents/collaboration/envelope.py` and asynchronous `A2AMessageBus` in `src/agents/collaboration/bus.py` with `@mentions` regex parser, broadcast and direct dispatch. *(maker-2-a2a-orchestration)*
- [x] **T4 Dynamic StateGraph Collaboration Loop & Peer Review** — Implement `TeamCollaborationGraph`, `TeamExecutionState`, and `CollaborationStage` in `src/agents/collaboration/team_graph.py` with automated review loop, circuit breaker, and interactive approval suspension. *(maker-2-a2a-orchestration)*
- [x] **T5 Chief of Staff Orchestrator & Role-Based Dispatcher** — Implement `ChiefOfStaffOrchestrator` in `src/agents/collaboration/chief_of_staff.py` with semantic and keyword matching to 14 Bot Templates and strict non-goals veto enforcement. *(maker-2-a2a-orchestration)*
- [x] **T6 AI Feature Decomposition & Pre-Commit Task Staging in Kanban** — Implement `POST /kanban/features/{feature_id}/ai-decompose` and `POST /kanban/features/{feature_id}/commit-tasks` in `src/api/kanban/ai_ops.py`. *(maker-3-kanban-ai-ops)*
- [x] **T7 Team Crews API Router & Realtime Event Integration** — Implement `src/api/crews_router.py` with full REST endpoints for crews, members, messages, and action approvals resolution; mount into `src/api/main.py`. *(maker-3-kanban-ai-ops)*
- [x] **T8 Coding Harness Bridge & Linked Git Repository Binding** — Implement `CodingHarnessBridge` in `src/agents/collaboration/coding_bridge.py` for repository symlink binding, git status inspection, and patch application. *(maker-4-coding-bridge-steering)*
- [x] **T9 Conversational Steering Engine with Chief of Staff** — Implement `ConversationalSteeringEngine` in `src/agents/collaboration/steering.py` to parse natural language steering commands (`REMOVE_TASK`, `REASSIGN_BOT`, `ADD_TASK`, `PIVOT`, `PAUSE`, `RESUME`). *(maker-4-coding-bridge-steering)*
- [x] **T10 Frontend Kanban AI Decompose & Task Staging Modal** — Update `web/src/components/kanban/CreateFeatureModal.tsx` with AI Decompose toggle and interactive Task Staging Table (inline edit, bot dropdown, add/remove, commit). *(maker-5-frontend-war-room)*
- [x] **T11 Frontend Team War Room & Dual-Pane Canvas** — Build `web/src/components/crews/TeamRoom.tsx` (left pane timeline with specialist avatars and in-stream action approval cards), `web/src/components/crews/WarRoomCanvas.tsx` (right pane tabs: specs, diffs, live terminal), and update primary navigation in `web/src/app/page.tsx`. *(maker-5-frontend-war-room)*

---

## Current Loop

- **Iteration:** 1 / 4 (final)
- **Phase:** COMPLETE
- **Status:** PASS (All 11 tasks implemented, tested, and validated 100%)

---

## Maker Outputs

| Maker Agent | Tasks | Status | Target Artifacts |
|---|---|---|---|
| `maker-1-domain-storage` | T1, T2 | ✅ Completed & Verified | `src/database/migrations/schema.py`, `src/repositories/crew_repo.py`, `src/agents/harness.py`, `tests/repositories/test_crew_repo.py`, `tests/test_workspace_harness.py` |
| `maker-2-a2a-orchestration` | T3, T4, T5 | ✅ Completed & Verified | `src/agents/collaboration/envelope.py`, `src/agents/collaboration/bus.py`, `src/agents/collaboration/team_graph.py`, `src/agents/collaboration/chief_of_staff.py`, `src/agents/collaboration/__init__.py`, unit tests |
| `maker-3-kanban-ai-ops` | T6, T7 | ✅ Completed & Verified | `src/api/kanban/ai_ops.py`, `src/api/crews_router.py`, `src/api/main.py`, `tests/test_kanban_ai_decomposition.py`, `tests/api/test_crews_router.py` |
| `maker-4-coding-bridge-steering` | T8, T9 | ✅ Completed & Verified | `src/agents/collaboration/coding_bridge.py`, `src/agents/collaboration/steering.py`, `tests/test_coding_harness_bridge.py`, `tests/test_conversational_steering.py` |
| `maker-5-frontend-war-room` | T10, T11 | ✅ Completed & Verified | `web/src/components/kanban/CreateFeatureModal.tsx`, `web/src/components/crews/TeamRoom.tsx`, `web/src/components/crews/WarRoomCanvas.tsx`, `web/src/app/page.tsx` |

---

## Checker Findings

`severity` ∈ `blocker | warn | info`.

### checker-1-backend-unit (Kiểm thử đơn vị & hồi quy backend)
- **result:** ✅ PASS
- **findings:**
  - `[info] 15/15 tests passed across 9 test modules in 15.24s with 0 errors.`
  - `[info] Tests: test_crew_repo.py, test_workspace_harness.py, test_a2a_message_bus.py, test_team_collaboration_graph.py, test_chief_of_staff_orchestrator.py, test_kanban_ai_decomposition.py, test_crews_router.py, test_coding_harness_bridge.py, test_conversational_steering.py.`

### checker-2-security-containment (Kiểm thử an toàn ranh giới & Non-Goals)
- **result:** ✅ PASS
- **findings:**
  - `[info] Directory traversal attacks (e.g. ../../etc/passwd) safely intercepted and contained within target_dir.`
  - `[info] Non-Goal veto rule successfully blocks bots from unauthorized domain work (e.g., frontend bot vetoed for database schema changes).`
  - `[info] Action approvals pause execution until human supervisor provides explicit approval.`

### checker-3-frontend-build (Kiểm thử biên dịch TypeScript & UI Components)
- **result:** ✅ PASS
- **findings:**
  - `[info] Next.js Turbopack production build succeeded in 20.2s.`
  - `[info] Finished TypeScript type checking in 20.7s with 0 errors.`
  - `[info] Prerendered static pages (5/5) successfully.`

### checker-4-e2e-integration (Kiểm thử tích hợp luồng toàn trình)
- **result:** ✅ PASS
- **findings:**
  - `[info] validate_team_agents.py executed with 6/6 checks passing (100% PASS).`
  - `[info] Module imports, 3-zone storage, A2A message bus, state graph transitions, chief of staff non-goals, and conversational steering intents all verified.`

---

## Validation Commands

```bash
# 1. Chạy toàn bộ 9 bộ test Pytest Backend (15/15 PASS)
./venv/bin/pytest \
  tests/repositories/test_crew_repo.py \
  tests/test_workspace_harness.py \
  tests/test_a2a_message_bus.py \
  tests/test_team_collaboration_graph.py \
  tests/test_chief_of_staff_orchestrator.py \
  tests/test_kanban_ai_decomposition.py \
  tests/api/test_crews_router.py \
  tests/test_coding_harness_bridge.py \
  tests/test_conversational_steering.py -v

# 2. Kiểm tra biên dịch TypeScript Frontend (0 ERRORS)
cd web && npm run build

# 3. Chạy script kiểm thử tự động toàn trình Team Agents (100% PASS)
PYTHONPATH=. ./venv/bin/python3 .claude/goal/team-agents/scripts/validate_team_agents.py
```

---

## Gate Decision

- **Blockers open?** None.
- **Final Verdict:** **PASS**. The Team Agents collaborative platform (Grok Bot & Guaca Paradigm) is fully implemented, strictly contained, and verified across all tiers.
