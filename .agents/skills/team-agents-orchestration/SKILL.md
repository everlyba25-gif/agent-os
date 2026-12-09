---
name: team-agents-orchestration
description: "Orchestrates the multi-agent Team of Agents platform in Agent-OS based on the Grok Bot and Guaca paradigm: Chief of Staff orchestrator, A2A communication bus, 3-zone workspace runtime, dynamic peer-review loop, AI Kanban decomposition, and Team War Room UI."
license: Proprietary.
---

# Team Agents Orchestration Skill (Agent-OS)

This skill provides operational knowledge and execution guidelines for orchestrating the multi-agent collaborative platform in Agent-OS.

## Core Capabilities
1. **Chief of Staff Pattern**: A centralized lead agent (Projects Manager) acts as the front door, decomposing goals into subtasks and mapping them to 14 Enterprise Bot Templates while enforcing strict non-goals.
2. **A2A Message Bus**: Asynchronous peer-to-peer and broadcast messaging using structured envelopes (`AgentMessageEnvelope`) supporting `@mentions` and artifact handoffs.
3. **3-Zone Storage & Containment**:
   - `data/`: Vault for persistent databases, vector indices, and locales.
   - `temp/`: Ephemeral scratchpad for single chats and short-lived crons.
   - `workspaces/{project_id}/`: Shared workspace with `repo/` (Git working tree), `shared/` (`specs.md`, `diff.patch`), and `artifacts/` (final deliverables).
4. **Dynamic Collaboration Graph**: Deterministic state machine supporting peer review loops (`PLANNING` -> `WORKING` -> `PEER_REVIEW` -> `AWAITING_APPROVAL` -> `COMPLETED`) with max loop circuit breaker and human-in-the-loop action approval gating.
5. **Team War Room UI**: Left pane collaborative chat with specialist avatars and interactive action approval cards; right pane live canvas with active specs, diff viewer, and sandboxed terminal.

Refer to `.claude/goal/team-agents/` and `docs/TEAM_AGENTS_GROK_BOT_ARCHITECTURE.md` for complete technical specifications.
