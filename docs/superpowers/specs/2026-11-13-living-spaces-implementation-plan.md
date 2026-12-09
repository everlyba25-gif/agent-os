# Kế Hoạch Triển Khai: Living Spaces Evolution (4 Trụ Cột)

> **Mã kế hoạch:** `PLAN-2026-11-13-LIVING-SPACES-EVOLUTION`  
> **Dựa trên thiết kế:** `RFC-2026-11-13-LIVING-SPACES-EVOLUTION`  
> **Người phê duyệt thiết kế:** @dmhoang  

---

## ⚠️ Hiệu chỉnh kỹ thuật quan trọng (Pre-Plan Research)

Sau khi kiểm tra thực tế môi trường macOS, có **2 điều chỉnh** so với bản thiết kế gốc:

| Vấn đề | Thiết kế gốc | Điều chỉnh thực tế |
|:---|:---|:---|
| **PDF Engine (Trụ cột 4)** | `WeasyPrint` (cần `libpango`) | ❌ `WeasyPrint` KHÔNG hoạt động trên macOS (thiếu `libpango` trong hệ thống). **Thay bằng: `PyMuPDF` v1.27 (đã cài) + `ReportLab` v4.5 (đã cài)** — cả hai chạy ngay, không cần hệ thống thư viện bên ngoài. |
| **Vector Store (Trụ cột 1)** | Mô tả dùng `ChromaDB` | ✅ Thực tế `poledoc` đã dùng `pgvector` + OpenAI embeddings qua `SQLAlchemy`. **Tích hợp vào cùng schema `DocumentChunk` + pgvector thay vì ChromaDB** để tránh thêm phụ thuộc mới. |

---

## Tổng quan & Phân giai đoạn

```mermaid
flowchart LR
    P1["🔗 Giai đoạn 1\n(Trụ cột 1)\nRAG 2 Chiều\n~3 ngày"]
    P2["🎨 Giai đoạn 2\n(Trụ cột 3)\nCanvas-First UX\n~4 ngày"]
    P3["📦 Giai đoạn 3\n(Trụ cột 4)\nExport Pipeline\n~3 ngày"]
    P4["💾 Giai đoạn 4\n(Trụ cột 2)\nDisk Mirroring\n~3 ngày"]

    P1 --> P2
    P2 --> P3
    P3 --> P4
```

> **Lý do thứ tự:** Trụ cột 1 (RAG) cần hoàn thành trước để các giai đoạn sau có thể kiểm tra việc re-indexing khi trang được approve/update. Trụ cột 2 (Disk Mirroring) xếp cuối vì phức tạp nhất và ít blocking nhất.

---

## Giai Đoạn 1: Trụ Cột 1 — RAG 2 Chiều (Living Spaces ↔ Knowledge Vault)

### Mục tiêu
Mỗi khi người dùng `Approve` hoặc lưu trang trong Living Space → trang đó tự động được embedding và nạp vào pgvector DB. Chỉ Agent được cấp phép (session có chọn Space) mới được truy vấn vào.

### Các bước công việc

#### Task 1.1: Tạo module `src/spaces/indexer.py`
**Tạo mới file:** `src/spaces/indexer.py`
- Class `SpacePageIndexer` với 2 phương thức chính:
  - `async index_page(page_id: str)` → đọc trang từ DB, chunk theo Markdown headings, gọi `llm_service.get_embedding()` cho từng chunk, lưu vào bảng mới `space_page_chunks`.
  - `async delete_page_index(page_id: str)` → xóa hết chunk của page đó khi trang bị xóa.
- **Chunking strategy:** Dùng regex tách theo `^#{1,3} `, tạo breadcrumb context header cho mỗi chunk: `"[Space: {space_name} > Page: {title} > Section: {h1} > {h2}]:\n{text}"`.

