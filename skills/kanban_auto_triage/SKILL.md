---
name: kanban_auto_triage
description: "Evaluates new Kanban cards to automatically classify assigned agent, urgency level, and Definition of Done verification."
version: 1.0.0
author: Agent-OS Core
license: MIT
metadata:
  agent_os:
    tags: [kanban, triage, project_management, laya, system1]
---

# Kanban Auto Triage Skill

Automates the triaging, prioritization, and Definition of Done (DoD) verification of Kanban board task cards in Agent-OS.

## Overview
- **Engine**: Laya System 1 (`laya-multilingual`)
- **Latency**: ~30ms
- **Tools**: `laya_classify`, `laya_score_urgency`, `laya_condition_gate`

## Capabilities
1. **Agent Assignment**: Categorizes ticket requirements and maps to specialized agents (e.g. `coder`, `researcher`, `reviewer`).
2. **Urgency Scoring**: Predicts priority (`low`, `medium`, `urgent`, `critical`) based on user context or alert severity.
3. **Definition of Done Verification**: Validates execution logs and output against card acceptance criteria without calling expensive LLMs.
