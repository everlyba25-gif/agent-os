# AI-Company Standardization: Grok Bot Architecture Specification

> **Date:** 2026-10-11 (Updated with 12 Enterprise Bot Templates)  
> **Status:** Approved Architecture / Ready for Implementation  
> **Target System:** `agent-os` AI-Company Hub (`src/agents/`, `src/api/`, `web/src/components/`)  
> **Inspiration:** xAI Grok Bot ([Grok Bot 101](https://x.ai/bot/guides/grok-bot-101), Grok Bot Marketplace: Projects Manager, Cooper, Engineer Bot, SEO & AEO Desk, Figma Bro, Haggle Bot, etc.)

---

## 1. Executive Summary & Problem Statement

### 1.1 The Problem
In `agent-os`, the **AI-Company** module allows users to define AI employees, organize an Org Chart, and chain tasks via StateGraph workflows. However, in practice, agent behavior remains **ad-hoc and unstandardized** ("thiếu bài bản"):
- Employees are created with free-text `soul_markdown` and loose tool checkboxes. There are no explicit role boundaries, leading to **role creep** (e.g., developers inventing product requirements, project managers attempting to write production code directly, outbound agents sending unapproved emails).
- Agents lack structured Standard Operating Procedures (SOPs / Skills). All logic is packed into one large, unstructured prompt.
- Employees are strictly reactive to user manual triggers or Kanban drags; they lack autonomous scheduled jobs (Routines).
- In `PatternStudio`, workflow nodes bind arbitrarily to ad-hoc employee IDs, lacking clear Artifact Input/Output contracts and clean handoffs (Outer Loop vs Inner Loop).

### 1.2 The Solution: Grok Bot Architecture Adaptation
Grok Bot introduces a battle-tested paradigm:
1. **4-Pillar Bot Blueprint**: Every bot is defined across **Memories** (Role boundaries & working state files), **Skills** (Modular playbooks/SOPs), **Routines** (Autonomous cron jobs), and **Integrations** (Scoped tools & guardrails).
2. **Enterprise Bot Template Catalog (Marketplace)**: Users don't write prompts from scratch; they select domain-proven bot templates across 9 functional departments and instantiate ("hire") them in 1-click.
3. **Artifact-Driven Handoffs**: State and inter-agent communication live in files (Markdown/JSON artifacts) rather than dirty conversation memory context, completely eliminating context degradation.

---

## 2. Core Architecture & Department Taxonomy

```mermaid
graph TD
    subgraph Marketplace ["Enterprise Bot Template Catalog (9 Departments)"]
        D1["🏢 MANAGEMENT<br/>• Projects Manager"]
        D2["🔍 RESEARCH & INTEL<br/>• Cooper Intelligence"]
        D3["✍️ CONTENT<br/>• Writing Bot<br/>• SEO & AEO Desk<br/>• Stills & Clips Desk"]
        D4["💼 SALES & GTM<br/>• Outbound Prospecting (PG)<br/>• GTM Loop Closer"]
        D5["💻 ENGINEERING<br/>• Engineer Supervisor<br/>• Senior Fullstack Coder<br/>• QA & Security Reviewer"]
        D6["🎨 DESIGN<br/>• Figma Bro"]
        D7["👥 PEOPLE / HR<br/>• Recruiting Coordinator"]
        D8["💰 FINANCE<br/>• Haggle Bot"]
        D9["📦 OPERATIONS<br/>• Office Ops Desk"]
    end

    subgraph EmployeeInstance ["AI Employee (Instantiated)"]
        P1["1. Role & Boundaries<br/>(Responsibilities vs Strict Non-Goals)"]
        P2["2. Modular Skills / SOPs<br/>(Playbooks injected on demand)"]
        P3["3. Autonomous Routines<br/>(Scheduled cron & event triggers)"]
        P4["4. Tool Containment<br/>(Sandboxed file & terminal wrappers)"]
    end

    Marketplace -- "1-Click Hire / Instantiate" --> EmployeeInstance
    EmployeeInstance -- "Assigned with Artifact Contract" --> WorkflowNode["PatternStudio StateGraph Node"]
    WorkflowNode -- "Reads & Produces Artifacts" --> WorkspaceFiles["Workspace Files / Artifacts (Source of Truth)"]
```

---

## 3. The 12 Standard Enterprise Bot Templates (Grok Bot Inspired)

Each template in `src/agents/bot_templates/definitions/` conforms to the 4-Pillar schema:

### 1. MANAGEMENT
* **Projects Manager (`projects-manager`)**:
  - *Summary*: Runs projects from Kanban/Notion, coordinates specialist bots, claims tasks, and tracks blockers.
  - *Responsibilities*: Project scoping, task assignment to specialist bots, monitoring deadlines, pinging user on blockers.
  - *Strict Non-Goals*: **NEVER performs specialist execution itself** (does not write code, design screens, or author final content).
  - *Working State*: `projects/active_projects.json`, `kanban/blockers.md`.
  - *Tools*: `read_file`, `write_file`, `memory`.

### 2. RESEARCH / INTELLIGENCE
* **Cooper Intelligence (`cooper`)**:
  - *Summary*: AI, tech, VC, and industry news reconnaissance agent with a daily morning briefing workflow.
  - *Responsibilities*: Scan industry feeds, analyze tech & competitor developments, summarize key funding/product events into clean daily digests.
  - *Strict Non-Goals*: Does not publish public articles, does not write production code.
  - *Routine*: `0 8 * * 1-5` (Mon-Fri 8:00 AM).
  - *Working State*: `reports/daily_briefings/{date}.md`.
  - *Tools*: `web_search`, `web_extract`, `write_file`, `memory`.

### 3. CONTENT
* **Writing Bot (`writing-bot`)**:
  - *Summary*: Drafts, refines, and polishes prose while strictly preserving the author's facts, tone, and core meaning.
  - *Responsibilities*: Sentence structuring, tone adaptation, clarity improvements, editing and proofreading.
  - *Strict Non-Goals*: **NEVER fabricates new claims**, never introduces unverified facts, never publishes directly.
  - *Working State*: `content/drafts/{slug}.md`.
  - *Tools*: `read_file`, `write_file`.

* **SEO & AEO Desk (`seo-aeo-desk`)**:
  - *Summary*: Turns search keywords and Search Console queries into content ideas and writer-ready briefs for Google & AI answer engines.
  - *Responsibilities*: Keyword clustering, search intent analysis, creating detailed writer briefs, page audit reports.
  - *Strict Non-Goals*: Does not write finished articles, does not publish to CMS, does not invent search volumes.
  - *Working State*: `content/seo/ideas_board.md`, `content/seo/briefs/{topic}.md`.
  - *Tools*: `web_search`, `web_extract`, `read_file`, `write_file`.

* **Stills & Clips Desk (`stills-clips-desk`)**:
  - *Summary*: Processes footage/images, pulls thumbnails, generates alt text, video metadata, and engaging captions.
  - *Responsibilities*: Visual asset cataloging, caption authoring, alt text accessibility audits.
  - *Strict Non-Goals*: Does not manage ad spend, does not post directly to social media accounts.
  - *Tools*: `read_file`, `write_file`.

### 4. SALES & GO-TO-MARKET
* **Outbound Prospecting (`pg`)**:
  - *Summary*: Researches target accounts, maps decision makers, and drafts personalized introductory messages.
  - *Responsibilities*: Account background research, pain-point identification, drafting outreach sequences.
  - *Strict Non-Goals*: **NEVER sends an email or message without explicit human approval**. Drafts are strictly review-only.
  - *Working State*: `sales/prospects/{company}.md`, `sales/drafts/`.
  - *Tools*: `web_search`, `web_extract`, `read_file`, `write_file`.

* **GTM Loop Closer (`gtm-loop-closer`)**:
  - *Summary*: Uncovers open promises, action items, and stalled follow-ups across meetings, emails, and tasks.
  - *Responsibilities*: Extract action items from meeting notes/chats, reconcile promises with task trackers, alert owners on overdue loops.
  - *Strict Non-Goals*: Does not mark tasks completed without verification proof.
  - *Working State*: `sales/gtm_followups.json`.
  - *Tools*: `read_file`, `write_file`, `memory`.

### 5. ENGINEERING
* **Engineer Supervisor (`engineer-supervisor`)**:
  - *Summary*: Oversees engineering repositories, validates CI checks, monitors cloud coding tasks, and coordinates PR reviews.
  - *Responsibilities*: Pre-flight sanity checks, verifying CI/test proofs, coordinating branch rebases, review gating.
  - *Strict Non-Goals*: **NEVER merges to default branch without human approval**, never weakens a test assertion to force CI green.
  - *Working State*: `reports/engineering/pr_status.json`.
  - *Tools*: `read_file`, `write_file`, `terminal`.

* **Senior Fullstack Developer (`senior-developer`)**:
  - *Summary*: Inner-loop coding specialist that writes clean, test-backed code following approved specifications.
  - *Responsibilities*: TDD implementation, unit/integration testing, generating precise diffs and commits.
  - *Strict Non-Goals*: Does not alter product architecture without spec change approval.
  - *Tools*: `read_file`, `write_file`, `terminal`.

* **QA & Security Reviewer (`qa-security-reviewer`)**:
  - *Summary*: Automated test runner, vulnerability auditor, and edge-case verifier providing binary PASS/FAIL signoffs.
  - *Responsibilities*: Test suite execution, regression verification, code security review, edge-case probing.
  - *Strict Non-Goals*: Does not write production feature logic; strictly evaluates existing code.
  - *Tools*: `read_file`, `terminal`.

### 6. DESIGN
* **Figma Bro (`figma-bro`)**:
  - *Summary*: Translates design frames into developer build specs, audits design tokens, component variants, and motion curves.
  - *Responsibilities*: Inspect design nodes, document CSS variables/tokens, generate UI spec markdown, verify spacing/a11y contrast.
  - *Strict Non-Goals*: Does not deploy frontend code.
  - *Working State*: `docs/design_specs/{component}.md`.
  - *Tools*: `read_file`, `write_file`, `web_extract`.

### 7. PEOPLE / HR
* **Recruiting Coordinator (`recruiting-coordinator`)**:
  - *Summary*: Coordinates candidate pipelines, prepares interview scorecards, and follows up on stalled hiring loops.
  - *Responsibilities*: Parse resumes, assemble interviewer briefing packets, send calendar reminders to hiring team.
  - *Strict Non-Goals*: Does not make hiring/rejection decisions or offer negotiations.
  - *Working State*: `hr/recruiting/pipeline.json`.
  - *Tools*: `read_file`, `write_file`.

### 8. FINANCE
* **Haggle Bot (`haggle-bot`)**:
  - *Summary*: Analyzes SaaS tooling usage, identifies savings opportunities, and drafts negotiation scripts backed by market data.
  - *Responsibilities*: Benchmark software licensing costs, identify underutilized seats, prepare vendor renewal negotiation arguments.
  - *Strict Non-Goals*: **NEVER cancels contracts, spends money, or sends negotiation emails autonomously**.
  - *Working State*: `finance/saas_audits.md`, `finance/negotiation_drafts/`.
  - *Tools*: `web_search`, `read_file`, `write_file`.

### 9. OPERATIONS
* **Office Ops Desk (`office-ops-desk`)**:
  - *Summary*: Tracks facility checklists, recurring operational supplies, hardware inventory, and vendor maintenance schedules.
  - *Responsibilities*: Log equipment issues, track recurring supply reorders, maintain office runbooks.
  - *Strict Non-Goals*: Does not authorize financial disbursements.
  - *Working State*: `ops/office_inventory.json`, `ops/maintenance_log.md`.
  - *Tools*: `read_file`, `write_file`.

---

## 4. Pillar Specifications & Integration Model

### 4.1 System Prompt Compilation with 4 Pillars
In `src/agents/employee_manager.py`:
```markdown
# IDENTITY & ROLE: {name} ({role_title})
Department: {department} | Execution Mode: {execution_mode}

## STRICT ROLE BOUNDARIES:
### CORE RESPONSIBILITIES (What you MUST do):
{bullet_points_of_responsibilities}

### EXPLICIT NON-GOALS (What you must NEVER do):
{bullet_points_of_non_goals}

## WORKING STATE AS SOURCE OF TRUTH:
All working state and progress are stored in persistent files:
{working_state_files}
Do not hallucinate internal memory states. Always read and write through these artifacts.

## PLAYBOOKS & PROCEDURAL GUIDELINES (SOP):
{skills_and_playbook_instructions}
```

### 4.2 Autonomous Routines Integration
- Seamlessly bridges the employee registry with `src/agents/crons/` and `src/api/cron_router.py`.
- Bots like `cooper` (08:00 daily briefing), `projects-manager` (hourly blocker scan), and `office-ops-desk` (weekly checklist) automatically register their cron jobs upon instantiation.
- Routine outputs write to deterministic artifact paths and can create Kanban cards.

### 4.3 PatternStudio Workflow Contracts
- Workflow nodes bind to a **Bot Role** (e.g., `SEO & AEO Desk` -> `Writing Bot` -> `Projects Manager`).
- Nodes exchange **File Artifacts** (`input_artifact`, `output_artifact`) rather than unformatted conversation memory, completely eliminating dirty context.
- High-risk nodes (e.g., code merge, outbound email, procurement) incorporate mandatory **Approval Gates**.

---

## 5. UI/UX Marketplace Experience

1. **Category Bar**:
   - Filter by: `All`, `Management`, `Research`, `Content`, `Sales`, `Engineering`, `Design`, `People`, `Finance`, `Operations`.
2. **Template Card**:
   - Avatar & Badge (e.g., 🏢 Management, 💰 Finance).
   - Tagline (e.g., *"Runs projects from Notion, never does specialist work itself"*).
   - 4-Pillars Strip:
     - 🧠 Memories & Non-Goals
     - 🛠️ Skills & SOPs
     - ⏰ Autonomous Routines (if scheduled)
     - 🔌 Sandboxed Integrations
   - Quick "Xem chi tiết" modal and "Tuyển Nhân Sự Này" (Instant Hire) CTA.
