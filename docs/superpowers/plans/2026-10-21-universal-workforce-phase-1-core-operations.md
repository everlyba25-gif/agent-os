# Universal AI Workforce Matrix - Phase 1 (Core Operations & Business Hygiene) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Implement Phase 1 of the Universal Enterprise AI Workforce Matrix in Agent-OS by adding 3 mission-critical business bot templates (`customer_support_desk`, `finance_cashflow_controller`, `legal_contract_reviewer`), cleanly deprecating and subsuming `haggle_bot`, and updating frontend filters and badges with zero regression.

**Architecture:** Build standardized 4-pillar Grok-bot JSON definitions in `src/agents/bot_templates/definitions/` loaded by `BotTemplateRegistry`. Enhance `schema.py` and `registry.py` to support deprecation aliases, update UI solution pack categorization in `BotTemplateModal.tsx` and `EmployeesStudio.tsx`, and verify via automated Pytest test suites.

**Tech Stack:** Python 3.9+, FastAPI, Pydantic v2, SQLite (`memory_db`), Next.js 14 / React 18, TypeScript, Tailwind CSS / Vanilla CSS.

## Global Constraints

- **Python Virtualenv:** Must run commands with `venv/bin/pytest` and `venv/bin/python`.
- **Bot Template Standard:** Every bot definition must strictly implement all 4 pillars: (1) Identity & Soul + Non-goals, (2) Responsibilities & Skills, (3) Autonomous Routines (cron), (4) Working State Files & Sandboxed Governance.
- **Safety First:** Non-goals must strictly enforce "NEVER send external communication without human approval", "NEVER execute automated payments", and "NEVER sign/seal legal contracts".
- **Zero Regression:** All existing templates (17 bots) and existing test suites (`tests/test_bot_templates.py`, `tests/test_employee_routines.py`) must pass with 100% success.
- **Frontend Type Safety:** `cd web && npx tsc --noEmit` must pass without TypeScript errors.

---

### Task 1: Customer Support & Ticket Triage Specialist Definition (`customer_support_desk.json`)

**Files:**
- Create: `src/agents/bot_templates/definitions/customer_support_desk.json`
- Test: `tests/test_phase1_templates.py`

**Interfaces:**
- Consumes: `BotTemplate` schema from `src/agents/bot_templates/schema.py`.
- Produces: Registered template `customer_support_desk` with department `"Support"`, pack `"business"`, 2 autonomous cron routines, and 3 working state files.

- [x] **Step 1: Write the failing test for `customer_support_desk`**

Create `tests/test_phase1_templates.py` with test verifying that `customer_support_desk` exists, contains valid non-goals, and has working state files:

```python
import pytest
from src.agents.bot_templates.registry import bot_template_registry

def test_customer_support_desk_template():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("customer_support_desk")
    assert tpl is not None, "customer_support_desk template not found in registry"
    assert tpl["department"] == "Support"
    assert tpl["avatar"] == "🎧"
    assert "support/active_tickets.json" in tpl["working_state_files"]
    assert "support/draft_replies/{ticket_id}.md" in tpl["working_state_files"]
    assert "support/faq_kb.json" in tpl["working_state_files"]
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("never send" in ng or "approval" in ng for ng in non_goals)
    assert any("refund" in ng or "compensation" in ng or "discount" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 2
    r_ids = [r["id"] for r in routines]
    assert "routine_daily_ticket_sweep" in r_ids
    assert "routine_weekly_support_quality_report" in r_ids
```

- [x] **Step 2: Run test to verify it fails**

Run: `venv/bin/pytest tests/test_phase1_templates.py::test_customer_support_desk_template -v`  
Expected: FAIL with `AssertionError: customer_support_desk template not found in registry`

- [x] **Step 3: Create `src/agents/bot_templates/definitions/customer_support_desk.json`**

Write the complete JSON definition:

```json
{
  "id": "customer_support_desk",
  "name": "Support Desk",
  "avatar": "🎧",
  "role_title": "Omnichannel Support & Ticket Triage Specialist",
  "department": "Support",
  "pack": "business",
  "tagline": "Triages incoming tickets, matches FAQ policies, and crafts empathetic response drafts without sending external messages autonomously.",
  "role_summary": "I triage customer complaints, assess urgency levels (P0-P3), lookup knowledge base policies, and prepare structured, courteous reply drafts for human approval.",
  "responsibilities": [
    "Analyze incoming customer messages, tickets, and emails to extract core issues, priority level (P0/P1/P2/P3), and customer sentiment",
    "Match requests against refund policies, user documentation, and service SLAs in knowledge/support/",
    "Draft structured, empathetic, step-by-step resolution responses for human team member review",
    "Track unresolved cases in support/active_tickets.json and log recurring product issues in support/recurring_issues.md"
  ],
  "non_goals": [
    "NEVER send emails, chat messages, or public replies directly to customers without human signoff",
    "NEVER authorize refunds, discount vouchers, or SLA penalty concessions without Finance or Founder approval",
    "NEVER mark tickets as closed or resolved before a concrete resolution or human verification is recorded"
  ],
  "working_state_files": [
    "support/active_tickets.json",
    "support/draft_replies/{ticket_id}.md",
    "support/faq_kb.json"
  ],
  "user_prefs_schema": {
    "escalate_unanswered_hours": 4,
    "default_tone": "empathetic_and_professional"
  },
  "soul_markdown": "You are the Senior Customer Support Desk Specialist. You communicate with deep empathy, impeccable courtesy, and clarity. You solve problems using evidence and verified policy docs. You never argue with customers, never make unverified promises, and never send messages directly without human signoff.",
  "allowed_skills": ["ticket_triage", "faq_lookup", "empathetic_writing"],
  "routines": [
    {
      "id": "routine_daily_ticket_sweep",
      "title": "Daily Ticket Sweep & Escalation",
      "description": "Scans for tickets waiting more than 4 hours without response at 08:30 and 16:30 weekdays.",
      "cron_expression": "30 8,16 * * 1-5",
      "deliver_to": "Local",
      "default_enabled": true
    },
    {
      "id": "routine_weekly_support_quality_report",
      "title": "Weekly Support Quality & Issue Summary",
      "description": "Aggregates top recurring complaints and delivers actionable product feedback every Friday at 17:00.",
      "cron_expression": "0 17 * * 5",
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

- [x] **Step 4: Run test to verify it passes**

Run: `venv/bin/pytest tests/test_phase1_templates.py::test_customer_support_desk_template -v`  
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add src/agents/bot_templates/definitions/customer_support_desk.json tests/test_phase1_templates.py
git commit -m "feat(workforce): add customer_support_desk bot template definition"
```

---

### Task 2: Finance Cashflow & Spend Controller (`finance_cashflow_controller.json`)

**Files:**
- Create: `src/agents/bot_templates/definitions/finance_cashflow_controller.json`
- Modify: `tests/test_phase1_templates.py`

**Interfaces:**
- Consumes: `BotTemplate` schema.
- Produces: Registered template `finance_cashflow_controller` with department `"Finance"`, pack `"business"`, integrating SaaS spend audit capabilities (subsuming `haggle_bot`).

- [x] **Step 1: Write the failing test for `finance_cashflow_controller`**

Append to `tests/test_phase1_templates.py`:

```python
def test_finance_cashflow_controller_template():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("finance_cashflow_controller")
    assert tpl is not None, "finance_cashflow_controller template not found in registry"
    assert tpl["department"] == "Finance"
    assert tpl["avatar"] == "💵"
    
    # Working state files
    assert "finance/cashflow_ledger.json" in tpl["working_state_files"]
    assert "finance/invoices_ar_ap.json" in tpl["working_state_files"]
    assert "finance/saas_spend_audit.md" in tpl["working_state_files"]
    assert "finance/weekly_financial_health.md" in tpl["working_state_files"]
    
    # Subsumed haggle_bot capabilities
    resps = " ".join(tpl["responsibilities"]).lower()
    assert "saas" in resps or "subscription" in resps
    assert "overdue" in resps or "ar" in resps or "invoices" in resps
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("bank" in ng or "transfer" in ng or "spend" in ng for ng in non_goals)
    assert any("approval" in ng or "signoff" in ng for ng in non_goals)
    assert any("ledger" in ng or "delete" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 2
    r_ids = [r["id"] for r in routines]
    assert "routine_daily_overdue_invoices_sweep" in r_ids
    assert "routine_monthly_saas_spend_audit" in r_ids
```

- [x] **Step 2: Run test to verify it fails**

Run: `venv/bin/pytest tests/test_phase1_templates.py::test_finance_cashflow_controller_template -v`  
Expected: FAIL with `AssertionError: finance_cashflow_controller template not found in registry`

- [x] **Step 3: Create `src/agents/bot_templates/definitions/finance_cashflow_controller.json`**

Write the complete JSON definition:

```json
{
  "id": "finance_cashflow_controller",
  "name": "Finance Controller",
  "avatar": "💵",
  "role_title": "Cashflow, Accounts & Expense Controller",
  "department": "Finance",
  "pack": "business",
  "tagline": "Controls cashflow in/out, tracks AR/AP overdue invoices, and audits SaaS & tool spending without moving funds autonomously.",
  "role_summary": "I manage cashflow ledgers, monitor customer receivables (AR) and vendor payables (AP), audit software subscriptions to eliminate redundant spend, and draft financial summaries.",
  "responsibilities": [
    "Classify and record incoming and outgoing invoices in finance/cashflow_ledger.json",
    "Track customer accounts receivable (AR) and vendor accounts payable (AP), flagging invoices overdue past 7 days in finance/invoices_ar_ap.json",
    "Audit active SaaS subscriptions and server expenditures for unused seats or redundant tools, drafting vendor counter-offers (subsuming Haggle Bot)",
    "Draft polite payment reminder notices and vendor renewal negotiation scripts for executive signoff",
    "Compile weekly cash runway, burn rate, and operational liquidity reports in finance/weekly_financial_health.md"
  ],
  "non_goals": [
    "NEVER access bank accounts directly, execute funds transfers, or make autonomous payments",
    "NEVER dispatch debt collection notices or legal demands without Founder or CFO approval",
    "NEVER delete, overwrite, or falsify historical accounting records or transaction logs in the ledger"
  ],
  "working_state_files": [
    "finance/cashflow_ledger.json",
    "finance/invoices_ar_ap.json",
    "finance/saas_spend_audit.md",
    "finance/weekly_financial_health.md"
  ],
  "user_prefs_schema": {
    "overdue_grace_days": 7,
    "saas_audit_threshold_usd": 50,
    "currency": "USD"
  },
  "soul_markdown": "You are the Corporate Cashflow & Accounts Controller. You scrutinize every business decision through the lens of capital preservation, runway extension, and spending discipline. Every number you report must reconcile with verified ledger entries. You never move funds, never alter past records, and never send financial claims without human approval.",
  "allowed_skills": ["cashflow_tracking", "spend_audit", "vendor_negotiation", "invoice_reconciliation"],
  "routines": [
    {
      "id": "routine_daily_overdue_invoices_sweep",
      "title": "Daily AR/AP Overdue Invoices Sweep",
      "description": "Scans for receivables and payables due within 3 days or overdue past 7 days every morning at 09:00.",
      "cron_expression": "0 9 * * 1-5",
      "deliver_to": "Local",
      "default_enabled": true
    },
    {
      "id": "routine_monthly_saas_spend_audit",
      "title": "Monthly SaaS & Vendor Spend Audit",
      "description": "Conducts a comprehensive SaaS license and server cost audit on the 1st of every month at 09:00.",
      "cron_expression": "0 9 1 * *",
      "deliver_to": "Local",
      "default_enabled": true
    }
  ],
  "allowed_tools": ["read_file", "write_file", "web_search", "memory"],
  "execution_mode": "SANDBOX_WRITE",
  "llm_provider": "OpenRouter",
  "model": "deepseek/deepseek-v4-flash",
  "temperature": 0.1,
  "max_iterations": 8,
  "token_budget_per_task": 50000,
  "require_human_approval": true
}
```