#### Task 1.2: Tạo bảng `space_page_chunks` trong schema
**Sửa file:** `src/database/migrations/schema.py`
- Thêm vào hàm `create_tables()`:
```sql
CREATE TABLE IF NOT EXISTS space_page_chunks (
    id          TEXT PRIMARY KEY,
    page_id     TEXT NOT NULL REFERENCES space_pages(id) ON DELETE CASCADE,
    space_id    TEXT NOT NULL,
    chunk_index INTEGER NOT NULL,
    content     TEXT NOT NULL,
    header_path TEXT DEFAULT '',
    embedding   VECTOR(1536),  -- pgvector: OpenAI text-embedding-3-small
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(page_id, chunk_index)
);
CREATE INDEX IF NOT EXISTS idx_space_chunks_page_id ON space_page_chunks(page_id);
CREATE INDEX IF NOT EXISTS idx_space_chunks_space_id ON space_page_chunks(space_id);
```
- Chú ý: sử dụng `pgvector.sqlalchemy.Vector(1536)` giống như `DocumentChunk` trong poledoc.

#### Task 1.3: Hook vào `SpacesService` (emit sau khi lưu)
**Sửa file:** `src/spaces/service.py`
- Trong `approve_review()` → sau khi `self.db.update_space_page()` / `self.create_page()` thành công → gọi background task: `asyncio.create_task(SpacePageIndexer().index_page(page_id))`.
- Trong `update_page()` → tương tự.
- Trong `delete_page()` → gọi `SpacePageIndexer().delete_page_index(page_id)`.
- **Non-blocking:** Dùng `asyncio.create_task` để không block response trả về người dùng.

#### Task 1.4: Thêm `SpaceChunkRepo` vào `src/repositories/space_repo.py`
**Sửa file:** `src/repositories/space_repo.py`
- Thêm phương thức `upsert_space_chunk(chunk_id, page_id, space_id, chunk_index, content, header_path, embedding)`.
- Thêm phương thức `delete_chunks_by_page(page_id)`.
- Thêm phương thức `search_space_chunks(query_embedding, space_id=None, top_k=10)` → cosine distance search qua pgvector.

#### Task 1.5: Tạo tool `search_space_knowledge`
**Sửa file:** `src/api/tools/space_tools.py`
- Thêm tool `@tool def search_space_knowledge(query: str, space_id: str) -> str`:
  - Nhận `query` → embed → cosine search trong `space_page_chunks` với filter `space_id`.
  - Trả về JSON danh sách kết quả: `[{page_id, title, header_path, snippet, score}]`.
- **Phân quyền:** Tool này chỉ được đưa vào toolset khi session có `space_id` được chọn (sửa `tool_scoper.py`).

#### Task 1.6: Đăng ký tool và phân quyền trong `tool_scoper.py`
**Sửa file:** `src/agents/tool_scoper.py`
- Thêm `search_space_knowledge` vào `ALL_TOOLS` dict.
- Thêm vào nhóm `space_session_tools` (giống `read_space_page`, `edit_space_page`).
- Logic: Tool `search_space_knowledge` chỉ được inject khi `session.space_id is not None`.

#### Task 1.7: Cập nhật `requirements.txt`
**Sửa file:** `requirements.txt`
- Không cần thêm phụ thuộc mới (pgvector đã có qua poledoc, lxml đã có, PyYAML đã có).
- Chỉ cần đảm bảo `pgvector>=0.2.0` trong requirements để hỗ trợ SQLite space_page_chunks.

**⚠️ Rủi ro & Giải pháp:** Nếu DB đang chạy là SQLite (không phải PostgreSQL), pgvector không hoạt động. Cần kiểm tra `DATABASE_URL` trong `.env`. Fallback: Dùng SQLite FTS5 fulltext search thay vector search cho môi trường SQLite đơn giản.

---

## Giai Đoạn 2: Trụ Cột 3 — Canvas-First Co-Authoring UX

