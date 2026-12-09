# AI-Company Standardization (Grok Bot Architecture) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Standardize the AI-Company system in `agent-os` by implementing Grok Bot's 4-pillar blueprint (Role boundaries, Modular skills/SOPs, Autonomous routines, Scoped tools), a ready-to-use Bot Template Marketplace with 12 enterprise templates across 9 departments, and artifact-driven workflow handoffs.

**Architecture:** Build a template registry in `src/agents/bot_templates/` containing 12 built-in specialist templates (Projects Manager, Cooper, Writing Bot, SEO Desk, Stills & Clips Desk, Outbound PG, GTM Loop Closer, Engineer Supervisor, Senior Developer, QA Reviewer, Figma Bro, Recruiting Coordinator, Haggle Bot, Office Ops Desk). Expose template endpoints in `src/api/employees_router.py`, compile deterministic system prompts in `src/agents/employee_manager.py`, link autonomous routines to `src/agents/crons/`, and provide a sleek "Tuyển Dụng Từ Mẫu" UI in `web/src/components/agents/EmployeesStudio.tsx`.

**Tech Stack:** Python 3.10+, FastAPI, Pydantic, SQLite (`src/memory/db.py`), Next.js 14, React 18, TypeScript, Tailwind CSS / Vanilla CSS, Lucide Icons.

---

## Global Constraints
- Preserve existing database schema and backward compatibility with previously created employees in `memory_db`.
- All generated system prompts must feature explicit **Responsibilities** and **Strict Non-Goals** to eliminate role creep.
- Working state must be treated as file-based artifacts (Markdown/JSON) rather than dirty in-memory conversation history.
- High-risk actions (sending emails, committing/merging to default branches, spending money) must enforce non-goals or approval gates.
- Code changes must adhere to existing project conventions and linting rules.

---

## Tasks

### Task 1: Create Bot Template Schema & 12 Built-in Templates Registry

**Files:**
- Create: `src/agents/bot_templates/__init__.py`
- Create: `src/agents/bot_templates/schema.py`
- Create: `src/agents/bot_templates/registry.py`
- Create: `src/agents/bot_templates/definitions/projects_manager.json`
- Create: `src/agents/bot_templates/definitions/cooper_intel.json`
- Create: `src/agents/bot_templates/definitions/writing_bot.json`
- Create: `src/agents/bot_templates/definitions/seo_aeo_desk.json`
- Create: `src/agents/bot_templates/definitions/stills_clips_desk.json`
- Create: `src/agents/bot_templates/definitions/outbound_prospecting.json`
- Create: `src/agents/bot_templates/definitions/gtm_loop_closer.json`
- Create: `src/agents/bot_templates/definitions/engineer_supervisor.json`
- Create: `src/agents/bot_templates/definitions/senior_developer.json`
- Create: `src/agents/bot_templates/definitions/qa_security_reviewer.json`
- Create: `src/agents/bot_templates/definitions/figma_bro.json`
- Create: `src/agents/bot_templates/definitions/recruiting_coordinator.json`
- Create: `src/agents/bot_templates/definitions/haggle_bot.json`
- Create: `src/agents/bot_templates/definitions/office_ops_desk.json`
- Test: `tests/test_bot_templates.py`

**Interfaces:**
- Produces:
  - `BotTemplateRegistry.get_all_templates(category: Optional[str] = None) -> List[Dict]`
  - `BotTemplateRegistry.get_template(template_id: str) -> Optional[Dict]`
  - `BotTemplateRegistry.instantiate(template_id: str, overrides: Dict) -> Dict`

- [x] **Step 1: Write test for Bot Template registry and schema validation**
  ```python
  # tests/test_bot_templates.py
  def test_load_all_built_in_templates():
      from src.agents.bot_templates.registry import bot_template_registry
      templates = bot_template_registry.get_all_templates()
      assert len(templates) >= 12
      ids = [t["id"] for t in templates]
      assert "projects_manager" in ids
      assert "cooper_intel" in ids
      assert "writing_bot" in ids
      assert "seo_aeo_desk" in ids
      assert "outbound_prospecting" in ids
      assert "gtm_loop_closer" in ids
      assert "engineer_supervisor" in ids
      assert "figma_bro" in ids
      assert "haggle_bot" in ids
      assert "office_ops_desk" in ids

  def test_template_strict_non_goals():
      from src.agents.bot_templates.registry import bot_template_registry
      pm = bot_template_registry.get_template("projects_manager")
      assert any("specialist" in ng.lower() for ng in pm["non_goals"])
      
      sales = bot_template_registry.get_template("outbound_prospecting")
      assert any("approval" in ng.lower() or "never send" in ng.lower() for ng in sales["non_goals"])
      
      haggle = bot_template_registry.get_template("haggle_bot")
      assert any("spend" in ng.lower() or "cancel" in ng.lower() for ng in haggle["non_goals"])
  ```