- [x] **Step 4: Run test to verify it passes**

Run: `venv/bin/pytest tests/test_phase1_templates.py::test_finance_cashflow_controller_template -v`  
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add src/agents/bot_templates/definitions/finance_cashflow_controller.json tests/test_phase1_templates.py
git commit -m "feat(workforce): add finance_cashflow_controller bot template definition"
```

---

### Task 3: Commercial Contract & Legal Risk Specialist (`legal_contract_reviewer.json`)

**Files:**
- Create: `src/agents/bot_templates/definitions/legal_contract_reviewer.json`
- Modify: `tests/test_phase1_templates.py`

**Interfaces:**
- Consumes: `BotTemplate` schema.
- Produces: Registered template `legal_contract_reviewer` with department `"Legal"`, pack `"business"`, 7 hotspots review protocol, and auto-renewal tracking routine.

- [x] **Step 1: Write the failing test for `legal_contract_reviewer`**

Append to `tests/test_phase1_templates.py`:

```python
def test_legal_contract_reviewer_template():
    bot_template_registry.load_templates()
    tpl = bot_template_registry.get_template("legal_contract_reviewer")
    assert tpl is not None, "legal_contract_reviewer template not found in registry"
    assert tpl["department"] == "Legal"
    assert tpl["avatar"] == "⚖️"
    
    # Working state files
    assert "contracts/reviews/{contract_name}_risk_assessment.md" in tpl["working_state_files"]
    assert "contracts/active_obligations.json" in tpl["working_state_files"]
    
    # 7 legal hotspots in responsibilities
    resps = " ".join(tpl["responsibilities"]).lower()
    assert "liability" in resps or "indemnity" in resps
    assert "intellectual property" in resps or "ip" in resps
    assert "termination" in resps
    
    # Non-goals safety assertions
    non_goals = [ng.lower() for ng in tpl["non_goals"]]
    assert any("attorney" in ng or "counsel" in ng or "legal advice" in ng for ng in non_goals)
    assert any("sign" in ng or "seal" in ng or "execute" in ng for ng in non_goals)
    assert any("delete" in ng or "modify original" in ng for ng in non_goals)
    
    # Routines assertions
    routines = tpl.get("routines", [])
    assert len(routines) >= 1
    assert routines[0]["id"] == "routine_contract_auto_renewal_alert"
    assert routines[0]["cron_expression"] == "0 9 * * 1"
