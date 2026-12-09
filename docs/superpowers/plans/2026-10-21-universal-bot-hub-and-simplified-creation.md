# Universal Bot Hub & Simplified Dual-Mode Agent Creation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a production-grade, multi-domain Bot Creation & Marketplace ecosystem in Agent-OS featuring: 1-prompt AI Quick Creation with offline heuristic fallback, 1-click Clone & Remix, Solution Packs across 5 domains, comprehensive error handling for edge cases, and polished Linear/Cursor UI aesthetics.

**Architecture:** 
1. Backend: Implement `/employees/generate-spec` (LLM-assisted persona synthesizer with intelligent keyword heuristic fallback and House Rules injection), `/employees/{id}/clone` (safe deep duplication with name disambiguation), and expand `BotTemplateRegistry` with Solution Packs and multi-domain templates (`personal_copilot.json`, `doc_reader_synthesizer.json`, `data_analyst.json`).
2. Frontend: Build `CreateBotModal.tsx` with Dual-Mode tabs (⚡ Quick AI Prompt vs ⚙️ Advanced Config), modernize `BotTemplateModal.tsx` with Solution Packs and 1-click Remix, and add Clone actions to `EmployeesStudio.tsx`.

**Tech Stack:** Python 3.10, FastAPI, Pydantic, React 19, Next.js 16 (Turbopack), Lucide React, Pytest.

## Global Constraints & Production Invariants

- **Zero Regression**: Existing 14 bot templates, existing employee CRUD, Org Chart, Kanban, and Team Workspace must continue working 100% without breakage.
- **Fail-Safe Offline Generation**: `/employees/generate-spec` must never crash or timeout if the external LLM is offline or unconfigured; it must seamlessly fall back to an intelligent heuristic synthesizer.
- **Universal Safety (House Rules)**: Core invariants (draft-first, no unauthorized external communication, no destructive operations) must be present in every generated bot.
- **Strict Verification**: After each task, run verification commands (pytest, tsc) to confirm previous features remain intact before proceeding.

---

### Task 1: Backend API Extensions & Robust Edge Case Handling

**Files:**
- Create: `tests/test_employees_quick_builder.py`
- Create: `src/agents/bot_templates/definitions/personal_copilot.json`
- Create: `src/agents/bot_templates/definitions/doc_reader_synthesizer.json`
- Create: `src/agents/bot_templates/definitions/data_analyst.json`
- Modify: `src/api/employees_router.py`
- Modify: `src/agents/bot_templates/registry.py`

**Interfaces:**
- Consumes: `memory_db.save_employee()`, `memory_db.get_employee()`, `bot_template_registry.get_all_templates()`.
- Produces: 
  - `POST /employees/generate-spec` $\to$ `{ "status": "success", "generator": "llm | heuristic_fallback", "spec": EmployeePayload }`
  - `POST /employees/{employee_id}/clone` $\to$ `{ "status": "success", "employee": Dict }`
  - Solution Pack filtering in `bot_template_registry.get_all_templates(pack=...)`.

- [ ] **Step 1: Write comprehensive test suite covering happy path and edge cases**

