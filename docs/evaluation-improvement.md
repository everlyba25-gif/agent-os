# BÁO CÁO ĐÁNH GIÁ CHUYÊN GIA VỀ TOÀN BỘ HỆ THỐNG AGENT-OS
**Vai trò:** Principal Software Architect & Product Engineering Lead  
**Dự án:** [Agent-OS](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os) (Hệ điều hành Trí tuệ Nhân tạo Đa tác nhân)  
**Thời gian lập:** 14/10/2026  
**Trạng thái hệ thống:** Đã vận hành trên cổng backend `8050` & frontend `5020`, hoàn tất tái cấu trúc Giai đoạn 1 & 2.

---

## MỤC LỤC
1. [Tổng Quan Vị Thế Hiện Tại Của Agent-OS](#1-tổng-quan-vị-thế-hiện-tại-của-agent-os)
2. [Bản Đồ Chức Năng & Đánh Giá Hiệu Quả Với Users](#2-bản-đồ-chức-năng--đánh-giá-hiệu-quả-với-users)
   - 2.1. [Phân hệ Tương tác: Chat & Dual-Pane Canvas](#21-phân-hệ-tương-tác-chat--dual-pane-canvas)
   - 2.2. [Phân hệ Quản trị Tác nhân: Workforce Studio](#22-phân-hệ-quản-trị-tác-nhân-workforce-studio)
   - 2.3. [Phân hệ Không gian Tạo tác: Living Spaces & Knowledge Vault](#23-phân-hệ-không-gian-tạo-tác-living-spaces--knowledge-vault)
   - 2.4. [Phân hệ Điều phối & Tự động hóa: Kanban, Workflows & Cron](#24-phân-hệ-điều-phối--tự-động-hóa-kanban-workflows--cron)
   - 2.5. [Phân hệ Giao tiếp Đa kênh & Cổng kết nối (Gateway)](#25-phân-hệ-giao-tiếp-đa-kênh--cổng-kết-nối-gateway)
   - 2.6. [Phân hệ Lõi Dữ liệu & An toàn (Backend Core & Safety)](#26-phân-hệ-lõi-dữ-liệu--an-toàn-backend-core--safety)
3. [Những Vấn Đề Cần Sửa (Bugs, Bottlenecks & Code Smells)](#3-những-vấn-đề-cần-sửa-bugs-bottlenecks--code-smells)
4. [Những Tính Năng Chiến Lược Cần Bổ Sung (Strategic Additions)](#4-những-tính-năng-chiến-lược-cần-bổ-sung-strategic-additions)
   - 4.1. [Visual Action Timeline (Hiển thị Tiến trình Từng bước)](#41-visual-action-timeline-hiển-thị-tiến-trình-từng-bước)
   - 4.2. [Command Palette Toàn năng (`Cmd + K` / `Ctrl + K`)](#42-command-palette-toàn-năng-cmd--k--ctrl--k)
   - 4.3. [Bộ Mẫu Khởi Tạo 1-Click (Workspace Blueprints / Starter Kits)](#43-bộ-mẫu-khởi-tạo-1-click-workspace-blueprints--starter-kits)
   - 4.4. [Trình Kiểm Soát Trí Nhớ Tác Nhân (Memory Inspector & Eraser)](#44-trình-kiểm-soát-trí-nhớ-tác-nhân-memory-inspector--eraser)
   - 4.5. [Động Cơ Xuất Bản Đa Định Dạng (Multi-format Publishing Engine)](#45-động-cơ-xuất-bản-đa-định-dạng-multi-format-publishing-engine)
5. [Những Cải Tiến Cốt Lõi Về Kiến Trúc & Vận Hành (Architectural Improvements)](#5-những-cải-tiến-cốt-lõi-về-kiến-trúc--vận-hành-architectural-improvements)
6. [Lộ Trình Triển Khai & Khuyến Nghị Hành Động](#6-lộ-trình-triển-khai--khuyến-nghị-hành-động)

---

## 1. TỔNG QUAN VỊ THẾ HIỆN TẠI CỦA AGENT-OS

Trải qua các đợt tái cấu trúc quy mô lớn vừa qua, **Agent-OS** đã có một bước chuyển mình mang tính nền tảng:
1. **Tầng Lưu trữ & Dữ liệu:** Đã xóa bỏ "God File" [src/memory/db.py](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/src/memory/db.py) (từ 3.548 dòng rút gọn còn 365 dòng dạng Facade Pattern) và phân rã thành **6 Domain Repositories** chuyên biệt:
   - [agent_repo.py](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/src/repositories/agent_repo.py): Quản lý danh tính, hồ sơ, kỹ năng của Agents.
   - [space_repo.py](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/src/repositories/space_repo.py): Quản lý Spaces, Pages, Revision Locks và Reviews.
   - [session_repo.py](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/src/repositories/session_repo.py): Quản lý phiên chat, phân tách ngữ cảnh và lịch sử.
   - [automation_repo.py](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/src/repositories/automation_repo.py): Quản lý Workflows DAG, Cron triggers và lịch sử thực thi.
   - [kanban_repo.py](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/src/repositories/kanban_repo.py): Quản lý Dự án, Giai đoạn, Tính năng và Tác vụ.
   - [knowledge_repo.py](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/src/repositories/knowledge_repo.py): Quản lý SmartNotes, FTS5 và siêu dữ liệu RAG.
2. **Chuẩn hóa API:** Router [src/api/main.py](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/src/api/main.py) đã chuyển hướng sang cấu trúc gateway `/api/v1/...` có bọc envelope `{ success, data, error, meta }` đồng nhất và bắt lỗi toàn cục.
3. **Trải nghiệm Tương tác Người dùng (UX):** Đã loại bỏ thanh Sidebar "22 tabs gây quá tải", thay bằng 5 không gian trọng tâm và đưa [WorkforceStudio](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/web/src/components/workforce/WorkforceStudio.tsx) vào trung tâm quản trị thống nhất. Đặc biệt, mô hình **Dual-Pane Workspace (Chat bên trái song song Living Canvas bên phải)** đã đi vào hoạt động thực tế.
4. **Tự động hóa Ngầm:** Tích hợp bộ lập lịch Cron trực tiếp vào đồ thị thực thi DAG trong [Workflows](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/web/src/components/Workflows.tsx), tách biệt phiên tự động hóa khỏi danh sách chat của người dùng.

Tuy nhiên, khi nhìn nhận dưới lăng kính **Hiệu quả thực tế với Người dùng (End-User Value)** và **Độ bền kiến trúc dài hạn (Production-Grade Reliability)**, hệ thống vẫn tồn tại những "khoảng trống" và điểm nghẽn kỹ thuật cần được phẫu thuật xử lý dứt điểm.

---

## 2. BẢN ĐỒ CHỨC NĂNG & ĐÁNH GIÁ HIỆU QUẢ VỚI USERS

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                                 AGENT-OS ARCHITECTURE                                  │
├───────────────────┬───────────────────┬────────────────────────┬───────────────────────┤
│  1. INTERACTION   │   2. WORKFORCE    │  3. LIVING KNOWLEDGE   │     4. OPERATIONS     │
│   (Chat & Canvas) │ (Nhân Sự Tác Nhân)│  (Không Gian Tạo Tác)  │   (Tác Vụ & Tự Động)  │
├───────────────────┼───────────────────┼────────────────────────┼───────────────────────┤
│ • Dual-Pane UI    │ • Unified Agents  │ • Living Spaces        │ • Kanban Boards       │
│ • Review Cards    │ • Brain Config    │   (Notion-like Pages)  │ • Visual DAG Workflows│
│ • Speech / Audio  │ • Skill Policies  │ • DocumentHub RAG      │ • Cron Scheduler      │
│ • Slack / Telegram│ • Learning Engine │ • Memory Graph         │ • Unattended Runs     │
└───────────────────┴───────────────────┴────────────────────────┴───────────────────────┘
```

### 2.1. Phân hệ Tương tác: Chat & Dual-Pane Canvas
- **Chức năng:** Trò chuyện đa mô hình (OpenAI, Gemini, Anthropic, Ollama), hiển thị thẻ duyệt tài liệu tương tác (*Interactive Review Cards*), và mở Canvas tài liệu song song bên phải màn hình.
- **Tác dụng với User:** 
  - **Rất xuất sắc:** Giải quyết vấn đề khó chịu nhất của Chatbot truyền thống là "xả tường chữ" (wall of text). Người dùng vừa trao đổi với Agent ở bên trái, vừa theo dõi tài liệu được cập nhật từng phiên bản (Revision) ở bên phải.
  - Tăng độ tin cậy thông qua cơ chế *Human-in-the-loop*: Người dùng có nút **Approve & Save** hoặc **Decline** trước khi Agent lưu nội dung vào Space.
- **Điểm yếu / Khoảng trống:**
  - **Thiếu Action Timeline trực quan:** Khi Agent gọi chuỗi công cụ (Ví dụ: `web_search` -> `read_file` -> `review_space_page`), giao diện chat chỉ hiển thị spinner chung chung hoặc văn bản chờ. Người dùng không biết Agent đang thực sự chạy bước nào, mất bao nhiêu giây, gây cảm giác ứng dụng bị treo.

### 2.2. Phân hệ Quản trị Tác nhân: Workforce Studio
- **Chức năng:** Quản lý tập trung mọi hình thái Agent (Book-Writer, Code-Assistant, AI Company Employees, Bot templates), gán vai trò, cấu hình Model, phân quyền Tools và theo dõi quá trình tự học (*Continuous Learning Journey*).
- **Tác dụng với User:** Người dùng có cảm giác đang quản lý một **"phòng ban nhân sự số"** thực thụ thay vì các prompt rời rạc. Mỗi con Agent có danh tính rõ ràng, có bộ nhớ riêng.
- **Điểm yếu / Khoảng trống:**
  - **Sự phân mảnh ở tầng cơ sở dữ liệu:** Mặc dù giao diện Frontend đã gom thành một, Backend vẫn tồn tại song song 2 bảng dữ liệu cũ: bảng `agent_profiles` và bảng `employees`. Điều này dẫn đến sự không đồng nhất khi cập nhật trạng thái hoạt động hoặc filter danh sách.

### 2.3. Phân hệ Không gian Tạo tác: Living Spaces & Knowledge Vault
- **Chức năng:** 
  - [Living Spaces](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/web/src/components/spaces/SpaceWorkspace.tsx): Quản lý các trang tài liệu sống dạng Notion/Markdown, hỗ trợ tạo phiên bản, chống xung đột ghi đè (*Optimistic Locking*).
  - [DocumentHub](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/web/src/components/DocumentHub.tsx): Nạp tài liệu nguồn (PDF, DOCX, TXT), tìm kiếm Vector và biểu đồ thực thể Tri thức (GraphRAG).
- **Tác dụng với User:** Chuyển đổi Agent-OS từ một công cụ tra cứu thông tin thụ động thành một **"xưởng sản xuất tri thức"**. Ví dụ: Trong ca viết sách, Agent tự động lưu từng chương vào không gian `Book-Writer/tieu-thu-trong-sinh/` với cấu trúc chỉn chu.
- **Điểm yếu / Khoảng trống:**
  - **Xung đột khái niệm nhận thức (Cognitive Boundary):** Người dùng vẫn bối rối: *"Khi nào nên upload file vào DocumentHub? Khi nào nên viết vào Living Space? Khi nào dùng SmartNotes?"*. Dữ liệu tri thức chưa được liên kết 2 chiều (ví dụ: một trang trong Space không thể tự động biến thành context cho DocumentHub RAG nếu không upload thủ công).

### 2.4. Phân hệ Điều phối & Tự động hóa: Kanban, Workflows & Cron
- **Chức năng:** Kanban Board (Projects -> Phases -> Tasks), Visual DAG Workflows (kéo thả node logic), và APScheduler kích hoạt chạy định kỳ.
- **Tác dụng với User:** Hỗ trợ mô hình tự động hóa không cần giám sát (*Unattended Automation*). Người dùng có thể lên lịch lúc 7:00 sáng Agent tự cào tin tức, tóm tắt và ghi vào Living Space mà không làm phiền khung chat chính.
- **Điểm yếu / Khoảng trống:**
  - Thiếu khả năng tự sửa lỗi (Self-Healing DAG): Nếu một node trong workflow gặp sự cố (ví dụ lỗi TTS như ghi nhận trong backend log gần đây), toàn bộ chuỗi sau đó bị ngắt (ABORTED) mà không có cơ chế Fallback sang tool dự phòng hoặc gửi thông báo cảnh báo trực tiếp về UI.

### 2.5. Phân hệ Giao tiếp Đa kênh & Cổng kết nối (Gateway)
- **Chức năng:** Cổng Telegram Bot, Slack Enterprise Gateway, Cầu nối thoại thời gian thực WebRTC (`ask_compute`).
- **Tác dụng với User:** Cho phép người dùng tương tác với hệ thống mọi lúc, mọi nơi ngay trên điện thoại hoặc môi trường trao đổi nhóm của doanh nghiệp.
- **Điểm yếu / Khoảng trống:** Cấu hình WebRTC thoại yêu cầu tài khoản OpenAI Realtime key đắt đỏ; cấu hình Slack đòi hỏi webhook URL có public IP/tunnel (người dùng cá nhân chạy local gặp khó khăn nếu thiếu script tự động tạo tunnel như cloudflared/ngrok).

### 2.6. Phân hệ Lõi Dữ liệu & An toàn (Backend Core & Safety)
- **Chức năng:** Cơ chế SQLite WAL mode, File Safety Guardrails, Sandbox Execution, PTY Terminal, Telemetry token cost.
- **Tác dụng với User:** Đảm bảo toàn quyền sở hữu dữ liệu (Data Sovereignty) 100% tại máy cục bộ, không phụ thuộc vào cloud của bên thứ ba, ngăn ngừa Agent thực thi các lệnh nguy hiểm làm hỏng hệ thống.

---

## 3. NHỮNG VẤN ĐỀ CẦN SỬA (BUGS, BOTTLENECKS & CODE SMELLS)

| STT | Vấn đề kỹ thuật | Vị trí mã nguồn | Mức độ | Tác hại thực tế & Hướng khắc phục |
| :--- | :--- | :--- | :--- | :--- |
| **1** | **Cơ chế "vá víu" `_auto_heal_missing_claimed_files`** | [src/api/main.py:657](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/src/api/main.py#L657) | 🔴 **Nghiêm trọng** | Dùng regex để quét text đầu ra của LLM và tự đoán đường dẫn tạo file khi LLM "chém gió" là đã lưu. Đây là bad practice che giấu lỗi thay vì giải quyết triệt để. **Cần sửa:** Dùng *Structured Tool Calling* bắt buộc, nếu LLM không gọi tool thì yêu cầu chạy lại (Tool Retry Loop) thay vì dùng regex đoán mò. |
| **2** | **System Prompt chứa 14 điều cấm tiêu cực** | [src/api/prompt_builder.py](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/src/api/prompt_builder.py) | 🔴 **Nghiêm trọng** | Prompt bị nhồi nhét: *"CẤM DÙNG TERMINAL", "CẤM TỰ NHẬN ĐÃ HOÀN THÀNH", "BẮT BUỘC CHỈ GỌI 1 CÔNG CỤ"*. Càng cấm đoán bằng chữ viết hoa, các LLM nhỏ/rẻ càng dễ bị loạn tư duy và tốn token vô ích. **Cần sửa:** Thay thế mệnh lệnh cấm bằng việc kiểm soát trạng thái tất định (FSM Guardrails) ở tầng mã Python. |
| **3** | **Quá tải danh sách công cụ (Tool Overload)** | [src/api/tools/__init__.py](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/src/api/tools/__init__.py) | 🟡 **Cao** | Mỗi lượt chat, hệ thống gửi tới hơn 20 tools vào context. LLM dễ bị phân tâm, tăng tỷ lệ ảo tưởng tham số. **Cần sửa:** Áp dụng *Dynamic Tool Scoping*: Chỉ cấp phát công cụ phù hợp với vai trò của Agent hiện tại (Agent Viết sách chỉ cần tool đọc/ghi file và Space; Agent Coder mới cần Terminal và Git). |
| **4** | **Các "God Component" còn sót lại ở Frontend** | [web/src/components/DocumentHub.tsx](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/web/src/components/DocumentHub.tsx) (125KB), [Workflows.tsx](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/web/src/components/Workflows.tsx) (86KB) | 🟡 **Cao** | Component quá đồ sộ gây chậm khi render, khó bảo trì và dễ sinh lỗi hồi quy (regression bugs). Cần tiếp tục phân rã thành các sub-components độc lập. |
| **5** | **Cảnh báo Recharts kích thước âm tràn ngập log** | `web.log` (hàng ngàn dòng lỗi `width(-1) height(-1) of chart`) | 🟢 **Trung bình** | Do thư viện biểu đồ không có kích thước ban đầu khi tab đang ẩn (display: none). Cần bọc ResponsiveContainer với `minWidth={0}` hoặc chỉ render biểu đồ khi tab active. |
| **6** | **Chênh lệch phiên bản Git Submodule `web`** | Thư mục `web/` | 🟢 **Trung bình** | Nhiều file components mới nằm ở trạng thái untracked trong submodule `web`, nếu đưa dự án sang máy khác hoặc deploy production sẽ bị thiếu file. Cần commit và đồng bộ submodule sạch sẽ. |

---

## 4. NHỮNG TÍNH NĂNG CHIẾN LƯỢC CẦN BỔ SUNG (STRATEGIC ADDITIONS)

Để Agent-OS thực sự đạt tới trải nghiệm mượt mà của các nền tảng thương mại hàng đầu (Cursor, Notion AI, Claude Artifacts), cần bổ sung **5 mảnh ghép then chốt**:

### 4.1. Visual Action Timeline (Hiển thị Tiến trình Từng bước)
- **Hiện trạng:** Người dùng chỉ nhìn thấy một icon loading quay tròn trong nhiều chục giây.
- **Bổ sung:** Một thanh tiến trình có thể mở rộng/thu gọn (*Collapsible Execution Tree*) hiển thị thời gian thực theo chuẩn SSE (Server-Sent Events):
  ```
  ⚡ Agent đang thực thi nhiệm vụ (3 bước)
  ├── ✅ 1. Tìm kiếm tài liệu: "Xu hướng AI 2026" (1.2s)
  ├── 🔄 2. Đang đọc và phân tích file chapter1.md...
  └── ⏳ 3. Chuẩn bị bản nháp trên Canvas
  ```
  Giúp người dùng nắm bắt 100% việc Agent đang làm gì, xóa bỏ hoàn toàn cảm giác sốt ruột.

### 4.2. Command Palette Toàn năng (`Cmd + K` / `Ctrl + K`)
- Khi hệ thống có nhiều phân hệ (Spaces, Kanban, Workflows, Workforce, Documents), thanh tìm kiếm nhanh là tính năng cứu cánh cho UX:
  - Gõ `> New Space Page`: Tạo nhanh tài liệu mới.
  - Gõ `@Book-Writer`: Chuyển đổi Agent đang hội thoại tức thì.
  - Gõ `#Chương 12`: Nhảy thẳng tới trang tài liệu tương ứng mà không cần duyệt menu.

### 4.3. Bộ Mẫu Khởi Tạo 1-Click (Workspace Blueprints / Starter Kits)
- Hiện tại, người dùng mới mở Agent-OS ra như đối diện với một "tờ giấy trắng".
- Cần cung cấp sẵn các bộ Template chuyên dụng chỉ bằng 1 cú click:
  1. **Blueprint: Writing Studio (Phòng Viết Sách & Kịch Bản):** Đi kèm Agent Book-Writer, sẵn cấu trúc thư mục Spaces (Nhân vật, Dàn ý, Các chương), quy trình tự động gộp chương sang file Markdown hoàn chỉnh.
  2. **Blueprint: Software Engineering Squad:** Đi kèm Agent Architect, Coder, Reviewer và bảng Kanban mẫu cho dự án phần mềm.
  3. **Blueprint: Daily Market Intelligence:** Đi kèm Workflow cào tin tức công nghệ mỗi sáng 7:00, tổng hợp báo cáo và lưu vào Space cá nhân.

### 4.4. Trình Kiểm Soát Trí Nhớ Tác Nhân (Memory Inspector & Eraser)
- Người dùng cần một nơi để **kiểm tra xem Agent đang nhớ gì về mình** trong cơ sở dữ liệu:
  - Xem danh sách *Facts*, *Preferences*, *Guidelines* đã được lưu vào SQLite.
  - Cho phép người dùng **sửa hoặc bấm "Xóa" một ký ức sai** mà Agent đã tự học nhầm trong quá khứ, tránh việc Agent tiếp tục lặp lại thói quen sai ở các phiên chat sau.

### 4.5. Động Cơ Xuất Bản Đa Định Dạng (Multi-format Publishing Engine)
- Người dùng tạo tài liệu và viết sách trên Living Spaces nhưng hiện tại mới chỉ lưu file Markdown nội bộ.
- Cần bổ sung tính năng **1-click Export**: Xuất bản toàn bộ Space hoặc nhóm chương sách thành **PDF** có mục lục chỉn chu, file **EPUB** đọc trên máy đọc sách, hoặc file **DOCX**.

---

## 5. NHỮNG CẢI TIẾN CỐT LÕI VỀ KIẾN TRÚC & VẬN HÀNH (ARCHITECTURAL IMPROVEMENTS)

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                        AGENT-OS ENGINE EVOLUTION ROADMAP                               │
├───────────────────────────────┬───────────────────────────────┬────────────────────────┤
│   GIAI ĐOẠN 1: TINH CHỈNH     │      GIAI ĐOẠN 2: ĐỘT PHÁ     │  GIAI ĐOẠN 3: NÂNG TẦM │
│     (Ổn định & Dọn dẹp)       │      (Trải nghiệm UX/UI)      │  (Hệ sinh thái Tri thức)│
├───────────────────────────────┼───────────────────────────────┼────────────────────────┤
│ • Gỡ bỏ regex auto-heal       │ • Stream Action Timeline      │ • Command Palette      │
│ • Dynamic Tool Scoping        │ • Phân rã God Components      │ • Starter Blueprints   │
│ • Tối ưu System Prompt        │ • Sửa lỗi Recharts UI log     │ • Memory Inspector UI  │
│ • Hợp nhất DB Schema Agent    │ • Kết nối 2 chiều Space-RAG   │ • Multi-format Export  │
└───────────────────────────────┴───────────────────────────────┴────────────────────────┘
```

### Cải tiến 1: Quản lý Ngữ cảnh Động & Tự động Tóm tắt (Rolling Context Compaction)
- **Vấn đề:** Các phiên làm việc chuyên sâu (như viết truyện 20–30 chương) khiến token lịch sử phình to, dẫn đến tốn chi phí và khiến LLM bị "Lost in the Middle" (quên các tình tiết ban đầu).
- **Giải pháp:** Khi phiên chat đạt ngưỡng 70% Context Window của Model, kích hoạt luồng background tự động tóm tắt các turn cũ thành một bản tóm lược logic (*Context Checkpoint*), giải phóng dung lượng cho các lượt sinh tiếp theo mà không làm mất sợi dây cốt truyện.

### Cải tiến 2: Thống nhất Mô hình Dữ liệu Tác nhân (Unified Agent Schema)
- Khai tử hoàn toàn bảng `employees` cũ, chỉ giữ lại một bảng `agents` duy nhất trong cơ sở dữ liệu.
- Mọi Agent (dù là AI Company executive hay trợ lý viết lách) đều tuân theo một schema chuẩn mực: `id`, `name`, `role`, `department`, `model_config`, `system_prompt`, `toolset_policy`, `memory_scope`.

### Cải tiến 3: Liên kết Hai Chiều giữa Living Spaces và Knowledge Vault
- Biến mỗi trang trong **Living Spaces** thành một nguồn dữ liệu có thể tìm kiếm được trong RAG.
- Khi người dùng hỏi: *"Trước đây tôi và bạn đã thống nhất thiết kế nhân vật Linh như thế nào?"*, Agent có thể tự động truy vấn vào các trang Space đã duyệt để lấy ngữ cảnh chính xác mà không cần người dùng copy-paste lại.

---

## 6. LỘ TRÌNH TRIỂN KHAI & KHUYẾN NGHỊ HÀNH ĐỘNG

Dựa trên nguyên tắc tối đa hóa giá trị cho người dùng và giảm thiểu rủi ro kỹ thuật, lộ trình triển khai được chia làm 3 giai đoạn:

### Giai đoạn 1: Độ tin cậy & Lõi Thực thi Tác nhân (Độ ưu tiên cao nhất)
1. **Dọn dẹp Prompt & Tool Scoping:** Gỡ bỏ các câu cấm viết hoa trong [src/api/prompt_builder.py](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/src/api/prompt_builder.py); cấu hình danh sách Tool động theo Agent Profile (Agent chỉ nhận 4–6 tools cần thiết thay vì 20+ tools).
2. **Loại bỏ Regex Auto-Heal:** Chuyển sang Structured Tool Calling có cơ chế Retry tự động nếu Agent quên gọi tool lưu file.
3. **Hợp nhất Schema Dữ liệu Agent:** Gộp bảng `employees` vào `agents` trong SQLite schema.

### Giai đoạn 2: Nâng tầm Trải nghiệm Người dùng (UX & Feedback Loop)
1. **Action Timeline:** Tích hợp trực quan hóa các bước gọi tool thời gian thực vào khung Chat [DualPaneWorkspace](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/web/src/components/workspace/DualPaneWorkspace.tsx).
2. **Dọn dẹp God Components & Recharts Warnings:** Tách nhỏ [DocumentHub.tsx](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/web/src/components/DocumentHub.tsx) và sửa lỗi kích thước biểu đồ âm.
3. **Commit & Sync Submodule Web:** Đảm bảo toàn bộ mã nguồn frontend được đồng bộ phiên bản sạch sẽ với repo chính.

### Giai đoạn 3: Hệ sinh thái Sản phẩm & Khả năng Mở rộng
1. **Starter Blueprints:** Cung cấp 3 mẫu không gian làm việc sẵn có (Writing Studio, Dev Squad, Daily Researcher).
2. **Command Palette (`Cmd + K`):** Hỗ trợ phím tắt điều hướng nhanh trong toàn bộ hệ thống.
3. **Multi-format Export:** Bổ sung tính năng xuất bản tài liệu Living Spaces ra PDF và EPUB.
