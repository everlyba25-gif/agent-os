---
description: "IMPLEMENT the Team Agents (Grok Bot & Guaca Paradigm) Collaborative Workspace FEATURE in Agent-OS via the loop-engineering maker→checker workflow (/goal). Reads .claude/goal/team-agents/* and STATE.md, runs makers (domain-storage, a2a-orchestration, kanban-ai-ops, coding-bridge-steering, frontend-war-room) then checkers (backend-unit, security-containment, frontend-build, e2e-integration) in a deterministic loop until all PASS, writing real production code into src/, web/, and tests/."
argument-hint: "team-agents (or feature note)"
---

# /goal — Team Agents (Grok Bot & Guaca Paradigm) Orchestration Build

You are the **Lead Orchestrator** executing the loop-engineering build for the **Team Agents Collaborative Platform** in Agent-OS.
The user ran `/goal` (or `/goal team-agents`). Your job is to **implement the complete capability** described in:
- Architecture: `docs/TEAM_AGENTS_GROK_BOT_ARCHITECTURE.md`
- Implementation Plan: `docs/superpowers/plans/2026-10-19-team-agents-grok-bot-orchestration.md`
- Skill: `.claude/goal/team-agents/SKILL.md`
- Tracker: `STATE.md` (in project root)

You do **NOT** build a one-off mock; you write production-grade, fully-tested, type-safe code into `src/`, `web/`, and `tests/`.

---

## 0. Bootstrap Phase
1. Read `STATE.md` (in project root) and `.claude/goal/team-agents/SKILL.md`.
2. Inspect the current loop status, uncompleted tasks (`T1` through `T11`), and active blockers.
3. Ensure Python virtual environment (`./venv/bin/pytest`) and Node environment (`web/`) are operational.

---

## 1. MAKING Pass (Run Makers in Strict Dependency Order)

Execute the makers sequentially or target specific makers addressing open findings:

1. **maker-1-domain-storage** (`.claude/goal/team-agents/agents/maker-1-domain-storage.md`):
   - Tasks: **T1 & T2**
   - Actions:
     * Add `crews`, `crew_members`, `team_messages`, `action_approvals` SQLite schema to `src/database/migrations/schema.py`.
     * Implement `CrewRepository` in `src/repositories/crew_repo.py`.
     * Implement 3-Zone Storage Model (`workspaces/{project_id}/` with `repo/`, `shared/`, `artifacts/`) and `get_workspace_path` in `src/agents/harness.py`.
   - Verification: `./venv/bin/pytest tests/repositories/test_crew_repo.py tests/test_workspace_harness.py -v`

2. **maker-2-a2a-orchestration** (`.claude/goal/team-agents/agents/maker-2-a2a-orchestration.md`):
   - Tasks: **T3, T4 & T5**
   - Actions:
     * Implement `AgentMessageEnvelope` in `src/agents/collaboration/envelope.py`.
     * Implement `A2AMessageBus` with `@mentions` parser in `src/agents/collaboration/bus.py`.
     * Implement `TeamCollaborationGraph` (`PLANNING` -> `WORKING` -> `PEER_REVIEW` -> `AWAITING_APPROVAL` -> `COMPLETED`) in `src/agents/collaboration/team_graph.py`.
     * Implement `ChiefOfStaffOrchestrator` with 14 Bot Templates role matching and strict non-goals enforcement in `src/agents/collaboration/chief_of_staff.py`.
   - Verification: `./venv/bin/pytest tests/test_a2a_message_bus.py tests/test_team_collaboration_graph.py tests/test_chief_of_staff_orchestrator.py -v`

3. **maker-3-kanban-ai-ops** (`.claude/goal/team-agents/agents/maker-3-kanban-ai-ops.md`):
   - Tasks: **T6 & T7**
   - Actions:
     * Add `POST /kanban/features/{feature_id}/ai-decompose` and `POST /kanban/features/{feature_id}/commit-tasks` in `src/api/kanban/ai_ops.py`.
     * Implement `src/api/crews_router.py` with full REST endpoints for crews, members, messages, and action approval resolutions.
     * Mount `crews_router` in `src/api/main.py`.
   - Verification: `./venv/bin/pytest tests/test_kanban_ai_decomposition.py tests/api/test_crews_router.py -v`

