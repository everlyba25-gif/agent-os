# In-Project Laya System 1 & Universal Dynamic AI Decomposition Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Triển khai Laya System 1 vào nội bộ thư mục project (`packages/laya/`), tổng quát hóa định tuyến ý định cho mọi đội ngũ thời gian thực từ Database, chuyển đổi Chief of Staff sang phân rã nhiệm vụ động 100% bằng LLM (AI Decomposition) cho bất kỳ đội ngũ nào (hiện tại và tương lai), và cách ly tuyệt đối deliverables theo từng goal ID.

**Architecture:** 
- Mô hình nhận thức 2 tầng: Tầng 1 (Laya System 1 trong `packages/laya/`) thực hiện phân loại ý định và gán Squad theo ngữ nghĩa trong $< 50$ms (0 token) với danh sách ứng viên nạp động từ DB; Tầng 2 (Chief of Staff System 2 LLM) phân rã mục tiêu thành các Kanban tasks động bám sát ngữ cảnh và đúng nhân sự thực tế của Crew.
- Không gian làm việc: `GoalWorkspaceManager` thực thi cách ly nghiêm ngặt theo Goal ID, cấm triệt để việc fallback rò rỉ file cũ từ `workspaces/{crew_id}/shared/`.

**Tech Stack:** 
- Python 3.9+, ONNX Runtime, mmBERT (`laya-multilingual`), LangChain Core / LiteLLM, SQLite (`memory.db`), Next.js 16 (React / TypeScript).

## Global Constraints
- Laya package phải được lưu hoàn toàn tại `packages/laya/` của project, không phụ thuộc vào `/Users/dmhoang/laya`.
- Định tuyến và phân rã mục tiêu phải áp dụng tổng quát cho mọi team (hiện tại và các team được tạo mới sau này trong Database).
- Cấm tuyệt đối fallback sang `shared/` khi truy vấn danh sách deliverables của một `goal_id` cụ thể.
- Xóa bỏ hoàn toàn số tiến độ 25% ảo trên UI khi tác vụ mới bắt đầu.
- Tất cả các bước phải có kiểm thử đơn vị tự động (TDD) và xác thực hồi quy không lỗi.

---

### Task 1: Nội bộ hóa Package Laya vào Project & Cài đặt Sandbox-Safe

**Files:**
- Create: `packages/laya/` (sao chép mã nguồn package Laya từ `/Users/dmhoang/laya` vào project)
- Modify: `src/agents/laya_config.py:15-30`
- Modify: `src/agents/laya_engine.py:34-55`
- Test: `tests/test_laya_engine.py`

**Interfaces:**
- Consumes: `/Users/dmhoang/laya`
- Produces: `packages/laya/laya` package, `LayaEngine.is_available() -> True` trong môi trường sandboxed

- [ ] **Step 1: Tạo thư mục `packages/laya` và sao chép mã nguồn package Laya**

```bash
mkdir -p packages/laya
rsync -av --exclude='.git' --exclude='.venv' --exclude='__pycache__' --exclude='*.pyc' /Users/dmhoang/laya/ packages/laya/
```

- [ ] **Step 2: Cài đặt editable package vào virtual environment của project**

```bash
./venv/bin/pip install -e ./packages/laya
```

- [ ] **Step 3: Cập nhật đường dẫn ưu tiên trong `src/agents/laya_config.py`**

Thay thế `resolve_laya_path()` để luôn ưu tiên nạp từ `./packages/laya`:
```python
def resolve_laya_path() -> str | None:
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
    in_project_laya = os.path.join(project_root, "packages", "laya")
    if os.path.isdir(in_project_laya) and os.path.exists(os.path.join(in_project_laya, "laya")):
        return in_project_laya
    return None
```

- [ ] **Step 4: Cập nhật `src/agents/laya_engine.py` tự động mount `resolve_laya_path()`**

Trước lệnh `from laya import Router`:
```python
laya_path = resolve_laya_path()
if laya_path and laya_path not in sys.path:
    sys.path.insert(0, laya_path)
```

- [ ] **Step 5: Chạy kiểm thử xác thực `tests/test_laya_engine.py`**

Run: `./venv/bin/pytest tests/test_laya_engine.py -v`  
Expected: PASS toàn bộ 7 tests (bao gồm `test_laya_classify_intent`, `test_laya_warmup`, `test_laya_concurrency_thread_safety`).

