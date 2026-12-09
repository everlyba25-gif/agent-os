# Interactive Review Cards & Living Spaces Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Triển khai Giai đoạn 1 từ OpenDots vào Agent-OS: Xây dựng hệ thống tài liệu sống (Living Spaces & Pages) với khoá phiên bản lạc quan (optimistic locking) và thẻ duyệt tài liệu tương tác trực tiếp trong Chat (Human-in-the-Loop Review Cards).

**Architecture:** Sử dụng kiến trúc module hoá hoàn toàn độc lập với Document Hub cũ: SQLite quản lý các bảng `spaces`, `space_pages`, `space_page_revisions`, `page_reviews`; tầng dịch vụ `SpacesService` đảm bảo tính toàn vẹn và kiểm soát xung đột phiên bản; REST API Router `spaces_router.py` cung cấp các endpoints duyệt và quản lý trang; Agent Tool `review_space_page` sinh khối dữ liệu đặc tả; Frontend Next.js render `PageReviewCard` và giao diện `SpaceWorkspace` 2 cột trực quan.

**Tech Stack:** Python 3.9+/FastAPI, SQLite, LangChain Tooling, Next.js 16/React 19, Lucide React, ReactMarkdown, Pytest, Vitest.

## Global Constraints

- **Non-breaking Guarantee:** KHÔNG thay đổi cấu trúc bảng cũ trong `memory.db` (`documents`, `smartnotes`, `sessions`, `kanban_tasks`). Mọi bảng mới phải dùng cú pháp `CREATE TABLE IF NOT EXISTS`.
- **Tool Integrity:** Giữ nguyên danh sách và hành vi của các công cụ hiện có trong `src/api/tools/io_tools.py` và `src/api/tools/kanban_tools.py`.
- **Graceful Degradation:** Khối `page-review` phải có định dạng JSON hợp lệ bên trong khối markdown fenced code block để vẫn đọc được rõ ràng khi hiển thị trên các kênh văn bản thuần túy (Telegram, CLI, Log).
- **Test Runner:** Sử dụng `./venv/bin/pytest` cho backend Python tests và `npm run test` (hoặc `vitest run`) cho frontend web tests.

---

### Task 1: Database Migration & Storage Layer

**Files:**
- Modify: `src/memory/db.py:280-320` (Thêm DDL cho 4 bảng `spaces`, `space_pages`, `space_page_revisions`, `page_reviews` và các helper methods cơ sở).
- Test: `tests/test_spaces_db.py`.

**Interfaces:**
- Consumes: `src.memory.db.memory_db` SQLite connection pool.
- Produces: 
  - `memory_db.create_space(id, name, description, icon, color) -> str`
  - `memory_db.get_spaces() -> list[dict]`
  - `memory_db.get_space(space_id) -> dict | None`
  - `memory_db.create_space_page(page_id, space_id, title, content, parent_id, created_by) -> dict`
  - `memory_db.get_space_pages(space_id) -> list[dict]`
  - `memory_db.get_space_page(page_id) -> dict | None`
  - `memory_db.update_space_page(page_id, title, content, updated_by) -> dict | None`
  - `memory_db.create_page_review(review_id, space_id, title, content, page_id, notes, created_by) -> dict`
  - `memory_db.get_page_review(review_id) -> dict | None`
  - `memory_db.update_page_review_status(review_id, status, rejection_reason) -> dict | None`

- [ ] **Step 1: Write the failing test**
  Tạo `tests/test_spaces_db.py` kiểm thử việc khởi tạo bảng và các thao tác CRUD cơ sở cho Space, Page và Review.

```python
import pytest
from src.memory.db import memory_db

def test_spaces_and_pages_db_crud():
    # 1. Create space
    space_id = "test_space_1"
    memory_db.create_space(space_id, "Test Space", "A test workspace", "folder", "#0969da")
    space = memory_db.get_space(space_id)
    assert space is not None
    assert space["name"] == "Test Space"

    # 2. Create page
    page = memory_db.create_space_page("page_1", space_id, "Hello Page", "# Content", None, "tester")
    assert page["revision"] == 1
    assert page["title"] == "Hello Page"

    # 3. Create review draft
    rev = memory_db.create_page_review("rev_1", space_id, "Draft Page", "Draft content", None, "Initial notes", "ai")
    assert rev["status"] == "pending"
    assert rev["title"] == "Draft Page"

    # 4. Update review status
    updated_rev = memory_db.update_page_review_status("rev_1", "approved")
    assert updated_rev["status"] == "approved"
```

