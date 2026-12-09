# Tài liệu Chi tiết về Module Tài liệu (PoleDoc / Document Hub) trong Agent-OS

## 1. Tổng quan & Mục tiêu

Module **Tài liệu** (tên gọi trên giao diện người dùng: **Document Hub**, backend engine: **PoleDoc**) là hệ thống quản trị tri thức và trợ lý nghiên cứu tài liệu thông minh trong Agent-OS. Được thiết kế theo định hướng kết hợp giữa **NotebookLM**, **VectifyAI OpenKB**, và chuẩn **Google Open Knowledge Format (OKF)**, module này cung cấp khả năng quản lý kho tài liệu đa định dạng, phân cấp linh hoạt theo dự án/chủ đề và tích hợp cơ chế **RAG đa tầng (Hybrid Search + Knowledge Graph + Wiki Pages + Agentic Reasoning)** với khả năng trích dẫn nguồn chuẩn xác đến từng phân đoạn/trang.

---

## 2. Kiến trúc Tổng thể & Công nghệ (Tech Stack)

Module được xây dựng theo kiến trúc phân tầng từ Frontend, API, Core Engine tới Cơ sở dữ liệu:

```
┌─────────────────────────────────────────────────────────────┐
│                       Frontend UI                           │
│     React / Next.js (DocumentHub.tsx, KaTeX, Framer Motion) │
└──────────────────────────────┬──────────────────────────────┘
                               │ REST & SSE Streaming
┌──────────────────────────────▼──────────────────────────────┐
│                    FastAPI Routers                          │
│     (src/api/documents_router.py - Topics, Docs, Chat, OKF) │
└──────────────────────────────┬──────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────┐
│                  PoleDoc Core Engine                        │
│  ├── Ingestion & OCR Service (MarkItDown, pdfplumber, Vision)│
│  ├── Page Index & Structure Extractor (TOC / Outlines)      │
│  ├── Knowledge Graph Extractor (Nodes & Edges Extraction)   │
│  ├── OKF Service (Open Knowledge Format Export & Import)    │
│  ├── Wiki Service (Synthesized Topic Pages)                 │
│  └── Query Engine & Hybrid Retriever (Vector + BM25 + Graph)│
└──────────────────────────────┬──────────────────────────────┘
                               │ SQLAlchemy ORM
┌──────────────────────────────▼──────────────────────────────┐
│                 PostgreSQL + pgvector                       │
│  ├── Projects, Topics (Recursive Tree), Documents           │
│  ├── Document Chunks (1536-dim Vector Embeddings)           │
│  ├── Knowledge Graph (Nodes, Edges, Synonyms)               │
│  └── Sessions & Messages (Tutor Sessions, Citations, Thinking)│
└─────────────────────────────────────────────────────────────┘
```

### Các thành phần chính:
* **Frontend UI (`web/src/components/DocumentHub.tsx`)**:
  - Giao diện 3 cột linh hoạt: Cây thư mục/Chủ đề (Left Panel) ➔ Danh sách tài liệu (Middle Panel) ➔ Cửa sổ AI Chat & Trình xem trước tệp (Right Panel).
  - Khả năng điều chỉnh độ rộng cột (Resizing), thu gọn thanh điều hướng bên trái.
  - Hỗ trợ công thức toán học (`KaTeX`), bảng biểu (`GFM Markdown`), khối suy nghĩ (`Thinking block`), và Popup chi tiết nguồn trích dẫn (`Citation Modal`).
* **FastAPI Router (`src/api/documents_router.py`)**:
  - Cung cấp các endpoints CRUD cho Dự án (`Project`), Chủ đề (`Topic`), Tệp (`Document`), và Phiên hội thoại (`TutorSession`).
  - Hỗ trợ xuất và nhập dữ liệu tri thức chuẩn OKF (`GET/POST /api/projects/{id}/okf/export|import`).
  - Hỗ trợ Server-Sent Events (SSE) cho luồng streaming câu trả lời, trạng thái tìm kiếm và nguồn trích dẫn.
* **Động cơ PoleDoc (`poledoc/`)**:
  - Quản lý các pipeline: OCR/Vision Parser, phân tách phân đoạn (Chunking), tạo Vector Embeddings, trích xuất cấu trúc văn bản, khử trùng lặp thực thể (Entity Resolution) và chuẩn hóa OKF.
