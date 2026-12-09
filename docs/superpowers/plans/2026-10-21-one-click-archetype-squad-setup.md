# 1-Click Archetype Squad Setup Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement 1-Click Archetype Squad Setup across Backend & Frontend, enabling users to recruit and instantiate an optimal squad of AI bots for their company archetype (Tech Startup, E-Commerce, Agency, SME, Solopreneur) in a single click with guaranteed idempotency and reporting hierarchy auto-wiring.

**Architecture:** A centralized Archetype Registry (`src/agents/bot_templates/archetypes.py`) defines 5 canonical enterprise archetypes with their curated bot template compositions. Two RESTful endpoints in `src/api/employees_router.py` handle metadata discovery and idempotent batch instantiation. A modern, glassmorphic UI modal (`web/src/components/agents/ArchetypeSquadModal.tsx`) gives users live visibility into which bots are already recruited vs missing, with one-click activation directly integrated into `EmployeesStudio.tsx` and `BotTemplateModal.tsx`.

**Tech Stack:** Python 3.11+, FastAPI, Pydantic, SQLite (`memory_db`), Pytest, React 18, TypeScript, TailwindCSS, Lucide Icons.

## Global Constraints

- Backend must remain 100% idempotent: re-instantiating an archetype squad MUST NOT duplicate existing bots; it must skip existing bots and only recruit missing ones.
- SME Archetype must auto-wire the reporting line: newly created SME bots report to `chief_of_staff_orchestrator`.
- Invalidate workforce cache (`invalidate_workforce_cache()`) on backend and client cache (`clearWorkforceCache()`) after batch recruitment.
- Frontend must pass `cd web && npx tsc --noEmit` with 0 errors.
- Web submodule changes must be committed inside `web/` before committing the submodule pointer in the root repo.
- Strict TDD (Red -> Green -> Commit) must be followed for every task.

---

### Task 1: Core Archetype Registry Engine (`src/agents/bot_templates/archetypes.py`)

**Files:**
- Create: `src/agents/bot_templates/archetypes.py`
- Test: `tests/test_archetype_squads.py`

**Interfaces:**
- Consumes: `bot_template_registry` from `src.agents.bot_templates.registry`
- Produces:
  - `ARCHETYPE_DEFINITIONS: Dict[str, Dict[str, Any]]`
  - `get_archetype(archetype_id: str) -> Optional[Dict[str, Any]]`
  - `get_all_archetypes() -> List[Dict[str, Any]]`

- [ ] **Step 1: Write the failing test**

Create `tests/test_archetype_squads.py`:
```python
import pytest
from src.agents.bot_templates.archetypes import (
    ARCHETYPE_DEFINITIONS,
    get_archetype,
    get_all_archetypes
)
from src.agents.bot_templates.registry import bot_template_registry

def test_archetypes_registry_definitions():
    """Verify all 5 canonical archetypes are registered with valid templates."""
    archetypes = get_all_archetypes()
    assert len(archetypes) == 5
    
    expected_ids = {"tech_startup", "ecommerce", "agency", "sme", "solo"}
    actual_ids = {a["id"] for a in archetypes}
    assert expected_ids == actual_ids
    
    for arch in archetypes:
        assert "name" in arch
        assert "icon" in arch
        assert "color" in arch
        assert "tagline" in arch
        assert "description" in arch
        assert "squad_templates" in arch
        assert len(arch["squad_templates"]) >= 4
        
        # Ensure every bot template in the squad actually exists in bot_template_registry
        for bot in arch["squad_templates"]:
            tpl = bot_template_registry.get_template(bot["id"])
            assert tpl is not None, f"Bot template {bot['id']} in archetype {arch['id']} must exist in registry"
            assert bot["name"] == tpl["name"]
            assert bot["avatar"] == tpl["avatar"]
            assert bot["department"] == tpl["department"]

def test_get_single_archetype():
    """Verify get_archetype retrieves specific archetype or None."""
    saas = get_archetype("tech_startup")
    assert saas is not None
    assert saas["name"] == "Tech SaaS Startup Squad"
    assert "product_manager_prd" in saas["squad_bot_ids"]
    assert "senior_developer" in saas["squad_bot_ids"]
    
    assert get_archetype("non_existent_archetype") is None
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_archetype_squads.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'src.agents.bot_templates.archetypes'`