### Mục tiêu
Phân rã `SpaceWorkspace.tsx` (1.869 dòng) thành các sub-component chuyên trách. Tích hợp Floating AI Toolbar (bôi đen → gọi AI inline). Kết nối Living Space như một Right Pane song song với Chat.

### Các bước công việc

#### Task 2.1: Phân rã thư mục `web/src/components/spaces/`
**Cấu trúc mới (tạo thư mục và files):**
```
web/src/components/spaces/
├── SpaceWorkspace.tsx         (giữ lại, refactor còn ~200 dòng: chỉ layout + routing state)
├── tree/
│   ├── SpaceDirectoryTree.tsx  (MỚI: cây Space/Page, expandable, kéo thả order_index)
│   └── SpaceTreeItem.tsx       (MỚI: 1 item trong cây, menu chuột phải: Rename, Delete, Move)
├── editor/
│   ├── SpacePageEditor.tsx     (MỚI: Markdown textarea + hotkeys + autosave debounce 1s)
│   ├── FloatingAiToolbar.tsx   (MỚI: Popover nổi khi bôi đen text trong editor)
│   └── MarkdownPreview.tsx     (TÁCH từ SpaceWorkspace.tsx: render GFM + KaTeX + Mermaid)
├── history/
│   ├── RevisionHistoryPanel.tsx (TÁCH từ SpaceWorkspace.tsx: danh sách revision)
│   └── RevisionDiffView.tsx    (MỚI: so sánh diff 2 phiên bản side-by-side)
├── modals/
│   ├── CreateSpaceModal.tsx    (TÁCH từ SpaceWorkspace.tsx)
│   ├── CreatePageModal.tsx     (TÁCH từ SpaceWorkspace.tsx)
│   └── ExportPublicationModal.tsx (MỚI: cho Trụ cột 4)
└── hooks/
    ├── useSpaceData.ts         (MỚI: logic fetch Spaces/Pages, extracted từ SpaceWorkspace)
    └── usePageEditor.ts        (MỚI: logic edit/save/conflict, extracted từ SpaceWorkspace)
```

#### Task 2.2: Tách state và data-fetching vào Custom Hooks
**Tạo mới:** `web/src/components/spaces/hooks/useSpaceData.ts`
- Xuất: `{ spaces, pagesBySpace, loadSpaces, selectedSpaceId, setSelectedSpaceId, selectedPageId, setSelectedPageId, currentPage }`.
- Tất cả fetch logic từ `SpaceWorkspace.tsx` (hàm `loadSpaces`, `loadPageDetails`) chuyển vào đây.

**Tạo mới:** `web/src/components/spaces/hooks/usePageEditor.ts`
- Xuất: `{ editTitle, editContent, setEditContent, isSaving, conflictError, handleSave, handleDelete }`.
- Toàn bộ logic `handleSavePage`, `handleDeletePage` từ `SpaceWorkspace.tsx` chuyển vào đây.

#### Task 2.3: Tạo `FloatingAiToolbar.tsx`
**Tạo mới:** `web/src/components/spaces/editor/FloatingAiToolbar.tsx`
- Lắng nghe sự kiện `mouseup` / `selectionchange` trong `SpacePageEditor`.
- Nếu `window.getSelection().toString().trim().length > 10` → hiển thị popover nổi tại vị trí chuột.
- Các nút bấm trong toolbar:
  - `✨ Viết lại sắc hơn` → `action: "rewrite"`
  - `✂️ Rút gọn` → `action: "summarize"`
  - `📊 Thành bảng` → `action: "table"`
  - `💬 Yêu cầu tự do...` → mở ô input thêm custom instruction.
- Gọi: `POST /api/spaces/pages/{page_id}/inline-transform` với payload `{selected_text, action, custom_instruction}`.
- Render kết quả stream trực tiếp vào editor dưới dạng diff (text mới nền xanh, text cũ gạch chân đỏ).
- 2 nút: `[✅ Chấp nhận]` → replace text | `[✗ Hủy]` → restore.