* **Cơ sở dữ liệu (PostgreSQL + `pgvector`)**:
  - Quản lý quan hệ dữ liệu đa cấp và tìm kiếm tương đồng vector (Cosine similarity trên 1536 chiều).

---

## 3. Mô hình Dữ liệu & Cấu trúc Phân cấp (Data Hierarchy)

Hệ thống quản lý dữ liệu theo cấu trúc quan hệ toàn diện trong `poledoc/models.py`:

| Bảng (Table) | Mô tả | Các trường quan trọng |
| :--- | :--- | :--- |
| **`projects`** | Không gian tri thức cấp cao nhất. | `id`, `name`, `description`, `category` |
| **`topics`** | Cây thư mục/chủ đề phân cấp vô hạn. | `id`, `uid`, `name`, `parent_id`, `color`, `path`, `expanded`, `project_id` |
| **`documents`** | Hồ sơ tài liệu được tải lên. | `id`, `project_id`, `topic_id`, `name`, `file_path`, `file_type`, `status`, `content`, `error_message` |
| **`document_chunks`** | Các đoạn văn bản sau khi chia nhỏ. | `id`, `document_id`, `chunk_index`, `content`, `page_number`, `embedding` (Vector 1536) |
| **`document_structures`** | Cây mục lục / dàn ý (TOC) của tài liệu. | `id`, `document_id`, `parent_id`, `title`, `level`, `page_number`, `content_preview` |
| **`nodes`** | Thực thể được trích xuất vào Knowledge Graph. | `id`, `project_id`, `type`, `name`, `description`, `properties`, `source_chunk_id` |
| **`edges`** | Mối quan hệ giữa các thực thể trong Graph. | `id`, `project_id`, `source_node_id`, `target_node_id`, `type`, `description`, `properties`, `source_chunk_id` |
| **`entity_synonyms`** | Bảng ánh xạ các từ đồng nghĩa và từ viết tắt của thực thể. | `id`, `project_id`, `node_type`, `name_a`, `name_b` |
| **`wiki_pages`** | Trang tri thức tổng hợp theo chủ đề. | `id`, `project_id`, `title`, `filepath`, `content` |
| **`tutor_sessions`** | Phiên nghiên cứu/hỏi đáp của người dùng. | `id`, `title`, `mode`, `project_id`, `document_id` |
| **`tutor_messages`** | Chi tiết tin nhắn trong từng phiên. | `id`, `session_id`, `role`, `content`, `thinking`, `sources` (JSON metadata) |
| **`ingestion_tasks`** | Hàng đợi tác vụ xử lý tệp nền. | `id`, `project_id`, `document_id`, `status`, `retry_count`, `max_retries` |

---

## 4. Quy trình Xử lý & Nạp Tài liệu (Ingestion Pipeline)

Khi người dùng tải lên một tệp tài liệu:

1. **Lưu trữ & Khởi tạo Record**: File vật lý được lưu vào thư mục `uploads/`. Tạo bản ghi `Document` ở trạng thái `pending` và ghi nhận một tác vụ `IngestionTask`.
2. **Trích xuất Nội dung Đa phương thức (`OCRService`)**:
   - **Tệp văn phòng (`.docx`, `.xlsx`, `.pptx`, `.doc`, `.xls`, `.ppt`)**: Tự động chuyển đổi sang Markdown chuẩn qua `MarkItDown`.
   - **Tệp `.pdf`**: Trích xuất văn bản qua `pdfplumber` / `pypdf`. Đối với các trang scan hoặc tài liệu phức tạp, kết hợp Vision LLM Parser để nhận diện bảng biểu, sơ đồ và công thức.
   - **Hình ảnh (`.png`, `.jpg`, `.jpeg`, `.tiff`, `.bmp`)**: Trích xuất qua mô hình Vision/OCR.
   - **Văn bản thô (`.txt`, `.md`, `.csv`)**: Đọc và chuẩn hóa UTF-8 trực tiếp.
3. **Phân đoạn & Sinh Vector Embedding**:
   - Tài liệu được chia thành các chunk ngữ cảnh kèm vị trí số trang (`page_number`).
   - Gọi embedding model để sinh vector biểu diễn 1536 chiều và lưu trữ trực tiếp vào cột `embedding` kiểu `Vector(1536)` trong PostgreSQL.