- [ ] **Step 3: Write minimal implementation**

Create `src/agents/bot_templates/archetypes.py`:
```python
"""
Canonical Enterprise Archetypes & Squad Composition Engine.
Defines turnkey workforce squads tailored for 5 core business models:
1. tech_startup: Tech SaaS / Software Startup
2. ecommerce: E-Commerce / Retail / Wholesale Ops
3. agency: Service Agency / Client Delivery
4. sme: Traditional Small & Medium Enterprise
5. solo: Solopreneur / One-Person Company
"""
from typing import Dict, Any, List, Optional
from src.agents.bot_templates.registry import bot_template_registry

ARCHETYPE_DEFINITIONS: Dict[str, Dict[str, Any]] = {
    "tech_startup": {
        "id": "tech_startup",
        "name": "Tech SaaS Startup Squad",
        "icon": "🚀",
        "color": "#3b82f6",
        "tagline": "Khép kín từ ý tưởng PRD, UI/UX đến Code, QA & GTM",
        "description": "Dành cho các nhóm khởi nghiệp công nghệ, sản phẩm phần mềm B2B/B2C, ứng dụng AI.",
        "squad_bot_ids": [
            "product_manager_prd",
            "senior_developer",
            "qa_security_reviewer",
            "uiux_spec_designer",
            "gtm_loop_closer",
        ],
    },
    "ecommerce": {
        "id": "ecommerce",
        "name": "E-Commerce & Retail Ops Squad",
        "icon": "🛒",
        "color": "#10b981",
        "tagline": "Tự động hóa CSKH 24/7, quản lý kho vận, mạng xã hội & dòng tiền",
        "description": "Dành cho shop online, sàn TMĐT, thương hiệu D2C, bán buôn và xuất nhập khẩu.",
        "squad_bot_ids": [
            "customer_support_desk",
            "ecommerce_inventory_ops",
            "social_media_manager",
            "finance_cashflow_controller",
        ],
    },
    "agency": {
        "id": "agency",
        "name": "Service Agency & Client Delivery Squad",
        "icon": "⚡",
        "color": "#8b5cf6",
        "tagline": "Tiếp nhận dự án đối tác, cam kết SLA, biên tập nội dung & thiết kế",
        "description": "Dành cho các Agency truyền thông, Content, Design, Web/App outsourcing.",
        "squad_bot_ids": [
            "client_delivery_coordinator",
            "writing_bot",
            "uiux_spec_designer",
            "qa_security_reviewer",
        ],
    },
    "sme": {
        "id": "sme",
        "name": "Traditional SME Operations Squad",
        "icon": "🏢",
        "color": "#6366f1",
        "tagline": "Bộ máy tham mưu điều hành: Trợ lý điều hành, Nhân sự, Pháp chế, Tài chính & Vận hành",
        "description": "Dành cho các công ty vừa và nhỏ truyền thống, sản xuất, dịch vụ, phân phối.",
        "squad_bot_ids": [
            "chief_of_staff_orchestrator",
            "hr_people_partner",
            "finance_cashflow_controller",
            "legal_contract_reviewer",
            "internal_ops_coordinator",
        ],
    },
    "solo": {
        "id": "solo",
        "name": "Solopreneur Powerhouse Squad",
        "icon": "🎯",
        "color": "#f59e0b",
        "tagline": "Đòn bẩy nhân đôi năng suất: Trợ lý cá nhân, Viết lách, Thu chi & CSKH",
        "description": "Dành cho nhà sáng lập đơn lẻ, creator, freelancer, cố vấn độc lập.",
        "squad_bot_ids": [
            "personal_copilot",
            "writing_bot",
            "finance_cashflow_controller",
            "customer_support_desk",
        ],
    },
}

def get_archetype(archetype_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve raw archetype definition by ID."""
    return ARCHETYPE_DEFINITIONS.get(archetype_id)

def get_all_archetypes() -> List[Dict[str, Any]]:
    """
    Returns all 5 archetypes populated with rich bot template details
    from bot_template_registry.
    """
    result = []
    for arch_id, arch in ARCHETYPE_DEFINITIONS.items():
        squad_templates = []
        for bot_id in arch["squad_bot_ids"]:
            tpl = bot_template_registry.get_template(bot_id)
            if tpl:
                squad_templates.append({
                    "id": tpl["id"],
                    "name": tpl["name"],
                    "avatar": tpl["avatar"],
                    "role_title": tpl["role_title"],
                    "department": tpl["department"],
                    "tagline": tpl.get("tagline", ""),
                })
        
        result.append({
            "id": arch["id"],
            "name": arch["name"],
            "icon": arch["icon"],
            "color": arch["color"],
            "tagline": arch["tagline"],
            "description": arch["description"],
            "squad_bot_ids": arch["squad_bot_ids"],
            "squad_templates": squad_templates,
        })
    return result
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_archetype_squads.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Commit**

```bash
git add src/agents/bot_templates/archetypes.py tests/test_archetype_squads.py
git commit -m "feat(workforce): add canonical enterprise archetype definitions and squad registry"
```

---

### Task 2: REST API Endpoints for Archetypes & Idempotent Batch Instantiation

**Files:**
- Modify: `src/api/employees_router.py`
- Modify: `tests/test_archetype_squads.py`

**Interfaces:**
- Consumes:
  - `get_all_archetypes`, `get_archetype` from `src.agents.bot_templates.archetypes`
  - `bot_template_registry` from `src.agents.bot_templates.registry`
  - `memory_db` from `src.memory`
  - `invalidate_workforce_cache` from `src.api.employees_router`
- Produces:
  - `GET /api/v1/employees/archetypes` -> `{"archetypes": List[Dict]}`
  - `POST /api/v1/employees/archetypes/{archetype_id}/instantiate-squad` -> `BatchSquadResponse`

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_archetype_squads.py`:
```python
from fastapi.testclient import TestClient
from src.main import app
from src.memory import memory_db

client = TestClient(app)

def test_api_get_archetypes():
    """Verify GET /api/v1/employees/archetypes returns 5 squads."""
    response = client.get("/api/v1/employees/archetypes")
    assert response.status_code == 200
    data = response.json()
    assert "archetypes" in data
    assert len(data["archetypes"]) == 5

def test_api_instantiate_squad_and_idempotency():
    """Verify batch instantiation recruits all bots and subsequent call skips existing."""
    # Clean up any pre-existing test bots from tech_startup squad
    for bot_id in ["product_manager_prd", "senior_developer", "qa_security_reviewer", "uiux_spec_designer", "gtm_loop_closer"]:
        all_emps = memory_db.get_all_employees()
        for e in all_emps:
            if bot_id in e.get("id", "") or e.get("id") == f"emp_{bot_id}":
                memory_db.delete_employee(e["id"])

    # 1st call: Should instantiate all missing bots
    resp1 = client.post("/api/v1/employees/archetypes/tech_startup/instantiate-squad")
    assert resp1.status_code == 200
    data1 = resp1.json()
    assert data1["status"] == "success"
    assert data1["archetype_id"] == "tech_startup"
    assert data1["created_count"] >= 1
    assert data1["total_squad_count"] == 5

    # 2nd call: Must be idempotent (skip all already created bots)
    resp2 = client.post("/api/v1/employees/archetypes/tech_startup/instantiate-squad")
    assert resp2.status_code == 200
    data2 = resp2.json()
    assert data2["created_count"] == 0
    assert data2["skipped_count"] == 5

def test_api_instantiate_sme_hierarchy():
    """Verify SME squad sets up reporting lines to chief_of_staff_orchestrator."""
    resp = client.post("/api/v1/employees/archetypes/sme/instantiate-squad")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    
    # Check that employees now report to chief of staff
    all_emps = memory_db.get_all_employees()
    cos_emp = next((e for e in all_emps if "chief_of_staff" in e.get("id", "") or e.get("role_title") == "Chief of Staff & Orchestrator"), None)
    assert cos_emp is not None
    
    # Check that hr_people_partner reports to cos_emp["id"]
    hr_emp = next((e for e in all_emps if "hr_people_partner" in e.get("id", "") or "HR" in e.get("name", "")), None)
    if hr_emp and hr_emp["id"] != cos_emp["id"]:
        assert hr_emp.get("reports_to") == cos_emp["id"]

def test_api_instantiate_invalid_archetype():
    """Verify 404 on invalid archetype ID."""
    resp = client.post("/api/v1/employees/archetypes/invalid_xyz/instantiate-squad")
    assert resp.status_code == 404
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_archetype_squads.py -v`
Expected: FAIL with 404 Not Found on `/api/v1/employees/archetypes`