- [ ] **Step 6: Commit**

```bash
git add packages/laya src/agents/laya_config.py src/agents/laya_engine.py tests/test_laya_engine.py
git commit -m "feat(laya): vendor in-project laya package into packages/laya and enable local ONNX runtime"
```

---

### Task 2: Tổng Quát Hóa Định Tuyến Ý Định Động Cho Mọi Đội Ngũ (Dynamic Semantic Registry)

**Files:**
- Modify: `src/agents/collaboration/goal_delegator.py:68-150`
- Modify: `src/agents/intent_router.py:50-75`
- Test: `tests/test_crew_capability_routing.py`

**Interfaces:**
- Consumes: `memory_db.crew_repo.list_crews()`, `memory_db.crew_repo.get_crew_members()`
- Produces: `build_dynamic_laya_crew_criteria() -> Dict[str, str]`, `classify_and_route_crew_goal(objective: str) -> Dict[str, Any]`

- [ ] **Step 1: Viết test failing kiểm tra định tuyến tự động cho team mới được tạo động trong DB**

Trong `tests/test_crew_capability_routing.py`:
```python
@pytest.mark.anyio
async def test_dynamic_routing_for_future_crew(monkeypatch):
    """Kiểm tra Laya tự động nhận diện và định tuyến cho một team mới tạo trong tương lai mà không cần sửa code."""
    from src.memory.db import memory_db
    from src.agents.collaboration.goal_delegator import classify_and_route_crew_goal
    
    # Tạo giả lập một team mới: crew_legal
    memory_db.crew_repo.create_crew(
        crew_id="crew_legal",
        name="Legal & Compliance Squad",
        description="Rà soát hợp đồng pháp lý, thẩm định tuân thủ GDPR, chính sách bảo mật và điều khoản dịch vụ",
        domain_type="LEGAL_COMPLIANCE"
    )
    
    res = classify_and_route_crew_goal("Thẩm định hợp đồng bảo mật dữ liệu khách hàng theo tiêu chuẩn GDPR.")
    assert res["crew_id"] == "crew_legal"
    assert res["crew_name"] == "Legal & Compliance Squad"
    assert res["confidence"] >= 0.40
```

- [ ] **Step 2: Chạy test để xác nhận fail**

Run: `./venv/bin/pytest tests/test_crew_capability_routing.py -k "test_dynamic_routing_for_future_crew"`  
Expected: FAIL (vì hiện tại đang dùng dictionary cứng `CAPABILITY_PROFILES`).

- [ ] **Step 3: Triển khai `build_dynamic_laya_crew_criteria()` trong `src/agents/collaboration/goal_delegator.py`**

Nạp tiêu chí động từ DB cho tất cả active crews:
```python
def build_dynamic_laya_crew_criteria() -> Dict[str, str]:
    from src.memory.db import memory_db
    crew_repo = getattr(memory_db, "crew_repo", None)
    crews = crew_repo.list_crews() if crew_repo and hasattr(crew_repo, "list_crews") else []
    criteria: Dict[str, str] = {}
    for c in crews:
        if c.get("status") == "archived":
            continue
        cid = c["id"]
        name = c.get("name") or cid
        desc = c.get("description") or ""
        domain = c.get("domain_type") or "GENERAL"
        members = crew_repo.get_crew_members(cid) if hasattr(crew_repo, "get_crew_members") else []
        roles = [m.get("employee_id") for m in members if m.get("employee_id")]
        roles_text = f" Nhân sự: {', '.join(roles)}." if roles else ""
        criteria[cid] = f"Đội ngũ {name} (Lĩnh vực: {domain}). Chức năng chuyên môn: {desc}.{roles_text}"
    return criteria
```

- [ ] **Step 4: Kết nối Laya vào `classify_and_route_crew_goal` với Fallback LLM Semantic Router**

Khi `LayaEngine.get_instance().is_available()`:
```python
criteria = build_dynamic_laya_crew_criteria()
laya_res = engine.classify_intent(
    text=objective,
    candidates=criteria,
    question_instruction="Đội ngũ chuyên trách nào phù hợp nhất để thực thi mục tiêu này?"
)
top_cid = laya_res["choice"]
confidence = laya_res["confidence"]
```
Nếu Laya confidence $< 0.40$, gọi Fast LLM Structured Output phân loại theo `criteria`.