- [ ] **Step 2: Run test to make sure it fails**
  Chạy `./venv/bin/pytest tests/test_spaces_db.py` và xác nhận lỗi do chưa có phương thức.

- [ ] **Step 3: Implement minimal code in `src/memory/db.py`**
  Thêm DDL cho các bảng trong `init_db()` và triển khai các hàm CRUD an toàn với tham số hóa SQL (SQL injection safe).

- [ ] **Step 4: Run test to make sure it passes**
  Chạy `./venv/bin/pytest tests/test_spaces_db.py` và xác nhận 100% passed.

- [ ] **Step 5: Commit changes**
  Commit git: `feat(db): add spaces, space_pages, and page_reviews tables and helpers`.

---

### Task 2: Service Layer & Optimistic Concurrency Control

**Files:**
- Create: `src/spaces/__init__.py`
- Create: `src/spaces/service.py`
- Test: `tests/test_spaces_service.py`

**Interfaces:**
- Consumes: `src.memory.db.memory_db`.
- Produces: `SpacesService` class với các methods:
  - `list_spaces() -> list[dict]`
  - `create_space(name: str, description: str, icon: str, color: str, space_id: str = None) -> dict`
  - `list_pages(space_id: str) -> list[dict]`
  - `get_page(page_id: str) -> dict` (raises 404 if not found)
  - `create_page(space_id: str, title: str, content: str, parent_id: str = None, author: str = "user") -> dict`
  - `update_page(page_id: str, title: str, content: str, expected_revision: int, author: str = "user") -> dict` (raises `RevisionConflictError` nếu expected_revision != current_revision)
  - `create_review_draft(space_id: str, title: str, content: str, page_id: str = None, notes: str = "", author: str = "ai_agent") -> dict`
  - `get_review(review_id: str) -> dict`
  - `approve_review(review_id: str, final_title: str = None, final_content: str = None) -> dict`
  - `decline_review(review_id: str, reason: str = "") -> dict`

- [ ] **Step 1: Write the failing test**
  Tạo `tests/test_spaces_service.py` kiểm thử logic nghiệp vụ, đặc biệt là phát hiện xung đột phiên bản khi chỉnh sửa đồng thời.

```python
import pytest
from src.spaces.service import SpacesService, RevisionConflictError

def test_spaces_service_optimistic_locking():
    svc = SpacesService()
    space = svc.create_space("Eng Team", "Engineering documents")
    page = svc.create_page(space["id"], "Arch Spec", "# Arch", author="user")
    assert page["revision"] == 1

    # First valid update with expected_revision = 1
    updated = svc.update_page(page["id"], "Arch Spec v2", "# Arch v2", expected_revision=1)
    assert updated["revision"] == 2

    # Second update with stale expected_revision = 1 must raise RevisionConflictError
    with pytest.raises(RevisionConflictError):
        svc.update_page(page["id"], "Arch Spec Conflict", "# Arch v3", expected_revision=1)
```

- [ ] **Step 2: Run test to make sure it fails**
  Chạy `./venv/bin/pytest tests/test_spaces_service.py`.

- [ ] **Step 3: Implement `src/spaces/service.py`**
  Cài đặt `SpacesService` và exception `RevisionConflictError`. Đảm bảo `approve_review` tự động tạo trang mới nếu `page_id is None` hoặc cập nhật trang hiện có nếu `page_id` tồn tại.

- [ ] **Step 4: Run test to make sure it passes**
  Chạy `./venv/bin/pytest tests/test_spaces_service.py` và xác nhận passed.

- [ ] **Step 5: Commit changes**
  Commit git: `feat(spaces): add SpacesService with optimistic revision concurrency control`.

---

### Task 3: REST API Router (`src/api/spaces_router.py`)

**Files:**
- Create: `src/api/spaces_router.py`
- Modify: `src/api/main.py:50-80` (Đăng ký `spaces_router` với FastAPI app).
- Test: `tests/test_spaces_api.py`

**Interfaces:**
- Consumes: `src.spaces.service.SpacesService`.
- Produces: FastAPI router mounted at `/api/spaces`.
  - `GET /api/spaces`
  - `POST /api/spaces`
  - `GET /api/spaces/{space_id}/pages`
  - `POST /api/spaces/{space_id}/pages`
  - `GET /api/spaces/{space_id}/pages/{page_id}`
  - `PUT /api/spaces/{space_id}/pages/{page_id}` (trả về HTTP 409 khi xung đột phiên bản)
  - `GET /api/spaces/reviews/{review_id}`
  - `POST /api/spaces/reviews/{review_id}/approve`
  - `POST /api/spaces/reviews/{review_id}/decline`