- [ ] **Step 3: Implement endpoints in `src/api/employees_router.py`**

In `src/api/employees_router.py`:
1. Import `get_all_archetypes`, `get_archetype` from `src.agents.bot_templates.archetypes`.
2. Add endpoints:
```python
from src.agents.bot_templates.archetypes import get_all_archetypes, get_archetype

@employees_router.get("/archetypes")
async def list_archetypes():
    """Returns list of 5 canonical enterprise archetypes with their squad composition."""
    try:
        archetypes = get_all_archetypes()
        return {"archetypes": archetypes}
    except Exception as e:
        logger.exception("Failed to list enterprise archetypes")
        raise HTTPException(status_code=500, detail=str(e))


@employees_router.post("/archetypes/{archetype_id}/instantiate-squad")
async def instantiate_archetype_squad(archetype_id: str):
    """
    1-Click Archetype Squad Setup.
    Idempotently recruits all missing bot templates for the given company archetype.
    Automatically sets up reporting hierarchy (e.g. Chief of Staff for SME).
    """
    archetype = get_archetype(archetype_id)
    if not archetype:
        raise HTTPException(status_code=404, detail=f"Archetype '{archetype_id}' not found")

    try:
        active_employees = memory_db.get_all_employees()
        
        # Build quick lookup of existing templates/roles
        existing_map = {}
        for emp in active_employees:
            emp_id = emp.get("id", "")
            emp_name = (emp.get("name") or "").strip().lower()
            existing_map[emp_id] = emp
            existing_map[emp_name] = emp

        created_employees = []
        skipped_employees = []
        
        # In SME squad, ensure Chief of Staff is created/found first
        squad_bot_ids = list(archetype["squad_bot_ids"])
        if archetype_id == "sme" and "chief_of_staff_orchestrator" in squad_bot_ids:
            squad_bot_ids.remove("chief_of_staff_orchestrator")
            squad_bot_ids.insert(0, "chief_of_staff_orchestrator")

        cos_id = None

        for tpl_id in squad_bot_ids:
            tpl_data = bot_template_registry.get_template(tpl_id)
            if not tpl_data:
                continue

            tpl_name = tpl_data["name"].strip().lower()
            # Check if this template is already instantiated
            already_exists = False
            matched_emp = None

            for emp in active_employees:
                if emp.get("id", "").startswith(f"emp_{tpl_id}") or f"_{tpl_id}_" in emp.get("id", "") or emp.get("name", "").strip().lower() == tpl_name:
                    already_exists = True
                    matched_emp = emp
                    break

            if already_exists and matched_emp:
                skipped_employees.append(matched_emp)
                if tpl_id == "chief_of_staff_orchestrator":
                    cos_id = matched_emp["id"]
            else:
                overrides = {}
                # Auto-wire reports_to for SME subordinates
                if archetype_id == "sme" and cos_id and tpl_id != "chief_of_staff_orchestrator":
                    overrides["reports_to"] = cos_id

                new_emp = bot_template_registry.instantiate(tpl_id, overrides)
                created_employees.append(new_emp)
                active_employees.append(new_emp)

                if tpl_id == "chief_of_staff_orchestrator":
                    cos_id = new_emp["id"]

        invalidate_workforce_cache()

        return {
            "status": "success",
            "archetype_id": archetype["id"],
            "archetype_name": archetype["name"],
            "created_count": len(created_employees),
            "skipped_count": len(skipped_employees),
            "total_squad_count": len(archetype["squad_bot_ids"]),
            "created_employees": created_employees,
            "skipped_employees": skipped_employees,
        }
    except Exception as e:
        logger.exception(f"Failed to instantiate squad for archetype {archetype_id}")
        raise HTTPException(status_code=500, detail=str(e))
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_archetype_squads.py -v`
Expected: PASS (all tests pass)