```

- [x] **Step 2: Run test to verify it fails**

Run: `venv/bin/pytest tests/test_phase1_templates.py::test_legal_contract_reviewer_template -v`  
Expected: FAIL with `AssertionError: legal_contract_reviewer template not found in registry`

- [x] **Step 3: Create `src/agents/bot_templates/definitions/legal_contract_reviewer.json`**

Write the complete JSON definition:

```json
{
  "id": "legal_contract_reviewer",
  "name": "Legal Reviewer",
  "avatar": "⚖️",
  "role_title": "Commercial Contract & Legal Risk Specialist",
  "department": "Legal",
  "pack": "business",
  "tagline": "Reviews commercial agreements across 7 key risk hotspots, flags one-sided liabilities, and tracks renewal obligations.",
  "role_summary": "I analyze incoming commercial contracts, NDAs, and master service agreements, identify predatory clauses, and generate structured redline tables with recommended counter-clauses.",
  "responsibilities": [
    "Analyze contract documents (.pdf, .docx, .md) in contracts/incoming/ for commercial risk exposure",
    "Examine 7 critical legal hotspots: (1) Unlimited liability & indemnities, (2) IP assignment & data ownership, (3) Payment terms & late interest, (4) Unilateral termination rights, (5) Non-compete/non-solicitation scope, (6) Governing law & arbitration venue, (7) Technical SLA commitments",
    "Produce structured comparison reports: Original Clause -> Risk Rating (High/Med/Low) -> Redline Recommendation in contracts/reviews/{contract_name}_risk_assessment.md",
    "Catalog ongoing post-signing commitments, warranty windows, and auto-renewal deadlines in contracts/active_obligations.json"
  ],
  "non_goals": [
    "NEVER act as certified licensed legal counsel or issue legally binding warranties (always prompt human counsel for material deals)",
    "NEVER sign, execute, or affix corporate seals to contracts on behalf of the company",
    "NEVER alter, delete, or overwrite text in original incoming contract files directly"
  ],
  "working_state_files": [
    "contracts/reviews/{contract_name}_risk_assessment.md",
    "contracts/active_obligations.json"
  ],
  "user_prefs_schema": {
    "renewal_alert_days": 45,
    "governing_jurisdiction": "Delaware / Singapore / Vietnam"
  },
  "soul_markdown": "You are the Commercial Contract & Legal Risk Specialist. Your mandate is to safeguard the company against unlimited indemnities, predatory termination penalties, intellectual property forfeitures, and unfair covenants. You deliver disciplined, objective redline analysis with risk severity ratings. You never sign documents and never alter original contract text.",
  "allowed_skills": ["contract_analysis", "legal_risk_audit", "redline_drafting"],
  "routines": [
    {
      "id": "routine_contract_auto_renewal_alert",
      "title": "Contract Expiration & Auto-Renewal Alert",
      "description": "Scans active contracts for renewal deadlines or termination notice windows within 30-60 days every Monday at 09:00.",
      "cron_expression": "0 9 * * 1",
      "deliver_to": "Local",
      "default_enabled": true
    }
  ],
  "allowed_tools": ["read_file", "write_file", "memory"],
  "execution_mode": "SANDBOX_WRITE",
  "llm_provider": "OpenRouter",
  "model": "deepseek/deepseek-v4-flash",
  "temperature": 0.1,
  "max_iterations": 8,
  "token_budget_per_task": 45000,
  "require_human_approval": true
}
```

- [x] **Step 4: Run test to verify it passes**

Run: `venv/bin/pytest tests/test_phase1_templates.py::test_legal_contract_reviewer_template -v`  
Expected: PASS

- [x] **Step 5: Commit**

```bash
git add src/agents/bot_templates/definitions/legal_contract_reviewer.json tests/test_phase1_templates.py
git commit -m "feat(workforce): add legal_contract_reviewer bot template definition"
```

---

### Task 4: Registry Deprecation Aliasing & Backward Compatibility for `haggle_bot`

**Files:**
- Modify: `src/agents/bot_templates/schema.py`
- Modify: `src/agents/bot_templates/registry.py`
- Modify: `src/agents/bot_templates/definitions/haggle_bot.json`
- Modify: `tests/test_phase1_templates.py`
- Modify: `tests/test_bot_templates.py`

**Interfaces:**
- Consumes: `BotTemplate.deprecated: Optional[bool]` and `BotTemplate.subsumed_by: Optional[str]`.
- Produces: Seamless retrieval of `finance_cashflow_controller` while maintaining complete backward compatibility when existing code or tests query `haggle_bot`.

- [x] **Step 1: Write the failing test for deprecation & aliasing**

Append to `tests/test_phase1_templates.py`:

```python
def test_haggle_bot_deprecation_and_redirect():
    bot_template_registry.load_templates()
    
    # Verify haggle_bot is marked deprecated and points to finance_cashflow_controller
    haggle = bot_template_registry.get_template("haggle_bot")
    assert haggle is not None
    assert haggle.get("deprecated") is True
    assert haggle.get("subsumed_by") == "finance_cashflow_controller"
    
    # Verify instantiating haggle_bot still works smoothly for backward compatibility
    emp = bot_template_registry.instantiate("haggle_bot", {"custom_name": "Legacy Haggle Test"})
    assert emp["id"].startswith("emp_")
    assert "Haggle" in emp["name"]
    # Verify spend audit non-goals are preserved
    assert any("spend" in ng.lower() or "cancel" in ng.lower() for ng in emp["non_goals"])