#### Task 2.4: Tạo API endpoint `inline-transform`
**Sửa file:** `src/api/spaces_router.py`
- Thêm endpoint `POST /api/spaces/pages/{page_id}/inline-transform`:
  ```python
  class InlineTransformRequest(BaseModel):
      selected_text: str
      action: str  # "rewrite" | "summarize" | "table" | "custom"
      custom_instruction: str = ""
  ```
- Gọi LLM với system prompt tương ứng action, stream kết quả về dưới dạng `StreamingResponse` (SSE hoặc chunked transfer).

#### Task 2.5: Kết nối `DualPaneLivingCanvas` với `DualPaneWorkspace`
**Sửa file:** `web/src/components/workspace/DualPaneWorkspace.tsx`
- Thêm logic: Khi user bấm nút **"Mở trong Canvas"** từ `PageReviewCard.tsx` → phải cập nhật `CanvasPane` phải (right pane) sang chế độ `Space` và load đúng `page_id` được review.
- **Sửa file:** `web/src/components/chat/PageReviewCard.tsx` — nút `Mở trong Living Spaces` hiện đang chỉ chuyển tab → thay thành gọi `openDocument({type: 'space_page', page_id, space_id})` qua `useCanvas()` context đã có sẵn.

---

## Giai Đoạn 3: Trụ Cột 4 — Pipeline Xuất Bản Đa Định Dạng (macOS compatible)

### Mục tiêu
Từ giao diện Living Space, người dùng chọn trang muốn xuất → chọn định dạng PDF / EPUB / DOCX → nhận file tải về với 1 cú click.

### Quyết định kỹ thuật engine (thay thế WeasyPrint)

| Định dạng | Engine | Trạng thái | Ghi chú |
|:---|:---|:---|:---|
| **PDF** | `PyMuPDF` (fitz) + `ReportLab` | ✅ Đã cài sẵn, chạy ngay trên macOS | ReportLab cho layout/style, fitz cho ghép file nếu cần |
| **EPUB** | `zipfile` + `lxml` (pure Python) | ✅ Đã cài sẵn | Tự build EPUB 3.0 structure, không cần thư viện ngoài |
| **DOCX** | `python-docx` | ⚠️ Chưa cài — cần `pip install python-docx` | Nhẹ, không phụ thuộc hệ thống |

### Các bước công việc

#### Task 3.1: Cập nhật `requirements.txt`
**Sửa file:** `requirements.txt`
- Thêm: `python-docx>=1.1.0`
- Thêm: `markdown>=3.5` (đã cài nhưng cần chắc chắn trong requirements)

> **Không cần** `weasyprint`, `ebooklib`, hay `pango`. PyMuPDF và ReportLab đã sẵn sàng.

#### Task 3.2: Tạo `src/spaces/compiler.py`
**Tạo mới:** `src/spaces/compiler.py`
- Class `SpaceCompiler`:
  - `compile(space_id: str, page_ids: list = None) -> CompiledBook`: 
    - Đọc danh sách pages từ DB, sort theo `parent_id` → `order_index`.
    - Build cây trang phân cấp (Chapter > Section > Sub-section).
    - Trả về `CompiledBook(title, author, pages: list[CompiledPage], toc: list[TocEntry])`.
  - `CompiledPage(page_id, title, content_md, depth, order)`.
  - `TocEntry(title, page_id, depth, page_number_estimate)`.

#### Task 3.3: Tạo `src/spaces/exporter.py`
**Tạo mới:** `src/spaces/exporter.py`
- Class `PdfExporter`:
  - Dùng `ReportLab Platypus`: `SimpleDocTemplate` với `A4PageTemplate`.
  - Build các `Paragraph`, `Heading1-3`, `Table`, `Spacer` từ Markdown content (parse bằng `markdown` + custom renderer).
  - Thêm bìa tự động (cover page): Title, Subtitle, Author, Date.
  - Thêm `TableOfContents` tự động với số trang chính xác.
  - Footer mỗi trang: số trang + tên sách.
  