4. **Trích xuất Cấu trúc & Đồ thị Tri thức (Knowledge Graph Extraction)**:
   - Trích xuất cấu trúc phân cấp mục lục (`DocumentStructure`).
   - Tự động nhận diện các thực thể (`nodes`) và mối liên hệ giữa các thực thể (`edges`) liên kết với từng phân đoạn nguồn (`source_chunk_id`).
   - Khử trùng lặp thực thể (`Entity Resolution`) bằng so khớp Levenshtein, blocking key, từ viết tắt và xác thực batch qua LLM.
5. **Cập nhật Wiki Pages & Trạng thái**: Tổng hợp các trang Wiki theo chủ đề và đánh dấu tài liệu là `completed`.

---

## 5. Cơ chế Truy vấn & Trợ lý AI (RAG & Agentic Reasoning)

### 5.1. Tự động viết lại câu hỏi (Query Context Rewriting)
Khi người dùng hỏi tiếp các câu trong hội thoại (ví dụ: *"Nó có ưu điểm gì so với phương án A?"*), hệ thống sẽ:
1. Đọc lịch sử các lượt tương tác trước đó.
2. Sử dụng LLM viết lại thành câu truy vấn độc lập, đầy đủ chủ ngữ và ngữ cảnh bằng tiếng Việt.
3. Gửi câu truy vấn tối ưu này tới bộ máy tìm kiếm dữ liệu.

### 5.2. Khoanh vùng Tri thức Linh hoạt (Scoping)
* **Toàn bộ Dự án (`Project-level`)**: Tìm kiếm thông tin trên tất cả các tài liệu thuộc dự án.
* **Theo Chủ đề / Cây thư mục (`Topic-level`)**: Sử dụng truy vấn SQL đệ quy (`WITH RECURSIVE child_topics`) để tự động tìm kiếm trên toàn bộ các tài liệu thuộc chủ đề hiện tại và tất cả các chủ đề/thư mục con.
* **Theo Tài liệu cụ thể (`Document-level`)**: Giới hạn phạm vi chỉ truy vấn bên trong đúng 1 tài liệu được chỉ định.

### 5.3. Công cụ Truy xuất Kết hợp (Hybrid Search Engine)
Query Engine tích hợp đồng thời 4 phương thức tìm kiếm để đạt độ chính xác tối đa:
* **Vector Semantic Search**: Tìm kiếm đoạn văn tương đồng ý nghĩa thông qua phép tính khoảng cách cosine trên `pgvector`.
* **Exact Match & Regex Search**: Tìm kiếm chính xác các cụm từ, mã hiệu, tên riêng hoặc biểu thức chính quy trong nội dung chunk.
* **Knowledge Graph Search với Mở rộng Từ đồng nghĩa (Synonym Expansion)**:
  - Trích xuất thực thể từ câu hỏi người dùng.
  - Tự động tra cứu bảng `entity_synonyms` để mở rộng danh sách thực thể sang các tên gọi thay thế/từ viết tắt.
  - Truy vết các nút thực thể liên quan và các quan hệ 1-hop lân cận để giải đáp các câu hỏi đa bước (multi-hop reasoning).
* **Outline / TOC Search**: Tìm kiếm dựa trên cấu trúc mục lục tài liệu.

### 5.4. Trích dẫn Nguồn & Minh bạch Thông tin (Citations & Thinking)
* **Luồng suy nghĩ (Thinking Mode)**: Tách luồng suy nghĩ (`<think>...</think>`) từ các mô hình lập luận (Reasoning Models) và hiển thị trực quan riêng biệt với câu trả lời chính thức.
* **Huy hiệu trích dẫn (NotebookLM-style Citations)**: Mỗi đoạn thông tin trả lời đều được gắn kèm thẻ nguồn trích dẫn. Người dùng có thể nhấp trực tiếp vào thẻ trích dẫn để mở modal xem lại nguyên văn đoạn phân đoạn (`chunk`), số trang (`page_number`) và tên tài liệu gốc.

---

## 6. Chuẩn Đồ thị Tri thức Mở OKF (Open Knowledge Format) & OpenKB

PoleDoc tích hợp đầy đủ chuẩn **Open Knowledge Format (OKF 1.0)** (`poledoc/services/okf_service.py`):