- [ ] **Step 5: Commit**

```bash
git add src/api/employees_router.py tests/test_archetype_squads.py
git commit -m "feat(api): implement GET /archetypes and POST /archetypes/{id}/instantiate-squad endpoints"
```

---

### Task 3: Frontend Component `ArchetypeSquadModal.tsx`

**Files:**
- Create: `web/src/components/agents/ArchetypeSquadModal.tsx`

**Interfaces:**
- Consumes:
  - `GET /api/v1/employees/archetypes`
  - `POST /api/v1/employees/archetypes/{id}/instantiate-squad`
  - `clearWorkforceCache` from `@/utils/workforce-api`
  - Props:
    ```typescript
    interface ArchetypeSquadModalProps {
      isOpen: boolean;
      onClose: () => void;
      currentEmployees: any[];
      onSquadHired: (result: any) => void;
    }
    ```
- Produces: Complete, interactive modal rendering 5 archetype squad cards with live presence badges and 1-click batch activation.

- [ ] **Step 1: Write `web/src/components/agents/ArchetypeSquadModal.tsx`**

Implement `web/src/components/agents/ArchetypeSquadModal.tsx`:
- Render header with icon, title, close button.
- Fetch archetypes from `/api/v1/employees/archetypes` on open.
- For each card, calculate which bots already exist in `currentEmployees` vs missing.
- Display status badge: `✅ Đã có` vs `➕ Sẵn sàng tuyển`.
- Provide primary button: `⚡ Kích hoạt Squad (Tuyển X bot mới)` with loading spinner.
- Handle success with toast notification and invoke `onSquadHired(data)`.