- Class `EpubExporter`:
  - Dùng `zipfile` + `lxml` (không cần `ebooklib`).
  - Tạo cấu trúc EPUB 3.0 chuẩn:
    - `META-INF/container.xml`
    - `OEBPS/content.opf` (manifest + spine)
    - `OEBPS/toc.ncx` và `OEBPS/nav.xhtml`
    - Mỗi trang → `OEBPS/chapter_{n}.xhtml` (Markdown → HTML qua `markdown` lib)
    - `OEBPS/style.css` (font, spacing, padding chuẩn EPUB)
  - Xuất ra bytes → trả về `StreamingResponse`.

- Class `DocxExporter`:
  - Dùng `python-docx`.
  - Apply style: Heading 1/2/3, Normal, Code (Courier), Table style.
  - Thêm bìa, mục lục (Word built-in TOC field).
  - Mỗi trang Space → 1 Section trong DOCX với `add_page_break()` giữa các chương.

#### Task 3.4: Thêm API endpoint xuất bản
**Sửa file:** `src/api/spaces_router.py`
```python
@spaces_router.post("/api/spaces/{space_id}/export")
async def export_space(space_id: str, req: ExportRequest) -> StreamingResponse:
    """
    Request body:
      format: "pdf" | "epub" | "docx"
      page_ids: list[str] | "all"
      theme: "academic" | "modern" | "novel"
      include_toc: bool
      cover_meta: { title, subtitle, author }
    """
```
- Gọi `SpaceCompiler().compile(space_id, page_ids)` → `exporter.export(compiled_book)`.
- Trả về `StreamingResponse` với đúng `Content-Type` và `Content-Disposition: attachment; filename="..."`.

#### Task 3.5: Tạo `ExportPublicationModal.tsx` trên Frontend
**Tạo mới:** `web/src/components/spaces/modals/ExportPublicationModal.tsx`
- Form gồm:
  - Chọn trang: `[☑ Tất cả]` hoặc danh sách checkbox pages với preview order.
  - Chọn định dạng: Radio buttons `PDF / EPUB / DOCX` với icon.
  - Chọn theme (dropdown): `Học thuật / Hiện đại / Tiểu thuyết`.
  - Thông tin ấn phẩm: Input `Tiêu đề`, `Phụ đề`, `Tác giả`.
  - Nút: `[📥 Tạo & Tải về]` → gọi `POST /api/spaces/{space_id}/export` → download file.
- Kết nối với nút **[Xuất bản 📥]** trên thanh công cụ của `SpaceWorkspace.tsx`.

---

## Giai Đoạn 4: Trụ Cột 2 — Phản Chiếu Ổ Đĩa (Disk Mirroring)

### Mục tiêu
Space có thể `mount` vào một thư mục trên ổ đĩa. Mọi thay đổi từ VSCode/Obsidian sẽ sync vào DB, và ngược lại. Xử lý xung đột an toàn, không bao giờ mất dữ liệu.

### Các bước công việc

#### Task 4.1: Cập nhật DB Schema
**Sửa file:** `src/database/migrations/schema.py`
- Thêm cột vào bảng `spaces`:
```sql
ALTER TABLE spaces ADD COLUMN mount_path TEXT DEFAULT NULL;
ALTER TABLE spaces ADD COLUMN sync_mode TEXT DEFAULT 'db_master';
  -- 'db_master'(default, không sync disk) | 'bidirectional' | 'disk_master'
ALTER TABLE spaces ADD COLUMN last_synced_at TIMESTAMP DEFAULT NULL;
```
- Thêm cột vào bảng `space_pages`:
```sql
ALTER TABLE space_pages ADD COLUMN file_relative_path TEXT DEFAULT NULL;
ALTER TABLE space_pages ADD COLUMN content_hash TEXT DEFAULT NULL;
```