### 6.1. Cấu trúc chuẩn OKF Schema
```json
{
  "format": "OpenKnowledgeFormat/1.0",
  "version": "1.0.0",
  "metadata": {
    "project_id": 1,
    "project_name": "Kho Tri Thức Doanh Nghiệp",
    "exported_at": "2026-08-26T10:15:00Z",
    "node_count": 45,
    "edge_count": 80,
    "synonym_count": 12
  },
  "nodes": [
    {
      "id": "1",
      "name": "Agentic RAG",
      "type": "Công nghệ",
      "description": "Kiến trúc truy xuất tăng cường tri thức tự trị",
      "properties": { "status": "active" },
      "provenance": {
        "chunk_id": 105,
        "document_id": 12,
        "document_name": "kien_truc_agent_os.pdf",
        "page_number": 3
      }
    }
  ],
  "edges": [
    {
      "id": "1",
      "source": "Agentic RAG",
      "target": "Vector Database",
      "type": "SỬ_DỤNG",
      "description": "Agentic RAG sử dụng Vector Database để tra cứu tương đồng",
      "provenance": { "chunk_id": 105 }
    }
  ],
  "synonyms": [
    {
      "node_type": "Công nghệ",
      "name_a": "Agentic RAG",
      "name_b": "Agent RAG"
    }
  ]
}
```

### 6.2. Google Open Knowledge Format (OKF v0.2) Bundle Specification
Bên cạnh định dạng JSON truyền thống, hệ thống hỗ trợ chuẩn **Google Open Knowledge Format (OKF v0.2)** dạng Bundle đóng gói `.zip` bao gồm:
1. `catalog.json`: Metadata về gói tri thức (tên, phiên bản chuẩn `open-knowledge-v0.2`, tổng số concepts, entities, quan hệ và nguồn gốc).
2. `concepts/*.md`: Tập tin Markdown đại diện cho các khái niệm/thực thể, tuân thủ cấu trúc YAML Frontmatter chuẩn OKF:
```markdown
---
type: Concept
title: Agentic RAG
status: active
trust: generated
sources:
  - document_id: 12
    document_name: kien_truc_agent_os.pdf
relationships:
  - source: Agentic RAG
    target: Vector Database
    type: SỬ_DỤNG
updated_at: '2026-10-07T10:15:00+00:00'
---

# Agentic RAG

Kiến trúc truy xuất tăng cường tri thức tự trị.

## Mối liên hệ
- **SỬ_DỤNG**: [Vector Database](Vector Database.md)
```
3. `synonyms.json`: Danh mục các từ đồng nghĩa được trích xuất từ đồ thị.
4. `README.md`: Hướng dẫn tổng quan về gói tri thức.

### 6.3. REST Endpoints hỗ trợ OKF (Dual-Mode):
* `GET /api/projects/{project_id}/okf/export?format=json|bundle`: Xuất đồ thị tri thức. Mặc định `format=json` (tương thích ngược hoàn toàn với các client cũ). Khi truyền `format=bundle`, API trả về tệp `.zip` chuẩn OKF v0.2.
* `GET /api/projects/{project_id}/okf/bundle/export`: Tải trực tiếp gói ZIP chuẩn OKF v0.2 (`application/zip`).
* `POST /api/projects/{project_id}/okf/bundle/import`: Nhập gói ZIP chuẩn OKF v0.2 (tự động phân tích frontmatter, liên kết markdown, khử trùng lặp và đồng bộ vào CSDL).
* `POST /api/projects/{project_id}/okf/import`: Nhập tệp JSON cấu trúc `.okf.json` truyền thống.

---

## 7. Các Tính năng Nổi bật trên Giao diện Người dùng (UI/UX)

* **Trình xem trước Tài liệu Trực tiếp (Preview Viewer)**: Cho phép đọc ngay nội dung Markdown đã được phân tích hoặc xem trực tiếp luồng văn bản/hình ảnh mà không cần tải về máy.
* **Quản lý Thư mục Trực quan**: Hỗ trợ tạo mới, đổi màu chủ đề, đổi tên, xóa thư mục và tệp tin với các modal cảnh báo và xác nhận thân thiện.
* **Lịch sử Phiên làm việc (Session History)**: Quản lý nhiều phiên làm việc độc lập theo từng chủ đề nghiên cứu, lưu trữ toàn bộ tin nhắn, nguồn trích dẫn và thời gian cập nhật.
* **Tương tác Thời gian thực**: Tốc độ phản hồi cao nhờ SSE Streaming, có nút Dừng sinh văn bản (Stop Generation) và nút Sao chép phản hồi nhanh (Copy to Clipboard).