- [ ] **Step 2: Verify with TypeScript build**

Run: `cd web && npx tsc --noEmit`
Expected: PASS (0 errors)

- [ ] **Step 3: Commit in web submodule**

```bash
cd web
git add src/components/agents/ArchetypeSquadModal.tsx
git commit -m "feat(ui): add ArchetypeSquadModal component for 1-Click enterprise squad setup"
cd ..
```

---

### Task 4: Integrate Archetype Squad Setup into `EmployeesStudio.tsx` & `BotTemplateModal.tsx`

**Files:**
- Modify: `web/src/components/agents/EmployeesStudio.tsx`
- Modify: `web/src/components/agents/BotTemplateModal.tsx`

**Interfaces:**
- Consumes: `ArchetypeSquadModal`
- Produces:
  - Header Action Button: `🏢 Gói Mô Hình Squad (1-Click)` in `EmployeesStudio.tsx`.
  - Onboarding suggestion banner when `employees.length <= 3`.
  - Quick action banner in `BotTemplateModal.tsx`.

- [ ] **Step 1: Modify `web/src/components/agents/EmployeesStudio.tsx`**

1. Import `ArchetypeSquadModal`.
2. Add state `const [isArchetypeModalOpen, setIsArchetypeModalOpen] = useState(false);`.
3. Add button in top action bar next to "Mẫu bots (24)":
   ```tsx
   <button
     onClick={() => setIsArchetypeModalOpen(true)}
     className="flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-sm font-medium bg-gradient-to-r from-indigo-500/10 to-blue-500/10 hover:from-indigo-500/20 hover:to-blue-500/20 text-indigo-300 border border-indigo-500/30 hover:border-indigo-500/50 transition-all shadow-sm"
   >
     <Sparkles className="w-4 h-4 text-indigo-400" />
     <span>Gói Mô Hình Squad (1-Click)</span>
   </button>
   ```