#### Task 4.2: Tạo `src/spaces/disk_sync.py`
**Tạo mới:** `src/spaces/disk_sync.py`
- Class `SpaceDiskSyncer`:
  - `slugify(title: str) -> str`: Vietnamese-aware slug, ví dụ `"Chương 1: Khởi Đầu" → "chuong-1-khoi-dau.md"`.
  - `write_page_to_disk(page: dict, mount_path: str)`: Ghi file `.md` với YAML frontmatter. Atomic write qua `.tmp` → `rename`.
  - `read_page_from_disk(filepath: str) -> dict`: Đọc file, parse YAML frontmatter, trả về `{page_id, content, hash}`.
  - `sha256(text: str) -> str`: Helper hash.
  - `resolve_conflict(page_id, disk_content, db_content, mount_path)`: Tạo file `.conflict.{timestamp}.md` + phát Review Card.

- Class `SpaceFileWatcher` (dùng `watchdog.observers.Observer`):
  - `start_watching(space_id: str, mount_path: str)`.
  - `stop_watching(space_id: str)`.
  - Handler `on_modified/on_created(event)`:
    - Debounce 500ms.
    - Đọc file → parse frontmatter → so hash → nếu khác DB: gọi `SpacesService.update_page()`.
    - Kích hoạt re-index (Trụ cột 1).
  - **Lưu ý macOS:** Dùng `watchdog.observers.fsevents.FSEventsObserver` (native macOS FSEvents API, không cần polling).

> ⚠️ **watchdog** chưa được cài (`pip3 show watchdog` trả về không có). Cần thêm vào `requirements.txt`.

#### Task 4.3: Cập nhật `requirements.txt`
**Sửa file:** `requirements.txt`
- Thêm: `watchdog>=4.0.0`

#### Task 4.4: Khởi động Watcher khi App Start
**Sửa file:** `src/api/main.py`
- Trong `lifespan` handler (startup):
  - Query danh sách spaces có `mount_path IS NOT NULL AND sync_mode != 'db_master'`.
  - Với mỗi space: `file_watcher.start_watching(space_id, mount_path)`.
- Trong `lifespan` shutdown: `file_watcher.stop_watching_all()`.

#### Task 4.5: API endpoint Mount Space
**Sửa file:** `src/api/spaces_router.py`
- Thêm: `PATCH /api/spaces/{space_id}/mount`
  ```json
  { "mount_path": "/Users/dmhoang/Documents/MyProject", "sync_mode": "bidirectional" }
  ```
- Validate path tồn tại, là thư mục, có quyền ghi.
- Trigger initial sync: Outbound (DB → Disk) cho tất cả pages hiện có.
- Kích hoạt FileWatcher cho space đó.

#### Task 4.6: Giao diện cài đặt Mount trong Space Settings Modal
**Sửa file:** `web/src/components/spaces/modals/CreateSpaceModal.tsx` (hoặc tạo `SpaceSettingsModal.tsx`)
- Thêm tab/section **"Đồng bộ ổ đĩa"**:
  - Input path thư mục + nút **[Duyệt folder]** (gọi Electron API hoặc native picker nếu có).
  - Chọn chế độ: Radio `Chỉ lưu DB (mặc định)` / `Đồng bộ 2 chiều`.
  - Nút **[Bật đồng bộ]** → gọi `PATCH /api/spaces/{space_id}/mount`.
  - Badge trạng thái: `🟢 Đang đồng bộ` / `🔴 Lỗi` / `⚪ Chưa mount`.

---

## Tổng hợp File Cần Tạo Mới & Sửa Đổi

