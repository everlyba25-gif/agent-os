# Thiết Kế Kiến Trúc Chi Tiết: Nâng Cấp Hệ Thống Living Spaces (4 Trụ Cột)

> **Mã thiết kế:** `RFC-2026-11-13-LIVING-SPACES-EVOLUTION`  
> **Tác giả:** Senior/Principal Software Architect  
> **Trạng thái:** Bản thiết kế hoàn chỉnh (Design Specification) — Sẵn sàng phê duyệt kỹ thuật  
> **Không sửa đổi mã nguồn trong lượt này theo yêu cầu người dùng.**

---

## 1. Tổng Quan Kiến Trúc & Mục Tiêu Hệ Thống

Living Spaces trong Agent-OS được định vị lại từ một "bản sao Notion tĩnh" thành **"Bộ nhớ làm việc bền vững và Không gian đồng tác tạo tác (Persistent Working Memory & Co-authoring Canvas)"**. 

Kiến trúc tiến hóa giải quyết triệt để 4 rào cản cốt lõi:
1. **Tri thức phân mảnh:** Đồng bộ 2 chiều dữ liệu giữa Living Spaces và Vector/Graph RAG.
2. **Dữ liệu bị cô lập trong SQLite:** Phản chiếu (mirror) thư mục trên ổ cứng để tương thích với VSCode/Obsidian/Git.
3. **Trải nghiệm UX chuyển tab nặng nề:** Tách nhỏ God Component và đưa Living Space thành Side-by-Side Canvas mượt mà, hỗ trợ bôi đen gọi AI inline.
4. **Tắc nghẽn đầu ra:** Cung cấp pipeline 1-click xuất bản sách/tài liệu ra PDF có mục lục chỉn chu, EPUB và DOCX.

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                        AGENT-OS LIVING SPACES ARCHITECTURE                             │
├────────────────────────────────┬───────────────────────────────┬───────────────────────┤
│    TRỤ CỘT 1: RAG 2 CHIỀU      │   TRỤ CỘT 2: DISK MIRRORING   │  TRỤ CỘT 3: CANVAS UX │
│  (Living Spaces ↔ Vector/Graph)│   (SQLite ↔ Local Files/Git)  │ (Inline AI & Modularity)
├────────────────────────────────┼───────────────────────────────┼───────────────────────┤
│ • Event-driven Indexing Hooks  │ • Space Mount Path (`.md`)    │ • Phân rã God Comp.   │
│ • Semantic Markdown Chunker    │ • Inbound: Watchdog File Sync │ • Side-by-Side Canvas │
│ • ChromaDB Collection Spaces   │ • Outbound: Auto Write & Slug │ • Floating Copilot Bar│
│ • Hybrid Cross-Domain Search   │ • Conflict Handling (.backup) │ • Inline Streaming    │
├────────────────────────────────┴───────────────────────────────┴───────────────────────┤
│                     TRỤ CỘT 4: PIPELINE XUẤT BẢN ĐA ĐỊNH DẠNG 1-CLICK                  │
│             (Compilation Engine -> Headless PDF / EPUB 3.0 / Executive DOCX)           │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Trụ Cột 1: Hợp Nhất Tri Thức 2 Chiều (Living Spaces ↔ Knowledge Vault / RAG)

### 2.1. Vấn đề kiến trúc
Hiện tại, khi Agent hoàn thành việc soạn thảo hoặc người dùng phê duyệt một trang (`space_pages`), nội dung chỉ lưu trong SQLite. Khi một phiên chat mới diễn ra, LLM không thể tự tìm lại tri thức này trừ khi người dùng thủ công copy-paste hoặc chỉ định rõ `page_id`.

### 2.2. Luồng dữ liệu Event-Driven Indexing