- [x] **Step 2: Run test to confirm it fails**
  Run `pytest tests/test_bot_templates.py` and verify failure.

- [x] **Step 3: Implement `schema.py` and `registry.py`**
  Implement Pydantic models for `BotTemplate`, loading JSON definitions from `src/agents/bot_templates/definitions/` with category indexing.

- [x] **Step 4: Create all JSON template definitions**
  Author all 12 enterprise templates across the 9 departments (`Management`, `Research`, `Content`, `Sales`, `Engineering`, `Design`, `People`, `Finance`, `Operations`).

- [x] **Step 5: Run tests and ensure all pass**
  Run `pytest tests/test_bot_templates.py`.

---

### Task 2: Standardize System Prompt Compiler with 4 Pillars in `EmployeeManager`

**Files:**
- Modify: `src/agents/employee_manager.py:97-150`
- Test: `tests/test_employee_manager_prompt.py`

**Interfaces:**
- Consumes: `Employee` dict (with `responsibilities`, `non_goals`, `working_state_files`, `soul_markdown`, `allowed_skills`)
- Produces: `EmployeeManager.build_system_prompt(emp, task_context) -> str`

- [x] **Step 1: Write test verifying compiled prompt structure**
  ```python
  # tests/test_employee_manager_prompt.py
  def test_build_system_prompt_includes_boundaries_and_non_goals():
      from src.agents.employee_manager import employee_manager
      emp = {
          "name": "Projects Manager",
          "role_title": "Project Lead",
          "department": "Management",
          "responsibilities": ["Track milestones", "Coordinate specialist bots"],
          "non_goals": ["Never write production code directly", "Never do specialist work"],
          "working_state_files": ["projects/active_projects.json"],
          "soul_markdown": "Deliver organized, unblocked workflow coordination."
      }
      prompt = employee_manager.build_system_prompt(emp)
      assert "STRICT ROLE BOUNDARIES" in prompt
      assert "CORE RESPONSIBILITIES" in prompt
      assert "EXPLICIT NON-GOALS" in prompt
      assert "Never do specialist work" in prompt
      assert "WORKING STATE AS SOURCE OF TRUTH" in prompt
  ```

- [x] **Step 2: Run test to confirm failure**
  Run `pytest tests/test_employee_manager_prompt.py`.

- [x] **Step 3: Update `build_system_prompt` in `employee_manager.py`**
  Incorporate explicit responsibilities, strict non-goals, and working state file paths into the compiled LLM system prompt.

- [x] **Step 4: Run tests and ensure pass**
  Run `pytest tests/test_employee_manager_prompt.py`.

---

### Task 3: Expose Bot Templates API Endpoints in Backend

**Files:**
- Modify: `src/api/employees_router.py`
- Test: `tests/test_employees_templates_api.py`

**Interfaces:**
- Produces:
  - `GET /employees/templates?category=...` -> `{"templates": [...]}`
  - `GET /employees/templates/{template_id}` -> `{"template": {...}}`
  - `POST /employees/templates/{template_id}/instantiate` -> `{"status": "success", "employee": {...}}`

- [x] **Step 1: Write API tests**
  ```python
  # tests/test_employees_templates_api.py
  from fastapi.testclient import TestClient
  from src.api.main import app

  client = TestClient(app)

  def test_get_templates_list_and_category_filter():
      res = client.get("/employees/templates")
      assert res.status_code == 200
      data = res.json()
      assert len(data["templates"]) >= 12

      res_sales = client.get("/employees/templates?category=Sales")
      assert res_sales.status_code == 200
      sales_templates = res_sales.json()["templates"]
      assert all(t["department"] == "Sales" for t in sales_templates)

  def test_instantiate_projects_manager():
      res = client.post("/employees/templates/projects_manager/instantiate", json={
          "custom_name": "Squad Project Manager"
      })
      assert res.status_code == 200
      assert res.json()["status"] == "success"
  ```

- [x] **Step 2: Run test to confirm failure**
  Run `pytest tests/test_employees_templates_api.py`.

- [x] **Step 3: Implement endpoints in `src/api/employees_router.py`**
  Connect `bot_template_registry` to the router, supporting category filtering, single template detail retrieval, and instantiation with `memory_db`.

- [x] **Step 4: Run tests and verify**
  Run `pytest tests/test_employees_templates_api.py`.

---

### Task 4: Connect Autonomous Routines to Scheduler