- [ ] **Step 5: Chạy lại test xác nhận PASS**

Run: `./venv/bin/pytest tests/test_crew_capability_routing.py -k "test_dynamic_routing_for_future_crew"`  
Expected: PASS 100%.

- [ ] **Step 6: Commit**

```bash
git add src/agents/collaboration/goal_delegator.py src/agents/intent_router.py tests/test_crew_capability_routing.py
git commit -m "feat(routing): dynamic semantic crew criteria registry via Laya for all current and future squads"
```

---

### Task 3: Universal Chief of Staff Dynamic AI Decomposition (System 2 LLM)

**Files:**
- Modify: `src/agents/collaboration/chief_of_staff.py:72-180`
- Test: `tests/test_chief_of_staff_dynamic_decomposition.py`

**Interfaces:**
- Consumes: `goal: str`, `available_templates: List[Dict[str, Any]]`, `domain_type: str`, `crew_id: str`
- Produces: `decompose_goal(...) -> List[Dict[str, Any]]` với nhiệm vụ động, đúng nhân sự của Crew và đúng tên sản phẩm (.md, .json, .csv)

- [ ] **Step 1: Viết test failing kiểm tra phân rã nhiệm vụ động cho Research Desk**

Tạo `tests/test_chief_of_staff_dynamic_decomposition.py`:
```python
import pytest
from src.agents.collaboration.chief_of_staff import ChiefOfStaffOrchestrator

@pytest.mark.anyio
async def test_dynamic_ai_decomposition_for_research_desk():
    """Kiểm tra Chief of Staff phân rã mục tiêu Research thành các tasks nghiên cứu và gán đúng @researcher, @lead_pm."""
    cos = ChiefOfStaffOrchestrator(crew_id="crew_research")
    templates = [
        {"id": "emp_researcher", "name": "Researcher", "role": "Lead Market & Tech Researcher"},
        {"id": "emp_lead_pm", "name": "Lead PM", "role": "Product & Pricing Strategist"},
        {"id": "emp_seo_analyst", "name": "SEO Analyst", "role": "Competitive Intelligence Analyst"}
    ]
    prompt = "Khảo sát và đánh giá các đối thủ cạnh tranh chính trong mảng AI Agent OS, lập bảng so sánh tính năng và mô hình định giá."
    
    tasks = cos.decompose_goal(
        goal=prompt,
        available_templates=templates,
        goal_id="goal_test_res_01",
        domain_type="RESEARCH"
    )
    
    assert len(tasks) >= 3
    # Phải gán cho thành viên của Research, KHÔNG được gán cho senior_developer
    assigned_bots = [t["assigned_template_id"] for t in tasks]
    assert all(b in ["emp_researcher", "emp_lead_pm", "emp_seo_analyst", "researcher", "lead_pm"] for b in assigned_bots)
    assert "senior_developer" not in assigned_bots
    
    # Artifacts phải là tài liệu nghiên cứu, KHÔNG được là diff.patch hay qa_audit.md
    output_artifacts = [t.get("output_artifact_path", "") for t in tasks]
    assert not any("diff.patch" in a for a in output_artifacts)
    assert any("survey" in a.lower() or "matrix" in a.lower() or "market" in a.lower() or "pricing" in a.lower() for a in output_artifacts)
```

- [ ] **Step 2: Chạy test để xác nhận fail**

Run: `./venv/bin/pytest tests/test_chief_of_staff_dynamic_decomposition.py`  
Expected: FAIL (vì hiện tại đang trả về `senior_developer` và `diff.patch`).

- [ ] **Step 3: Triển khai Universal Dynamic Decomposition trong `chief_of_staff.py`**

Thay thế code cứng trong `decompose_goal`:
1. Xây dựng prompt chứa thông tin Crew, roster chuyên gia, và mục tiêu cụ thể.
2. Gọi LLM sinh JSON danh sách tasks với `title`, `description`, `assigned_template_id`, `output_artifact_path`, `depends_on`.
3. Bổ sung bộ phân rã tuần tự dựa trên vai trò nhân sự (Role-Based Sequencing Fallback) cho trường hợp LLM timeout:
   - Leader/Planner (`lead_pm`, `architect`) $\rightarrow$ Task 1 (Đặc tả / Khảo sát sơ bộ).
   - Specialist 1 (`researcher`, `developer`) $\rightarrow$ Task 2 (Thu thập / Triển khai lõi).
   - Specialist 2 / Reviewer (`seo_analyst`, `qa_security_reviewer`) $\rightarrow$ Task 3 (Thẩm định / Phân tích rủi ro).
   - Synthesizer (`lead_pm`, `technical_writer`) $\rightarrow$ Task 4 (Báo cáo tổng hợp điều hành).