- [ ] **Step 1: Write the failing test**
  Tạo `tests/test_spaces_api.py` sử dụng `TestClient(app)` kiểm thử các API endpoints.

```python
from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)

def test_spaces_api_endpoints():
    # Create space
    res = client.post("/api/spaces", json={"name": "Product Specs", "description": "PRDs"})
    assert res.status_code == 200
    space_id = res.json()["space"]["id"]

    # Create review draft
    rev_res = client.post(f"/api/spaces/{space_id}/reviews", json={
        "title": "Roadmap Q4",
        "content": "# Q4 Goals\n- Feature X",
        "notes": "Generated by AI"
    })
    assert rev_res.status_code == 200
    rev_id = rev_res.json()["review"]["id"]

    # Approve review
    appr_res = client.post(f"/api/spaces/reviews/{rev_id}/approve", json={})
    assert appr_res.status_code == 200
    assert appr_res.json()["status"] == "approved"
    assert "page" in appr_res.json()
```

- [ ] **Step 2: Run test to make sure it fails**
  Chạy `./venv/bin/pytest tests/test_spaces_api.py`.

- [ ] **Step 3: Implement `src/api/spaces_router.py` and register in `src/api/main.py`**
  Định nghĩa các Pydantic request models (`SpaceCreate`, `PageCreate`, `PageUpdate`, `ReviewDraftCreate`, `ReviewApproveRequest`, `ReviewDeclineRequest`). Bắt lỗi `RevisionConflictError` và trả về `HTTPException(status_code=409, detail=...)`.

- [ ] **Step 4: Run test to make sure it passes**
  Chạy `./venv/bin/pytest tests/test_spaces_api.py`.

- [ ] **Step 5: Commit changes**
  Commit git: `feat(api): expose REST endpoints for Spaces, Pages and Human Reviews`.

---

### Task 4: Agent Review & Space Tools

**Files:**
- Create: `src/api/tools/space_tools.py`
- Modify: `src/api/tools/__init__.py`
- Test: `tests/test_space_tools.py`

**Interfaces:**
- Consumes: `src.spaces.service.SpacesService`.
- Produces: LangChain tools:
  - `review_space_page(title: str, content: str, space_id: str = "default", page_id: str = None, notes: str = "") -> str`
  - `list_spaces() -> str`
  - `list_space_pages(space_id: str) -> str`
  - `read_space_page(space_id: str, page_id: str) -> str`
  - `edit_space_page(space_id: str, page_id: str, content: str, expected_revision: int, title: str = None) -> str`

- [ ] **Step 1: Write the failing test**
  Tạo `tests/test_space_tools.py` gọi các tool functions và kiểm tra định dạng chuỗi trả về chuẩn xác (đặc biệt là khối ````page-review ... ````).

```python
import json
from src.api.tools.space_tools import review_space_page, list_spaces

def test_review_space_page_tool_output():
    out = review_space_page.invoke({
        "title": "Báo cáo Q3",
        "content": "# Nội dung báo cáo",
        "notes": "Tóm tắt từ tài liệu dự án"
    })
    assert "````page-review" in out
    # Verify JSON content inside the fenced block
    json_str = out.split("````page-review\n")[1].split("\n````")[0]
    data = json.loads(json_str)
    assert data["title"] == "Báo cáo Q3"
    assert data["status"] == "pending"
    assert "review_id" in data
```

- [ ] **Step 2: Run test to make sure it fails**
  Chạy `./venv/bin/pytest tests/test_space_tools.py`.

- [ ] **Step 3: Implement `src/api/tools/space_tools.py` and register in `src/api/tools/__init__.py`**
  Thêm các tool với đầy đủ type hints và docstrings rõ ràng để LLM hiểu ngữ cảnh sử dụng. Đưa vào danh sách `AGENT_TOOLS` và cập nhật `__all__`.

- [ ] **Step 4: Run test to make sure it passes**
  Chạy `./venv/bin/pytest tests/test_space_tools.py`.

- [ ] **Step 5: Commit changes**
  Commit git: `feat(tools): add space_tools with review_space_page tool`.

---

### Task 5: Frontend Interactive `PageReviewCard` in Chat

**Files:**
- Create: `web/src/components/chat/PageReviewCard.tsx`
- Modify: `web/src/components/chat/ChatMessageItem.tsx:238-250` (Thêm nhánh nhận diện `lang === 'page-review'`).

**Interfaces:**
- Consumes: Review JSON data parsed from markdown block, `getApiUrl` từ `web/src/utils/api.ts`.
- Produces: Interactive React card rendering with buttons for approval and decline.