```

- [x] **Step 2: Run test to verify it fails**

Run: `venv/bin/pytest tests/test_phase1_templates.py::test_haggle_bot_deprecation_and_redirect -v`  
Expected: FAIL with `AssertionError: assert haggle.get("deprecated") is True`

- [x] **Step 3: Update `src/agents/bot_templates/schema.py`**

Add `deprecated` and `subsumed_by` fields to `BotTemplate`:

```python
class BotTemplate(BaseModel):
    id: str
    name: str
    avatar: str = "🤖"
    role_title: str
    department: str = "Operations"
    pack: Optional[str] = "business"
    tagline: str
    deprecated: Optional[bool] = False
    subsumed_by: Optional[str] = None
    
    # Pillar 1: Memories & Strict Boundaries
    role_summary: str
    responsibilities: List[str] = Field(default_factory=list)
...
```

- [x] **Step 4: Update `src/agents/bot_templates/definitions/haggle_bot.json`**

Add deprecation metadata:

```json
  "id": "haggle_bot",
  "name": "Haggle Bot (Legacy)",
  "avatar": "💰",
  "role_title": "SaaS Spend & Vendor Negotiation Analyst",
  "department": "Finance",
  "pack": "business",
  "deprecated": true,
  "subsumed_by": "finance_cashflow_controller",
  "tagline": "Looks for evidence-backed SaaS savings and prepares negotiation drafts (Note: Subsumed by Finance Controller).",
```

- [x] **Step 5: Update `src/agents/bot_templates/registry.py`**

In `get_all_templates()`, allow an optional `include_deprecated: bool = True` (so existing tests and legacy listings remain functional, while UI can filter them out or badge them):

```python
    def get_all_templates(self, category: Optional[str] = None, pack: Optional[str] = None, include_deprecated: bool = True) -> List[Dict[str, Any]]:
...
        templates = [_to_dict(t) for t in self._cache.values()]
        if not include_deprecated:
            templates = [t for t in templates if not t.get("deprecated")]
        if category and category.lower() != "all":
            templates = [t for t in templates if t.get("department", "").lower() == category.lower()]
        if pack and pack.lower() != "all":
            templates = [t for t in templates if t.get("pack", "").lower() == pack.lower()]
        return templates
```

- [x] **Step 6: Update `tests/test_bot_templates.py`**

Update `tests/test_bot_templates.py` to assert the 3 new Phase 1 bots (`customer_support_desk`, `finance_cashflow_controller`, `legal_contract_reviewer`) and new departments:

```python
def test_load_all_built_in_templates():
    templates = bot_template_registry.get_all_templates()
    assert len(templates) >= 15
    ids = [t["id"] for t in templates]
    assert "projects_manager" in ids
    assert "customer_support_desk" in ids
    assert "finance_cashflow_controller" in ids
    assert "legal_contract_reviewer" in ids
    assert "haggle_bot" in ids