Create `tests/test_employees_quick_builder.py`:
```python
import pytest
from fastapi.testclient import TestClient
from src.main import app
from src.memory.db import memory_db

client = TestClient(app)

def test_clone_employee_happy_path():
    base_emp = {
        "id": "emp_test_base_01",
        "name": "Base Specialist",
        "role_title": "Specialist",
        "department": "Research",
        "soul_markdown": "Test soul",
        "allowed_tools": ["read_file"]
    }
    memory_db.save_employee(base_emp)

    res = client.post("/employees/emp_test_base_01/clone", json={"custom_name": "Cloned Specialist"})
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    cloned = data["employee"]
    assert cloned["name"] == "Cloned Specialist"
    assert cloned["id"] != "emp_test_base_01"
    assert cloned["department"] == "Research"

def test_clone_employee_not_found():
    res = client.post("/employees/emp_non_existent/clone", json={})
    assert res.status_code == 404
    assert "not found" in res.json()["detail"].lower()

def test_generate_spec_happy_path_and_house_rules():
    res = client.post("/employees/generate-spec", json={
        "prompt": "Bot chuyên đọc hợp đồng pháp lý PDF và tóm tắt rủi ro thanh toán"
    })
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    spec = data["spec"]
    assert len(spec["name"]) > 0
    assert len(spec["role_title"]) > 0
    assert "HOUSE RULES" in spec["soul_markdown"]
    assert len(spec["allowed_tools"]) > 0

def test_generate_spec_empty_prompt_edge_case():
    res = client.post("/employees/generate-spec", json={"prompt": "  "})
    assert res.status_code == 400
    assert "ít nhất" in res.json()["detail"].lower() or "empty" in res.json()["detail"].lower()

def test_solution_packs_catalog():
    res = client.get("/employees/templates?pack=personal")
    assert res.status_code == 200
    data = res.json()
    templates = data["templates"]
    assert len(templates) > 0
    pack_ids = [t["id"] for t in templates]
    assert "personal_copilot" in pack_ids or any(t.get("pack") == "personal" for t in templates)

def test_existing_employees_and_templates_regression():
    # Verify existing endpoints still function without regression
    res_list = client.get("/employees")
    assert res_list.status_code == 200
    res_all_tpl = client.get("/employees/templates")
    assert res_all_tpl.status_code == 200
    assert len(res_all_tpl.json()["templates"]) >= 14
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_employees_quick_builder.py -v`  
Expected: FAIL on new endpoints.

- [ ] **Step 3: Implement new multi-domain template definitions**

Create `src/agents/bot_templates/definitions/personal_copilot.json`, `doc_reader_synthesizer.json`, `data_analyst.json` with complete schema, routines, and boundaries.

- [ ] **Step 4: Implement Solution Packs in `registry.py` and endpoints in `employees_router.py`**

- In `registry.py`: Map each template to one of 5 Solution Packs (`engineering`, `research`, `content`, `business`, `personal`) and support filtering by `pack`.
- In `employees_router.py`:
  - `POST /employees/generate-spec`: Input validation (min length 4), LLM generation with automatic keyword-heuristic fallback on error/timeout, injection of House Rules invariant.
  - `POST /employees/{employee_id}/clone`: Safe lookup, generates unique `emp_copy_{hex}` ID, appends `(Bản sao)` if no custom name provided, persists and returns copy.

- [ ] **Step 5: Run tests and regression checks**

Run: `pytest tests/test_employees_quick_builder.py tests/test_employees_templates_api.py -v`  
Expected: 100% PASS.

- [ ] **Step 6: Commit Task 1 changes**

```bash
git add src/ tests/test_employees_quick_builder.py
git commit -m "feat(api): add robust generate-spec, clone, and solution-packs to employee router"
```

---

### Task 2: Frontend `CreateBotModal.tsx` (Dual-Mode Creation) with Polished UI

**Files:**
- Create: `web/src/components/agents/CreateBotModal.tsx`
- Modify: `web/src/components/agents/EmployeesStudio.tsx`
- Test: `cd web && npx tsc --noEmit`

**Interfaces:**
- Consumes: `/employees/generate-spec`, `/employees`, `/employees/{id}/clone`.
- Produces: Production-grade Dual-Mode creation modal with loading indicators, input validation, suggestion chips, and Clone button on employee cards.

- [ ] **Step 1: Build `CreateBotModal.tsx`**

- Design: Modern Linear/Cursor aesthetic, modal backdrop with smooth fade-in, responsive layout.
- Tabs:
  - `⚡ Tạo Nhanh bằng AI (Mặc định)`:
    - Textarea with placeholder: *"Mô tả mục tiêu của bot (VD: Bot phân tích hợp đồng pháp lý PDF và cảnh báo rủi ro)..."*
    - 4 Suggestion Chips with quick click-to-populate.
    - Optional name & department inputs.
    - Submit button with animated loading state (*"Đang phân tích nhiệm vụ & sinh cấu hình an toàn..."*).
    - Error message banner if API fails.
    - Checkbox: *"Mở xem chi tiết trước khi lưu"* $\to$ switches to Advanced tab prefilled with generated data.
  - `⚙️ Cấu hình Chuyên sâu (Advanced)`:
    - Full 6-tab editor (Identity, Boundaries, Soul, Tools, Routines, Governance).