- [ ] **Step 1: Implement `PageReviewCard.tsx`**
  - Props: `{ reviewData: { review_id, space_id, page_id, title, content, notes, status }, onApproved?: (page: any) => void }`.
  - State: `status` ('pending' | 'approved' | 'declined'), `previewExpanded` (boolean), `isSubmitting` (boolean), `error` (string | null).
  - UI: Header với badge `ĐANG CHỜ DUYỆT`, tiêu đề trang Markdown nháp, nút bấm xem trước Markdown thu gọn/mở rộng, nút **[✅ Phê duyệt & Lưu vào Space]** và **[❌ Từ chối]**.
  - Khi người dùng bấm phê duyệt: Gọi `POST /api/spaces/reviews/{review_id}/approve`. Sau khi thành công, chuyển card sang màu xanh lá `✅ ĐÃ PHÊ DUYỆT & LƯU VÀO SPACE`, hiển thị link dẫn tới trang.

- [ ] **Step 2: Integrate into `ChatMessageItem.tsx`**
  Trong component `code` của `ReactMarkdown`:
  ```tsx
  if (lang === 'page-review') {
    try {
      const parsedData = JSON.parse(codeString);
      return <PageReviewCard reviewData={parsedData} />;
    } catch (e) {
      // Fallback to CodeBlock if invalid JSON
      return <CodeBlock language="json" code={codeString} />;
    }
  }
  ```

- [ ] **Step 3: Test component syntax and TypeScript correctness**
  Chạy `npm run lint` hoặc `npx tsc --noEmit` trong thư mục `web/` để đảm bảo không có lỗi type.

- [ ] **Step 4: Commit changes**
  Commit git: `feat(web): add interactive PageReviewCard in chat message stream`.

---

### Task 6: Frontend Living Spaces View (`SpaceWorkspace.tsx`)

**Files:**
- Create: `web/src/components/spaces/SpaceWorkspace.tsx`
- Modify: `web/src/app/page.tsx` (Thêm tab `'spaces'` vào danh sách `activeTab` và render `SpaceWorkspace`).

**Interfaces:**
- Consumes: REST endpoints `/api/spaces`, `/api/spaces/{space_id}/pages`.
- Produces: Top-level workspace tab for managing living pages with autosave and revision tracking.

- [ ] **Step 1: Implement `SpaceWorkspace.tsx`**
  - Left pane: Danh sách Spaces và cây Pages trong Space được chọn, nút `+ Không gian mới`, `+ Tạo trang`.
  - Right pane: Trình soạn thảo Markdown hai cột (Editor + Live Preview với `ReactMarkdown`, hỗ trợ bảng, toán học Katex, checklist), thanh trạng thái hiển thị phiên bản (`Revision #N`) và nút Lưu thay đổi.
  - Xử lý xung đột phiên bản: Nếu server trả về 409 Conflict, hiển thị modal cảnh báo người dùng và gợi ý nạp lại bản mới nhất để tránh mất dữ liệu.

- [ ] **Step 2: Add Navigation Tab in `web/src/app/page.tsx`**
  - Thêm `'spaces'` vào type union `activeTab`.
  - Thêm mục menu trên thanh Sidebar với icon `BookMarked` hoặc `Layers`, tên hiển thị `Living Spaces` / `Tài liệu sống`.
  - Render `<SpaceWorkspace />` khi `activeTab === 'spaces'`.

- [ ] **Step 3: Verify Frontend Build**
  Chạy `npm run build` trong `web/` để xác minh toàn bộ ứng dụng biên dịch hoàn toàn sạch sẽ.

- [ ] **Step 4: Commit changes**
  Commit git: `feat(web): implement Living Spaces workspace view in main navigation`.

---

### Task 7: Regression & End-to-End Verification

**Files:**
- Test: `tests/test_tools_io.py`, `tests/test_spaces_*.py`, `tests/test_chat_*.py`.

- [ ] **Step 1: Run Backend Regression Test Suite**
  Chạy `./venv/bin/pytest tests/test_spaces_db.py tests/test_spaces_service.py tests/test_spaces_api.py tests/test_space_tools.py tests/test_tools_io.py`.
  Đảm bảo 100% tests mới và cũ đều PASS.

- [ ] **Step 2: Run Frontend Build Verification**
  Chạy `cd web && npm run build` để chứng minh không có bất kỳ regression nào trong ứng dụng Web.

- [ ] **Step 3: End-to-End Verification Summary**
  Tổng kết kết quả kiểm thử và báo cáo hoàn thành Giai đoạn 1.