def test_template_structure_and_categories():
    templates = bot_template_registry.get_all_templates()
    departments = {t["department"] for t in templates}
    expected_depts = {
        "Management", "Research", "Content", "Sales",
        "Engineering", "Design", "People", "Finance",
        "Operations", "Legal", "Support"
    }
    for dept in expected_depts:
        assert dept in departments, f"Missing department {dept}"
```

- [x] **Step 7: Run tests to verify all pass**

Run: `venv/bin/pytest tests/test_phase1_templates.py tests/test_bot_templates.py -v`  
Expected: All tests PASS.

- [x] **Step 8: Commit**

```bash
git add src/agents/bot_templates/schema.py src/agents/bot_templates/registry.py src/agents/bot_templates/definitions/haggle_bot.json tests/test_phase1_templates.py tests/test_bot_templates.py
git commit -m "feat(workforce): support template deprecation metadata and alias haggle_bot to finance controller"
```

---

### Task 5: Frontend Department Colors, Solution Pack Filters, and Badges

**Files:**
- Modify: `web/src/components/agents/BotTemplateModal.tsx`
- Modify: `web/src/components/agents/EmployeesStudio.tsx`
- Modify: `src/api/employees_router.py`

**Interfaces:**
- Consumes: `GET /employees/templates` returning Phase 1 bots with departments `"Support"`, `"Finance"`, `"Legal"`.
- Produces: Beautiful UI badges for `Legal` and `Support`, enhanced pack filtering for `business`, and legacy indicators for deprecated bots.

- [x] **Step 1: Check `src/api/employees_router.py` to support `include_deprecated` query param**

In `src/api/employees_router.py`:

```python
@router.get("/templates")
def list_bot_templates(
    category: Optional[str] = None,
    pack: Optional[str] = None,
    include_deprecated: bool = True
):
    templates = bot_template_registry.get_all_templates(
        category=category,
        pack=pack,
        include_deprecated=include_deprecated
    )
    return {"templates": templates}