```mermaid
sequenceDiagram
    autonumber
    participant UI as Living Space UI / Review Card
    participant Svc as SpacesService (Backend)
    participant Bus as PageEventBus (In-process Async)
    participant Chunker as MarkdownSemanticChunker
    participant Chroma as ChromaDB (Living Spaces Collection)
    participant Graph as KnowledgeGraph (GraphRAG)

    UI->>Svc: approve_review() hoặc update_page()
    Svc->>Svc: Ghi SQLite (space_pages, space_page_revisions)
    Svc->>Bus: emit("PAGE_INDEX_REQUESTED", {page_id, space_id, revision})
    Svc-->>UI: Trả kết quả lưu thành công ngay (Non-blocking)

    Note over Bus,Chroma: Luồng xử lý ngầm (Background Task)
    Bus->>Chunker: chunk_markdown(content, max_tokens=500, overlap=50)
    Chunker-->>Bus: Danh sách chunks (kèm breadcrumb header h1 > h2 > h3)
    Bus->>Chroma: upsert_embeddings(collection="agentos_spaces", chunks, metadata)
    opt Nếu GraphRAG được bật
        Bus->>Graph: extract_and_link_entities(page_id, content)
    end
```

### 2.3. Thiết kế kỹ thuật chi tiết

#### 1. Schema Metadata trong ChromaDB
Tạo collection riêng: `agentos_living_spaces` (hoặc phân vùng metadata trong collection RAG chính):
* `chunk_id`: `f"{page_id}_{revision}_{chunk_index}"`
* `page_id`: ID trang trong SQLite
* `space_id`: ID không gian
* `space_name`: Tên của Space (phục vụ lọc theo không gian)
* `title`: Tiêu đề trang
* `header_path`: Đường dẫn phân cấp mục, ví dụ: `# Chương 1 > ## Nhân vật > ### Tiểu sử`
* `author`: Người cập nhật (`user` hoặc `agent_id`)
* `updated_at`: ISO timestamp