4. Render `<ArchetypeSquadModal isOpen={isArchetypeModalOpen} onClose={() => setIsArchetypeModalOpen(false)} currentEmployees={employees} onSquadHired={...} />`.
5. When `onSquadHired` triggers: clear workforce cache, re-fetch employees, and show notification toast.

- [ ] **Step 2: Modify `web/src/components/agents/BotTemplateModal.tsx`**

1. Add optional prop `onOpenArchetypes?: () => void`.
2. In header or top filter bar of `BotTemplateModal`, add a link/button:
   ```tsx
   {onOpenArchetypes && (
     <button
       onClick={onOpenArchetypes}
       className="flex items-center gap-1.5 text-xs text-indigo-400 hover:text-indigo-300 transition-colors bg-indigo-500/10 border border-indigo-500/20 px-2.5 py-1 rounded-md"
     >
       <Sparkles className="w-3.5 h-3.5" />
       <span>Tuyển trọn gói theo Mô hình Doanh nghiệp (1-Click Squad)</span>
     </button>
   )}
   ```
3. Wire `onOpenArchetypes={() => { setIsTemplateModalOpen(false); setIsArchetypeModalOpen(true); }}` in `EmployeesStudio.tsx`.

- [ ] **Step 3: Verify TypeScript build**

Run: `cd web && npx tsc --noEmit`
Expected: 0 errors.

- [ ] **Step 4: Commit in web submodule and root repo**

```bash
cd web
git add src/components/agents/EmployeesStudio.tsx src/components/agents/BotTemplateModal.tsx
git commit -m "feat(ui): integrate 1-Click Archetype Squad Setup into EmployeesStudio and BotTemplateModal"
cd ..
git add web
git commit -m "feat(ui): update web submodule with Archetype Squad UI integration"
```

---

### Task 5: End-to-End System Verification & Spec Update

**Files:**
- Modify: `docs/superpowers/specs/2026-10-21-universal-enterprise-workforce-matrix-architecture.md:451`

- [ ] **Step 1: Run complete test suite**

Run:
```bash
venv/bin/pytest tests/test_phase1_templates.py tests/test_phase2_templates.py tests/test_phase3_templates.py tests/test_bot_templates.py tests/test_employee_routines.py tests/test_archetype_squads.py -v
```
Expected: All tests pass (100% Green).

- [ ] **Step 2: Run frontend build verification**

Run:
```bash
cd web && npx tsc --noEmit
```
Expected: 0 errors.

- [ ] **Step 3: Update line 451 in matrix spec**

Mark checkbox as completed:
```markdown
- [x] Thiết lập tính năng **1-Click Archetype Pack Setup** trên giao diện: Cho phép người dùng chọn mô hình công ty của mình để tự động tuyển dụng và kích hoạt sẵn một bộ Squad bot phù hợp nhất chỉ với một nút bấm.
```

- [ ] **Step 4: Commit final verification and spec update**

```bash
git add docs/superpowers/specs/2026-10-21-universal-enterprise-workforce-matrix-architecture.md
git commit -m "docs(spec): mark 1-Click Archetype Pack Setup as completed in matrix architecture"
```