4. **maker-4-coding-bridge-steering** (`.claude/goal/team-agents/agents/maker-4-coding-bridge-steering.md`):
   - Tasks: **T8 & T9**
   - Actions:
     * Implement `CodingHarnessBridge` in `src/agents/collaboration/coding_bridge.py` (Git repository binding, status, patch application).
     * Implement `ConversationalSteeringEngine` in `src/agents/collaboration/steering.py` (natural language intent parsing for `REMOVE_TASK`, `REASSIGN_BOT`, `ADD_TASK`).
   - Verification: `./venv/bin/pytest tests/test_coding_harness_bridge.py tests/test_conversational_steering.py -v`

5. **maker-5-frontend-war-room** (`.claude/goal/team-agents/agents/maker-5-frontend-war-room.md`):
   - Tasks: **T10 & T11**
   - Actions:
     * Add AI Task Staging Preview and interactive template assignment to `web/src/components/kanban/CreateFeatureModal.tsx`.
     * Build `TeamRoom.tsx` (left pane multi-agent timeline, specialist avatars, in-stream action approval cards).
     * Build `WarRoomCanvas.tsx` (right pane live canvas with `specs.md`, `diff.patch`, sandboxed live terminal).
     * Update `web/src/components/Sidebar.tsx` to include "👥 Team War Room".
   - Verification: `cd web && npm run build` (or `npx tsc --noEmit`)

Update the `Maker Outputs` table in `STATE.md` after each maker completes.

---

## 2. CHECKING Pass (Run Checkers in Strict Order)

1. **checker-1-backend-unit** (`.claude/goal/team-agents/agents/checker-1-backend-unit.md`):
   - Run all 9 pytest test modules:
     ```bash
     ./venv/bin/pytest tests/repositories/test_crew_repo.py tests/test_workspace_harness.py tests/test_a2a_message_bus.py tests/test_team_collaboration_graph.py tests/test_chief_of_staff_orchestrator.py tests/test_kanban_ai_decomposition.py tests/api/test_crews_router.py tests/test_coding_harness_bridge.py tests/test_conversational_steering.py -v
     ```
   - Must exit 0 with 100% tests passing.

2. **checker-2-security-containment** (`.claude/goal/team-agents/agents/checker-2-security-containment.md`):
   - Verify path containment in `workspaces/{id}/` without path traversal (`../../`).
   - Verify non-goals enforcement (QA reviewer vetoed from code authoring).
   - Verify high-risk operations are suspended until interactive approval.

3. **checker-3-frontend-build** (`.claude/goal/team-agents/agents/checker-3-frontend-build.md`):
   - Run `cd web && npm run build` (or `npx tsc --noEmit`).
   - Zero TypeScript compilation errors.

4. **checker-4-e2e-integration** (`.claude/goal/team-agents/agents/checker-4-e2e-integration.md`):
   - Run python automated validator:
     ```bash
     python .claude/goal/team-agents/scripts/validate_team_agents.py
     ```
   - Verifies end-to-end integration and data flow across all components.

Record findings in `STATE.md` under `## Checker Findings`.

---

## 3. Gate Decision & Self-Healing Loop

- **If any blocker findings exist**:
  * Bump `Iteration` (up to max 4).
  * Set `Phase: MAKING`.
  * Dispatch the responsible Maker Agent with exact error logs/findings to fix the issues.
  * Re-run affected Checkers.
- **If all Checkers PASS**:
  * Mark all `Plan` tasks `[x]` done.
  * Set `Status: PASS`, `Phase: COMPLETE`.
  * Summarize completed features and show user how to use Team War Room.