#### 2. Chiến lược Semantic Chunking cho Markdown
Không cắt theo độ dài ký tự thô mà cắt theo cấu trúc phân cấp cây tiêu đề Markdown:
* Tách khối theo `#`, `##`, `###`.
* Giữ nguyên ngữ cảnh khối bảng (`table`), code block (` ``` `) và danh sách liên kết.
* Mỗi chunk được bọc tiền tố ngữ cảnh (Context Injection):
  `"[Nguồn: Space '{space_name}' > Trang '{title}' > Mục '{header_path}']:\n{chunk_text}"`

#### 3. Bộ thu hồi hợp nhất (Hybrid Retrieval Integration)
Mở rộng công cụ `search_knowledge` và engine RAG:
```python
class UnifiedKnowledgeRetriever:
    async def search(self, query: str, space_id: Optional[str] = None, top_k: int = 5):
        # 1. Tìm trong tài liệu tải lên (DocumentHub PDFs/DOCXs)
        doc_results = await self.doc_retriever.search(query, top_k=top_k)
        
        # 2. Tìm trong Living Spaces Pages
        space_results = await self.space_retriever.search(
            query, 
            filter_metadata={"space_id": space_id} if space_id else None,
            top_k=top_k
        )
        
        # 3. Reciprocal Rank Fusion (RRF) để xếp hạng kết quả kết hợp
        return self.fuse_and_rerank(doc_results, space_results, top_k=top_k)
```

#### 4. Cơ chế dọn dẹp khi xóa/rollback (Cache Invalidation)
* Khi gọi `delete_page(page_id)`: Phát event `PAGE_DELETED` $\rightarrow$ Xóa toàn bộ chunk có `metadata.page_id == page_id` trong ChromaDB.
* Khi rollback revision cũ: Xóa chunks của revision hiện tại và re-index revision được khôi phục.

---

## 3. Trụ Cột 2: Cơ Chế Phản Chiếu Ổ Đĩa (Disk Mirroring & Git-Backed Spaces)

### 3.1. Vấn đề kiến trúc
Người dùng kỹ thuật (developer, technical writer, researcher) muốn lưu trữ tài liệu dưới dạng các file Markdown vật lý trên ổ đĩa để quản lý bằng Git, mở bằng VS Code, Obsidian, Cursor. Hiện tại dữ liệu bị nhốt trong SQLite.

### 3.2. Mô hình Kiến trúc Phản chiếu (Mirroring Architecture)

```
       [ Local File System ]                     [ SQLite DB ]
  /my-project/docs/                               
  ├── architecture.md       ◄─── Watchdog ───►   space_pages
  ├── specs/                     File-Sync       (id, space_id,
  │   └── review-cards.md   ◄─── Bidirect ───►    title, content,
  └── novel/chapter1.md                          revision, order)
```

### 3.3. Thiết kế kỹ thuật chi tiết

#### 1. Mở rộng Database Schema
Thêm các cột mới vào bảng `spaces`:
```sql
ALTER TABLE spaces ADD COLUMN mount_path TEXT DEFAULT NULL;
ALTER TABLE spaces ADD COLUMN sync_mode TEXT DEFAULT 'bidirectional'; -- 'bidirectional' | 'db_master' | 'disk_master'
ALTER TABLE spaces ADD COLUMN last_synced_at TIMESTAMP DEFAULT NULL;

ALTER TABLE space_pages ADD COLUMN file_relative_path TEXT DEFAULT NULL;
ALTER TABLE space_pages ADD COLUMN content_hash TEXT DEFAULT NULL;
```

#### 2. Frontmatter YAML chuẩn hóa trên đĩa
Mỗi file `.md` được đồng bộ ra đĩa sẽ có YAML header ở đầu file:
```markdown
---
agentos_page_id: "page_7a8b9c0d1e2f"
agentos_space_id: "space_engineering"
revision: 3
updated_by: "agent_tech_writer"
updated_at: "2026-11-13T15:30:00Z"
order_index: 10
---

# Bản Thiết Kế Hệ Thống
Nội dung tài liệu...
```

#### 3. Inbound Sync (Ổ đĩa $\rightarrow$ Database)
Sử dụng thư viện `watchdog` trong service nền `DiskSpaceWatcher`:
* Lắng nghe sự kiện `FileModifiedEvent`, `FileCreatedEvent`, `FileDeletedEvent` trong `mount_path`.
* **Debounce 500ms** để tránh ghi đè liên tục khi người dùng đang gõ phím.
* Đọc file $\rightarrow$ tính SHA256 checksum $\rightarrow$ nếu khác `content_hash` trong DB:
  * Parse YAML frontmatter (lấy `agentos_page_id`, nếu chưa có thì sinh mới).
  * Cập nhật vào bảng `space_pages`, bump revision, gán `updated_by = 'local_disk'`.
  * Kích hoạt Trụ cột 1 để re-index RAG.

#### 4. Outbound Sync (Database $\rightarrow$ Ổ đĩa)
Khi người dùng hoặc Agent cập nhật trang qua UI/API (`update_page`, `approve_review`):
* Chuyển đổi tiêu đề trang thành tên file an toàn (Safe Slug):
  `"Chương 1: Khởi Đầu Mới" -> "01-chuong-1-khoi-dau-moi.md"`
* Nếu trang có `parent_id`: Tạo thư mục con tương ứng.
* Ghi nguyên tử (Atomic Write) qua file tạm `.tmp` rồi đổi tên (rename) để tránh đọc file dở dang.

#### 5. Chiến lược xử lý xung đột (Conflict Resolution)
Nếu cả file trên đĩa và bản ghi trong DB cùng bị thay đổi mà `content_hash` không khớp:
* **Không ghi đè mất dữ liệu.**
* Tạo một file xung đột trên đĩa: `<filename>.conflict.<timestamp>.md`.
* Bắn thông báo cảnh báo về UI Living Spaces và tạo một Thẻ Thẩm Định (Review Card) để người dùng chọn phiên bản muốn giữ lại.

---

## 4. Trụ Cột 3: Nâng Cấp Trải Nghiệm "Canvas-First Co-Authoring"

### 4.1. Vấn đề kiến trúc
Component `SpaceWorkspace.tsx` hiện tại là một **God Component (1.869 dòng)**, ôm đồm mọi thứ từ cây thư mục, fetch API, editor, modal review, preview KaTeX, và copilot chat. Giao diện bị cô lập thành một tab riêng biệt thay vì tích hợp mượt mà song song với Chatbot.

### 4.2. Phân rã Component Kiến trúc Frontend

```
web/src/components/spaces/
├── SpaceWorkspace.tsx (Shell Container < 200 dòng, điều phối Layout)
├── tree/
│   ├── SpaceDirectoryTree.tsx (Cây phân cấp Spaces/Pages, kéo thả sắp xếp)
│   └── SpaceItemRow.tsx (Menu chuột phải, icon, badge revision)
├── editor/
│   ├── SpacePageEditor.tsx (Tích hợp Monaco / TipTap Markdown Editor)
│   ├── FloatingAiToolbar.tsx (Thanh công cụ nổi khi bôi đen text)
│   └── MarkdownLivePreview.tsx (Render GFM, KaTeX, Mermaid diagrams)
├── history/
│   ├── RevisionHistoryDrawer.tsx (Ngăn kéo lịch sử phiên bản)
│   └── SplitDiffViewer.tsx (So sánh Diff trực quan giữa 2 bản sửa)
└── canvas/
    └── DualPaneLivingCanvas.tsx (Kết nối trực tiếp với DualPaneWorkspace)
```

### 4.3. Thiết kế tương tác Canvas-First & Inline AI

```
┌──────────────────────────────────────┬──────────────────────────────────────┐
│       LEFT PANE: CONVERSATION        │      RIGHT PANE: LIVING CANVAS       │
│                                      │                                      │
│ User: "Hãy chỉnh lại đoạn mở đầu    │ # Chương 1: Bình Minh Mới            │
│ của chương 1 cho kịch tính hơn"      │                                      │
│                                      │ [Bóng tối bao trùm thành phố khi    ]│
│ Agent: "Tôi đã gửi gợi ý chỉnh sửa   │ [tiếng còi báo động xé tan màn đêm..]│
│ trực tiếp vào khối văn bản đang chọn │   ┌─────────────────────────────┐    │
│ trên Canvas."                        │   │ ✨ Viết lại │ 🎯 Sắc sảo    │    │
│                                      │   │ 📊 Tạo bảng │ 📐 Mermaid    │    │
│ [Thẻ Thẩm Định Diff Inline: Xem]     │   └─────────────────────────────┘    │
│ [✅ Chấp nhận]    [❌ Giữ bản cũ]    │                                      │
└──────────────────────────────────────┴──────────────────────────────────────┘
```

#### 1. Thanh công cụ nổi Inline AI (Floating AI Toolbar)
* Khi người dùng bôi đen (select text) trong `SpacePageEditor`:
  * Xuất hiện menu popover ngay trên con trỏ chuột với các hành động nhanh:
    * `[✨ Viết lại sắc bén hơn]` (Improve Tone)
    * `[✂️ Rút gọn / Tóm tắt]` (Summarize)
    * `[📊 Chuyển thành bảng dữ liệu]` (Convert to Table)
    * `[📐 Vẽ sơ đồ Mermaid từ đoạn này]` (Generate Diagram)
    * `[💬 Yêu cầu tự do...]` (Custom Prompt Input)
* Gửi payload đến API: `POST /api/spaces/pages/{page_id}/inline-transform`
  ```json
  {
    "selected_text": "...",
    "action": "improve_tone",
    "custom_instruction": "Viết theo phong cách trinh thám hồi hộp",
    "start_offset": 120,
    "end_offset": 280
  }
  ```

#### 2. Streaming Diff Preview
* Text sinh ra từ LLM được stream trực tiếp vào khung editor với định dạng Diff trực quan:
  * Đoạn chữ cũ: Nền đỏ gạch ngang (Strikethrough).
  * Đoạn chữ mới: Nền xanh lá cây nhấp nháy.
* Hai nút bấm nổi tại chỗ: **[Chấp nhận (Tab)]** hoặc **[Hủy bỏ (Esc)]**.

---

## 5. Trụ Cột 4: Pipeline Xuất Bản Đa Định Dạng 1-Click (Multi-Format Publishing Pipeline)

### 5.1. Vấn đề kiến trúc
Tài liệu sau khi được người dùng và AI cộng tác hoàn thiện (ví dụ: một cuốn sách 20 chương, báo cáo kiến trúc hệ thống, giáo trình kinh tế) chỉ nằm dưới dạng Markdown rời rạc trong DB. Không có cách nào để xuất bản thành file PDF in ấn chuẩn, sách điện tử EPUB hay tài liệu DOCX gửi đối tác.

### 5.2. Luồng biên tập và xuất bản (Compilation Pipeline)

```mermaid
flowchart LR
    A[Các trang trong Space] --> B[Space Compiler & Ordering]
    B --> C[Tạo Table of Contents & Metadata]
    C --> D{Format Engine}
    D -->|PDF| E[WeasyPrint / Headless Engine + CSS Paged Media]
    D -->|EPUB| F[EBookLib Packager + NCX Navigation]
    D -->|DOCX| G[Python-docx + Corporate Style Template]
    E --> H[File tải về 1-Click]
    F --> H
    G --> H
```

### 5.3. Thiết kế kỹ thuật chi tiết

#### 1. Bộ gom và sắp xếp nội dung (Space Compiler)
Service `src/spaces/compiler.py`:
* Đọc toàn bộ các trang thuộc `space_id` được chọn (hoặc danh sách `page_ids` tùy biến do người dùng chọn trong modal xuất bản).
* Sắp xếp theo thứ tự phân cấp cây (`parent_id`) và chỉ số thứ tự (`order_index`).
* Tự động xử lý liên kết chéo nội bộ: chuyển các link `space://page_xxx` thành anchor link nội bộ `#chapter-xxx`.
* Tự động render trước các khối mã Mermaid thành SVG và KaTeX math thành HTML vector chuẩn trước khi đưa vào engine in.

#### 2. Động cơ xuất bản PDF (Print-Ready PDF via CSS Paged Media)
* Sử dụng `weasyprint` (hoặc headless chromium):
* Hỗ trợ chuẩn in ấn xuất bản chuyên nghiệp:
  ```css
  @page {
      size: A4;
      margin: 25mm 20mm 20mm 20mm;
      @bottom-right {
          content: counter(page);
          font-family: 'Inter', sans-serif;
          font-size: 9pt;
      }
      @top-center {
          content: string(chapter-title);
          font-size: 9pt;
          color: #666;
          border-bottom: 0.5pt solid #ddd;
      }
  }
  @page :first {
      /* Trang bìa không đánh số trang */
      @bottom-right { content: normal; }
      @top-center { content: normal; }
  }
  ```
* Bìa sách tự động: Tên sách, Tác giả, Ngày xuất bản, Logo tổ chức.
* Mục lục (TOC) 2 cấp tự động đánh số trang chính xác.

#### 3. Động cơ xuất bản EPUB 3.0
* Thư viện: `ebooklib`.
* Cấu trúc gói EPUB hợp chuẩn:
  * `mimetype`, `META-INF/container.xml`.
  * `OEBPS/content.opf`, `toc.ncx` và `nav.xhtml`.
  * Mỗi trang trong Space trở thành một file `chapter_xx.xhtml`.
  * Tương thích 100% với Apple Books, Kindle (qua Amazon Send-to-Kindle), Google Play Books.

#### 4. Động cơ xuất bản Word DOCX
* Thư viện: `python-docx`.
* Áp dụng file mẫu định dạng doanh nghiệp (`executive_template.docx`):
  * Heading 1, 2, 3 với màu nhận diện thương hiệu.
  * Các khối Callout (Note, Tip, Warning) đóng khung viền trang nhã.
  * Bảng dữ liệu có tiêu đề hàng đầu lặp lại khi sang trang.

#### 5. API Endpoints & Frontend UI Modal
```http
POST /api/spaces/{space_id}/export
Content-Type: application/json

{
  "format": "pdf",              // "pdf" | "epub" | "docx"
  "page_ids": ["all"],          // hoặc danh sách page_id cụ thể
  "theme": "academic",          // "academic" | "modern" | "novel"
  "include_toc": true,
  "cover_meta": {
    "title": "Báo Cáo Xu Hướng Trí Tuệ Nhân Tạo 2026",
    "subtitle": "Nghiên cứu kiến trúc Agentic Systems",
    "author": "Đội Ngũ Agent-OS & Kỹ Sư Trưởng"
  }
}
```
* Trên UI: Thêm nút **[Xuất bản ấn phẩm 📥]** trên thanh công cụ của Space.
* Khi bấm, mở modal `ExportPublicationModal.tsx` cho phép xem trước TOC, chọn theme, chỉnh thông tin tác giả và tải file về với 1 cú click.

---

## 6. Lộ Trình Triển Khai Kỹ Thuật (Phasing & Risk Mitigation)

Nhằm đảm bảo hệ thống luôn ổn định và không phát sinh lỗi hồi quy (regression bugs), lộ trình được chia thành 4 bước tuần tự:

| Giai đoạn | Trọng tâm công việc | Thành phần tác động | Rủi ro & Giải pháp phòng ngừa |
| :--- | :--- | :--- | :--- |
| **Giai đoạn 1** | **Trụ cột 1: RAG 2 Chiều** | `src/spaces/service.py`, `src/rag/`, ChromaDB | *Rủi ro:* Quá tải embedding khi lưu trang lớn.<br>*Giải pháp:* Xử lý bất đồng bộ qua `BackgroundTasks` hoặc in-process worker queue. |
| **Giai đoạn 2** | **Trụ cột 3: Canvas UX & Phân rã Component** | `web/src/components/spaces/`, `DualPaneWorkspace.tsx` | *Rủi ro:* Lỗi giao diện khi tách God Component 1.800 dòng.<br>*Giải pháp:* Tách từng sub-component độc lập và viết unit test bằng Vitest. |
| **Giai đoạn 3** | **Trụ cột 4: Xuất bản Đa định dạng (Export Pipeline)** | `src/spaces/compiler.py`, `src/spaces/exporter.py` | *Rủi ro:* Thiếu thư viện hệ thống khi cài `weasyprint` (pango/cairo).<br>*Giải pháp:* Bổ sung fallback sang headless chromium hoặc pure-python engine. |
| **Giai đoạn 4** | **Trụ cột 2: Phản chiếu Ổ đĩa (Disk Mirroring)** | `src/spaces/disk_sync.py`, SQLite schema | *Rủi ro:* Xung đột file khi người dùng sửa đồng thời trên VSCode và Web.<br>*Giải pháp:* Cơ chế `.conflict.md` và Review Card thẩm định an toàn tuyệt đối. |

---

## 7. Kết Luận Kiến Trúc
Bản thiết kế này biến **Living Spaces** từ một tính năng thứ yếu trở thành **trung tâm tạo tác tri thức (Core Knowledge Canvas)** của Agent-OS. Nó kết nối liền mạch giữa:
* **LLM Trí tuệ nhân tạo** (sinh nội dung, tạo review card),
* **Hệ thống dữ liệu** (RAG 2 chiều, Disk mirroring với Git), và
* **Người dùng thực tế** (soạn thảo mượt mà trên Canvas, xuất bản ấn phẩm hoàn chỉnh).

