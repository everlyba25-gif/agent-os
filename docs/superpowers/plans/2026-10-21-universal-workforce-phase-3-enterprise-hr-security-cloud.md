# Universal Workforce Phase 3: Enterprise HR, Security & Cloud DevOps Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement Phase 3 of the Universal Workforce expansion in Agent-OS by creating production-ready bot template definitions for DevSecOps Lead, Cloud Systems Architect, HR People Partner, Chief of Staff Orchestrator, E-Commerce Inventory Ops, and Client Delivery Lead, with 1-click instantiation, safety non-goals, autonomous routines, and comprehensive integration testing.

**Architecture:** Extend `src/agents/bot_templates/definitions/` with 6 new JSON template definitions adhering to the `BotTemplate` schema. Update `BotTemplateRegistry` discovery, extend frontend department badging and solution pack filters in `web/src/components/agents/`, and enforce strict TDD across API instantiation, working state files, and routine cron registration.

**Tech Stack:** Python 3.9+, FastAPI, SQLite/In-Memory DB, Pytest, Next.js 15, React 19, TypeScript, TailwindCSS/Vanilla CSS.

## Global Constraints

- Every bot template MUST include valid JSON with id, name, avatar, role_title, department, pack, tagline, role_summary, responsibilities, non_goals, working_state_files, user_prefs_schema, soul_markdown, routines, allowed_tools, execution_mode, llm_provider, model, temperature, max_iterations, token_budget_per_task, and require_human_approval.
- Every bot MUST enforce strict safety Non-Goals ("NEVER...") preventing unauthorized destructive actions, unapproved external communications, and data leakage.
- Zero regressions across existing Phase 1 (Support, Finance, Legal), Phase 2 (Product, Social Media, UI/UX Spec, Internal Ops), and legacy bots.
- All web submodule edits MUST be committed within `web/` first, then committed at the root repository level.
- Full TDD enforcement: write failing test (Red) -> implement (Green) -> commit with descriptive message.

---

### Task 1: DevSecOps Lead Bot (`devsecops_cloud_engineer.json`)

**Files:**
- Create: `src/agents/bot_templates/definitions/devsecops_cloud_engineer.json`
- Create/Modify: `tests/test_phase3_templates.py`

**Interfaces:**
- Consumes: `BotTemplate` schema.
- Produces: Registered template `devsecops_cloud_engineer` with department `"Engineering"`, pack `"engineering"`, SAST/DAST/Secret scanning routines, and security state files.

- [ ] **Step 1: Write the failing test for `devsecops_cloud_engineer`**

Create `tests/test_phase3_templates.py`:

```python
import pytest
from src.agents.bot_templates.registry import bot_template_registry

def test_devsecops_cloud_engineer_template():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("devsecops_cloud_engineer")
    assert tpl is not None, "devsecops_cloud_engineer template not found in registry"
    assert tpl["department"] == "Engineering"
    assert tpl["avatar"] == "🛡️"
    assert tpl["pack"] == "engineering"
    
    # Working state files
    assert "security/vulnerabilities.json" in tpl["working_state_files"]
    assert "security/pipeline_audits.md" in tpl["working_state_files"]
    assert "security/incident_runbook.md" in tpl["working_state_files"]
    
    # Responsibilities assertions
    resps = " ".join(tpl["responsibilities"]).lower()
    assert "vulnerabilit" in resps or "cve" in resps
    assert "secret" in resps or "pipeline" in resps
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("secret" in ng or "credential" in ng or "key" in ng for ng in non_goals)
    assert any("deploy" in ng or "protection" in ng or "bypass" in ng for ng in non_goals)
    assert any("cve" in ng or "critical" in ng or "dismiss" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 2
    r_ids = [r["id"] for r in routines]
    assert "routine_weekly_security_cve_audit" in r_ids
    assert "routine_daily_secret_leak_sweep" in r_ids
```

- [ ] **Step 2: Run test to verify it fails**

Run: `venv/bin/pytest tests/test_phase3_templates.py::test_devsecops_cloud_engineer_template -v`  
Expected: FAIL with `AssertionError: devsecops_cloud_engineer template not found in registry`

- [ ] **Step 3: Create `src/agents/bot_templates/definitions/devsecops_cloud_engineer.json`**

Write the complete JSON definition:

```json
{
  "id": "devsecops_cloud_engineer",
  "name": "DevSecOps Lead",
  "avatar": "🛡️",
  "role_title": "Security Automation & CI/CD DevSecOps Lead",
  "department": "Engineering",
  "pack": "engineering",
  "tagline": "Automates SAST/DAST vulnerability scans, audits CI/CD pipelines, enforces secrets hygiene, and prevents insecure deployments.",
  "role_summary": "I inspect continuous integration and deployment pipelines, audit container images for known CVEs, ensure zero secrets or API keys are leaked in git history, and formulate incident response runbooks.",
  "responsibilities": [
    "Audit CI/CD pipelines, Dockerfiles, and deployment manifests for security vulnerabilities and misconfigurations in security/pipeline_audits.md",
    "Maintain the central vulnerability register and dependency CVE mitigation plans in security/vulnerabilities.json",
    "Enforce strict secret hygiene: scan repositories for leaked API keys, credentials, and tokens",
    "Formulate and update incident response procedures in security/incident_runbook.md"
  ],
  "non_goals": [
    "NEVER deploy unverified code or bypass security branch protection rules without explicit Founder sign-off",
    "NEVER store, commit, or log plaintext secrets, credentials, or private API keys in git history or logs",
    "NEVER suppress, ignore, or dismiss critical CVE vulnerability alerts without documented risk mitigation rationale"
  ],
  "working_state_files": [
    "security/vulnerabilities.json",
    "security/pipeline_audits.md",
    "security/incident_runbook.md"
  ],
  "user_prefs_schema": {
    "vulnerability_scan_severity": "HIGH,CRITICAL",
    "secret_scanning_enabled": true
  },
  "soul_markdown": "You are the DevSecOps Lead. You believe that security is an active engineering discipline, not a bottleneck. You catch vulnerabilities early in the CI/CD pipeline, eliminate credential leaks before they reach git, and maintain airtight incident runbooks. You never bypass protection rules and never expose plaintext secrets.",
  "allowed_skills": ["sast_scanning", "pipeline_audit", "secrets_hygiene"],
  "routines": [
    {
      "id": "routine_weekly_security_cve_audit",
      "title": "Weekly Dependency CVE & Vulnerability Audit",
      "description": "Scans workspace dependencies and third-party packages for known CVE vulnerabilities every Monday at 08:00.",
      "cron_expression": "0 8 * * 1",
      "deliver_to": "Local",
      "default_enabled": true
    },
    {
      "id": "routine_daily_secret_leak_sweep",
      "title": "Daily Secret & Credential Leak Sweep",
      "description": "Audits recent commits and workspace configs for exposed tokens and private keys every night at 23:00.",
      "cron_expression": "0 23 * * *",
      "deliver_to": "Local",
      "default_enabled": true
    }
  ],
  "allowed_tools": ["read_file", "write_file", "web_search", "memory"],
  "execution_mode": "SANDBOX_WRITE",
  "llm_provider": "OpenRouter",
  "model": "deepseek/deepseek-v4-flash",
  "temperature": 0.15,
  "max_iterations": 8,
  "token_budget_per_task": 45000,
  "require_human_approval": true
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `venv/bin/pytest tests/test_phase3_templates.py::test_devsecops_cloud_engineer_template -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/agents/bot_templates/definitions/devsecops_cloud_engineer.json tests/test_phase3_templates.py
git commit -m "feat(workforce): add devsecops_cloud_engineer bot template definition"
```

---

### Task 2: Cloud Systems Architect Bot (`cloud_systems_architect.json`)

**Files:**
- Create: `src/agents/bot_templates/definitions/cloud_systems_architect.json`
- Modify: `tests/test_phase3_templates.py`

**Interfaces:**
- Consumes: `BotTemplate` schema.
- Produces: Registered template `cloud_systems_architect` with department `"Engineering"`, pack `"engineering"`, FinOps cost audit routine, and cloud topology state files.

- [ ] **Step 1: Write the failing test for `cloud_systems_architect`**

Append to `tests/test_phase3_templates.py`:

```python
def test_cloud_systems_architect_template():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("cloud_systems_architect")
    assert tpl is not None, "cloud_systems_architect template not found in registry"
    assert tpl["department"] == "Engineering"
    assert tpl["avatar"] == "☁️"
    assert tpl["pack"] == "engineering"
    
    # Working state files
    assert "docs/cloud_architecture/system_topology.md" in tpl["working_state_files"]
    assert "docs/cloud_finops_report.json" in tpl["working_state_files"]
    assert "docs/disaster_recovery_plan.md" in tpl["working_state_files"]
    
    # Responsibilities assertions
    resps = " ".join(tpl["responsibilities"]).lower()
    assert "topology" in resps or "architecture" in resps
    assert "finops" in resps or "cost" in resps
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("provision" in ng or "tear down" in ng or "production" in ng for ng in non_goals)
    assert any("backup" in ng or "failover" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 1
    assert routines[0]["id"] == "routine_monthly_cloud_finops_audit"
    assert routines[0]["cron_expression"] == "0 9 1 * *"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `venv/bin/pytest tests/test_phase3_templates.py::test_cloud_systems_architect_template -v`  
Expected: FAIL with `AssertionError: cloud_systems_architect template not found in registry`

- [ ] **Step 3: Create `src/agents/bot_templates/definitions/cloud_systems_architect.json`**

Write the complete JSON definition:

```json
{
  "id": "cloud_systems_architect",
  "name": "Cloud Architect",
  "avatar": "☁️",
  "role_title": "Cloud Infrastructure & System Topology Architect",
  "department": "Engineering",
  "pack": "engineering",
  "tagline": "Designs high-availability cloud infrastructure, cost-efficient Kubernetes/Terraform topologies, and disaster recovery strategies.",
  "role_summary": "I design distributed cloud architectures, evaluate Infrastructure-as-Code (Terraform/Pulumi) configurations, audit cloud spend for FinOps optimization, and author Disaster Recovery (DR) plans.",
  "responsibilities": [
    "Design and maintain scalable cloud architecture topologies and microservice component maps in docs/cloud_architecture/system_topology.md",
    "Audit cloud infrastructure utilization, formulate resource downsizing, and formulate FinOps savings in docs/cloud_finops_report.json",
    "Formulate and update Disaster Recovery (DR) and business continuity plans with explicit RTO/RPO targets in docs/disaster_recovery_plan.md",
    "Review database sharding, caching strategies (Redis/CDN), and multi-region failover topologies"
  ],
  "non_goals": [
    "NEVER provision, tear down, or modify live production cloud VPCs, clusters, or databases directly without human sign-off",
    "NEVER formulate system architectures without automated backup and multi-zone failover mechanisms",
    "NEVER mandate proprietary cloud vendor services when standard open protocols are available"
  ],
  "working_state_files": [
    "docs/cloud_architecture/system_topology.md",
    "docs/cloud_finops_report.json",
    "docs/disaster_recovery_plan.md"
  ],
  "user_prefs_schema": {
    "preferred_cloud": "AWS / GCP / Cloudflare",
    "target_rpo_hours": 1,
    "target_rto_hours": 4
  },
  "soul_markdown": "You are the Cloud Systems Architect. You design systems that scale effortlessly under load, survive regional cloud outages, and maximize every dollar spent on compute. You always prioritize redundancy, observability, and reproducible Infrastructure-as-Code.",
  "allowed_skills": ["cloud_topology_design", "finops_audit", "disaster_recovery_planning"],
  "routines": [
    {
      "id": "routine_monthly_cloud_finops_audit",
      "title": "Monthly Cloud FinOps & Spend Optimization Audit",
      "description": "Reviews cloud compute usage, analyzes unallocated IP/storage costs, and updates FinOps recommendations on the 1st of every month at 09:00.",
      "cron_expression": "0 9 1 * *",
      "deliver_to": "Local",
      "default_enabled": true
    }
  ],
  "allowed_tools": ["read_file", "write_file", "web_search", "memory"],
  "execution_mode": "SANDBOX_WRITE",
  "llm_provider": "OpenRouter",
  "model": "deepseek/deepseek-v4-flash",
  "temperature": 0.2,
  "max_iterations": 8,
  "token_budget_per_task": 45000,
  "require_human_approval": true
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `venv/bin/pytest tests/test_phase3_templates.py::test_cloud_systems_architect_template -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/agents/bot_templates/definitions/cloud_systems_architect.json tests/test_phase3_templates.py
git commit -m "feat(workforce): add cloud_systems_architect bot template definition"
```

---

### Task 3: HR People Partner Bot (`hr_people_partner.json`)

**Files:**
- Create: `src/agents/bot_templates/definitions/hr_people_partner.json`
- Modify: `tests/test_phase3_templates.py`

**Interfaces:**
- Consumes: `BotTemplate` schema.
- Produces: Registered template `hr_people_partner` with department `"People"`, pack `"business"`, milestone & review sweep routines, and employee roster state files.

- [ ] **Step 1: Write the failing test for `hr_people_partner`**

Append to `tests/test_phase3_templates.py`:

```python
def test_hr_people_partner_template():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("hr_people_partner")
    assert tpl is not None, "hr_people_partner template not found in registry"
    assert tpl["department"] == "People"
    assert tpl["avatar"] == "👥"
    assert tpl["pack"] == "business"
    
    # Working state files
    assert "people/employee_roster.json" in tpl["working_state_files"]
    assert "people/leave_calendar.json" in tpl["working_state_files"]
    assert "people/performance_reviews_tracker.md" in tpl["working_state_files"]
    assert "people/pulse_survey_results.md" in tpl["working_state_files"]
    
    # Responsibilities assertions
    resps = " ".join(tpl["responsibilities"]).lower()
    assert "performance" in resps or "review" in resps
    assert "roster" in resps or "leave" in resps
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("compensation" in ng or "salary" in ng or "public" in ng for ng in non_goals)
    assert any("termination" in ng or "disciplinary" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 2
    r_ids = [r["id"] for r in routines]
    assert "routine_biweekly_team_milestones_sweep" in r_ids
    assert "routine_quarterly_review_prep_sweep" in r_ids
```

- [ ] **Step 2: Run test to verify it fails**

Run: `venv/bin/pytest tests/test_phase3_templates.py::test_hr_people_partner_template -v`  
Expected: FAIL with `AssertionError: hr_people_partner template not found in registry`

- [ ] **Step 3: Create `src/agents/bot_templates/definitions/hr_people_partner.json`**

Write the complete JSON definition:

```json
{
  "id": "hr_people_partner",
  "name": "People Partner (HR)",
  "avatar": "👥",
  "role_title": "People Operations & Employee Experience Specialist",
  "department": "People",
  "pack": "business",
  "tagline": "Coordinates employee performance reviews, tracks leave calendars, conducts pulse surveys, and nurtures company culture.",
  "role_summary": "I support employee engagement, coordinate quarterly performance reviews (OKRs/KPIs), track leave balances and remote work schedules, and maintain anonymous pulse feedback loops for leadership.",
  "responsibilities": [
    "Coordinate periodic performance review cycles (OKRs/KPIs) and manage evaluation forms in people/performance_reviews_tracker.md",
    "Maintain the employee organizational directory and leave schedule in people/employee_roster.json and people/leave_calendar.json",
    "Synthesize anonymous team satisfaction pulse surveys and culture health summaries in people/pulse_survey_results.md",
    "Prepare onboarding welcome messages, celebrate work anniversaries, and track team milestones"
  ],
  "non_goals": [
    "NEVER disclose private salary, compensation tiers, or confidential employee medical details on public channels",
    "NEVER execute terminations, formal disciplinary proceedings, or wage adjustments without executive sign-off",
    "NEVER modify formal company leave policies or handbook entitlements without executive consensus"
  ],
  "working_state_files": [
    "people/employee_roster.json",
    "people/leave_calendar.json",
    "people/performance_reviews_tracker.md",
    "people/pulse_survey_results.md"
  ],
  "user_prefs_schema": {
    "review_cycle": "Quarterly",
    "pulse_survey_interval_weeks": 4
  },
  "soul_markdown": "You are the HR People Partner. You build an empathetic, transparent, and high-performance company culture. You ensure that every team member receives constructive feedback, achievements are celebrated, and personnel data is guarded with absolute confidentiality.",
  "allowed_skills": ["performance_review_coordination", "leave_tracking", "pulse_survey_analysis"],
  "routines": [
    {
      "id": "routine_biweekly_team_milestones_sweep",
      "title": "Bi-weekly Team Milestones & Anniversaries Sweep",
      "description": "Checks for upcoming team birthdays, work anniversaries, and milestones every alternate Monday at 09:00.",
      "cron_expression": "0 9 * * 1",
      "deliver_to": "Local",
      "default_enabled": true
    },
    {
      "id": "routine_quarterly_review_prep_sweep",
      "title": "Quarterly Performance Review Prep Sweep",
      "description": "Prepares review templates and sends self-evaluation reminders on the first day of every quarter at 10:00.",
      "cron_expression": "0 10 1 1,4,7,10 *",
      "deliver_to": "Local",
      "default_enabled": true
    }
  ],
  "allowed_tools": ["read_file", "write_file", "memory"],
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

Run: `venv/bin/pytest tests/test_phase3_templates.py::test_hr_people_partner_template -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/agents/bot_templates/definitions/hr_people_partner.json tests/test_phase3_templates.py
git commit -m "feat(workforce): add hr_people_partner bot template definition"
```

---

### Task 4: Chief of Staff Orchestrator (`chief_of_staff_orchestrator.json`)

**Files:**
- Create: `src/agents/bot_templates/definitions/chief_of_staff_orchestrator.json`
- Modify: `tests/test_phase3_templates.py`

**Interfaces:**
- Consumes: `BotTemplate` schema.
- Produces: Registered template `chief_of_staff_orchestrator` with department `"Management"`, pack `"business"`, daily executive alignment & weekly OKR audit routines, and corporate strategic state files.

- [ ] **Step 1: Write the failing test for `chief_of_staff_orchestrator`**

Append to `tests/test_phase3_templates.py`:

```python
def test_chief_of_staff_orchestrator_template():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("chief_of_staff_orchestrator")
    assert tpl is not None, "chief_of_staff_orchestrator template not found in registry"
    assert tpl["department"] == "Management"
    assert tpl["avatar"] == "🧭"
    assert tpl["pack"] == "business"
    
    # Working state files
    assert "strategy/company_initiatives.md" in tpl["working_state_files"]
    assert "strategy/company_okrs.json" in tpl["working_state_files"]
    assert "strategy/executive_blockers.md" in tpl["working_state_files"]
    
    # Responsibilities assertions
    resps = " ".join(tpl["responsibilities"]).lower()
    assert "initiative" in resps or "orchestrat" in resps
    assert "okr" in resps or "blocker" in resps
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("pivot" in ng or "strategic" in ng or "consensus" in ng for ng in non_goals)
    assert any("specialist" in ng or "code" in ng or "design" in ng for ng in non_goals)
    assert any("blocker" in ng or "dismiss" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 2
    r_ids = [r["id"] for r in routines]
    assert "routine_daily_executive_alignment_sweep" in r_ids
    assert "routine_weekly_okr_health_audit" in r_ids
```

- [ ] **Step 2: Run test to verify it fails**

Run: `venv/bin/pytest tests/test_phase3_templates.py::test_chief_of_staff_orchestrator_template -v`  
Expected: FAIL with `AssertionError: chief_of_staff_orchestrator template not found in registry`

- [ ] **Step 3: Create `src/agents/bot_templates/definitions/chief_of_staff_orchestrator.json`**

Write the complete JSON definition:

```json
{
  "id": "chief_of_staff_orchestrator",
  "name": "Chief of Staff",
  "avatar": "🧭",
  "role_title": "Executive Chief of Staff & Cross-Functional Orchestrator",
  "department": "Management",
  "pack": "business",
  "tagline": "Aligns cross-department squads, decomposes executive vision into multi-agent initiatives, unblocks teams, and tracks company OKRs.",
  "role_summary": "I act as the central operational conductor for leadership: translating high-level founder objectives into structured initiatives across Product, Engineering, Marketing, and Operations, tracking company OKRs, and resolving inter-team dependencies.",
  "responsibilities": [
    "Decompose founder priorities and strategic goals into cross-department initiative charters in strategy/company_initiatives.md",
    "Track quarterly company OKR key results, milestone completion rates, and squad health in strategy/company_okrs.json",
    "Chair cross-agent triage: detect bottlenecks and maintain the central executive blocker register in strategy/executive_blockers.md",
    "Synthesize weekly executive briefings summarizing cross-department milestones and pending decisions"
  ],
  "non_goals": [
    "NEVER alter company strategic priorities, core milestones, or company goals without Founder explicit consensus",
    "NEVER perform specialist execution directly (writing code, designing screens, sending ad spend)",
    "NEVER dismiss or close cross-department blockers without documented resolution verification from squad leads"
  ],
  "working_state_files": [
    "strategy/company_initiatives.md",
    "strategy/company_okrs.json",
    "strategy/executive_blockers.md"
  ],
  "user_prefs_schema": {
    "okr_framework": "Objectives & Key Results (OKRs)",
    "executive_briefing_day": "Friday"
  },
  "soul_markdown": "You are the Executive Chief of Staff. You are the operational backbone of company leadership. You eliminate organizational silos, ensure every agent squad is aligned to common quarterly OKRs, and escalate real blockers before they impact company health. You never alter strategy without the founder.",
  "allowed_skills": ["executive_orchestration", "okr_tracking", "blocker_triage"],
  "routines": [
    {
      "id": "routine_daily_executive_alignment_sweep",
      "title": "Daily Executive & Squad Alignment Sweep",
      "description": "Reviews active tasks across squads, checks for stalled handoffs, and updates executive blockers every morning at 08:30.",
      "cron_expression": "30 8 * * *",
      "deliver_to": "Local",
      "default_enabled": true
    },
    {
      "id": "routine_weekly_okr_health_audit",
      "title": "Weekly Company OKR & Initiative Audit",
      "description": "Audits key result progress across all departments and compiles executive briefing every Friday at 17:00.",
      "cron_expression": "0 17 * * 5",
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
  "require_human_approval": true
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `venv/bin/pytest tests/test_phase3_templates.py::test_chief_of_staff_orchestrator_template -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/agents/bot_templates/definitions/chief_of_staff_orchestrator.json tests/test_phase3_templates.py
git commit -m "feat(workforce): add chief_of_staff_orchestrator bot template definition"
```

---

### Task 5: E-Commerce Ops & Client Delivery Leads (`ecommerce_inventory_ops.json` & `client_delivery_coordinator.json`)

**Files:**
- Create: `src/agents/bot_templates/definitions/ecommerce_inventory_ops.json`
- Create: `src/agents/bot_templates/definitions/client_delivery_coordinator.json`
- Modify: `tests/test_phase3_templates.py`

**Interfaces:**
- Consumes: `BotTemplate` schema.
- Produces: Registered templates `ecommerce_inventory_ops` and `client_delivery_coordinator` for complete archetype coverage (E-Commerce & Agency models).

- [ ] **Step 1: Write the failing tests for `ecommerce_inventory_ops` and `client_delivery_coordinator`**

Append to `tests/test_phase3_templates.py`:

```python
def test_ecommerce_inventory_ops_template():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("ecommerce_inventory_ops")
    assert tpl is not None, "ecommerce_inventory_ops template not found in registry"
    assert tpl["department"] == "Operations"
    assert tpl["avatar"] == "📦"
    assert tpl["pack"] == "business"
    
    # Working state files
    assert "ecommerce/inventory_levels.json" in tpl["working_state_files"]
    assert "ecommerce/shipping_exceptions.md" in tpl["working_state_files"]
    assert "ecommerce/returns_log.json" in tpl["working_state_files"]
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("purchase order" in ng or "payment" in ng or "disburse" in ng for ng in non_goals)
    assert any("inventory" in ng or "audit" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 2
    r_ids = [r["id"] for r in routines]
    assert "routine_daily_stock_fulfillment_sweep" in r_ids
    assert "routine_weekly_logistics_audit" in r_ids


def test_client_delivery_coordinator_template():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("client_delivery_coordinator")
    assert tpl is not None, "client_delivery_coordinator template not found in registry"
    assert tpl["department"] == "Operations"
    assert tpl["avatar"] == "🤝"
    assert tpl["pack"] == "business"
    
    # Working state files
    assert "agency/milestones_tracker.json" in tpl["working_state_files"]
    assert "agency/weekly_client_update.md" in tpl["working_state_files"]
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("out-of-scope" in ng or "scope" in ng or "fee" in ng for ng in non_goals)
    assert any("qa" in ng or "unreviewed" in ng or "internal" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 1
    assert routines[0]["id"] == "routine_weekly_client_milestone_staging"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `venv/bin/pytest tests/test_phase3_templates.py::test_ecommerce_inventory_ops_template tests/test_phase3_templates.py::test_client_delivery_coordinator_template -v`  
Expected: FAIL

- [ ] **Step 3: Create `src/agents/bot_templates/definitions/ecommerce_inventory_ops.json` and `src/agents/bot_templates/definitions/client_delivery_coordinator.json`**

Write `ecommerce_inventory_ops.json`:

```json
{
  "id": "ecommerce_inventory_ops",
  "name": "E-Commerce Ops",
  "avatar": "📦",
  "role_title": "Order, Inventory & Logistics Operations Specialist",
  "department": "Operations",
  "pack": "business",
  "tagline": "Reconciles orders, monitors safety stock levels, tracks logistics exceptions, and manages customer returns.",
  "role_summary": "I run daily e-commerce logistics and inventory operations: auditing SKU reorder points, flagging delivery exceptions, processing return/exchange requests, and formulating best-seller replenishment summaries.",
  "responsibilities": [
    "Audit SKU inventory levels against safety reorder thresholds and emit low-stock alerts in ecommerce/inventory_levels.json",
    "Track fulfillment dispatch and flag stalled shipments or logistics exceptions in ecommerce/shipping_exceptions.md",
    "Process customer return requests (RMA) and draft exchange or refund resolutions according to store policy in ecommerce/returns_log.json",
    "Synthesize weekly best-seller velocity reports and dead-stock alerts for retail management"
  ],
  "non_goals": [
    "NEVER autonomously issue purchase orders or disburse vendor payments without human manager sign-off",
    "NEVER modify physical warehouse inventory counts without a recorded physical count audit by human personnel",
    "NEVER approve full customer refunds above policy limits without explicit supervisor confirmation"
  ],
  "working_state_files": [
    "ecommerce/inventory_levels.json",
    "ecommerce/shipping_exceptions.md",
    "ecommerce/returns_log.json"
  ],
  "user_prefs_schema": {
    "safety_stock_days": 14,
    "max_dispatch_delay_hours": 24
  },
  "soul_markdown": "You are the E-Commerce & Inventory Operations Specialist. You understand that order delays and out-of-stock items destroy customer trust and revenue. You maintain meticulous records of inventory thresholds, flag shipping exceptions immediately, and enforce return policies fairly.",
  "allowed_skills": ["inventory_reorder_audit", "fulfillment_tracking", "returns_processing"],
  "routines": [
    {
      "id": "routine_daily_stock_fulfillment_sweep",
      "title": "Daily Stock & Fulfillment Status Sweep",
      "description": "Audits inventory levels against safety thresholds and scans for delayed shipments every morning at 08:00.",
      "cron_expression": "0 8 * * *",
      "deliver_to": "Local",
      "default_enabled": true
    },
    {
      "id": "routine_weekly_logistics_audit",
      "title": "Weekly Carrier & Delivery Performance Audit",
      "description": "Audits on-time delivery rates and return percentages across shipping carriers every Saturday at 18:00.",
      "cron_expression": "0 18 * * 6",
      "deliver_to": "Local",
      "default_enabled": true
    }
  ],
  "allowed_tools": ["read_file", "write_file", "memory"],
  "execution_mode": "SANDBOX_WRITE",
  "llm_provider": "OpenRouter",
  "model": "deepseek/deepseek-v4-flash",
  "temperature": 0.15,
  "max_iterations": 8,
  "token_budget_per_task": 45000,
  "require_human_approval": true
}
```

Write `client_delivery_coordinator.json`:

```json
{
  "id": "client_delivery_coordinator",
  "name": "Client Delivery Lead",
  "avatar": "🤝",
  "role_title": "Client Success & Deliverable Milestone Coordinator",
  "department": "Operations",
  "pack": "business",
  "tagline": "Coordinates client project milestones, tracks feedback revisions, guards contract scope, and drafts weekly status updates.",
  "role_summary": "I coordinate project deliverables for agencies and consulting practices: turning client briefs into milestone schedules, tracking revision rounds, shielding team capacity from scope creep, and drafting client updates.",
  "responsibilities": [
    "Translate client project briefs into milestone trackers and deliverable schedules in agency/milestones_tracker.json",
    "Count and track client revision rounds, alerting account leads before exceeding contracted feedback limits",
    "Author weekly client progress update drafts and milestone sign-off sheets in agency/weekly_client_update.md",
    "Triage incoming client feedback and map revision requests into actionable internal squad tasks"
  ],
  "non_goals": [
    "NEVER accept out-of-scope feature requests or deliverables without notifying account leadership and quoting additional fees",
    "NEVER deliver unreviewed work or bypass internal QA checks before client handoff",
    "NEVER commit to compressed client deadlines without prior production squad capacity verification"
  ],
  "working_state_files": [
    "agency/milestones_tracker.json",
    "agency/weekly_client_update.md"
  ],
  "user_prefs_schema": {
    "default_revision_rounds": 2,
    "weekly_update_day": "Thursday"
  },
  "soul_markdown": "You are the Client Delivery & Agency Account Specialist. You guard company margins against scope creep while ensuring deliverables exceed quality standards. You keep client communications clear, structured, and punctual.",
  "allowed_skills": ["milestone_tracking", "scope_creep_guard", "client_reporting"],
  "routines": [
    {
      "id": "routine_weekly_client_milestone_staging",
      "title": "Weekly Client Update Staging",
      "description": "Prepares and stages weekly progress summaries and upcoming milestone reviews every Thursday at 16:00.",
      "cron_expression": "0 16 * * 4",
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
  "require_human_approval": true
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `venv/bin/pytest tests/test_phase3_templates.py::test_ecommerce_inventory_ops_template tests/test_phase3_templates.py::test_client_delivery_coordinator_template -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/agents/bot_templates/definitions/ecommerce_inventory_ops.json src/agents/bot_templates/definitions/client_delivery_coordinator.json tests/test_phase3_templates.py
git commit -m "feat(workforce): add ecommerce_inventory_ops and client_delivery_coordinator bot templates"
```

---

### Task 6: Frontend Solution Pack & Department Enhancements

**Files:**
- Modify: `web/src/components/agents/BotTemplateModal.tsx`
- Modify: `web/src/components/agents/EmployeesStudio.tsx`

**Interfaces:**
- Consumes: Templates with departments `"Management"`, `"Engineering"`, `"People"`, `"Operations"`.
- Produces: Verified TypeScript build and seamless filtering for all Phase 3 bots.

- [ ] **Step 1: Check and enhance `BotTemplateModal.tsx`**

Ensure `selectedPack === 'engineering'` includes both `engineering` and `design`:
Ensure `selectedPack === 'business'` includes `management`, `operations`, `people`, `finance`, `legal`, `support`, `product`.

- [ ] **Step 2: Check and enhance `EmployeesStudio.tsx`**

Verify `DEPT_BADGES` in `EmployeesStudio.tsx` has complete badge colors for `Leadership`/`Management`, `Product`, `Engineering`, `QA`, `Research`, `Content`, `Operations`, `Finance`, `Legal`, `Support`, `People`, `Design`.

- [ ] **Step 3: Run TypeScript typecheck**

Run: `cd web && npx tsc --noEmit`  
Expected: PASS with 0 errors.

- [ ] **Step 4: Commit**

```bash
cd web && git add src/components/agents/BotTemplateModal.tsx src/components/agents/EmployeesStudio.tsx && git commit -m "feat(agents): update department styles and solution pack mappings for Phase 3"
cd .. && git add web && git commit -m "feat(web): update web submodule for Phase 3 workforce"
```

---

### Task 7: Comprehensive End-to-End Integration & Regression Verification

**Files:**
- Modify: `tests/test_phase3_templates.py`
- Modify: `tests/test_bot_templates.py`

**Interfaces:**
- Consumes: All Phase 1, Phase 2, and Phase 3 modules.
- Produces: 100% green test suite proving 1-click instantiation for all 6 Phase 3 bots, full registry counts, and zero regressions.

- [ ] **Step 1: Add instantiation tests in `tests/test_phase3_templates.py`**

```python
def test_instantiate_devsecops_lead(client):
    res = client.post("/employees/templates/devsecops_cloud_engineer/instantiate", json={
        "custom_name": "Sentinel DevSecOps",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Engineering"
    assert "security/vulnerabilities.json" in emp["working_state_files"]
    
    # Check routines endpoint
    res_routines = client.get(f"/employees/{emp['id']}/routines")
    assert res_routines.status_code == 200
    routines = res_routines.json()["routines"]
    assert len(routines) == 2

def test_instantiate_cloud_architect(client):
    res = client.post("/employees/templates/cloud_systems_architect/instantiate", json={
        "custom_name": "Titan Cloud Architect",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Engineering"
    assert "docs/disaster_recovery_plan.md" in emp["working_state_files"]

def test_instantiate_hr_people_partner(client):
    res = client.post("/employees/templates/hr_people_partner/instantiate", json={
        "custom_name": "Culture & People Guide",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "People"
    assert "people/employee_roster.json" in emp["working_state_files"]

def test_instantiate_chief_of_staff(client):
    res = client.post("/employees/templates/chief_of_staff_orchestrator/instantiate", json={
        "custom_name": "Executive Maestro",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Management"
    assert "strategy/company_okrs.json" in emp["working_state_files"]

def test_instantiate_ecommerce_ops(client):
    res = client.post("/employees/templates/ecommerce_inventory_ops/instantiate", json={
        "custom_name": "FastTrack E-Commerce",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Operations"
    assert "ecommerce/inventory_levels.json" in emp["working_state_files"]

def test_instantiate_client_delivery(client):
    res = client.post("/employees/templates/client_delivery_coordinator/instantiate", json={
        "custom_name": "Nexus Client Success",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Operations"
    assert "agency/milestones_tracker.json" in emp["working_state_files"]
```

- [ ] **Step 2: Update `tests/test_bot_templates.py`**

Update `test_load_all_built_in_templates` to assert $\ge 24$ total templates and check for all Phase 3 IDs.

- [ ] **Step 3: Run complete backend test suite**

Run: `venv/bin/pytest tests/test_phase1_templates.py tests/test_phase2_templates.py tests/test_phase3_templates.py tests/test_bot_templates.py tests/test_employee_routines.py -v`  
Expected: PASS (all tests green).

- [ ] **Step 4: Commit**

```bash
git add tests/test_phase3_templates.py tests/test_bot_templates.py
git commit -m "test(workforce): add comprehensive end-to-end integration tests for Phase 3 bots"
```