- Keyboard shortcuts: `Esc` closes modal, `Cmd+Enter` / `Ctrl+Enter` submits.

- [ ] **Step 2: Integrate `CreateBotModal` and Clone button into `EmployeesStudio.tsx`**

- Wire "+ Thêm" button in `EmployeesStudio.tsx` to open `CreateBotModal`.
- On each employee card:
  - Add "Nhân bản (Clone)" button with Lucide `<Copy size={13} />`.
  - On click, prompt or clone directly with toast notification and reload employee list.

- [ ] **Step 3: Verify TypeScript compilation**

Run: `cd web && npx tsc --noEmit`  
Expected: 0 errors.

- [ ] **Step 4: Commit Task 2 changes**

```bash
git add web/src/components/agents/CreateBotModal.tsx web/src/components/agents/EmployeesStudio.tsx
git commit -m "feat(ui): implement polished Dual-Mode CreateBotModal and Clone actions"
```

---

### Task 3: Overhaul `BotTemplateModal.tsx` (Solution Packs & 1-Click Remix)

**Files:**
- Modify: `web/src/components/agents/BotTemplateModal.tsx`
- Modify: `web/src/components/agents/EmployeesStudio.tsx`
- Test: `cd web && npx tsc --noEmit`

**Interfaces:**
- Consumes: `/employees/templates?pack=...`, `/employees/templates/{id}/instantiate`.
- Produces: Solution Packs filter tabs and 1-click "Tuyển Ngay" and "Tùy biến (Remix)" buttons.

- [ ] **Step 1: Update `BotTemplateModal.tsx`**

- Top Solution Packs filter bar:
  - `Tất cả` • `💻 Kỹ thuật & Dev` • `📚 Nghiên cứu & Tri thức` • `✍️ Nội dung & Marketing` • `💼 Kinh doanh & Vận hành` • `🎯 Cá nhân & Solo`.
- Template Card upgrades:
  - Primary button: **[Tuyển Ngay]** $\to$ instant hire with success notification.
  - Secondary button: **[Tùy biến (Remix)]** $\to$ invokes callback to open `CreateBotModal` in Quick Mode with prefilled prompt and tagline.

- [ ] **Step 2: Connect Remix flow in `EmployeesStudio.tsx`**

- Handle `onRemix(template)`: Closes template modal, opens `CreateBotModal` with template prompt prefilled in textarea.

- [ ] **Step 3: Verify TypeScript compilation**

Run: `cd web && npx tsc --noEmit`  
Expected: 0 errors.

- [ ] **Step 4: Commit Task 3 changes**

```bash
git add web/src/components/agents/BotTemplateModal.tsx web/src/components/agents/EmployeesStudio.tsx
git commit -m "feat(ui): add Solution Packs and 1-click Remix to BotTemplateModal"
```

---

### Task 4: Full Verification, Production Build, Service Restart & Live E2E Check

**Files:**
- Run complete test suite (backend & frontend)
- Service restart via `./agent-os restart`

- [ ] **Step 1: Run complete backend pytest suite**

Run: `pytest tests/test_employees_quick_builder.py tests/test_employees_templates_api.py tests/test_crews_api.py -v`  
Expected: 100% PASS.

- [ ] **Step 2: Run full production Next.js build**

Run: `cd web && npm run build`  
Expected: Compiled successfully with 0 errors.

- [ ] **Step 3: Restart Agent-OS services**

Run: `./agent-os restart`  
Expected: Backend (port 8050) and Web (port 5020) start cleanly.

- [ ] **Step 4: Verify live API & web endpoints**

Run:
```bash
curl -s http://127.0.0.1:8050/employees/templates?pack=personal | grep "personal_copilot"
curl -s -I http://localhost:5020
```
Expected: HTTP 200 OK.

- [ ] **Step 5: Commit root repository update**

```bash
git add web
git commit -m "chore: update web submodule with production-ready Universal Bot Hub"
```