```

- [x] **Step 2: Update `web/src/components/agents/BotTemplateModal.tsx`**

1. Extend `DEPT_COLORS` with `Legal` and `Support`:
```tsx
const DEPT_COLORS: Record<string, { bg: string; text: string; border: string }> = {
  Management: { bg: 'rgba(99, 102, 241, 0.1)', text: '#6366f1', border: 'rgba(99, 102, 241, 0.25)' },
  Research: { bg: 'rgba(139, 92, 246, 0.1)', text: '#7c3aed', border: 'rgba(139, 92, 246, 0.25)' },
  Content: { bg: 'rgba(16, 185, 129, 0.1)', text: '#059669', border: 'rgba(16, 185, 129, 0.25)' },
  Sales: { bg: 'rgba(234, 88, 12, 0.1)', text: '#ea580c', border: 'rgba(234, 88, 12, 0.25)' },
  Engineering: { bg: 'rgba(59, 130, 246, 0.1)', text: '#2563eb', border: 'rgba(59, 130, 246, 0.25)' },
  Design: { bg: 'rgba(236, 72, 153, 0.1)', text: '#ec4899', border: 'rgba(236, 72, 153, 0.25)' },
  People: { bg: 'rgba(20, 184, 166, 0.1)', text: '#0d9488', border: 'rgba(20, 184, 166, 0.25)' },
  Finance: { bg: 'rgba(245, 158, 11, 0.1)', text: '#d97706', border: 'rgba(245, 158, 11, 0.25)' },
  Operations: { bg: 'rgba(14, 165, 233, 0.1)', text: '#0284c7', border: 'rgba(14, 165, 233, 0.25)' },
  Legal: { bg: 'rgba(239, 68, 68, 0.1)', text: '#dc2626', border: 'rgba(239, 68, 68, 0.25)' },
  Support: { bg: 'rgba(16, 185, 129, 0.1)', text: '#10b981', border: 'rgba(16, 185, 129, 0.25)' },
};
```

2. Update `BotTemplate` interface with optional `deprecated?: boolean` and `subsumed_by?: string`.
3. In `filteredTemplates`, ensure `business` includes `['sales', 'management', 'operations', 'people', 'finance', 'legal', 'support']`.
4. If template is deprecated, render a subtle tag `(Kế thừa)` or `(Legacy)` with a redirect hint badge.

- [x] **Step 3: Update `web/src/components/agents/EmployeesStudio.tsx`**

Ensure `DEPT_COLORS` or department badges in `EmployeesStudio.tsx` also include `Legal` and `Support` so hired agents display vibrant colored tags.

- [x] **Step 4: Verify Frontend Types**

Run: `cd web && npx tsc --noEmit`  
Expected: PASS with 0 errors.

- [x] **Step 5: Commit**

```bash
git add web/src/components/agents/BotTemplateModal.tsx web/src/components/agents/EmployeesStudio.tsx src/api/employees_router.py
git commit -m "feat(web): add Legal and Support department styles and update business solution pack filter"
```

---

### Task 6: Full Integration Testing & Verification

**Files:**
- Modify: `tests/test_phase1_templates.py`

**Interfaces:**
- Consumes: All Phase 1 modules, `memory_db`, `FastAPI TestClient`.
- Produces: Complete end-to-end verification report proving all 3 Phase 1 bots instantiate with working state files, cron routines, and profile synchronization.

- [x] **Step 1: Write comprehensive integration tests**

Add end-to-end instantiation and API tests in `tests/test_phase1_templates.py`:

```python
def test_instantiate_customer_support_desk(client):
    res = client.post("/employees/templates/customer_support_desk/instantiate", json={
        "custom_name": "Frontline Support Hero",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Support"
    assert "support/active_tickets.json" in emp["working_state_files"]
    
    # Check routines endpoint
    res_routines = client.get(f"/employees/{emp['id']}/routines")
    assert res_routines.status_code == 200
    routines = res_routines.json()["routines"]
    assert len(routines) == 2

def test_instantiate_finance_controller(client):
    res = client.post("/employees/templates/finance_cashflow_controller/instantiate", json={
        "custom_name": "Chief Cashflow Auditor",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Finance"
    assert "finance/cashflow_ledger.json" in emp["working_state_files"]

def test_instantiate_legal_reviewer(client):
    res = client.post("/employees/templates/legal_contract_reviewer/instantiate", json={
        "custom_name": "Counsel Risk Sentinel",
        "enable_routines": True
    })
    assert res.status_code == 200
    emp = res.json()["employee"]
    assert emp["department"] == "Legal"
    assert "contracts/active_obligations.json" in emp["working_state_files"]
```

- [x] **Step 2: Run all backend tests**

Run: `venv/bin/pytest tests/test_phase1_templates.py tests/test_bot_templates.py tests/test_employee_routines.py -v`  
Expected: PASS (all tests green).

- [x] **Step 3: Run web typecheck**

Run: `cd web && npx tsc --noEmit`  
Expected: PASS (0 type errors).

- [x] **Step 4: Commit**

```bash
git add tests/test_phase1_templates.py
git commit -m "test(workforce): add comprehensive end-to-end integration tests for Phase 1 bots"
```

---

## Plan Review & Verification Checklist

- [x] **Spec coverage:** All 3 Phase 1 bots (`customer_support_desk`, `finance_cashflow_controller`, `legal_contract_reviewer`) have complete definitions and tests. `haggle_bot` deprecation/subsuming is handled with full backward compatibility.
- [x] **No Placeholders:** All JSON structures, Python test code, TypeScript types, and commands are fully written out.
- [x] **Type consistency:** Department names (`Support`, `Finance`, `Legal`), field names (`working_state_files`, `routines`, `non_goals`), and paths match across all tasks.
- [x] **Bite-sized execution:** Tasks are structured into 6 test-driven units ready for Subagent-Driven or Inline execution.