### Files mới cần tạo (backend)
| File | Giai đoạn | Mô tả |
|:---|:---:|:---|
| `src/spaces/indexer.py` | 1 | RAG indexer: chunk + embed pages |
| `src/spaces/compiler.py` | 3 | Book compiler: sort, flatten, TOC |
| `src/spaces/exporter.py` | 3 | PDF/EPUB/DOCX engine |
| `src/spaces/disk_sync.py` | 4 | File watcher + bidirectional sync |

### Files mới cần tạo (frontend)
| File | Giai đoạn | Mô tả |
|:---|:---:|:---|
| `web/src/components/spaces/tree/SpaceDirectoryTree.tsx` | 2 | Cây Space/Page |
| `web/src/components/spaces/tree/SpaceTreeItem.tsx` | 2 | 1 item trong cây |
| `web/src/components/spaces/editor/SpacePageEditor.tsx` | 2 | Markdown editor |
| `web/src/components/spaces/editor/FloatingAiToolbar.tsx` | 2 | Inline AI toolbar |
| `web/src/components/spaces/editor/MarkdownPreview.tsx` | 2 | GFM+KaTeX+Mermaid preview |
| `web/src/components/spaces/history/RevisionHistoryPanel.tsx` | 2 | Lịch sử revision |
| `web/src/components/spaces/history/RevisionDiffView.tsx` | 2 | Diff viewer |
| `web/src/components/spaces/hooks/useSpaceData.ts` | 2 | Data fetching hook |
| `web/src/components/spaces/hooks/usePageEditor.ts` | 2 | Editor state hook |
| `web/src/components/spaces/modals/CreateSpaceModal.tsx` | 2 | Tách từ SpaceWorkspace |
| `web/src/components/spaces/modals/CreatePageModal.tsx` | 2 | Tách từ SpaceWorkspace |
| `web/src/components/spaces/modals/ExportPublicationModal.tsx` | 3 | Modal xuất bản |

### Files sửa đổi
| File | Giai đoạn | Thay đổi |
|:---|:---:|:---|
| `src/database/migrations/schema.py` | 1 & 4 | Thêm bảng `space_page_chunks`, cột `mount_path`, `content_hash` |
| `src/repositories/space_repo.py` | 1 & 4 | Thêm chunk CRUD và hash methods |
| `src/spaces/service.py` | 1 & 4 | Hook indexer + syncer vào approve/update/delete |
| `src/api/spaces_router.py` | 1,2,3,4 | Endpoint `inline-transform`, `export`, `mount` |
| `src/api/tools/space_tools.py` | 1 | Thêm `search_space_knowledge` tool |
| `src/agents/tool_scoper.py` | 1 | Đăng ký tool, chỉ inject khi session có space |
| `src/api/main.py` | 4 | Khởi động FileWatcher trong lifespan |
| `requirements.txt` | 3 & 4 | Thêm `python-docx`, `watchdog`, `markdown` |
| `web/src/components/spaces/SpaceWorkspace.tsx` | 2 | Refactor còn ~200 dòng (shell) |
| `web/src/components/workspace/DualPaneWorkspace.tsx` | 2 | Kết nối Living Canvas |
| `web/src/components/chat/PageReviewCard.tsx` | 2 | Nút "Mở Canvas" → openDocument() |

---

## Checklist phê duyệt trước khi bắt đầu

> Trước khi implement mỗi giai đoạn, cần xác nhận:

- [ ] **G1 (RAG):** DB đang dùng PostgreSQL (pgvector) hay SQLite? → Quyết định có dùng pgvector hay fallback FTS5.
- [ ] **G2 (UX):** Có muốn giữ `SpaceCopilotPane.tsx` hiện tại hay merge vào `FloatingAiToolbar` luôn?
- [ ] **G3 (Export):** Theme PDF: Cần 1 theme cơ bản trước (Academic), hay cần cả 3 themes ngay từ đầu?
- [ ] **G4 (Disk):** Thư mục `watchdog` cần chạy nền liên tục — có muốn thêm nút `[Bật/Tắt]` manual trên UI thay vì auto-start?
