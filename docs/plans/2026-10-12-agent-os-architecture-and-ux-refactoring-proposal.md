# BÁO CÁO PHÂN TÍCH KIẾN TRÚC TOÀN DIỆN & ĐỀ XUẤT TÁI THIẾT KẾ AGENT-OS

**Vai trò:** Principal Software Architect & Product UX Strategist  
**Dự án:** Agent-OS (Hệ điều hành Trí tuệ Nhân tạo Đa tác nhân)  
**Thời gian:** 12/10/2026  
**Trạng thái:** Báo cáo Phân tích Chiến lược & Đề xuất Tái cấu trúc (Strategic Architectural Audit & Refactoring Proposal)

---

## MỤC LỤC
1. [Tóm tắt Điều hành (Executive Summary)](#1-tóm-tắt-điều-hành-executive-summary)
2. [Chẩn đoán Toàn diện: Hiện trạng "Bẫy tích lũy chức năng" (The Accretion Trap)](#2-chẩn-đoán-toàn-diện-hiện-trạng-bẫy-tích-lũy-chức-năng)
   - 2.1. Phân mảnh & Chồng chéo Khái niệm (Concept Collision)
   - 2.2. Khủng hoảng Trải nghiệm Người dùng (UI/UX Cognitive Overload)
   - 2.3. Nợ Kỹ thuật & Các "God Files" ở Backend
   - 2.4. Vấn đề Vận hành LLM: Prompt Band-Aids & Tool Overload
3. [Mô hình Khái niệm Mới: 4 Trụ Cột Hợp Nhất (The 4 Core Primitives)](#3-mô-hình-khái-niệm-mới-4-trụ-cột-hợp-nhất)
   - Trụ cột 1: **Workforce** (Lực lượng tác nhân thống nhất)
   - Trụ cột 2: **Canvas & Knowledge** (Không gian tạo tác & Kho tri thức)
   - Trụ cột 3: **Operations & Missions** (Điều phối nhiệm vụ & Tự động hóa)
   - Trụ cột 4: **Control Plane** (Trung tâm quản trị & Giám sát)
4. [Đề xuất Chỉnh sửa Cụ thể: Thêm / Bớt / Gộp / Tái cấu trúc](#4-đề-xuất-chỉnh-sửa-cụ-thể-thêm--bớt--gộp--tái-cấu-trúc)
   - 4.1. Những thứ cần LOẠI BỎ (Cut)
   - 4.2. Những thứ cần HỢP NHẤT (Merge & Consolidate)
   - 4.3. Những thứ cần BỔ SUNG & HOÀN THIỆN (Add)
5. [Tái thiết kế Trải nghiệm Người dùng (UI/UX Redesign Blueprint)](#5-tái-thiết-kế-trải-nghiệm-người-dùng-uiux-redesign-blueprint)
   - 5.1. Thiết kế Sidebar Tinh gọn (Từ 22 tabs xuống 4 trung tâm)
   - 5.2. Mô hình "Dual-Pane Workspace": Chat tương tác + Canvas song song
   - 5.3. Loại bỏ Modal chồng chéo & Thống nhất Design System
6. [Tái cấu trúc Kiến trúc Kỹ thuật (Backend Architecture Refactoring)](#6-tái-cấu-trúc-kiến-trúc-kỹ-thuật-backend-architecture-refactoring)
   - 6.1. Module hóa `src/memory/db.py` thành Data Repositories
   - 6.2. Dọn dẹp `src/api/main.py` và Thống nhất API v1 Standards
   - 6.3. Tối ưu hóa LLM Action Loop & Dynamic Tool Dispatching
7. [Lộ trình Triển khai 4 Giai đoạn (Phased Implementation Roadmap)](#7-lộ-trình-triển-khai-4-giai-đoạn)
8. [Kết luận & Khuyến nghị Hành động Ngay](#8-kết-luận--khuyến-nghị-hành-động-ngay)

---

## 1. TÓM TẮT ĐIỀU HÀNH (EXECUTIVE SUMMARY)

Agent-OS sở hữu một nền tảng tiềm năng lớn: khả năng chạy đa mô hình, tích hợp RAG/GraphRAG, Kanban điều phối, Living Spaces từ OpenDots, bộ kỹ năng mở rộng đa dạng (80+ skills), cơ chế an toàn và hỗ trợ giao tiếp đa kênh (Telegram, Slack, Voice).

Tuy nhiên, do phương thức phát triển **"bổ sung dần chức năng theo từng đợt nhanh" (Fast Feature Accretion)** mà thiếu một khung thiết kế tổng thể (Master Architecture), hệ thống đang bộc lộ những triệu chứng nghiêm trọng của **"Phức tạp ngẫu nhiên" (Accidental Complexity)**:
- **Người dùng bị quá tải nhận thức:** Giao diện xuất hiện tới **22 tab/mục rời rạc**, người dùng không biết phải bắt đầu từ đâu, khi nào dùng Chat, khi nào dùng Living Spaces, khi nào dùng Kanban, hay tạo Agent ở đâu.
- **Khái niệm nghiệp vụ bị nhân đôi, nhân ba:** Có tới **4 nơi quản lý Agent**, **6 nơi lưu trữ tri thức/ghi chú**, và **3 nơi định nghĩa quy trình tự động**.
- **Nợ kỹ thuật ở tầng mã nguồn:** Backend bị chi phối bởi các file khổng lồ (**`src/memory/db.py` dài 3.548 dòng**, **`src/api/main.py` dài gần 1.000 dòng** chứa lẫn lộn router, regex sửa lỗi file, endpoint bộ nhớ), trong khi Frontend có các component đơn lẻ lên tới **125KB (`DocumentHub.tsx`)** và **86KB (`Workflows.tsx`)**.
- **Vá víu logic prompt:** System prompt bị nhồi nhét **14+ mệnh lệnh cấm tiêu cực** và backend phải dùng regex để "tự chữa lành" việc LLM ảo tưởng lưu file.

**Mục tiêu của đề xuất này:** Không phải xóa đi làm lại từ đầu, mà là **Phẫu thuật Tái cấu trúc Hệ thống (Architectural Refactoring & UX Unification)**:
1. Đóng gói lại hệ sinh thái thành **4 Trụ cột Cốt lõi (4 Core Primitives)**.
2. Cắt giảm 22 tab sidebar xuống **3 không gian làm việc chính + 1 trung tâm quản trị**.
3. Áp dụng mô hình **Dual-Pane (Chat + Living Canvas)** biến Agent-OS từ một "dashboard phân mảnh" thành một "Hệ điều hành tương tác công tác thực thụ".
4. Phân rã Backend thành các Domain Repositories và chuẩn hóa API RESTful.

---

## 2. CHẨN ĐOÁN TOÀN DIỆN: HIỆN TRẠNG "BẪY TÍCH LŨY CHỨC NĂNG"

### 2.1. Phân mảnh & Chồng chéo Khái niệm (Concept Collision)

Khảo sát mã nguồn thực tế cho thấy hệ thống có 3 cụm khái niệm bị phân mảnh nặng nề:

| Cụm Khái niệm | Các thành phần hiện tại đang chồng chéo | Hậu quả thực tế |
| :--- | :--- | :--- |
| **Agent / Worker** | 1. `agent_profiles` (Book-Writer, Code-Assistant...)<br>2. `employees` (C-Level, PM, Dev trong AI Company)<br>3. `SpecialistDot` (Đang triển khai theo OpenDots)<br>4. Bot Templates (Grok style)<br>5. Laya Engine | Người dùng không hiểu: Một con Agent là một "Profile"? Một "Nhân viên"? Hay một "Dot"? Khi chat, profile nào đang nói chuyện? AI Company có liên quan gì đến profile đang active ở header? |
| **Tài liệu & Tri thức** | 1. `DocumentHub` (RAG, upload PDF/DOCX, GraphRAG)<br>2. `Living Spaces & Pages` (Không gian soạn thảo sống)<br>3. `SmartNotes`<br>4. `KnowledgeGraph` (vẽ đồ thị từ markdown file)<br>5. `memory_layers/` (SOUL.md, USER.md...)<br>6. `Learning Journey` (Kỹ năng học được từ chat) | Khi Agent nghiên cứu xong 1 tài liệu: Nó lưu vào đâu? Lưu vào Space Page? Hay tạo Document? Hay ghi file vào `temp/`? Hay lưu vào SmartNote? Dữ liệu bị xé nhỏ ra 6 ngóc ngách không liên kết. |
| **Quy trình & Tác vụ** | 1. `KanbanBoard` (Projects -> Phases -> Features -> Tasks)<br>2. `Workflows` (Kéo thả node)<br>3. `PatternStudio` (Orchestrator-Workers, Evaluator-Optimizer)<br>4. `CronManager` (Chạy định kỳ)<br>5. Company Projects (bản chất lại gọi ngầm sang Kanban) | Ranh giới giữa một "Workflow tự động", một "Quy trình Pattern đa tác nhân" và một "Dự án Kanban" bị mờ nhạt. Khái niệm nhảy cóc qua lại khiến logic điều phối phân tán. |

---

### 2.2. Khủng hoảng Trải nghiệm Người dùng (UI/UX Cognitive Overload)

1. **Thanh Sidebar "22 mục" gây choáng ngợp:**
   Trong `web/src/app/page.tsx` (dòng 58):
   ```typescript
   const [activeTab, setActiveTab] = useState<'console' | 'pty' | 'kanban' | 'workflows' | 'knowledge' | 'agents' | 'employees' | 'patterns' | 'analytics' | 'sessions' | 'cron' | 'skills' | 'settings' | 'models' | 'env' | 'mcp' | 'channels' | 'system' | 'profile' | 'documents' | 'company' | 'spaces'>('console');
   ```
   Một ứng dụng người dùng không thể để 22 chế độ ngang hàng. Người dùng phải liên tục nhớ xem tính năng mình cần nằm ở tab nào:
   - Quản lý Nhân viên: Bấm vào `company`? Hay bấm vào `employees`? Hay bấm vào `agents`?
   - Cài đặt hệ thống: Bấm vào icon Settings ở dưới? Hay bấm vào `models`, `env`, `mcp`, `channels`, `system`? (Trong khi các tab này lại mở ra cùng một modal `UnifiedSettingsModal`!).

2. **Giao diện dạng "Silo" đứt gãy luồng tương tác (Fragmented Siloed Workspaces):**
   - Khi đang ở màn hình **Chat**, nếu muốn xem bảng Kanban, người dùng phải rời bỏ hoàn toàn màn hình Chat để sang tab Kanban.
   - Khi Agent tạo một trang tài liệu mới trong **Living Spaces**, người dùng chỉ thấy một dòng thông báo hoặc Card thẩm định, muốn xem chi tiết lại phải chuyển tab sang Living Spaces, mất ngữ cảnh hội thoại.
   - Không có khả năng tương tác song song (Side-by-side workspace) như các công cụ hiện đại (Cursor, Notion AI, Claude Artifacts, ChatGPT Canvas).

3. **Kích thước các Component giao diện quá tải (God Components):**
   - `DocumentHub.tsx`: **125.184 bytes (~3.000 dòng mã)**. Gom tất cả: Upload, Topic tree, Chunks view, Entity graph, Tutor session, Search modal vào một file duy nhất.
   - `Workflows.tsx`: **85.903 bytes**.
   - `CronManager.tsx`: **77.641 bytes**.
   - `Chat.tsx`: **60.196 bytes**.
   - `page.tsx`: **43.408 bytes**.
   Hậu quả: Tải trang chậm, re-render không kiểm soát, nguy cơ lỗi hồi quy (regression bug) cực cao mỗi khi chỉnh sửa một tính năng nhỏ.

---

### 2.3. Nợ Kỹ thuật & Các "God Files" ở Backend

1. **`src/memory/db.py` (3.548 dòng, 152KB):**
   - Toàn bộ cơ sở dữ liệu SQLite được quản lý trong một class `MemoryDB` duy nhất.
   - Chứa hàng trăm câu lệnh SQL viết thô (`SELECT... INSERT... PRAGMA...`) cho 15 thực thể hoàn toàn khác nhau: Chat sessions, FTS5 triggers, Kanban tasks, Projects, Phases, Features, Cron, Profiles, Employees, Spaces, Pages, Reviews, SmartNotes, Workflows, Telemetry.
   - Thiếu cấu trúc Repository Pattern hoặc Data Access Object (DAO). Bất kỳ thay đổi schema nào đều có thể làm đứt gãy các module không liên quan.

2. **`src/api/main.py` (934 dòng) ôm đồm quá nhiều trách nhiệm:**
   - Mount 24 routers hai lần (vừa ở root `/`, vừa ở `/api/v1/`).
   - Tự định nghĩa trực tiếp hơn 20 endpoints: `/memory/graph`, `/memory/layer/{id}`, `/memory/entries/{target}`, `/memory/stats`, `/analytics`, `/history`, `/api/profiles`...
   - Chứa hàm chữa cháy `_auto_heal_missing_claimed_files`: Dùng regex quét văn bản đầu ra của LLM để tự động ghi file nếu LLM "chém gió" là đã lưu file!
   - Chứa logic sinh prompt tóm tắt graceful Hermes, quản lý lifespan và task recovery.

3. **Sự không nhất quán trong API Contracts:**
   - Một số router trả về `{ "ok": true }`.
   - Một số router trả về `{ "success": true, "data": ... }`.
   - Một số endpoint trả về danh sách thuần `[...]`.
   - Lỗi trả về khi thì HTTP 400 kèm `{"detail": ...}`, khi thì HTTP 200 kèm `{"error": "message"}`.

---

### 2.4. Vấn đề Vận hành LLM: Prompt Band-Aids & Tool Overload

1. **"Băng dán" System Prompt (`src/api/prompt_builder.py`):**
   Hệ thống hiện đang nhồi nhét **14 điều răn tiêu cực** trong system prompt:
   - *Quy tắc 5:* BẮT BUỘC CHỈ GỌI 1 CÔNG CỤ TẠI MỘT THỜI ĐIỂM.
   - *Quy tắc 8:* KHI TẠO FILE BẮT BUỘC PHẢI GỌI `write_file` TRƯỚC KHI TRẢ LỜI, CẤM DÙNG TERMINAL ĐỂ CHECK.
   - *Quy tắc 11:* THỰC THI THAY VÌ HỨA SUÔNG.
   - *Quy tắc 12:* CẤM TỰ NHẬN ĐÃ HOÀN THÀNH KHI CHƯA GỌI TOOL.
   - *Quy tắc 13:* BẮT BUỘC SUY NGHĨ VÀ TRẢ LỜI 100% BẰNG TIẾNG VIỆT...
   
   *Nhận định của Kiến trúc sư:* Khi prompt xuất hiện hàng loạt câu lệnh viết hoa gắt gao mang tính cấm đoán, đó là dấu hiệu rõ ràng cho thấy **Vòng lặp thực thi của Agent (Agentic Execution Loop) đang thiếu khả năng kiểm soát trạng thái tất định (Deterministic State Transitions)**. Vì thiếu Finite State Machine (FSM) và Tool Call Guardrails ở tầng mã lệnh, lập trình viên buộc phải "năn nỉ/đe dọa" LLM bằng prompt, dẫn đến hao tốn token vô ích và làm suy giảm khả năng suy luận logic của mô hình.

2. **Quá tải công cụ (28 tools trong `AGENT_TOOLS`):**
   Mỗi lượt gọi LLM, hệ thống gửi toàn bộ danh sách 28 tools. Điều này khiến LLM dễ bị phân tâm (Distraction), tăng xác suất chọn sai tool hoặc ảo tưởng tham số.

---

## 3. MÔ HÌNH KHÁI NIỆM MỚI: 4 TRỤ CỘT HỢP NHẤT (THE 4 CORE PRIMITIVES)

Để đưa Agent-OS từ một mớ công cụ hỗn độn thành một **Hệ điều hành thực thụ**, chúng ta tái định nghĩa toàn bộ hệ thống xoay quanh **4 Trụ cột Cốt lõi**:

```
┌───────────────────────────────────────────────────────────────────────────────────┐
│                               AGENT-OS 2.0 ECOSYSTEM                              │
├─────────────────┬───────────────────┬──────────────────────┬──────────────────────┤
│   1. WORKFORCE  │ 2. CANVAS & KNOWLEDGE │ 3. OPERATIONS & MISSIONS │   4. CONTROL PLANE   │
│   (Ai Con Người)│    (Không Gian Tạo Tác) │    (Thực Thi Tác Vụ)  │   (Vận Hành & Giám Sát)│
├─────────────────┼───────────────────┼──────────────────────┼──────────────────────┤
│ • Unified Agent │ • Living Spaces   │ • Kanban Board       │ • Model Hub & Routing│
│   Entities      │   (Dynamic Canvas)│   (Human/AI backlog) │ • Tools & MCP Hub    │
│ • Teams & Depts │ • Knowledge Vault │ • Automated Pipelines│ • Gateways (Slack,   │
│ • Roles & Specs │   (RAG/GraphRAG)  │   (Visual Workflows) │   Telegram, Voice)   │
│ • Memory Tiers  │ • Artifact Hub    │ • Scheduled Triggers │ • Observability &    │
│   (Soul/Journey)│   (Output files)  │   (Cron & Webhooks)  │   Cost Telemetry     │
└─────────────────┴───────────────────┴──────────────────────┴──────────────────────┘
```

### Trụ cột 1: WORKFORCE (Lực lượng Tác nhân Thống nhất)
- **Hợp nhất toàn bộ:** Bỏ sự phân biệt lỏng lẻo giữa "Profiles", "Employees", "Dots", "Grok Bots".
- **Một thực thể duy nhất: `Agent`**:
  - `id`, `name`, `avatar`, `role`, `department` (Phòng ban: Kỹ thuật, Nội dung, Điều phối...).
  - `brain_config`: Model (Claude/Gemini/GPT), temperature, system instruction (Soul).
  - `toolset_policy`: Danh mục kỹ năng được phép dùng (Permissions & Sandbox policies).
  - `assigned_spaces`: Các không gian làm việc mà Agent được quyền đọc/ghi.
  - `memory_context`: Bộ nhớ cá nhân & quá trình tự học (Continuous Learning Journey).

### Trụ cột 2: CANVAS & KNOWLEDGE (Không gian Tạo tác & Kho Tri thức)
- Hợp nhất **Living Spaces**, **DocumentHub**, **SmartNotes**, và **Artifacts**.
- Người dùng và Agent làm việc trên một **Trung tâm Tri thức & Không gian Tạo tác**:
  - **Dynamic Canvas (Living Pages):** Nơi Agent cùng người dùng soạn thảo, ghi chép bản thảo, tài liệu có phiên bản (Versioned Markdown).
  - **Knowledge Vault (RAG / Kho tài liệu nguồn):** Nơi nạp tài liệu tham khảo (PDF, DOCX, Codebases), tự động lập chỉ mục Vector và Đồ thị tri thức (GraphRAG).
  - **Artifacts:** Các sản phẩm xuất bản cuối cùng (Hình ảnh, Infographic, Video, PDF hoàn chỉnh).

### Trụ cột 3: OPERATIONS & MISSIONS (Điều phối Nhiệm vụ & Tác vụ)
- Hợp nhất **Kanban Board**, **Workflows (Pipelines)**, **Pattern Studio**, và **Cron**.
- **Mental Model rõ ràng:**
  - **Missions (Kanban Backlog):** Đầu việc có mục tiêu, do con người giao hoặc Agent tự phân rã (Orchestrator). Có trạng thái: To Do -> In Progress (Agent đang chạy) -> Review (Chờ duyệt) -> Done.
  - **Pipelines (Tự động hóa):** Chuỗi công việc lặp lại (ví dụ: Cào tin tức -> Tóm tắt -> Gửi Telegram).
  - **Triggers:** Kích hoạt theo lịch biểu (Cron) hoặc theo sự kiện (Webhook, Email đến).

### Trụ cột 4: CONTROL PLANE (Trung tâm Vận hành & Hệ thống)
- Gom toàn bộ các màn hình cấu hình kỹ thuật vào một khu vực Quản trị tập trung:
  - Cấu hình Models (OpenAI, Anthropic, Gemini, Local Ollama).
  - Cấu hình MCP & Plugin Skills.
  - Cấu hình Kênh liên lạc ngoài (Slack, Telegram, Voice).
  - Giám sát tài nguyên (Token Cost, CPU/RAM, Database, Nhật ký Log).

---

## 4. ĐỀ XUẤT CHỈNH SỬA CỤ THỂ: THÊM / BỚT / GỘP / TÁI CẤU TRÚC

### 4.1. Những thứ cần LOẠI BỎ (Cut)

| Thành phần đề xuất BỎ | Lý do kỹ thuật / UX | Giải pháp thay thế |
| :--- | :--- | :--- |
| **Tab riêng cho `models`, `env`, `mcp`, `channels`, `system`, `profile` trên sidebar** | Gây loãng thanh điều hướng, bản chất các tab này chỉ kích hoạt modal hoặc hiển thị trang cấu hình ít khi dùng liên tục. | Đưa tất cả vào bên trong **Settings & Control Center** với cấu trúc tab phụ rõ ràng. |
| **Sự tồn tại song song giữa `AgentsManager` và `EmployeesStudio`** | Hai giao diện cùng tạo và cấu hình Agent với hai schema dữ liệu khác nhau, gây xung đột nhận thức. | Giữ lại một giao diện quản trị Agent duy nhất trong `Workforce Hub`. |
| **Tab `SmartNotes` độc lập** | Đã có Living Spaces & Pages từ OpenDots với cấu trúc thư mục, revision locking và review cards vượt trội hơn hẳn. | Chuyển đổi dữ liệu SmartNotes thành các trang trong `Default Space`. |
| **Logic `_auto_heal_missing_claimed_files` trong `main.py`** | Dùng regex để đoán và tạo file từ text LLM là bad practice, che giấu lỗi thay vì giải quyết triệt để. | Buộc Agent gọi tool thông qua cơ chế Structured Tool Calling và Tool Retry của LangChain. |
| **Mount router kép (vừa ở `/`, vừa ở `/api/v1/`)** | Gây nhập nhằng route, khó bảo trì, vi phạm nguyên tắc RESTful. | Thống nhất 100% endpoint nghiệp vụ dưới `/api/v1/...`. Chuyển hướng hoặc deprecate các root endpoints cũ. |

---

### 4.2. Những thứ cần HỢP NHẤT (Merge & Consolidate)

- **Gộp quản trị nhân sự:** `AgentsManager` (Profiles) + `EmployeesStudio` (AI Company) + `Bot Templates` -> **Workforce Studio**.
- **Gộp quản trị tri thức:** `DocumentHub` (RAG) + `Living Spaces` (Pages) + `SmartNotes` + `KnowledgeGraph` -> **Knowledge & Canvas Hub**.
- **Gộp điều phối tự động:** `Kanban Board` + `Workflows` (DAG) + `Pattern Studio` + `Cron Manager` -> **Missions & Automation Hub**.

---

### 4.3. Những thứ cần BỔ SUNG & HOÀN THIỆN (Add)

1. **Dual-Pane Layout (Mô hình Workspace Hai Cửa Sổ):**
   - Khi chat với Agent, cửa sổ bên phải có thể mở **Living Canvas (Tài liệu đang soạn)** hoặc **Mission Progress (Tiến độ tác vụ)** song song.
   - Khi Agent gọi `review_space_page`, nội dung nháp được hiển thị trực tiếp trên Canvas bên phải để người dùng vừa đọc vừa trao đổi tiếp với Agent ở bên trái.
2. **Dynamic Tool Scoping (Cơ chế Phân bổ Tool Động):**
   - Chỉ cấp phát nhóm tool tương ứng với vai trò và tác vụ cụ thể của Agent thay vì gửi toàn bộ 28 tools vào mọi turn.
3. **Domain Repositories Layer ở Backend:**
   - Chia nhỏ `src/memory/db.py` thành các repository classes chuyên biệt (`agent_repo`, `space_repo`, `kanban_repo`...).

---

## 5. TÁI THIẾT KẾ TRẢI NGHIỆM NGƯỜI DÙNG (UI/UX REDESIGN BLUEPRINT)

### 5.1. Thiết kế Sidebar Tinh gọn (Từ 22 tabs xuống 4 trung tâm)

```
┌────────────────────────────────────────────────────────┐
│ [✨ AgentOS]                          [Thu gọn < ]     │
├────────────────────────────────────────────────────────┤
│  [ + Cuộc trò chuyện mới ]                             │
├────────────────────────────────────────────────────────┤
│  KHÔNG GIAN LÀM VIỆC (WORKSPACES)                      │
│  💬 Trò chuyện & Canvas        (Chat & Dual Canvas)   │
│  📚 Tri thức & Tài liệu        (Spaces, Docs, Graph)  │
│  🎯 Nhiệm vụ & Quy trình       (Kanban & Pipelines)   │
│  👥 Đội ngũ Tác nhân          (Workforce Studio)     │
├────────────────────────────────────────────────────────┤
│  GẦN ĐÂY (RECENTS)                                     │
│  📌 Nghiên cứu Thị trường AI 2026                      │
│  • Viết sách: Chương 4 Kỹ thuật                        │
│  • Tự động hóa Báo cáo Sáng                            │
├────────────────────────────────────────────────────────┤
│  [⚙️ Cài đặt & Quản trị]      [🌙 Sáng/Tối] [👤 Profile]│
└────────────────────────────────────────────────────────┘
```

---

### 5.2. Mô hình "Dual-Pane Workspace": Chat tương tác + Canvas song song

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ [Sidebar] │          CHAT STREAM (Trái - 50%)        │      LIVING CANVAS (Phải - 50%)   │
├───────────┼──────────────────────────────────────────┼───────────────────────────────────┤
│           │ User: "Nghiên cứu xu hướng Agentic AI    │ 📄 Báo cáo Xu hướng Agentic AI   │
│           │       và tạo bản nháp chương 1"          │ [Phiên bản: Rev 2] [Lưu vào Space]│
│           │                                          │ ───────────────────────────────── │
│           │ Agent: "Tôi đã soạn thảo khung nội dung  │ # Chương 1: Bối cảnh Phát triển   │
│           │ bên phải. Bạn hãy kiểm tra xem mục 1.2   │                                   │
│           │ đã đầy đủ chưa?"                         │ Trong năm 2026, các hệ thống AI   │
│           │                                          │ đang chuyển dịch từ phản hồi thụ  │
│           │ [Review Card: Nhấn duyệt để áp dụng]     │ động sang điều phối đa tác nhân...│
│           │                                          │ • 1.1 Tổng quan thị trường        │
│           │                                          │ • 1.2 Mô hình Orchestrator-Worker │
│           │                                          │                                   │
│           │ ┌──────────────────────────────────────┐ │ [✅ Phê duyệt]  [✏️ Tự sửa đổi] │
│           │ │ Nhập tin nhắn phản hồi cho Agent...  │ │                                   │
│           │ └──────────────────────────────────────┘ │                                   │
└───────────┴──────────────────────────────────────────┴───────────────────────────────────┘
```

---

## 6. TÁI CẤU TRÚC KIẾN TRÚC KỸ THUẬT (BACKEND ARCHITECTURE)

### 6.1. Module hóa `src/memory/db.py`

Tách file 3.500 dòng thành cấu trúc Layered Architecture rõ ràng:
- `src/database/connection.py`
- `src/repositories/agent_repository.py`
- `src/repositories/session_repository.py`
- `src/repositories/space_repository.py`
- `src/repositories/kanban_repository.py`
- `src/repositories/workflow_repository.py`
- `src/repositories/cron_repository.py`

### 6.2. Dọn dẹp `src/api/main.py` và Chuẩn hóa API Router
- `main.py` chỉ làm nhiệm vụ bootstrap server và mount `api_v1_router`.
- Di dời các endpoint nội bộ về đúng router của nó.
- Chuẩn hóa cấu trúc envelope: `{ success: true, data: ..., error: null, meta: ... }`.

---

## 7. LỘ TRÌNH TRIỂN KHAI 4 GIAI ĐOẠN (PHASED ROADMAP)

- **Giai đoạn 1 (Tuần 1):** Tinh gọn Giao diện Sidebar & Hợp nhất Quản trị Agent.
- **Giai đoạn 2 (Tuần 2):** Module hóa Backend Core, dọn dẹp `main.py` và tách Data Repositories.
- **Giai đoạn 3 (Tuần 3):** Triển khai Dual-Pane Workspace (Chat song song Living Canvas).
- **Giai đoạn 4 (Tuần 4):** Tối ưu hóa LLM Action Loop, Dynamic Tool Scoping & Dọn dẹp System Prompt.

---

## 8. KẾT LUẬN & KHUYẾN NGHỊ HÀNH ĐỘNG NGAY

Agent-OS sở hữu nền tảng công nghệ rất phong phú và mạnh mẽ. Việc tái cấu trúc này không phải là loại bỏ những gì đã làm, mà là **nâng cấp một căn nhà đang xây ngổn ngang thành một biệt thự có quy hoạch kiến trúc bài bản**.

Khuyến nghị khởi động **Giai đoạn 1** ngay để mang lại diện mạo tinh tế, gọn gàng và trải nghiệm mượt mà ngay lập tức cho người dùng!