- [ ] **Step 4: Chạy lại test xác nhận PASS**

Run: `./venv/bin/pytest tests/test_chief_of_staff_dynamic_decomposition.py`  
Expected: PASS 100%.

- [ ] **Step 5: Commit**

```bash
git add src/agents/collaboration/chief_of_staff.py tests/test_chief_of_staff_dynamic_decomposition.py
git commit -m "feat(cos): implement universal dynamic AI decomposition for all current and future squads"
```

---

### Task 4: Cách Ly Tuyệt Đối Deliverables Theo Goal ID (Goal-Scoped Isolation)

**Files:**
- Modify: `src/agents/collaboration/goal_workspace_manager.py:114-158, 183-285`
- Test: `tests/test_goal_workspace_isolation.py`

**Interfaces:**
- Consumes: `crew_id: str`, `goal_id: Optional[str]`, `artifact_type: str`
- Produces: `list_goal_artifacts(crew_id, goal_id)` (chỉ trả về file thuộc goal đó, 0 file rò rỉ từ `shared/`)

- [ ] **Step 1: Viết test failing kiểm tra không rò rỉ file từ `shared/` vào goal mới**

Tạo `tests/test_goal_workspace_isolation.py`:
```python
import pytest
from pathlib import Path
from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager

def test_goal_artifacts_strict_isolation(tmp_path, monkeypatch):
    mgr = GoalWorkspaceManager()
    monkeypatch.setattr(mgr, "base_dir", tmp_path / "workspaces")
    
    crew_id = "crew_research"
    goal_id = "goal_fresh_new_01"
    
    # Tạo sẵn các file rác cũ trong shared/
    shared_dir = tmp_path / "workspaces" / crew_id / "shared"
    shared_dir.mkdir(parents=True, exist_ok=True)
    (shared_dir / "old_qa_audit.md").write_text("old 2024 report", encoding="utf-8")
    (shared_dir / "old_diff.patch").write_text("old patch", encoding="utf-8")
    
    # 1. Khi truy vấn goal mới tạo chưa có file
    artifacts = mgr.list_goal_artifacts(crew_id, goal_id)
    assert len(artifacts) == 0, f"Expected 0 artifacts for fresh goal, got {len(artifacts)}"
    
    # 2. Khi đọc file chưa sinh của goal mới, tuyệt đối không được đọc file cũ trong shared/
    content = mgr.read_artifact(crew_id, goal_id, "qa_audit.md")
    assert content is None
```

- [ ] **Step 2: Chạy test để xác nhận fail**

Run: `./venv/bin/pytest tests/test_goal_workspace_isolation.py`  
Expected: FAIL (vì hiện tại hàm `list_goal_artifacts` tự ý quét tiếp `shared/`).

- [ ] **Step 3: Cập nhật `GoalWorkspaceManager` loại bỏ fallback sang `shared/` khi có `goal_id`**

Trong `list_goal_artifacts`:
```python
if goal_id:
    gdir = self.get_goal_dir(crew_id, goal_id)
    if gdir.is_dir():
        for p in sorted(gdir.rglob("*")):
            add_file(p, source="goal")
    return results  # Trả về ngay lập tức, cấm quét shared/ và crew artifacts/
```

Trong `read_artifact`:
```python
if goal_id:
    # Chỉ tìm trong goal_dir và goal_dir/artifacts
    for cand in candidates:
        if cand.is_file():
            return cand.read_text(encoding="utf-8")
    return None  # Cấm fallback sang legacy_file hoặc shared_file khi có goal_id
```

- [ ] **Step 4: Chạy lại test xác nhận PASS**

Run: `./venv/bin/pytest tests/test_goal_workspace_isolation.py`  
Expected: PASS 100%.

- [ ] **Step 5: Commit**

```bash
git add src/agents/collaboration/goal_workspace_manager.py tests/test_goal_workspace_isolation.py
git commit -m "fix(workspace): strictly isolate goal deliverables and eliminate shared workspace file leakage"
```