**Files:**
- Modify: `src/agents/bot_templates/registry.py`
- Modify: `src/api/employees_router.py`
- Test: `tests/test_employee_routines.py`

- [x] **Step 1: Write test for routine auto-registration upon template instantiation**
  ```python
  # tests/test_employee_routines.py
  def test_instantiate_cooper_registers_daily_cron():
      from src.agents.bot_templates.registry import bot_template_registry
      from src.memory.db import memory_db
      emp = bot_template_registry.instantiate("cooper_intel", {
          "custom_name": "Cooper Daily Intelligence",
          "enable_routines": True
      })
      cron_tasks = memory_db.get_all_cron_tasks()
      matches = [c for c in cron_tasks if c.get("agent_profile") == emp["id"] or emp["id"] in str(c.get("description", ""))]
      assert len(matches) > 0
  ```

- [x] **Step 2: Implement routine hook in instantiation logic**
  Call `memory_db.add_cron_task` with the employee's ID, default title, and schedule.

- [x] **Step 3: Run test and ensure pass**
  Verify with `pytest tests/test_employee_routines.py`.

---

### Task 5: Build "Hire from Template" Marketplace Modal in Frontend

**Files:**
- Create: `web/src/components/agents/BotTemplateModal.tsx`
- Modify: `web/src/components/agents/EmployeesStudio.tsx`

- [x] **Step 1: Create `BotTemplateModal.tsx`**
  - Department Category tabs (`All`, `Management`, `Research`, `Content`, `Sales`, `Engineering`, `Design`, `People`, `Finance`, `Operations`).
  - Search input for templates.
  - Template card showcasing:
    - Department badge & Avatar
    - Title & Tagline
    - 4-Pillars icons & tool list
    - "Việc làm" (Responsibilities) vs "Ranh giới cấm" (Strict Non-Goals)
    - CTA: "Tuyển Nhân Sự Này" (Instant Hire)
  - Hire confirmation drawer with custom name & department selection.

- [x] **Step 2: Integrate Modal into `EmployeesStudio.tsx`**
  - Add button `"Tuyển Dụng Từ Mẫu" (Hire from Template)` with a sparkles/plus icon in the header toolbar.
  - On hire complete, refresh employee list and select newly hired employee.

- [x] **Step 3: Test modal rendering and interactions**

---

### Task 6: Upgrade Employee Inspector Tabs with 4-Pillars View

**Files:**
- Modify: `web/src/components/agents/EmployeesStudio.tsx`

- [x] **Step 1: Update tab navigation in Employee Editor**
  - Change tabs to: `Hồ sơ & Ranh giới` (Identity & Boundaries), `Bộ kỹ năng SOP` (Skills & Playbooks), `Lịch trình tự động` (Routines), `Công cụ & Quản trị` (Tools & Governance).

- [x] **Step 2: Add explicit Responsibilities and Non-Goals editors**
  - Render editable bullet-list inputs for "Việc nhân sự này PHẢI LÀM" (Responsibilities) and "Việc nhân sự này KHÔNG ĐƯỢC LÀM" (Non-Goals).

- [x] **Step 3: Add Autonomous Routines display**
  - Show active scheduled cron routines with execution status and "Chạy ngay" (Trigger Now) button.

---

### Task 7: Artifact-Driven Contracts & Role Selection in PatternStudio

**Files:**
- Modify: `web/src/components/workflows/PatternStudio.tsx`
- Modify: `src/agents/workflows/prompts.py`
- Modify: `src/agents/workflows/engine.py`

- [x] **Step 1: Update Node Editor in `PatternStudio.tsx`**
  - Display clear badges for `Input Artifact` (e.g. `specs.md`) and `Output Artifact` (e.g. `code_diff.md`).
  - Add "Recommended Template Role" selector when assigning node steps.

- [x] **Step 2: Enhance `src/agents/workflows/engine.py` context propagation**
  - When a node specifies an `input_artifact`, pass the file's literal contents directly into the agent task prompt instead of arbitrary conversation thread history, preventing dirty context.

- [x] **Step 3: Test workflow execution with artifact handoff**
  Verify that Node 1 produces a file artifact and Node 2 reads that file artifact cleanly.

---

### Task 8: End-to-End Verification & Documentation

**Files:**
- Test: Full integration test suite `pytest tests/test_bot_templates.py tests/test_employees_templates_api.py tests/test_employee_routines.py`
- Documentation: Update `README.md` or AI Company documentation.

- [x] **Step 1: Run all backend tests and ensure 100% pass**
- [x] **Step 2: Verify frontend compiles cleanly (`npm run build` or Next.js typecheck in `web/`)**
- [x] **Step 3: Document newly available templates and usage guidelines**
