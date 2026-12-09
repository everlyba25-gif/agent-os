# Interactive Review Cards & Living Spaces: Phase 1 Specification

> **Date:** 2026-10-12  
> **Status:** Approved Architecture / Ready for Implementation  
> **Target Subsystems:** `src/spaces/`, `src/api/spaces_router.py`, `src/api/tools/space_tools.py`, `web/src/components/spaces/`, `web/src/components/chat/`  
> **Inspiration:** OpenDots Living Spaces & Human-in-the-Loop Review Cards ([OpenDots Reference](https://github.com/CopilotKit/OpenDots))

---

## 1. Executive Summary & Problem Statement

### 1.1 Hiện trạng & Vấn đề (The Problem)
Trong hệ thống `agent-os` hiện tại:
1. **Document Hub (`DocumentHub.tsx`, `documents_router.py`)**: Hoạt động xuất sắc cho việc nạp tài liệu tĩnh (PDF, DOCX, TXT) và xây dựng RAG / GraphRAG. Tuy nhiên, đây là kho lưu trữ "chỉ đọc" đối với quá trình làm việc hàng ngày của Agent; người dùng và Agent không có một **Living Document Canvas (Không gian tài liệu sống)** để cùng soạn thảo, ghi chú cấu trúc, cập nhật tài liệu dạng trang (Notion-like / Wiki-like) theo thời gian thực.
2. **Thiếu cơ chế duyệt tài liệu tương tác trong hội thoại (Lack of In-Chat Human Review)**: Khi Agent thực hiện nghiên cứu hoặc lập kế hoạch, Agent thường in toàn bộ nội dung Markdown dài hàng trang trực tiếp vào chat, làm loãng ngữ cảnh cuộc trò chuyện, hoặc tự ý ghi đè file trên đĩa mà không cho người dùng cơ hội kiểm tra kỹ lưỡng trước khi lưu.
3. **Nguy cơ xung đột phiên bản (Concurrency Conflicts)**: Nếu Agent và người dùng cùng sửa một tài liệu mà không có cơ chế khoá phiên bản lạc quan (Optimistic Concurrency Control / Revision check), dữ liệu người dùng có nguy cơ bị ghi đè mất mát.

### 1.2 Giải pháp từ OpenDots (The Solution)
Chuyển hóa mẫu thiết kế (Design Pattern) từ OpenDots vào Agent-OS:
1. **Hệ thống Living Spaces & Pages**:
   - **Space**: Không gian làm việc phân vùng theo dự án hoặc chủ đề (ví dụ: `space_engineering`, `space_marketing`, `space_personal`).
   - **Page**: Tài liệu Markdown sống với cấu trúc phân cấp (hỗ trợ `parent_id`), gắn kèm chỉ số phiên bản tăng dần (`revision`).
   - **Optimistic Locking**: Khi sửa đổi trang (`edit_space_page`), Agent bắt buộc phải truyền `expected_revision`. Nếu trang đã bị thay đổi bởi người dùng hoặc tác nhân khác, hệ thống sẽ từ chối để tránh ghi đè dữ liệu.
2. **Interactive Review Cards (`review_space_page` & `PageReviewCard`)**:
   - Khi Agent soạn thảo tài liệu mới hoặc cập nhật lớn, Agent gọi công cụ `review_space_page`.
   - Thay vì ghi thẳng vào Database, hệ thống tạo một bản ghi thẩm định (`page_reviews`) ở trạng thái `pending`.
   - Giao diện Chat hiển thị một **Interactive Review Card** trực quan: Tên tài liệu, Không gian đích, Thẻ phân biệt (Tạo mới vs Sửa đổi), bản xem trước Markdown, nút **[✅ Phê duyệt & Lưu vào Space]** và **[❌ Từ chối]**.
   - Khi được phê duyệt, trang được lưu chính thức vào Space, cấp phát `page_id` và `revision`, đồng thời Card chuyển sang trạng thái thành công kèm đường liên kết trực tiếp tới trang.

### 1.3 Cam kết An toàn & Không gây ảnh hưởng hệ thống cũ (Non-breaking Guarantees)
- **Zero-impact on Document Hub & SmartNotes**: Toàn bộ bảng dữ liệu và logic của `DocumentHub` (`documents_router.py`), `SmartNotes` (`smartnotes_router.py`), RAG/GraphRAG giữ nguyên 100%. Bảng `spaces`, `space_pages`, `page_reviews` hoàn toàn độc lập trong SQLite.
- **Zero-impact on Existing Agent Tools**: Các công cụ hiện có (`read_file`, `write_file`, `create_kanban_task`, `terminal`...) hoạt động không đổi. Các công cụ Spaces (`review_space_page`, `create_space_page`, `read_space_page`...) được bổ sung như một module mở rộng sạch sẽ trong `src/api/tools/space_tools.py`.
- **Graceful UI Fallback**: Khối đánh dấu ````page-review ... ```` được bắt và hiển thị thành Card tương tác trên Web UI. Nếu xem trên kênh văn bản thô (Telegram, CLI, Log), nội dung vẫn là JSON/Markdown hoàn toàn dễ đọc.

---

## 2. Kiến trúc Tổng thể & Luồng Dữ liệu (Architecture & Data Flow)

```mermaid
sequenceDiagram
    autonumber
    actor User as Người dùng
    participant ChatUI as Web Console / Chat
    participant LLM as Agent Engine (FastAPI)
    participant Tool as Tool: review_space_page
    participant SpaceSvc as Spaces Service
    participant SQLite as SQLite (memory.db)

    User->>ChatUI: "Hãy nghiên cứu xu hướng AI 2026 và tạo bản nháp tài liệu"
    ChatUI->>LLM: Gửi tin nhắn
    LLM->>Tool: Gọi tool review_space_page(title, content, space_id)
    Tool->>SpaceSvc: create_review_draft(title, content, space_id)
    SpaceSvc->>SQLite: Lưu vào page_reviews (status: 'pending')
    SpaceSvc-->>Tool: review_id, status: 'pending'
    Tool-->>LLM: Trả về payload Review Card
    LLM-->>ChatUI: Xuất khối ```page-review {review_id, title, ...}```
    ChatUI->>ChatUI: ChatMessageItem render PageReviewCard tương tác

    Note over User,ChatUI: Người dùng kiểm tra bản nháp trên giao diện
    User->>ChatUI: Bấm nút "Phê duyệt & Lưu vào Space"
    ChatUI->>SpaceSvc: POST /api/spaces/reviews/{review_id}/approve
    SpaceSvc->>SQLite: Tạo/Cập nhật SpacePage (revision: 1)
    SpaceSvc->>SQLite: Cập nhật review status: 'approved'
    SpaceSvc-->>ChatUI: Thành công, trả về Page Metadata
    ChatUI->>ChatUI: PageReviewCard đổi sang trạng thái "Đã lưu", hiển thị link tài liệu
```

---

## 3. Thiết kế Cấu trúc Dữ liệu SQLite (Database Schema)

Tất cả bảng mới được định nghĩa trong SQLite (`src/memory/db.py` hoặc migration chuyên biệt) sử dụng `CREATE TABLE IF NOT EXISTS`:

```sql
-- 1. Bảng Không gian làm việc (Spaces)
CREATE TABLE IF NOT EXISTS spaces (
    id TEXT PRIMARY KEY,                       -- e.g. 'space_default', 'space_eng'
    name TEXT NOT NULL,                        -- e.g. 'Kỹ thuật & Phần mềm'
    description TEXT DEFAULT '',
    icon TEXT DEFAULT 'folder',                -- Lucide icon name
    color TEXT DEFAULT '#0969da',              -- Accent hex color
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Bảng Trang tài liệu sống (Space Pages)
CREATE TABLE IF NOT EXISTS space_pages (
    id TEXT PRIMARY KEY,                       -- UUID v4
    space_id TEXT NOT NULL,                    -- FK to spaces.id
    parent_id TEXT DEFAULT NULL,               -- Nested page hierarchy
    title TEXT NOT NULL,
    content TEXT NOT NULL,                     -- Markdown content
    revision INTEGER NOT NULL DEFAULT 1,       -- Optimistic concurrency counter
    created_by TEXT DEFAULT 'user',            -- 'user' | employee_id
    updated_by TEXT DEFAULT 'user',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (space_id) REFERENCES spaces (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_space_pages_space_id ON space_pages (space_id);
CREATE INDEX IF NOT EXISTS idx_space_pages_parent_id ON space_pages (parent_id);

-- 3. Bảng Lịch sử Phiên bản Trang (Space Page Revisions)
CREATE TABLE IF NOT EXISTS space_page_revisions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    page_id TEXT NOT NULL,
    revision INTEGER NOT NULL,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    changed_by TEXT DEFAULT 'user',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (page_id) REFERENCES space_pages (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_page_revisions_page_id ON space_page_revisions (page_id);

-- 4. Bảng Thẩm định Duyệt Bản nháp (Page Reviews - Human-in-the-Loop)
CREATE TABLE IF NOT EXISTS page_reviews (
    id TEXT PRIMARY KEY,                       -- UUID or 'rev_' prefix
    space_id TEXT NOT NULL,
    page_id TEXT DEFAULT NULL,                 -- NULL if new page, string if editing
    title TEXT NOT NULL,
    content TEXT NOT NULL,                     -- Proposed draft content
    notes TEXT DEFAULT '',                     -- Summary of what was changed
    status TEXT NOT NULL DEFAULT 'pending',    -- 'pending' | 'approved' | 'declined'
    rejection_reason TEXT DEFAULT '',
    created_by TEXT DEFAULT 'ai_agent',        -- Agent / employee ID
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    reviewed_at TIMESTAMP DEFAULT NULL,
    FOREIGN KEY (space_id) REFERENCES spaces (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_page_reviews_status ON page_reviews (status);
```

---

## 4. Đặc tả API Hợp đồng (REST API Contracts)

Module Router mới: `src/api/spaces_router.py` (prefix `/api/spaces`).

### 4.1 Spaces & Pages Endpoints
- `GET /api/spaces`: Liệt kê tất cả Spaces kèm số lượng Pages bên trong.
- `POST /api/spaces`: Tạo Space mới (`id`, `name`, `description`, `icon`, `color`).
- `GET /api/spaces/{space_id}/pages`: Lấy danh sách Pages trong Space theo cấu trúc cây (tree).
- `POST /api/spaces/{space_id}/pages`: Tạo trang mới trực tiếp (`title`, `content`, `parent_id`).
- `GET /api/spaces/{space_id}/pages/{page_id}`: Lấy nội dung chi tiết trang kèm `revision`.
- `PUT /api/spaces/{space_id}/pages/{page_id}`: Cập nhật trang.
  - Body: `{ title, content, expected_revision }`.
  - Logic: Nếu `expected_revision != current_revision`, trả về HTTP 409 Conflict với thông tin phiên bản mới nhất.
- `DELETE /api/spaces/{space_id}/pages/{page_id}`: Xóa trang.

### 4.2 Human-in-the-Loop Review Endpoints
- `GET /api/spaces/reviews/{review_id}`: Lấy thông tin bản nháp cần duyệt.
- `POST /api/spaces/reviews/{review_id}/approve`:
  - Body: `{ final_title?: string, final_content?: string }` (cho phép người dùng sửa đổi nhẹ trước khi ấn duyệt).
  - Kết quả: Lưu vào `space_pages`, chuyển status sang `approved`, trả về `{ status: 'approved', page: { id, space_id, title, revision } }`.
- `POST /api/spaces/reviews/{review_id}/decline`:
  - Body: `{ reason?: string }`.
  - Kết quả: Chuyển status sang `declined`, lưu `rejection_reason`.

---

## 5. Định nghĩa Agent Tools (`src/api/tools/space_tools.py`)

Khai báo các LangChain tools chuẩn hóa để đưa vào bộ công cụ của Agent:

1. `review_space_page(title: str, content: str, space_id: str = "default", page_id: str = None, notes: str = "") -> str`:
   - *Mục đích*: Xuất trình bản nháp trang Markdown cho con người kiểm tra và duyệt trước khi lưu vào Space.
   - *Đầu ra*: Trả về chuỗi định dạng khối Markdown đặc biệt:
     ```markdown
     ````page-review
     {
       "review_id": "rev_...",
       "space_id": "default",
       "page_id": null,
       "title": "Bản báo cáo xu hướng...",
       "content": "...",
       "notes": "Đã tổng hợp các số liệu...",
       "status": "pending"
     }
     ````
     *(Đã gửi bản nháp vào thẻ thẩm định. Vui lòng kiểm tra và duyệt trên giao diện chat).*
     ```
2. `list_spaces() -> str`: Liệt kê các Không gian làm việc hiện có để Agent chọn `space_id` phù hợp.
3. `list_space_pages(space_id: str) -> str`: Liệt kê danh mục trang trong Space.
4. `read_space_page(space_id: str, page_id: str) -> str`: Đọc nội dung hiện tại và `revision` của trang.
5. `edit_space_page(space_id: str, page_id: str, content: str, expected_revision: int, title: str = None) -> str`: Chỉnh sửa trang trực tiếp (chỉ khi người dùng yêu cầu sửa trực tiếp mà không cần qua review card).

---

## 6. Thiết kế Giao diện Người dùng (Frontend UI/UX)

### 6.1 Interactive Card trong Chat: `PageReviewCard.tsx`
- **Vị trí**: Nhúng trong `ChatMessageItem.tsx`. Khi gặp mã `language-page-review`, component sẽ bóc tách JSON và render `PageReviewCard`.
- **Giao diện**:
  - Khung viền sang trọng màu gradient xanh navy (`#0969da` / `#2ea043`).
  - Thanh tiêu đề: Huy hiệu `ĐANG CHỜ DUYỆT`, Tiêu đề trang, Không gian đích (`Space: Default`).
  - Nút chuyển đổi: `Xem trước tài liệu` / `Thu gọn`.
  - Hai nút hành động lớn:
    - **[✅ Phê duyệt & Lưu vào Space]**: Khi bấm, hiển thị loading spinner, gọi API approve, tự động chuyển card sang trạng thái màu xanh lá `✅ ĐÃ LƯU VÀO SPACE` kèm link mở trang.
    - **[❌ Từ chối]**: Mở ô nhập lý do ngắn (tùy chọn) và đánh dấu từ chối.

### 6.2 Không gian Làm việc Tài liệu Sống: `SpaceWorkspace.tsx`
- **Vị trí**: Tab mới `spaces` trên thanh điều hướng chính (`web/src/app/page.tsx`).
- **Bố cục 2 cột (Dual-pane)**:
  - **Cột trái (Sidebar 280px)**:
    - Danh sách các Spaces (có thể tạo mới Space, đổi màu, đổi icon).
    - Cây thư mục Pages trong Space hiện tại.
    - Nút `+ Trang mới`.
  - **Cột phải (Editor Canvas)**:
    - Tiêu đề trang (editable inline).
    - Trạng thái phiên bản: `Phiên bản #1 • Đã lưu tự động lúc 08:30`.
    - Trình soạn thảo Markdown chia đôi màn hình (Edit & Live Preview) hoặc chế độ tập trung (Focus mode).
    - Nút `Lưu thay đổi`, `Xem lịch sử phiên bản`.

---

## 7. Kế hoạch Kiểm thử & Bảo toàn Hệ thống Cũ (Verification & Testing)

1. **Unit Tests Backend**:
   - `tests/test_spaces_service.py`: Kiểm thử CRUD Space, Page, Revisions, Concurrency conflict detection khi sai `expected_revision`.
   - `tests/test_page_review.py`: Kiểm thử luồng tạo review, duyệt review, từ chối review.
   - `tests/test_space_tools.py`: Kiểm thử gọi tool `review_space_page` từ LLM runtime.
2. **Regression Testing**:
   - Chạy toàn bộ test suites hiện có: `./venv/bin/pytest tests/test_tools_io.py`, `tests/test_chat_*.py` để đảm bảo không có bất kỳ xung đột nào làm gãy hệ thống chat hoặc công cụ hiện hành.
3. **Frontend Verification**:
   - Chạy `npm run test` (vitest) hoặc kiểm tra build `npm run build` trong `web/` để đảm bảo code TypeScript chặt chẽ, không lỗi syntax hoặc thiếu types.