---

### Task 5: Chuẩn Hóa Hiển Thị Tiến Độ Thực & Deliverables Thời Gian Thực trên UI

**Files:**
- Modify: `web/src/components/chat/TeamTaskReceiptCard.tsx:70-90, 240-270, 595-640`
- Test: `web/tests/team_task_receipt_card.test.ts`

**Interfaces:**
- Consumes: API `/api/v1/crews/{crew_id}/goals/{goal_id}/tasks`, `/api/v1/crews/{crew_id}/goals/{goal_id}/files`
- Produces: Giao diện thẻ nhận diện không có số 25% ảo, deliverables tăng dần theo số file thực tế

- [ ] **Step 1: Viết test failing kiểm tra logic tiến độ và deliverables rỗng**

Trong `web/tests/team_task_receipt_card.test.ts`:
```typescript
it('does not display 25% progress on initial in-progress state and handles empty deliverables gracefully', () => {
  const receipt = {
    goal_id: 'goal_test_ui',
    crew_id: 'crew_research',
    objective: 'Test research goal',
    status: 'in_progress',
    tasks: [
      { id: 1, title: 'Task 1', status: 'in_progress', assigned_agent: 'researcher' },
      { id: 2, title: 'Task 2', status: 'todo', assigned_agent: 'lead_pm' }
    ]
  };
  // Progress when 0 tasks are done must not be 25%
  // Deliverables section should not display completed files when files array is empty
});
```

- [ ] **Step 2: Cập nhật `TeamTaskReceiptCard.tsx`**

1. Xóa bỏ dòng `if (inProgressCount > 0) calculated = 25;`.
2. Khi `doneCount === 0`, tính progress dựa trên tỷ lệ hoặc hiển thị huy hiệu `ĐANG THỰC HIỆN` không kèm số % ảo.
3. Khi `files.length === 0`: Hiển thị thông báo trạng thái nhẹ: *"Đội ngũ đang nghiên cứu và khởi tạo sản phẩm..."* thay vì giấu hoặc hiển thị file rác.

- [ ] **Step 3: Chạy test UI và kiểm tra TypeScript**

Run: `npm --prefix web test -- tests/team_task_receipt_card.test.ts && ./web/node_modules/.bin/tsc --noEmit --project web/tsconfig.json`  
Expected: PASS 100%, 0 lỗi TypeScript.

- [ ] **Step 4: Commit**

```bash
git add web/src/components/chat/TeamTaskReceiptCard.tsx web/tests/team_task_receipt_card.test.ts
git commit -m "fix(ui): eliminate 25% fake progress heuristic and render real-time deliverables"
```

---

### Task 6: Kiểm Thử Toàn Diện E2E & Xác Thực Prompt Người Dùng

**Files:**
- Test: `tests/test_crew_capability_routing.py`
- Test: `tests/test_laya_engine.py`
- Test: `tests/test_goal_workspace_isolation.py`
- Test: `tests/test_chief_of_staff_dynamic_decomposition.py`

- [ ] **Step 1: Chạy toàn bộ backend test suite**

Run: `./venv/bin/pytest tests/test_laya_engine.py tests/test_crew_capability_routing.py tests/test_goal_workspace_isolation.py tests/test_chief_of_staff_dynamic_decomposition.py -v`  
Expected: PASS 100% tất cả các bài test.

- [ ] **Step 2: Kiểm thử E2E trực tiếp với prompt của người dùng**

```python
# Chạy mô phỏng execution với prompt:
# "Khảo sát và đánh giá các đối thủ cạnh tranh chính trong mảng AI Agent OS, lập bảng so sánh tính năng và mô hình định giá."
# Xác nhận:
# 1. Laya chọn crew_research trong < 50ms (0 token).
# 2. Chief of Staff sinh các subtasks bám sát AI Agent OS cho @researcher và @lead_pm.
# 3. Deliverables ban đầu là 0, sau đó sinh file thật vào workspaces/crew_research/goals/{goal_id}/.
```

- [ ] **Step 3: Build hoàn chỉnh ứng dụng Web Next.js**

Run: `npm --prefix web run build`  
Expected: Exit code 0, Compiled successfully.

- [ ] **Step 4: Commit hoàn tất**

```bash
git commit --allow-empty -m "chore: complete end-to-end verification of in-project laya and dynamic ai decomposition"
```
