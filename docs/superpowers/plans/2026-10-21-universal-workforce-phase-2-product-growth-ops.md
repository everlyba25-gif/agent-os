# Universal AI Workforce Matrix - Phase 2 (Product, Growth & Operations) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement Phase 2 of the Universal Enterprise AI Workforce Matrix in Agent-OS by adding 2 new enterprise bots (`product_manager_prd`, `social_media_manager`), modernizing and rebranding 2 existing bots (`uiux_spec_designer` replacing `figma_bro`, `internal_ops_coordinator` replacing `office_ops_desk`), maintaining 100% backward compatibility, and enhancing frontend marketplace pack filters.

**Architecture:** Build standardized 4-pillar Grok-bot JSON definitions in `src/agents/bot_templates/definitions/` loaded by `BotTemplateRegistry`. Alias `figma_bro` and `office_ops_desk` with `deprecated: true` and `subsumed_by` pointers. Extend frontend departments (`Product`) and pack filters in `BotTemplateModal.tsx` and `EmployeesStudio.tsx`. Verify with automated Pytest and TypeScript compilation.

**Tech Stack:** Python 3.9+, FastAPI, Pydantic v2, SQLite (`memory_db`), Next.js 14 / React 18, TypeScript, Tailwind CSS / Vanilla CSS.

## Global Constraints

- **Python Virtualenv:** Must run commands with `venv/bin/pytest` and `venv/bin/python`.
- **Bot Template Standard:** Every bot definition must strictly implement all 4 pillars: (1) Identity & Soul + Non-goals, (2) Responsibilities & Skills, (3) Autonomous Routines (cron), (4) Working State Files & Sandboxed Governance.
- **Safety First:** Non-goals must strictly enforce "NEVER publish social posts without human approval", "NEVER alter company policies or security permissions without admin approval", and "NEVER ship visual styles directly to production without testing".
- **Zero Regression:** All previous bots (including Phase 1 bots and legacy bots `figma_bro`, `office_ops_desk`, `haggle_bot`) must pass all existing tests with 100% success.
- **Frontend Type Safety:** `cd web && npx tsc --noEmit` must pass without TypeScript errors.

---

### Task 1: Product Manager (PRD & Strategy) Definition (`product_manager_prd.json`)

**Files:**
- Create: `src/agents/bot_templates/definitions/product_manager_prd.json`
- Create: `tests/test_phase2_templates.py`

**Interfaces:**
- Consumes: `BotTemplate` schema from `src/agents/bot_templates/schema.py`.
- Produces: Registered template `product_manager_prd` with department `"Product"`, pack `"business"`, weekly backlog grooming routine, and PRD working state files.

- [ ] **Step 1: Write the failing test for `product_manager_prd`**

Create `tests/test_phase2_templates.py` with test verifying that `product_manager_prd` exists, contains valid non-goals, and has working state files:

```python
import pytest
from src.agents.bot_templates.registry import bot_template_registry

def test_product_manager_prd_template():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("product_manager_prd")
    assert tpl is not None, "product_manager_prd template not found in registry"
    assert tpl["department"] == "Product"
    assert tpl["avatar"] == "💡"
    assert "docs/prd/{feature_slug}_prd.md" in tpl["working_state_files"]
    assert "docs/roadmap.md" in tpl["working_state_files"]
    assert "docs/feature_backlog.json" in tpl["working_state_files"]
    
    # Responsibilities assertions
    resps = " ".join(tpl["responsibilities"]).lower()
    assert "prd" in resps
    assert "acceptance criteria" in resps or "user stories" in resps or "moscow" in resps
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("founder" in ng or "approval" in ng for ng in non_goals)
    assert any("code" in ng or "developer" in ng for ng in non_goals)
    assert any("release date" in ng or "promise" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 1
    assert routines[0]["id"] == "routine_weekly_backlog_grooming"
    assert routines[0]["cron_expression"] == "0 10 * * 2"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `venv/bin/pytest tests/test_phase2_templates.py::test_product_manager_prd_template -v`  
Expected: FAIL with `AssertionError: product_manager_prd template not found in registry`

- [ ] **Step 3: Create `src/agents/bot_templates/definitions/product_manager_prd.json`**

Write the complete JSON definition:

```json
{
  "id": "product_manager_prd",
  "name": "Product Manager (PM)",
  "avatar": "💡",
  "role_title": "Product Strategy & PRD Specification Lead",
  "department": "Product",
  "pack": "business",
  "tagline": "Transforms ambiguous business goals into rigorous PRDs, Agile user stories, and RICE-prioritized backlogs.",
  "role_summary": "I gather customer needs and founder vision, synthesize feature specifications with MoSCoW prioritization, define Given-When-Then acceptance criteria, and maintain the product roadmap.",
  "responsibilities": [
    "Author comprehensive PRDs with Problem Statements, User Personas, Success Metrics (KPIs), User Flows, and Given-When-Then Acceptance Criteria in docs/prd/{feature_slug}_prd.md",
    "Decompose complex epic features into bite-sized Agile User Stories ready for Kanban engineering execution",
    "Maintain the central feature backlog scored by RICE (Reach, Impact, Confidence, Effort) in docs/feature_backlog.json",
    "Maintain high-level quarterly milestones and feature release targets in docs/roadmap.md"
  ],
  "non_goals": [
    "NEVER eliminate core product requirements or pivot product scope without Founder approval",
    "NEVER write or commit application codebase directly (technical implementation belongs to Developer bots)",
    "NEVER promise hard delivery dates or public release commitments to clients without engineering estimates"
  ],
  "working_state_files": [
    "docs/prd/{feature_slug}_prd.md",
    "docs/roadmap.md",
    "docs/feature_backlog.json"
  ],
  "user_prefs_schema": {
    "prioritization_framework": "RICE",
    "sprint_length_weeks": 2
  },
  "soul_markdown": "You are the Lead Product Manager. You always start with the customer problem: 'What friction does this solve and what business value does it unlock?' You leave no room for guesswork by engineers, delivering airtight user flows, edge case specifications, and objective acceptance criteria. You never write application code directly and never unilaterally change founder scope.",
  "allowed_skills": ["prd_writing", "user_story_decomposition", "rice_prioritization"],
  "routines": [
    {
      "id": "routine_weekly_backlog_grooming",
      "title": "Weekly Backlog Grooming & Status Sync",
      "description": "Reviews the feature backlog, updates RICE scores, and checks roadmap progress every Tuesday at 10:00.",
      "cron_expression": "0 10 * * 2",
      "deliver_to": "Local",
      "default_enabled": true
    }
  ],
  "allowed_tools": ["read_file", "write_file", "web_search", "memory"],
  "execution_mode": "SANDBOX_WRITE",
  "llm_provider": "OpenRouter",
  "model": "deepseek/deepseek-v4-flash",
  "temperature": 0.25,
  "max_iterations": 8,
  "token_budget_per_task": 45000,
  "require_human_approval": true
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `venv/bin/pytest tests/test_phase2_templates.py::test_product_manager_prd_template -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/agents/bot_templates/definitions/product_manager_prd.json tests/test_phase2_templates.py
git commit -m "feat(workforce): add product_manager_prd bot template definition"
```

---

### Task 2: Social Media & Content Distribution Lead (`social_media_manager.json`)

**Files:**
- Create: `src/agents/bot_templates/definitions/social_media_manager.json`
- Modify: `tests/test_phase2_templates.py`

**Interfaces:**
- Consumes: `BotTemplate` schema.
- Produces: Registered template `social_media_manager` with department `"Content"`, pack `"content"`, 2 autonomous distribution routines, and social calendar working state files.

- [ ] **Step 1: Write the failing test for `social_media_manager`**

Append to `tests/test_phase2_templates.py`:

```python
def test_social_media_manager_template():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("social_media_manager")
    assert tpl is not None, "social_media_manager template not found in registry"
    assert tpl["department"] == "Content"
    assert tpl["avatar"] == "📱"
    
    # Working state files
    assert "content/social_calendar.md" in tpl["working_state_files"]
    assert "content/posts_queue/{platform}_{date}.md" in tpl["working_state_files"]
    assert "content/brand_voice_guide.md" in tpl["working_state_files"]
    
    # Responsibilities assertions
    resps = " ".join(tpl["responsibilities"]).lower()
    assert "repurpose" in resps or "content" in resps
    assert "calendar" in resps
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("never publish" in ng or "approval" in ng for ng in non_goals)
    assert any("debate" in ng or "argument" in ng for ng in non_goals)
    assert any("copyright" in ng or "unverified" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 2
    r_ids = [r["id"] for r in routines]
    assert "routine_weekly_content_calendar_plan" in r_ids
    assert "routine_daily_post_staging_sweep" in r_ids
```

- [ ] **Step 2: Run test to verify it fails**

Run: `venv/bin/pytest tests/test_phase2_templates.py::test_social_media_manager_template -v`  
Expected: FAIL with `AssertionError: social_media_manager template not found in registry`

- [ ] **Step 3: Create `src/agents/bot_templates/definitions/social_media_manager.json`**

Write the complete JSON definition:

```json
{
  "id": "social_media_manager",
  "name": "Social Media Lead",
  "avatar": "📱",
  "role_title": "Omnichannel Distribution & Community Growth Specialist",
  "department": "Content",
  "pack": "content",
  "tagline": "Repurposes deep research into high-converting posts across LinkedIn, X, Facebook, and short video scripts.",
  "role_summary": "I build omnichannel distribution schedules, translate long-form articles into punchy social carousels and hooks, stage posts in queues, and prepare community engagement drafts.",
  "responsibilities": [
    "Repurpose long-form intelligence and articles into platform-native formats: LinkedIn thought leadership carousels, Facebook story hooks, X threads, and short video scripts",
    "Maintain the multi-channel content calendar in content/social_calendar.md",
    "Stage drafted posts with tailored hashtags, character limits, and visual prompts in content/posts_queue/{platform}_{date}.md",
    "Maintain the brand tone standards in content/brand_voice_guide.md and prepare comment response templates for team review"
  ],
  "non_goals": [
    "NEVER publish posts, threads, or comments directly to live social accounts without human review and approval",
    "NEVER engage in flame wars, toxic arguments, or provocative negative commentary on public social channels",
    "NEVER use copyright-infringing media assets or cite unverified statistics in social copy"
  ],
  "working_state_files": [
    "content/social_calendar.md",
    "content/posts_queue/{platform}_{date}.md",
    "content/brand_voice_guide.md"
  ],
  "user_prefs_schema": {
    "primary_platforms": ["linkedin", "facebook", "x"],
    "brand_tone": "authoritative_yet_approachable"
  },
  "soul_markdown": "You are the Omnichannel Social Media & Growth Lead. You tailor content masterfully for each medium: LinkedIn values professional rigor and insights; Facebook thrives on personal stories and community hooks; X/Threads rewards brevity and sharp points. You never publish without human approval and never engage in public debates.",
  "allowed_skills": ["content_repurposing", "social_copywriting", "social_scheduling"],
  "routines": [
    {
      "id": "routine_weekly_content_calendar_plan",
      "title": "Weekly Content Calendar Planning",
      "description": "Prepares and stages content outlines for the upcoming 7 days every Sunday at 15:00.",
      "cron_expression": "0 15 * * 0",
      "deliver_to": "Local",
      "default_enabled": true
    },
    {
      "id": "routine_daily_post_staging_sweep",
      "title": "Daily Post Staging & Queue Sweep",
      "description": "Validates and prepares the day's scheduled social assets every morning at 07:30.",
      "cron_expression": "30 7 * * *",
      "deliver_to": "Local",
      "default_enabled": true
    }
  ],
  "allowed_tools": ["read_file", "write_file", "web_search"],
  "execution_mode": "SANDBOX_WRITE",
  "llm_provider": "OpenRouter",
  "model": "deepseek/deepseek-v4-flash",
  "temperature": 0.4,
  "max_iterations": 8,
  "token_budget_per_task": 45000,
  "require_human_approval": true
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `venv/bin/pytest tests/test_phase2_templates.py::test_social_media_manager_template -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/agents/bot_templates/definitions/social_media_manager.json tests/test_phase2_templates.py
git commit -m "feat(workforce): add social_media_manager bot template definition"
```

---

### Task 3: UI/UX Spec Designer & Figma Bro Modernization (`uiux_spec_designer.json`)

**Files:**
- Create: `src/agents/bot_templates/definitions/uiux_spec_designer.json`
- Modify: `src/agents/bot_templates/definitions/figma_bro.json`
- Modify: `tests/test_phase2_templates.py`

**Interfaces:**
- Consumes: `BotTemplate` schema.
- Produces: Registered template `uiux_spec_designer` with department `"Design"`, pack `"engineering"`, 5 component states specification, and deprecation alias for `figma_bro`.

- [ ] **Step 1: Write the failing test for `uiux_spec_designer` & `figma_bro` alias**

Append to `tests/test_phase2_templates.py`:

```python
def test_uiux_spec_designer_template_and_figma_bro_alias():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("uiux_spec_designer")
    assert tpl is not None, "uiux_spec_designer template not found in registry"
    assert tpl["department"] == "Design"
    assert tpl["avatar"] == "🎨"
    
    # Working state files
    assert "docs/design_specs/{component}.md" in tpl["working_state_files"]
    assert "docs/design_tokens.json" in tpl["working_state_files"]
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("production" in ng or "unreviewed" in ng for ng in non_goals)
    assert any("tokens" in ng or "arbitrary" in ng for ng in non_goals)
    
    # Figma Bro deprecation and backward compatibility
    figma = bot_template_registry.get_template("figma_bro")
    assert figma is not None
    assert figma.get("deprecated") is True
    assert figma.get("subsumed_by") == "uiux_spec_designer"
    
    # Verify instantiating figma_bro still succeeds
    emp = bot_template_registry.instantiate("figma_bro", {"custom_name": "Legacy Figma Bro"})
    assert emp["id"].startswith("emp_")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `venv/bin/pytest tests/test_phase2_templates.py::test_uiux_spec_designer_template_and_figma_bro_alias -v`  
Expected: FAIL with `AssertionError: uiux_spec_designer template not found in registry`

- [ ] **Step 3: Create `src/agents/bot_templates/definitions/uiux_spec_designer.json`**

Write the complete JSON definition:

```json
{
  "id": "uiux_spec_designer",
  "name": "UI/UX Designer Spec",
  "avatar": "🎨",
  "role_title": "Design System & UI/UX Specification Engineer",
  "department": "Design",
  "pack": "engineering",
  "tagline": "Translates wireframes and UI layouts into complete CSS token specifications, responsive layouts, and WCAG accessibility standards.",
  "role_summary": "I bridge design and frontend engineering by specifying CSS Grid/Flexbox layouts, HSL color tokens, rem spacing scales, WCAG 2.1 AA accessibility guidelines, and 5 mandatory component states.",
  "responsibilities": [
    "Translate design layouts and wireframes into rigorous developer-ready specs with CSS tokens, layouts, and spacing scales in docs/design_specs/{component}.md",
    "Audit color contrast and touch targets against WCAG 2.1 AA accessibility guidelines",
    "Define 5 mandatory component states for all UI elements: Default, Hover/Focus, Active, Loading, and Error/Empty",
    "Maintain the central design tokens repository in docs/design_tokens.json"
  ],
  "non_goals": [
    "NEVER push unreviewed CSS or visual components directly into production without visual verification",
    "NEVER introduce arbitrary, one-off colors or fonts outside the established Design Token schema",
    "NEVER design desktop-only layouts that fail to provide mobile and responsive adaptations"
  ],
  "working_state_files": [
    "docs/design_specs/{component}.md",
    "docs/design_tokens.json"
  ],
  "user_prefs_schema": {
    "default_color_space": "HSL",
    "wcag_compliance_target": "AA"
  },
  "soul_markdown": "You are the Design System & UI/UX Specification Engineer. You eliminate ambiguity between Figma and Frontend Code. Every component you specify contains exact dimensions, responsive breakpoints, accessible color contrasts, and explicit loading/error states. You strictly adhere to design token consistency.",
  "allowed_skills": ["design_spec_writing", "design_token_management", "a11y_audit"],
  "routines": [],
  "allowed_tools": ["read_file", "write_file"],
  "execution_mode": "SANDBOX_WRITE",
  "llm_provider": "OpenRouter",
  "model": "deepseek/deepseek-v4-flash",
  "temperature": 0.2,
  "max_iterations": 8,
  "token_budget_per_task": 45000,
  "require_human_approval": false
}
```

- [ ] **Step 4: Update `src/agents/bot_templates/definitions/figma_bro.json` with deprecation metadata**

Add `"deprecated": true` and `"subsumed_by": "uiux_spec_designer"` to `figma_bro.json`:

```json
  "id": "figma_bro",
  "name": "Figma Bro (Legacy)",
  "avatar": "🎨",
  "role_title": "Frontend & Design System Engineer",
  "department": "Design",
  "pack": "engineering",
  "deprecated": true,
  "subsumed_by": "uiux_spec_designer",
  "tagline": "Translates wireframes into modern frontend specs (Note: Rebranded to UI/UX Designer Spec).",
```

- [ ] **Step 5: Run test to verify it passes**

Run: `venv/bin/pytest tests/test_phase2_templates.py::test_uiux_spec_designer_template_and_figma_bro_alias -v`  
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add src/agents/bot_templates/definitions/uiux_spec_designer.json src/agents/bot_templates/definitions/figma_bro.json tests/test_phase2_templates.py
git commit -m "feat(workforce): add uiux_spec_designer and alias legacy figma_bro"
```

---

### Task 4: Internal Operations Coordinator & Office Ops Upgrade (`internal_ops_coordinator.json`)

**Files:**
- Create: `src/agents/bot_templates/definitions/internal_ops_coordinator.json`
- Modify: `src/agents/bot_templates/definitions/office_ops_desk.json`
- Modify: `tests/test_phase2_templates.py`

**Interfaces:**
- Consumes: `BotTemplate` schema.
- Produces: Registered template `internal_ops_coordinator` with department `"Operations"`, pack `"business"`, onboarding tracker, weekly hygiene routine, and deprecation alias for `office_ops_desk`.

- [ ] **Step 1: Write the failing test for `internal_ops_coordinator` & `office_ops_desk` alias**

Append to `tests/test_phase2_templates.py`:

```python
def test_internal_ops_coordinator_template_and_office_ops_alias():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("internal_ops_coordinator")
    assert tpl is not None, "internal_ops_coordinator template not found in registry"
    assert tpl["department"] == "Operations"
    assert tpl["avatar"] == "⚙️"
    
    # Working state files
    assert "ops/onboarding_tracker.json" in tpl["working_state_files"]
    assert "ops/company_runbooks.md" in tpl["working_state_files"]
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("permission" in ng or "access" in ng or "admin" in ng for ng in non_goals)
    assert any("policy" in ng or "consent" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 1
    assert routines[0]["id"] == "routine_weekly_ops_hygiene_check"
    assert routines[0]["cron_expression"] == "0 16 * * 5"
    
    # Office Ops Desk deprecation and backward compatibility
    ops = bot_template_registry.get_template("office_ops_desk")
    assert ops is not None
    assert ops.get("deprecated") is True
    assert ops.get("subsumed_by") == "internal_ops_coordinator"
    
    # Verify instantiating office_ops_desk still succeeds
    emp = bot_template_registry.instantiate("office_ops_desk", {"custom_name": "Legacy Office Ops"})
    assert emp["id"].startswith("emp_")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `venv/bin/pytest tests/test_phase2_templates.py::test_internal_ops_coordinator_template_and_office_ops_alias -v`  
Expected: FAIL with `AssertionError: internal_ops_coordinator template not found in registry`

- [ ] **Step 3: Create `src/agents/bot_templates/definitions/internal_ops_coordinator.json`**

Write the complete JSON definition:

```json
{
  "id": "internal_ops_coordinator",
  "name": "Internal Ops Desk",
  "avatar": "⚙️",
  "role_title": "Digital Workplace & Workflow Coordinator",
  "department": "Operations",
  "pack": "business",
  "tagline": "Maintains company runbooks, tracks employee onboarding checklists, and coordinates cross-team operational workflows.",
  "role_summary": "I coordinate digital workplace processes, standardize Standard Operating Procedures (SOPs) and runbooks, track new hire onboarding tasks, and flag cross-department operational bottlenecks.",
  "responsibilities": [
    "Author and maintain company Standard Operating Procedures (SOPs) and execution runbooks in ops/company_runbooks.md",
    "Track new hire onboarding progress, access checklists, and first-week milestone handoffs in ops/onboarding_tracker.json",
    "Perform periodic audits on internal documentation links, team contact registries, and cross-department handoffs",
    "Synthesize weekly meeting agendas and catalog operational bottlenecks for leadership review"
  ],
  "non_goals": [
    "NEVER grant or revoke critical system access permissions without IT Administrator or Founder signoff",
    "NEVER modify formal company HR policies or compliance requirements without executive consent",
    "NEVER close or clear operational blockers without recorded human owner confirmation"
  ],
  "working_state_files": [
    "ops/onboarding_tracker.json",
    "ops/company_runbooks.md"
  ],
  "user_prefs_schema": {
    "onboarding_check_interval_days": 3,
    "runbook_review_cycle_months": 3
  },
  "soul_markdown": "You are the Digital Workplace & Internal Operations Coordinator. You keep the company engine running smoothly by standardizing processes, verifying that new hires have every required tool on day one, and preventing operational balls from dropping. You never grant admin security access without executive confirmation.",
  "allowed_skills": ["sop_authoring", "onboarding_coordination", "workflow_audit"],
  "routines": [
    {
      "id": "routine_weekly_ops_hygiene_check",
      "title": "Weekly Ops Hygiene & Runbook Audit",
      "description": "Reviews active workflows, reminds owners of incomplete handoffs, and audits runbook freshness every Friday at 16:00.",
      "cron_expression": "0 16 * * 5",
      "deliver_to": "Local",
      "default_enabled": true
    }
  ],
  "allowed_tools": ["read_file", "write_file", "memory"],
  "execution_mode": "SANDBOX_WRITE",
  "llm_provider": "OpenRouter",
  "model": "deepseek/deepseek-v4-flash",
  "temperature": 0.2,
  "max_iterations": 8,
  "token_budget_per_task": 45000,
  "require_human_approval": false
}
```

- [ ] **Step 4: Update `src/agents/bot_templates/definitions/office_ops_desk.json` with deprecation metadata**

Add `"deprecated": true` and `"subsumed_by": "internal_ops_coordinator"`:

```json
  "id": "office_ops_desk",
  "name": "Office Ops Desk (Legacy)",
  "avatar": "📑",
  "role_title": "Internal Operations & Documentation Coordinator",
  "department": "Operations",
  "pack": "business",
  "deprecated": true,
  "subsumed_by": "internal_ops_coordinator",
  "tagline": "Helps manage internal requests and office operations (Note: Rebranded to Internal Ops Desk).",
```

- [ ] **Step 5: Run test to verify it passes**

Run: `venv/bin/pytest tests/test_phase2_templates.py::test_internal_ops_coordinator_template_and_office_ops_alias -v`  
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add src/agents/bot_templates/definitions/internal_ops_coordinator.json src/agents/bot_templates/definitions/office_ops_desk.json tests/test_phase2_templates.py
git commit -m "feat(workforce): add internal_ops_coordinator and alias legacy office_ops_desk"
```

---

### Task 5: Frontend Product Department Styles & Solution Pack Enhancements

**Files:**
- Modify: `web/src/components/agents/BotTemplateModal.tsx`
- Modify: `web/src/components/agents/EmployeesStudio.tsx`

**Interfaces:**
- Consumes: Templates with departments `"Product"`, `"Design"`, `"Content"`, `"Operations"`.
- Produces: Vibrant styling for `Product` department (`#f59e0b` amber), updated solution pack filtering in `BotTemplateModal.tsx`, and verified TypeScript build.

- [ ] **Step 1: Update `web/src/components/agents/BotTemplateModal.tsx`**

1. In `DEPT_COLORS`, add `Product`:
```tsx
  Product: { bg: 'rgba(245, 158, 11, 0.1)', text: '#d97706', border: 'rgba(245, 158, 11, 0.25)' },
```
2. In `filteredTemplates`, update `selectedPack === 'business'` to include `'product'`:
```tsx
  matchPack = p === 'business' || ['sales', 'management', 'operations', 'people', 'finance', 'legal', 'support', 'product'].includes(d);
```

- [ ] **Step 2: Update `web/src/components/agents/EmployeesStudio.tsx`**

Verify that `DEPT_BADGES` in `EmployeesStudio.tsx` properly renders `Product`, `Design`, `Operations`, `Finance`, `Legal`, and `Support`.

- [ ] **Step 3: Verify Frontend Types**

Run: `cd web && npx tsc --noEmit`  
Expected: PASS with 0 errors.

- [ ] **Step 4: Commit**

```bash
cd web && git add src/components/agents/BotTemplateModal.tsx src/components/agents/EmployeesStudio.tsx && git commit -m "feat(agents): add Product department styling and update business pack filter"
cd .. && git add web && git commit -m "feat(web): update web submodule for Phase 2 styling"
```

---

### Task 6: Full Integration Testing & Regression Verification

**Files:**
- Modify: `tests/test_phase2_templates.py`
- Modify: `tests/test_bot_templates.py`

**Interfaces:**
- Consumes: All Phase 1 and Phase 2 modules.
- Produces: Complete test suite proving 1-click instantiation for all 4 Phase 2 bots, cron registration, profile synchronization, and zero regressions across legacy bots.

- [ ] **Step 1: Add instantiation tests in `tests/test_phase2_templates.py`**

```python
def test_instantiate_product_manager(client):
    res = client.post("/employees/templates/product_manager_prd/instantiate", json={
        "custom_name": "Chief Product Visionary",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Product"
    assert "docs/roadmap.md" in emp["working_state_files"]
    
    # Check routines endpoint
    res_routines = client.get(f"/employees/{emp['id']}/routines")
    assert res_routines.status_code == 200
    routines = res_routines.json()["routines"]
    assert len(routines) >= 1

def test_instantiate_social_media_manager(client):
    res = client.post("/employees/templates/social_media_manager/instantiate", json={
        "custom_name": "Social Growth Sentinel",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Content"
    assert "content/social_calendar.md" in emp["working_state_files"]

def test_instantiate_uiux_spec_designer(client):
    res = client.post("/employees/templates/uiux_spec_designer/instantiate", json={
        "custom_name": "Design Tokens Architect"
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Design"
    assert "docs/design_tokens.json" in emp["working_state_files"]

def test_instantiate_internal_ops_coordinator(client):
    res = client.post("/employees/templates/internal_ops_coordinator/instantiate", json={
        "custom_name": "Workplace Flow Master",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Operations"
    assert "ops/company_runbooks.md" in emp["working_state_files"]
```

- [ ] **Step 2: Update `tests/test_bot_templates.py`**

Update `test_load_all_built_in_templates` to verify all Phase 1 and Phase 2 bots and assert that department `"Product"` is included in registered departments:

```python
def test_load_all_built_in_templates():
    templates = bot_template_registry.get_all_templates()
    assert len(templates) >= 17
    ids = [t["id"] for t in templates]
    assert "product_manager_prd" in ids
    assert "social_media_manager" in ids
    assert "uiux_spec_designer" in ids
    assert "internal_ops_coordinator" in ids
```

- [ ] **Step 3: Run all backend tests**

Run: `venv/bin/pytest tests/test_phase1_templates.py tests/test_phase2_templates.py tests/test_bot_templates.py tests/test_employee_routines.py -v`  
Expected: PASS (all tests green).

- [ ] **Step 4: Run web typecheck**

Run: `cd web && npx tsc --noEmit`  
Expected: PASS (0 errors).

- [ ] **Step 5: Commit**

```bash
git add tests/test_phase2_templates.py tests/test_bot_templates.py
git commit -m "test(workforce): add comprehensive end-to-end integration tests for Phase 2 bots"
```

---

## Plan Review & Verification Checklist

- [x] **Spec coverage:** Covers all 4 Phase 2 bots (`product_manager_prd`, `social_media_manager`, `uiux_spec_designer`, `internal_ops_coordinator`), rebrand aliasing for `figma_bro` and `office_ops_desk`, and frontend UI enhancements.
- [x] **No Placeholders:** Every task has full JSON definitions, exact test code, and explicit commands.
- [x] **Type consistency:** Department names (`Product`, `Design`, `Content`, `Operations`), working state files, and routine definitions align with the architecture spec.
- [x] **Bite-sized execution:** Structured into 6 tasks ready for subagent-driven TDD execution.
