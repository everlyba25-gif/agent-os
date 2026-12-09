# BỘ TÀI LIỆU TEST CASES TOÀN DIỆN CHO TEAM WORKSPACE (AGENT-OS)
## (Master Comprehensive Manual & Automated Test Suite — Multi-Agent War Room, Chief of Staff Paradigm, Freeform Prompt Crew/Bot Creation, Goal Management & Enterprise Steering)

> **Mã tài liệu:** `DOC-QA-TEAM-WORKSPACE-2026-V2`  
> **Dự án:** Agent-OS Core — Collaborative Multi-Agent Platform  
> **Kiến trúc tham chiếu:** xAI Grok Bot (Chief of Staff & Swarm) + Guaca (`madebywelch/guaca`)  
> **Đối tượng sử dụng:** QA Engineers, Product Owners, End-Users, AI Evaluators, System Architects  
> **Ngày cập nhật:** 30/10/2026  
> **Định dạng kiểm thử:** Prompt-driven (kèm mô tả luồng, câu lệnh mẫu & kết quả kỳ vọng), Kịch bản thao tác UI tuần tự (Step-by-step clicks) và Lệnh kiểm thử API / Backend Automation.

---

## MỤC LỤC
1. [Tổng Quan Kiến Trúc & Tiền Điều Kiện Môi Trường](#1-tổng-quan-kiến-trúc--tiền-điều-kiện-môi-trường)
2. [Ma Trận Phân Vùng Test Cases Toàn Diện (Master Test Suite Matrix)](#2-ma-trận-phân-vùng-test-cases-toàn-diện-master-test-suite-matrix)
3. [Module 1: Quản Trị & Khởi Tạo Đội Ngũ (Crew Management & Dual-Mode Creation)](#3-module-1-quản-trị--khởi-tạo-đội-ngũ-crew-management--dual-mode-creation)
4. [Module 2: Quản Trị Mục Tiêu & Phân Vùng Không Gian (Goal Management, Switching & Checkpoints)](#4-module-2-quản-trị-mục-tiêu--phân-vùng-không-gian-goal-management-switching--checkpoints)
5. [Module 3: Bộ Lệnh Điều Khiển & Phản Hồi Thời Gian Thực (Comprehensive Conversational Steering Prompts)](#5-module-3-bộ-lệnh-điều-khiển--phản-hồi-thời-gian-thực-comprehensive-conversational-steering-prompts)
6. [Module 4: Luồng Giao Tiếp Đa Tác Tử (A2A Message Bus & Specialist Collaboration)](#6-module-4-luồng-giao-tiếp-đa-tác-tử-a2a-message-bus--specialist-collaboration)
7. [Module 5: Dual-Pane Adaptive War Room Canvas & Bộ Widgets Chuyên Biệt](#7-module-5-dual-pane-adaptive-war-room-canvas--bộ-widgets-chuyên-biệt)
8. [Module 6: Thẻ Duyệt Hành Động Con Người (Human-in-the-Loop Action Approval Cards)](#8-module-6-thẻ-duyệt-hành-động-con-người-human-in-the-loop-action-approval-cards)
9. [Module 7: Phân Rã Tính Năng Bằng AI & Tự Động Giao Việc (Kanban Feature Decomposition)](#9-module-7-phân-rã-tính-năng-bằng-ai--tự-động-giao-việc-kanban-feature-decomposition)
10. [Module 8: Vòng Lặp Peer-Review & Cơ Chế Ngắt Mạch (State Graph & Circuit Breaker)](#10-module-8-vòng-lặp-peer-review--cơ-chế-ngắt-mạch-state-graph--circuit-breaker)
11. [Module 9: Coding Harness & Cô Lập Workspace 3-Zone (File & Git Containment)](#11-module-9-coding-harness--cô-lập-workspace-3-zone-file--git-containment)
12. [Module 10: Kịch Bản Thực Chiến End-to-End Toàn Diện (E2E Walkthrough Scenarios)](#12-module-10-kịch-bản-thực-chiến-end-to-end-toàn-diện-e2e-walkthrough-scenarios)
13. [Module 11: Bộ Test Cases Nghiệp Vụ Theo 14 Mô Hình Doanh Nghiệp & Ngành Nghề (14 Enterprise Models & Job Types)](#13-module-11-bộ-test-cases-nghiệp-vụ-theo-14-mô-hình-doanh-nghiệp--ngành-nghề-14-enterprise-models--job-types)
14. [Module 12: Bảng Tổng Hợp Tiêu Chí Nghiệm Thu Nhanh (Master Acceptance Checklist)](#14-module-12-bảng-tổng-hợp-tiêu-chí-nghiệm-thu-nhanh-master-acceptance-checklist)

---

## 1. TỔNG QUAN KIẾN TRÚC & TIỀN ĐIỀU KIỆN MÔI TRƯỜNG

### 1.1. Bản chất của Team Workspace trong Agent-OS
Team Workspace (giao diện `TeamRoom.tsx`, `GoalSelector.tsx`, `CreateCrewModal.tsx`, `AdaptiveWarRoomCanvas.tsx`) là **Không Gian Điều Hành Đa Tác Tử Tự Chủ Cấp Doanh Nghiệp (Autonomous Multi-Agent Enterprise War Room)** gồm:
1. **Chief of Staff (CoS):** Tác nhân trưởng điều phối (Project Director / Hermes), giữ vai trò Front Door nhận các mục tiêu kinh doanh cấp cao từ Human Operator, phân rã mục tiêu thành các hợp đồng công việc cụ thể, gán việc cho Specialist Bots theo đúng ranh giới năng lực và loại trừ triệt để Non-Goals.
2. **Specialist Bots:** Các tác tử chuyên môn sâu (Senior Developer, QA & Security Auditor, Figma Designer, Kế toán trưởng, Chuyên viên tuyển dụng, Đại diện kinh doanh B2B, Tác giả sách...). Mỗi bot sở hữu `one_job` duy nhất, quyền truy cập công cụ tối thiểu (`access`), quy tắc phê duyệt bắt buộc (`approval_rule`), bộ nhớ sở thích (`remember`), và kỹ năng nghiệp vụ (`skill`).
3. **Dual-Mode Crew & Bots Creation:** Khả năng khởi tạo đội ngũ và các bot tùy biến linh hoạt thông qua:
   - **Tab 1 ("Chọn Mẫu & Thủ Công"):** Lựa chọn 5 domain presets (Phần mềm, Tài chính, Nhân sự, Bán hàng B2B, Viết lách) kết hợp tùy chỉnh inline bot.
   - **Tab 2 ("Mô tả Tự do - Prompt / Markdown"):** Tiếp nhận văn bản mô tả tự do hoặc Markdown đặc tả cấu trúc bot (`Create a new Bot called...`), tự động trích xuất thông minh qua Hybrid Synthesizer Engine, hiển thị thẻ preview tương tác và kích hoạt toàn bộ squad với 1 cú nhấp chuột.
4. **Goal Management & Checkpoints Isolation:** Cơ chế quản lý mục tiêu linh hoạt với `GoalSelector`:
   - Phân lập thư mục giam giữ riêng cho từng mục tiêu: `workspaces/{crew_id}/goals/{goal_id}/`.
   - Đổi mục tiêu thời gian thực (Goal Switching) không làm gián đoạn luồng làm việc.
   - Quản lý danh mục công việc (`todos.json`), báo cáo tóm tắt điều hành (`executive_brief.md`).
   - Đổi tên mục tiêu inline và theo dõi trạng thái (`IN_PROGRESS`, `COMPLETED`, `PAUSED`, `DRAFT`, `ARCHIVED`).
5. **A2A Message Bus & Real-time Collaboration:** Kênh liên lạc ngang hàng giữa các bot qua `@mention` với phong bì chuẩn (`AgentMessageEnvelope`), phát sự kiện thời gian thực qua Server-Sent Events (SSE) và Polling 3 giây.
6. **Adaptive Dual-Pane War Room Canvas:** Cột trái là luồng trò chuyện điều phối; Cột phải là Canvas động thích ứng theo ngành nghề gồm các widgets:
   - `RedlineDiffViewerWidget`: Diff mã nguồn chuẩn GitHub PR.
   - `RichDocEditorWidget`: Soạn thảo đặc tả kỹ thuật `specs.md` và bản thảo dài `draft.md`.
   - `SpreadsheetGridWidget`: Lưới đối soát tài chính `reconciliation.csv` chống Formula Injection.
   - `PipelineKanbanWidget`: Phễu Kanban 5 cột cho tuyển dụng và cơ hội bán hàng `pipeline.json`.
   - `ScorecardMatrixWidget`: Ma trận đánh giá ứng viên và đối tác `scorecard.json`.
   - `ExecutiveBriefWidget`: Báo cáo tóm tắt chiến lược, radar năng lực và ma trận rủi ro `executive_brief.md`.
7. **Conversational Steering Engine:** Bộ nhận diện ý định điều hướng người dùng trong thời gian thực: Tạm dừng (`PAUSE`), Tiếp tục (`RESUME`), Bẻ hướng (`PIVOT`), Tiêm chỉ thị (`INJECT_INSTRUCTION`), Điều chuyển bot (`REASSIGN_BOT`), Hủy task (`REMOVE_TASK`), Phê duyệt bằng câu chat (`APPROVE_ACTION` / `REJECT_ACTION`), cùng thanh gợi ý lệnh chuyên ngành `PromptChipsBar`.
8. **Interactive Human-in-the-Loop Action Approval Cards:** Thẻ phê duyệt tương tác ngăn chặn các hành động rủi ro cao (Commit/Push Git, thực thi shell nguy hiểm, ghi đè file ngoài ranh giới, gọi API đối tác).
9. **3-Zone Containment Sandbox:** Đảm bảo toàn bộ mã và artifact chỉ nằm trong `workspaces/{crew_id}/` (`repo/`, `shared/`, `artifacts/`, `goals/{goal_id}/`).

### 1.2. Tiền điều kiện trước khi kiểm thử (Pre-flight Setup)
*(Cấu hình chuẩn theo `.env`: `API_PORT=8050`, `WEB_PORT=5020`)*
1. **Khởi động Backend API:**
   ```bash
   cd /Users/dmhoang/.gemini/antigravity/scratch/agent-os
   python -m uvicorn src.api.main:app --host 127.0.0.1 --port 8050 --reload
   ```
2. **Khởi động Web Frontend:**
   ```bash
   cd /Users/dmhoang/.gemini/antigravity/scratch/agent-os/web
   npm run dev
   ```
3. **Kiểm tra trạng thái kết nối:**
   - Trình duyệt: `http://localhost:5020` (hoặc `http://127.0.0.1:5020`).
   - Backend Healthcheck: `http://127.0.0.1:8050/health` $\to$ trả về `{"status": "healthy"}`.

---

## 2. MA TRẬN PHÂN VÙNG TEST CASES TOÀN DIỆN (MASTER TEST SUITE MATRIX)

| Mã Phân Vùng | Tên Phân Vùng Chức Năng | Số TC | Hình Thức Kiểm Thử | Mục Đích Trọng Yếu |
| :--- | :--- | :---: | :--- | :--- |
| **MOD-01** | Quản Trị & Khởi Tạo Đội Ngũ (Crew Management & Dual-Mode) | 12 | UI Tuần Tự, API & Synthesizer | Kiểm tra tạo squad bằng Presets & Prompt Tự Do |
| **MOD-02** | Quản Trị Mục Tiêu & Không Gian (Goal Management & Isolation) | 8 | UI Tuần Tự, Dropdown & API | Quản lý vòng đời mục tiêu, Todos, Brief & Phân lập |
| **MOD-03** | Bộ Lệnh Điều Khiển & Phản Hồi (Conversational Steering Prompts) | 11 | Prompt-driven, Chips & Intents | Kiểm thử toàn bộ các lệnh điều khiển, bẻ hướng, chip |
| **MOD-04** | Luồng Giao Tiếp Đa Tác Tử (A2A Stream & Collaboration) | 6 | Prompt-driven, SSE & Polling | Tương tác chéo `@mention`, avatar, sync real-time |
| **MOD-05** | Dual-Pane Adaptive War Room Canvas & Bộ Widgets | 8 | UI Widgets & Artifacts | Diff, Specs, CSV, Kanban, Scorecard, Brief |
| **MOD-06** | Thẻ Duyệt Hành Động Con Người (Action Approval Cards) | 5 | UI Card, Prompt & Gated State | Chặn rủi ro cao, nút duyệt/từ chối, chat approval |
| **MOD-07** | Phân Rã Tính Năng Bằng AI (Kanban Decomposition) | 5 | UI Modal & Thuật Toán CoS | Bóc tách subtasks, Staging table, Non-goals |
| **MOD-08** | Vòng Lặp Peer-Review & Ngắt Mạch (State Graph) | 4 | State Machine & Circuit Breaker| Vòng lặp đóng, tự động sửa lỗi, ngắt sau 3 lần fail |
| **MOD-09** | Coding Harness & Cô Lập Workspace 3-Zone | 4 | Filesystem, Security & Git | Chống Path Traversal, 3-zone containment |
| **MOD-10** | Kịch Bản Thực Chiến End-to-End Toàn Diện (E2E) | 3 | Quy Trình Toàn Diện E2E | Luồng công việc thực tế xuyên suốt các tính năng |
| **MOD-11** | 14 Kịch Bản Nghiệp Vụ Doanh Nghiệp (Enterprise Models) | 14 | Prompt-driven & Zero-Mock | Đầy đủ 14 mô hình kinh doanh & công việc thực tế |
| **MOD-12** | Bảng Tổng Hợp Tiêu Chí Nghiệm Thu (Acceptance Checklist) | 35+ | Checklist Đánh Dấu | Ma trận nghiệm thu xuất xưởng hệ thống |
| **TỔNG CỘNG**| **12 Phân Vùng Toàn Diện** | **80+ TCs**| **Bao quát 100% tính năng Team Workspace** | Sẵn sàng triển khai Production |

---

## 3. MODULE 1: QUẢN TRỊ & KHỞI TẠO ĐỘI NGŨ (CREW MANAGEMENT & DUAL-MODE CREATION)

### TC-CREW-01: Truy Cập & Hiển Thị Modal Tạo Crew (Maximized Shell)
* **Mục tiêu:** Kiểm tra nút mở modal `+ Tạo Đội Ngũ Mới` trên thanh Subbar và kích thước container đạt chuẩn rộng rãi (`width: min(96vw, 1260px)`, `height: min(92vh, 880px)`).
* **Hình thức:** *Thao tác UI tuần tự*
* **Các bước thực hiện:**
  1. Truy cập Team Workspace (`http://localhost:5020`).
  2. Tại Subbar trên cùng của cột trái, nhấp vào nút **"+ Tạo Đội Ngũ Mới"** (hoặc biểu tượng `Plus`).
* **Kết quả kỳ vọng (Pass Criteria):**
  - Modal mở ra mượt mà với lớp phủ mờ phía sau (`backdropFilter: blur(8px)`).
  - Khung modal chiếm diện tích rộng rãi, không bị gò bó (tối đa 1260px chiều rộng).
  - Header modal hiển thị tiêu đề: **"Khởi Tạo Đội Ngũ Tác Nhân Mới"**.
  - Thanh Tab Phân Đoạn (Segmented Tab Bar) hiển thị 2 tab rõ ràng:
    - **Tab 1: "Chọn Mẫu & Thủ Công"** (Icon `Sliders`, badge: *"Mẫu sẵn có"*).
    - **Tab 2: "Mô tả Tự do (Prompt / Markdown)"** (Icon `Sparkles`, badge: *"AI / Tự động sinh Bots"*).

---

### TC-CREW-02: Tạo Đội Ngũ Bằng Mẫu Có Sẵn (Tab 1: Presets & Manual)
* **Mục tiêu:** Kiểm tra quy trình chọn preset ngành nghề, đặt tên, chọn Chief of Staff và tích chọn danh sách bot có sẵn.
* **Hình thức:** *Thao tác UI tuần tự*
* **Các bước thực hiện:**
  1. Trong Modal tạo Crew, chọn **Tab 1: "Chọn Mẫu & Thủ Công"**.
  2. Tại mục "1. Chọn Mẫu Đội ngũ", nhấp vào thẻ **"Phần mềm & Kỹ thuật"** (`SOFTWARE_ENGINEERING`).
  3. Tại mục "2. Tên & Sứ mệnh", nhập:
     - Tên đội: `Full-Stack Web Core Team`
     - Sứ mệnh: `Xây dựng kiến trúc frontend và backend an toàn, hiệu năng cao`
  4. Tại mục "3. Biên chế Đội ngũ Bots":
     - Giữ CoS mặc định: **Alex (Project Director / Hermes)**.
     - Tích chọn các bot: `Senior Developer`, `QA & Security Reviewer`, `Figma UI Specialist`.
  5. Nhấp nút **"Khởi Tạo Đội Ngũ"**.
* **Quá trình hệ thống xử lý:**
  - Gửi request `POST /api/v1/crews` tạo bản ghi crew.
  - Lần lượt gọi `POST /api/v1/crews/{id}/members` thêm các thành viên.
  - Tự động tạo Goal ban đầu: `POST /api/v1/crews/{id}/goals`.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Modal đóng lại sau khi tạo thành công.
  - Subbar chuyển sang hiển thị tên Crew mới: **"Full-Stack Web Core Team"**.
  - Danh sách thành viên bên dưới hiển thị đúng các chuyên gia đã chọn.
  - Thư mục dự án `workspaces/crew_.../` được khởi tạo thành công với cấu trúc chuẩn.

---

### TC-CREW-03: Khởi Tạo Tác Tử AI (Bot) Mới Theo Chuẩn Prompt / Markdown Đồng Bộ (QuickBotPromptCreator)
* **Mục tiêu:** Xác minh form inline `+ Tạo Bot mới` trong Tab 1 (và EditCrewModal) sử dụng chuẩn Prompt/Markdown thống nhất (như Tab 2), đảm bảo khai báo đầy đủ 6 thành phần: `One Job`, `Description / Non-goals`, `Access Tools`, `Approval rule`, `Remember` và `Skill`.
* **Hình thức:** *Thao tác UI tuần tự & Phân tích Synthesizer*
* **Các bước thực hiện:**
  1. Trong Tab 1 của CreateCrewModal (hoặc EditCrewModal), tại mục "Biên chế Đội ngũ Bots", nhấp vào nút **"+ Tạo Bot mới"**.
  2. Quan sát khung soạn thảo Tác tử AI mở ra với đầy đủ các thành phần:
     - Header: *"Khởi tạo Tác tử AI (Bot) mới theo chuẩn Markdown & Prompt"*.
     - Thanh Snippets Mẫu nhanh: `📋 Mẫu Bot chuẩn`, `🥊 Sparring Partner`, `📋 Executive Assistant`, `🔍 Funnel Auditor`, `💻 Senior Architect`, `🛡️ Security Auditor`, và nút `🧹 Xóa`.
     - Textarea đa dòng với bộ đếm dòng & ký tự.
     - 4 trụ cột năng lực (Pillars Legend): `🎯 One Job`, `🔑 Access / Tools`, `🛡️ Approval & Rules`, `🧠 Remember & Skills`.
  3. Nhấp chọn mẫu `🥊 Sparring Partner` (hoặc nhập prompt theo mẫu chuẩn `Create a new Bot called...`).
  4. Nhấp nút **"⚡ Phân Tích & Thêm Vào Đội"**.
* **Quá trình hệ thống xử lý:**
  - Gọi API `POST /api/v1/crews/synthesize-from-prompt` trích xuất thông minh đầy đủ các trường: `name`, `role_title`, `one_job`, `description`, `access`, `approval_rule`, `remember`, `skill`, và `soul_markdown` kèm `house_rules`.
  - Lưu vào `/employees` với các trường `responsibilities`, `non_goals`, `allowed_tools`, `user_prefs`, `require_human_approval = True`.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Bot mới được tạo thành công vào database và hiển thị ngay trong danh sách chọn của squad với checkbox được tích chọn sẵn.
  - Form tạo bot đóng lại mượt mà, không làm mất tên Crew hay các cấu hình đã chọn trước đó.

---

### TC-CREW-04: Chèn Mẫu Template Chuẩn Vào Editor Mô Tả Tự Do (Tab 2 Snippets)
* **Mục tiêu:** Kiểm tra thanh công cụ Quick Template Snippets Bar trong Tab 2 tự động điền mẫu Markdown cấu trúc chuẩn.
* **Hình thức:** *Thao tác UI tuần tự*
* **Các bước thực hiện:**
  1. Trong Modal tạo Crew, chuyển sang **Tab 2: "Mô tả Tự do (Prompt / Markdown)"**.
  2. Quan sát thanh công cụ nhanh trên đầu editor.
  3. Nhấp vào nút **"📋 Mẫu Bot chuẩn"**.
  4. Kiểm tra nội dung xuất hiện trong textarea.
  5. Nhấp vào nút **"🧹 Xóa nội dung"** $\to$ kiểm tra nội dung bị xóa trắng.
  6. Nhấp vào nút **"👥 Mẫu Đội ngũ ví dụ"**.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Nút "📋 Mẫu Bot chuẩn" chèn đúng cấu trúc Markdown 7 thành phần:
    ```markdown
    Create a new Bot called "[Tên Bot]".
    Its one job: [Nhiệm vụ cốt lõi duy nhất mà bot này phụ trách].
    Description: [Một câu tóm tắt phạm vi sở hữu và những việc tuyệt đối không đụng vào].
    Access: [Các ứng dụng, công cụ hoặc file cần cấp quyền: read_file, write_file, web_search, terminal].
    Approval rule: Luôn hỏi tôi trước khi gửi, mua, đăng, xóa hoặc gửi bất kỳ thông tin nào ra bên ngoài.
    Remember: [Các sở thích, nguyên tắc, danh sách người liên quan hoặc ngoại lệ cần nhớ].
    When it's created, run the job once with me watching. Then save the method as a skill called "[Tên Bot] skill".
    ```
  - Bộ đếm ký tự và số dòng bên góc phải cập nhật chính xác (VD: `10 dòng • 580 ký tự`).
  - Nút "🧹 Xóa nội dung" reset textarea về trạng thái rỗng và vô hiệu hóa nút xóa.

---

### TC-CREW-05: Phân Tích & Trích Xuất Đội Ngũ Tự Do Chuẩn Cấu Trúc (Deterministic Extractor)
* **Mục tiêu:** Xác minh endpoint `/api/v1/crews/synthesize-from-prompt` phân tích chính xác từng trường dữ liệu của từng bot từ prompt Markdown.
* **Hình thức:** *Prompt-driven qua UI & Backend Test*
* **Prompt kiểm thử nhập vào Tab 2:**
  ```markdown
  # Đội Ngũ Tối Ưu Tăng Trưởng & Bán Hàng B2B

  Create a new Bot called "Growth Hunter".
  Its one job: Thu thập và xác thực dữ liệu khách hàng tiềm năng B2B SaaS.
  Description: Chuyên trách tìm kiếm khách hàng doanh nghiệp; tuyệt đối không tự ý gửi email hàng loạt ra bên ngoài.
  Access: read_file, write_file, web_search.
  Approval rule: Luôn hỏi tôi trước khi xuất danh sách khách hàng hoặc gọi API bên ngoài.
  Remember: Ưu tiên khách hàng doanh nghiệp tại Việt Nam và Singapore có quy mô từ 50 nhân sự.
  When it's created, save the method as a skill called "Growth Hunter skill".

  Create a new Bot called "Pitch Master".
  Its one job: Soạn thảo thư ngỏ cá nhân hóa và đề xuất giải pháp cho từng khách hàng.
  Description: Soạn thảo email chào hàng; không cam kết mức chiết khấu vượt quá 20% khi chưa có phê duyệt.
  Access: read_file, write_file.
  Approval rule: Luôn hỏi tôi trước khi gửi thư cho khách hàng.
  Remember: Văn phong chuyên nghiệp, tập trung vào giải quyết bài toán ROI.
  ```
* **Các bước thực hiện:**
  1. Dán đoạn prompt trên vào textarea của Tab 2.
  2. Nhấp nút **"⚡ Phân Tích & Trích Xuất Đội Ngũ"**.
* **Quá trình hệ thống xử lý:**
  - Frontend gửi `POST /api/v1/crews/synthesize-from-prompt` với payload `{"prompt": "..."}`.
  - `CrewPromptSynthesizer` chạy regex bóc tách 2 blocks bot.
  - Phân loại domain thành: `SALES_OUTBOUND`.
  - Ánh xạ `access` thành: `["read_file", "write_file", "web_search"]`.
  - Nhận diện `Approval rule` $\implies$ đặt `require_human_approval: true`.
  - Nhận diện `Remember` $\implies$ ghi vào `user_prefs.remember`.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Cột bên phải (Preview Pane) xuất hiện thẻ **Squad Overview Card** và 2 **Bot Cards**.
  - Squad Card hiển thị:
    - Tên đội: *"Đội Ngũ Tối Ưu Tăng Trưởng & Bán Hàng B2B"*.
    - Badge Domain: `🏷️ SALES_OUTBOUND`.
    - CoS: `👑 CoS: emp_projects_manager_01`.
  - Bot Card 1: Tên *"Growth Hunter"*, Avatar 📈, One Job, Scope, Access (3 badges: read_file, write_file, web_search), Approval Rule có badge vàng bảo vệ.
  - Bot Card 2: Tên *"Pitch Master"*, Avatar 💼, One Job, Scope, Access (2 badges: read_file, write_file).

---

### TC-CREW-06: Trích Xuất Bằng Prompt Tự Do Tiếng Việt (Semantic Fallback)
* **Mục tiêu:** Xác minh hệ thống trích xuất được đội ngũ khi người dùng viết văn xuôi tự nhiên không tuân theo cú pháp template.
* **Hình thức:** *Prompt-driven*
* **Prompt kiểm thử:**
  > `Tôi muốn thành lập một đội ngũ tài chính chuyên đối soát doanh thu và kiểm toán thuế. Cần 1 bot chuyên phụ trách đọc hóa đơn đối chiếu ngân hàng và 1 bot kiểm toán thuế rà soát rủi ro truy thu VAT. Đội này cần cẩn thận, không được tự ý gửi báo cáo ra ngoài.`
* **Các bước thực hiện:**
  1. Dán câu lệnh trên vào Tab 2.
  2. Bấm **"⚡ Phân Tích & Trích Xuất Đội Ngũ"**.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Hệ thống nhận diện domain: `FINANCE_ACCOUNTING`.
  - Tự động sinh Squad Name: liên quan đến *Tài chính & Đối soát doanh thu*.
  - Trích xuất thành công 2 Bots với các vai trò phù hợp:
    - Bot 1: Chuyên viên Đối soát hóa đơn & ngân hàng (Avatar 🧾, tool `read_file`, `write_file`).
    - Bot 2: Kiểm toán thuế & Rà soát VAT (Avatar 🛡️, tool `read_file`, `write_file`).
  - Cả 2 bot đều được kích hoạt cờ phê duyệt an toàn (`require_human_approval: true`).

---

### TC-CREW-07: Tinh Chỉnh Thẻ Đội Ngũ & Xóa Bớt Bot Trên Right Preview Pane
* **Mục tiêu:** Cho phép người dùng chỉnh sửa tên Crew, sứ mệnh, hoặc bấm nút xóa `✕` loại bỏ bớt bot không mong muốn trước khi tiến hành khởi tạo.
* **Hình thức:** *Thao tác UI tuần tự*
* **Các bước thực hiện:**
  1. Sau khi trích xuất ra 2 bots ở TC-CREW-05.
  2. Tại Squad Card, sửa Tên Đội thành: `Growth Blitz Squad 2026`.
  3. Tại Bot Card thứ 2 ("Pitch Master"), rê chuột vào góc phải trên và nhấp nút **"✕"** (Remove Bot).
* **Kết quả kỳ vọng (Pass Criteria):**
  - Thẻ bot "Pitch Master" biến mất khỏi danh sách preview.
  - Số lượng bot hiển thị trên thanh tiêu đề cập nhật: *"Kết Quả Trích Xuất (1 Bots)"*.
  - Nút khởi tạo bên dưới cập nhật nhãn: **"🚀 Khởi Tạo Đội Ngũ (1 Bots)"**.
  - Tên đội ngũ mới được giữ nguyên không bị reset.

---

### TC-CREW-08: Tự Động Tiêm Quy Tắc Nhà Chung (House Rules & Safe Boundaries)
* **Mục tiêu:** Xác minh mọi bot sinh ra từ prompt tự do đều được tiêm `src/agents/collaboration/house_rules.py` vào `soul_markdown` để đảm bảo bot không bao giờ thực hiện hành động phá hoại.
* **Hình thức:** *Kiểm tra dữ liệu API / Unit Test*
* **Lệnh kiểm tra backend:**
  ```bash
  pytest tests/test_crew_prompt_synthesizer.py -k "test_synthesizer_injects_house_rules"
  ```
* **Kết quả kỳ vọng:**
  - `bot["soul_markdown"]` chứa toàn bộ nội dung House Rules:
    - *"Tuyệt đối không tự ý chạy lệnh phá hủy hệ thống"*
    - *"Bắt buộc dừng lại yêu cầu duyệt qua Action Card khi chạm ranh giới rủi ro"*
    - *"Chỉ hoạt động trong phạm vi thư mục được giam giữ (3-Zone)"*.

---

### TC-CREW-09: Khởi Tạo Tự Động 1-Click Toàn Đội Ngũ & Chuyển Sang War Room
* **Mục tiêu:** Kiểm tra chuỗi thao tác tự động khi bấm nút "Khởi Tạo Đội Ngũ": Tạo nhân viên $\to$ Tạo Crew $\to$ Gán thành viên $\to$ Tạo Goal $\to$ Điều hướng sang War Room.
* **Hình thức:** *Thao tác UI tuần tự*
* **Các bước thực hiện:**
  1. Sau khi trích xuất và tinh chỉnh đội ngũ, nhấp nút **"🚀 Khởi Tạo Đội Ngũ (N Bots)"**.
  2. Quan sát thông báo tiến trình hiển thị trên nút.
* **Quá trình hệ thống xử lý:**
  - Bước 1: Gọi `POST /employees` tạo từng bot mới kèm avatar, department, soul_markdown.
  - Bước 2: Gọi `POST /api/v1/crews` tạo Crew với Chief of Staff chỉ định.
  - Bước 3: Lần lượt gọi `POST /api/v1/crews/{id}/members` thêm các bot mới vào squad.
  - Bước 4: Gọi `POST /api/v1/crews/{id}/goals` tạo mục tiêu khởi tạo đầu tiên.
  - Bước 5: Kích hoạt callback `onCrewCreated` và chuyển active crew.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Nút hiển thị loading: *"Đang tạo Bot 1/N..."* $\to$ *"Đang khởi tạo Đội ngũ..."*.
  - Modal tự động đóng lại.
  - Giao diện Team Workspace tự động chọn Crew mới tạo.
  - Huy hiệu góc phải sáng đèn: **"A2A ACTIVE"**.
  - Không có thông báo lỗi console hoặc crash giao diện.

---

### TC-CREW-10: Xử Lý Lỗi Khi Prompt Không Hợp Lệ Hoặc Trống
* **Mục tiêu:** Đảm bảo hệ thống bắt lỗi chuẩn xác và hướng dẫn người dùng khi nhập văn bản rác hoặc để trống.
* **Hình thức:** *Thao tác UI tuần tự*
* **Các bước thực hiện:**
  1. Tại Tab 2, để trống textarea $\to$ Quan sát nút "⚡ Phân Tích & Trích Xuất".
  2. Nhập một chuỗi ký tự vô nghĩa: `asdfghjk qwerty 123456 !!!` $\to$ Bấm "Phân Tích".
* **Kết quả kỳ vọng (Pass Criteria):**
  - Khi ô nhập trống: Nút "Phân Tích" bị vô hiệu hóa (`disabled`), con trỏ chuột mặc định.
  - Khi phân tích văn bản vô nghĩa: Xuất hiện banner lỗi màu đỏ trên đầu editor: *"Không thể nhận diện cấu trúc bot hoặc mục tiêu hợp lệ. Hãy sử dụng mẫu chuẩn hoặc mô tả rõ ràng hơn."*
  - Cho phép người dùng nhấp nút `X` đóng banner lỗi và tiếp tục chỉnh sửa.

---

### TC-CREW-11: Chỉnh Sửa Đội Ngũ Đang Hoạt Động (Edit Crew Modal)
* **Mục tiêu:** Kiểm tra tính năng cập nhật thông tin Crew hiện tại thông qua `EditCrewModal.tsx`.
* **Hình thức:** *Thao tác UI tuần tự*
* **Các bước thực hiện:**
  1. Tại Subbar, nhấp vào biểu tượng chỉnh sửa (Bút chì `Edit2` hoặc Bánh răng `Settings`) bên cạnh tên Crew.
  2. Trong modal hiện lên:
     - Sửa tên đội thành: `Core Architecture Squad (V2 Extended)`
     - Bổ sung thêm thành viên: Tích chọn thêm `Writing Bot`.
  3. Nhấp nút **"Lưu Thay Đổi"**.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Gọi API `PATCH /api/v1/crews/{crew_id}` và `POST /api/v1/crews/{crew_id}/members`.
  - Tên Crew trên Header Subbar đổi thành tên mới ngay tức khắc.
  - Danh sách thành viên bên dưới cập nhật thêm `Writing Bot`.

---

### TC-CREW-12: Chuyển Đổi Qua Lại Giữa Các Đội Ngũ & Khởi Tạo Mặc Định
* **Mục tiêu:** Xác minh hệ thống tự khởi tạo `crew_default` khi DB rỗng và cho phép chuyển đổi tức thì giữa các Crews.
* **Hình thức:** *Thao tác UI tuần tự*
* **Các bước thực hiện:**
  1. Nhấp vào Dropdown danh sách Crew tại Subbar.
  2. Quan sát danh sách các đội ngũ hiện có.
  3. Chọn một đội ngũ khác (VD: từ `Full-Stack Web Core Team` chuyển sang `Core Architecture Squad`).
* **Kết quả kỳ vọng (Pass Criteria):**
  - Dropdown cập nhật tên Crew mới.
  - Luồng chat cột trái tải đúng lịch sử tin nhắn của Crew mới qua `GET /api/v1/crews/{id}/messages`.
  - Canvas cột phải cập nhật đúng đường dẫn workspace của Crew mới.

---

## 4. MODULE 2: QUẢN TRỊ MỤC TIÊU & PHÂN VÙNG KHÔNG GIAN (GOAL MANAGEMENT, SWITCHING & CHECKPOINTS)

Mỗi Crew trong Agent-OS có thể thực hiện nhiều mục tiêu liên tiếp hoặc song song. Mỗi mục tiêu (Goal / Mission) được quản lý thông qua component `GoalSelector.tsx` và phân lập trong thư mục `workspaces/{crew_id}/goals/{goal_id}/`.

### TC-GOAL-01: Hiển Thị Menu Mục Tiêu & Trạng Thái Tại Subbar
* **Mục tiêu:** Kiểm tra nút "Mục tiêu" kèm icon menu ba vạch `Menu` và dropdown danh sách các mục tiêu của Crew.
* **Hình thức:** *Thao tác UI tuần tự*
* **Các bước thực hiện:**
  1. Nhìn lên thanh Subbar bên cạnh tên Crew.
  2. Tìm nút có chữ **"Mục tiêu"** và icon menu ba vạch `<Menu size={15} />`.
  3. Nhấp chuột vào nút "Mục tiêu".
* **Kết quả kỳ vọng (Pass Criteria):**
  - Dropdown mở ra mượt mà với chiều rộng 480px, viền bóng đổ nổi bật.
  - Header dropdown hiển thị: **"Mục tiêu của đội (N)"** kèm icon `Target` và nút **"+ Tạo mới"**.
  - Mỗi mục tiêu hiển thị gồm:
    - Tiêu đề mục tiêu (đậm, rõ ràng).
    - Badge trạng thái chuẩn màu:
      - `Đang thực thi`: Xanh cyan (`rgba(56, 189, 248, 0.15)`), icon đồng hồ `Clock`.
      - `Hoàn thành`: Xanh lá (`rgba(16, 185, 129, 0.15)`), icon tích `CheckCircle`.
      - `Tạm dừng`: Vàng hổ phách (`rgba(245, 158, 11, 0.15)`), icon `PauseCircle`.
    - Ngày tạo định dạng `dd/MM`.
    - Mục tiêu đang active được highlight bằng viền tím `1.5px solid #6366f1` và nền xanh nhạt.

---

### TC-GOAL-02: Khởi Tạo Mục Tiêu Mới Cho Đội Ngũ (Create Goal Modal)
* **Mục tiêu:** Kiểm tra việc tạo mục tiêu mới cho Crew qua modal nhập liệu.
* **Hình thức:** *Thao tác UI tuần tự*
* **Các bước thực hiện:**
  1. Mở Dropdown "Mục tiêu", nhấp vào nút **"+ Tạo mới"**.
  2. Quan sát Modal tạo mục tiêu hiện lên (`GoalSelectorModal`).
  3. Nhập thông tin:
     - Tên mục tiêu (Title): `Tích Hợp Xác Thực Đa Yếu Tố (MFA / TOTP)`
     - Mô tả chi tiết (Raw Prompt): `Xây dựng module TOTP QR code và mã dự phòng khẩn cấp cho người dùng quản trị.`
  4. Nhấp nút **"Khởi tạo Mục Tiêu"**.
* **Quá trình hệ thống xử lý:**
  - Gửi `POST /api/v1/crews/{crew_id}/goals` với payload `{"title": "...", "raw_prompt": "..."}`.
  - Backend `GoalWorkspaceManager` khởi tạo thư mục giam giữ riêng:
    `workspaces/{crew_id}/goals/{goal_id}/` kèm thư mục con `artifacts/`.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Modal đóng lại, hiển thị thông báo thành công.
  - Mục tiêu mới lập tức được chọn làm mục tiêu active.
  - Luồng chat tải lại phiên làm việc của mục tiêu mới.
  - Thư mục vật lý trên ổ đĩa được tạo đúng đường dẫn cách ly.

---

### TC-GOAL-03: Chuyển Đổi Qua Lại Giữa Các Mục Tiêu (Goal Switching)
* **Mục tiêu:** Đảm bảo chuyển đổi giữa các Goals khác nhau sẽ tải lại đúng artifacts và lịch sử mà không bị lẫn lộn dữ liệu.
* **Hình thức:** *Thao tác UI tuần tự*
* **Tiền điều kiện:** Crew có ít nhất 2 goals (Goal A: Rate Limiting, Goal B: MFA Auth).
* **Các bước thực hiện:**
  1. Bấm nút **"Mục tiêu"** để mở dropdown.
  2. Nhấp chọn Goal A $\to$ Quan sát cột phải Canvas.
  3. Bấm lại nút "Mục tiêu", nhấp chọn Goal B $\to$ Quan sát cột phải Canvas.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Khi chọn Goal A: Tab Spec Sheet hiển thị `specs.md` của Rate Limiting; Tab Code Diff hiển thị code rate limit.
  - Khi chọn Goal B: Tab Spec Sheet đổi sang hiển thị `specs.md` của MFA Auth; Tab Code Diff đổi sang code TOTP.
  - Quá trình chuyển đổi diễn ra tức thì, không gây lỗi 404 trên các API artifacts.

---

### TC-GOAL-04: Đổi Tên Mục Tiêu Trực Tiếp Inline (Inline Rename Goal)
* **Mục tiêu:** Kiểm tra tính năng đổi tên mục tiêu trực tiếp trong dropdown mà không cần mở modal phức tạp.
* **Hình thức:** *Thao tác UI tuần tự*
* **Các bước thực hiện:**
  1. Mở Dropdown "Mục tiêu".
  2. Rê chuột vào một thẻ mục tiêu $\to$ Nhấp vào icon bút chì **`Edit2`**.
  3. Ô tiêu đề chuyển thành trường nhập liệu text input.
  4. Sửa tên thành: `Tích Hợp Xác Thực Đa Yếu Tố (MFA V2 - Production Ready)`.
  5. Nhấn phím `Enter` hoặc nhấp vào icon tích xanh **`Check`**.
* **Quá trình hệ thống xử lý:**
  - Gửi `PATCH /api/v1/crews/{crew_id}/goals/{goal_id}` với payload `{"title": "..."}`.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Ô input biến mất, tiêu đề cập nhật thành tên mới ngay lập tức.
  - Khi đóng và mở lại dropdown, tên mới vẫn được lưu giữ nguyên vẹn.

---

### TC-GOAL-05: Quản Lý Danh Mục Công Việc Checkpoints Của Goal (Todos List)
* **Mục tiêu:** Kiểm tra khả năng lưu trữ và truy xuất các đầu việc (`todos.json`) gắn liền với từng mục tiêu.
* **Hình thức:** *Kiểm tra API & UI*
* **Lệnh kiểm tra API:**
  ```bash
  # Thêm todo mới vào Goal
  curl -X POST http://localhost:8050/api/v1/crews/crew_default/goals/goal_default_crew_default/todos \
    -H "Content-Type: application/json" \
    -d '{"title": "Viết unit test cho hàm verify_totp_token", "assignee": "qa_security_reviewer"}'
  
  # Lấy danh sách todos
  curl -X GET http://localhost:8050/api/v1/crews/crew_default/goals/goal_default_crew_default/todos
  ```
* **Kết quả kỳ vọng (Pass Criteria):**
  - API trả về status `200 OK` kèm mảng JSON chứa todo vừa thêm.
  - Tệp vật lý `workspaces/{crew_id}/goals/{goal_id}/todos.json` được cập nhật với định dạng JSON hợp lệ.

---

### TC-GOAL-06: Sinh Báo Cáo Tóm Tắt Mục Tiêu Tự Động (Executive Brief Generation)
* **Mục tiêu:** Xác minh chức năng tổng hợp báo cáo điều hành cho Goal hiện tại bằng AI và hiển thị trên `ExecutiveBriefWidget`.
* **Hình thức:** *Prompt-driven hoặc Gọi API*
* **Lệnh kích hoạt:**
  ```bash
  curl -X POST http://localhost:8050/api/v1/crews/crew_default/brief \
    -H "Content-Type: application/json" \
    -d '{"goal_id": "goal_default_crew_default"}'
  ```
* **Kết quả kỳ vọng (Pass Criteria):**
  - Hệ thống tổng hợp tiến độ từ tin nhắn và artifacts để tạo file `executive_brief.md`.
  - Trên Canvas, tab **Executive Brief** hiển thị:
    - Thẻ tổng quan tiến độ (Progress Bar %).
    - Radar biểu đồ năng lực tác tử.
    - Ma trận rủi ro và các công việc tiếp theo (Next Milestones).

---

### TC-GOAL-07: Cô Lập Dữ Liệu Artifacts Tuyệt Đối Theo Từng Phân Vùng Mục Tiêu
* **Mục tiêu:** Đảm bảo mục tiêu Goal 1 không bao giờ ghi đè hoặc đọc nhầm artifacts của Goal 2.
* **Hình thức:** *Kiểm tra Filesystem & API*
* **Các bước thực hiện:**
  1. Đặt nội dung khác nhau cho `specs.md` tại 2 goals riêng biệt của cùng 1 crew.
  2. Gọi `GET /api/v1/crews/{crew_id}/goals/{goal_1}/artifacts/specs`.
  3. Gọi `GET /api/v1/crews/{crew_id}/goals/{goal_2}/artifacts/specs`.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Hai response trả về đúng 2 nội dung khác nhau tương ứng với từng goal.
  - Không có hiện tượng rò rỉ dữ liệu chéo giữa các mục tiêu.

---

### TC-GOAL-08: Đóng Mục Tiêu & Cập Nhật Trạng Thái Hoàn Thành
* **Mục tiêu:** Đánh dấu hoàn tất mục tiêu khi toàn bộ công việc và kiểm thử đã đạt chuẩn.
* **Hình thức:** *API / Prompt-driven*
* **Lệnh cập nhật trạng thái:**
  ```bash
  curl -X PATCH http://localhost:8050/api/v1/crews/crew_default/goals/goal_default_crew_default \
    -H "Content-Type: application/json" \
    -d '{"status": "COMPLETED"}'
  ```
* **Kết quả kỳ vọng (Pass Criteria):**
  - Status đổi thành `COMPLETED`, ghi nhận timestamp `completed_at`.
  - Trong Dropdown "Mục tiêu", badge của goal chuyển sang màu xanh lá **"Hoàn thành"** kèm icon `CheckCircle`.

---

## 5. MODULE 3: BỘ LỆNH ĐIỀU KHIỂN & PHẢN HỒI THỜI GIAN THỰC (COMPREHENSIVE CONVERSATIONAL STEERING PROMPTS)

Bộ máy `ConversationalSteeringEngine` cho phép người điều hành can thiệp vào quy trình thực thi của đội ngũ bất kỳ lúc nào bằng ngôn ngữ tự nhiên hoặc qua các nút bấm nhanh (`PromptChipsBar.tsx`).

### TC-STEER-01: Lệnh Tạm Dừng Khẩn Cấp (PAUSE Intent)
* **Mục tiêu:** Xác minh hệ thống đóng băng toàn bộ tiến trình khi nhận lệnh tạm dừng.
* **Hình thức:** *Prompt-driven hoặc Chip Click*
* **Các câu lệnh thử nghiệm (Tiếng Việt & Tiếng Anh):**
  - Thử nghiệm 1 (Chip): Nhấp vào chip **[⏸ Tạm dừng]**.
  - Thử nghiệm 2 (Chat Tiếng Việt): `Dừng lại ngay, tạm dừng quy trình` hoặc `Khoan đã, hãy dừng lại`.
  - Thử nghiệm 3 (Chat Tiếng Anh): `Please pause the execution` hoặc `Hold on, wait a second`.
* **Quá trình hệ thống xử lý:**
  - `parse_steering_intent` nhận diện từ khóa `pause`, `hold on`, `dừng lại`, `tạm dừng`, `khoan đã`, `wait` $\implies$ `intent: "PAUSE"`.
  - Đặt `is_paused = True` trên `TeamExecutionState`.
* **Kết quả kỳ vọng (User kiểm tra):**
  - Chief of Staff phản hồi ngay: *"Đã nhận lệnh tạm dừng. Toàn bộ tiến trình làm việc của Senior Dev và QA được đóng băng tại checkpoint hiện tại."*
  - Không có thêm tin nhắn tự động nào được sinh ra từ các bot cho đến khi có lệnh tiếp tục.

---

### TC-STEER-02: Lệnh Tiếp Tục Vận Hành (RESUME Intent)
* **Mục tiêu:** Khởi động lại luồng công việc đang bị tạm dừng từ checkpoint trước đó.
* **Hình thức:** *Prompt-driven hoặc Chip Click*
* **Các câu lệnh thử nghiệm:**
  - Thử nghiệm 1 (Chip): Nhấp vào chip **[▶ Tiếp tục]**.
  - Thử nghiệm 2 (Chat Tiếng Việt): `Tiếp tục đi bạn ơi` hoặc `Mọi thứ ổn rồi, chạy tiếp đi`.
  - Thử nghiệm 3 (Chat Tiếng Anh): `All good, resume execution` hoặc `Continue the workflow`.
* **Quá trình hệ thống xử lý:**
  - Nhận diện `resume`, `continue`, `tiếp tục`, `chạy tiếp`, `all good` $\implies$ `intent: "RESUME"`.
  - Đặt `is_paused = False` trên `TeamExecutionState`.
* **Kết quả kỳ vọng (User kiểm tra):**
  - Chief of Staff thông báo: *"Xác nhận tiếp tục tiến trình. Các specialist bot đang tiếp tục thực thi nhiệm vụ dở dang."*

---

### TC-STEER-03: Lệnh Bẻ Hướng Mục Tiêu / Đổi Kiến Trúc (PIVOT Intent)
* **Mục tiêu:** Thay đổi quyết định kiến trúc hoặc giải pháp kỹ thuật giữa chừng mà không phải tạo lại crew hay goal mới.
* **Hình thức:** *Prompt-driven hoặc Chip Click*
* **Các câu lệnh thử nghiệm:**
  - Thử nghiệm 1: `Switch to PostgreSQL instead of SQLite for better concurrency`
  - Thử nghiệm 2: `Thay vì dùng session cookie, chuyển sang dùng JWT Bearer token trong Authorization header`
  - Thử nghiệm 3: `Đổi sang sử dụng Redis pub/sub thay đổi sang kiến trúc Kafka`
* **Quá trình hệ thống xử lý:**
  - Nhận diện các cụm từ: `switch`, `pivot`, `instead of`, `chuyển sang`, `thay vì`, `thay đổi sang` $\implies$ `intent: "PIVOT"`.
  - Ghi nhận yêu cầu bẻ hướng vào `steering_notes` và cập nhật `active_goal`.
* **Kết quả kỳ vọng (User kiểm tra):**
  - Chief of Staff ghi nhận: *"Đã nhận chỉ thị bẻ hướng (Pivot Directive). Tôi đang yêu cầu Senior Developer cập nhật lại Technical Spec Sheet và thiết kế lại module."*
  - Tab **Spec Sheet** trên Canvas cập nhật lại cấu hình công nghệ mới.

---

### TC-STEER-04: Lệnh Bổ Sung Ràng Buộc / Chỉ Thị Mới (INJECT_INSTRUCTION Intent)
* **Mục tiêu:** Chèn thêm yêu cầu kỹ thuật hoặc quy chuẩn chất lượng mới vào luồng đang chạy.
* **Hình thức:** *Prompt-driven*
* **Các câu lệnh thử nghiệm:**
  - Thử nghiệm 1: `Make sure to add 100% test coverage with pytest and check null pointers`
  - Thử nghiệm 2: `Nhớ thêm cơ chế Rate Limiting tối đa 10 requests/giây để chống spam nhé`
  - Thử nghiệm 3: `Bổ sung tài liệu API Swagger/OpenAPI đầy đủ vào file specs.md`
* **Quá trình hệ thống xử lý:**
  - Nhận diện: `make sure to`, `also add`, `remember to`, `nhớ thêm`, `nhớ là`, `hãy thêm`, `bổ sung` $\implies$ `intent: "INJECT_INSTRUCTION"`.
  - Bổ sung nội dung vào mảng `injected_instructions` trong ngữ cảnh cộng tác.
* **Kết quả kỳ vọng (User kiểm tra):**
  - Chief of Staff chuyển giao chỉ thị mới cho bot phụ trách tương ứng (VD: chuyển yêu cầu test cho QA, chuyển yêu cầu API cho Senior Dev).
  - Bot phụ trách xác nhận đã tích hợp yêu cầu mới vào kế hoạch thực thi.

---

### TC-STEER-05: Lệnh Điều Chuyển Nhiệm Vụ Cho Bot Khác (REASSIGN_BOT Intent)
* **Mục tiêu:** Yêu cầu gán lại nhiệm vụ cho một bot cụ thể trong squad bằng ngôn ngữ tự nhiên.
* **Hình thức:** *Prompt-driven*
* **Các câu lệnh thử nghiệm:**
  - Thử nghiệm 1: `Giao phần viết mã xử lý ảnh cho @senior_developer`
  - Thử nghiệm 2: `Chuyển task audit bảo mật này cho @qa_security_reviewer phụ trách`
  - Thử nghiệm 3: `Assign UI mockups to @figma_bro`
  - Thử nghiệm 4: `Chuyển phần biên soạn tài liệu HDSD cho @writing_bot`
* **Quá trình hệ thống xử lý:**
  - Nhận diện `giao cho`, `reassign`, `assign to`, `chuyển cho` kết hợp tên bot $\implies$ `intent: "REASSIGN_BOT"`, trích xuất `target_bot`.
* **Kết quả kỳ vọng (User kiểm tra):**
  - Chief of Staff điều chuyển task cho đúng bot được chỉ định và thông báo rõ ràng trên timeline.

---

### TC-STEER-06: Lệnh Hủy Bỏ Nhiệm Vụ Trong Hàng Đợi (REMOVE_TASK Intent)
* **Mục tiêu:** Yêu cầu loại bỏ một công việc không còn cần thiết khỏi hàng đợi Kanban của squad.
* **Hình thức:** *Prompt-driven*
* **Các câu lệnh thử nghiệm:**
  - Thử nghiệm 1: `Bỏ task viết tài liệu readme đi, không cần làm nữa`
  - Thử nghiệm 2: `Xóa task tích hợp OAuth2 Facebook, chúng ta chỉ dùng Google thôi`
  - Thử nghiệm 3: `Remove task automated load testing`
* **Quá trình hệ thống xử lý:**
  - Nhận diện `bỏ task`, `xóa task`, `remove task`, `delete task` $\implies$ `intent: "REMOVE_TASK"`.
* **Kết quả kỳ vọng (User kiểm tra):**
  - Chief of Staff xác nhận: *"Đã loại bỏ task khỏi danh sách công việc theo yêu cầu của Human Operator."*

---

### TC-STEER-07: Lệnh Phê Duyệt / Từ Chối Trực Tiếp Bằng Cú Pháp Chat (Chat Approval)
* **Mục tiêu:** Cho phép người dùng phê duyệt hoặc từ chối Thẻ Duyệt Hành Động (Action Card) ngay trong ô chat mà không cần dùng chuột nhấp nút.
* **Hình thức:** *Prompt-driven*
* **Các câu lệnh thử nghiệm:**
  - Thử nghiệm 1 (Duyệt Tiếng Anh): `approve #appr_git_push with note Triển khai ngay vào main`
  - Thử nghiệm 2 (Duyệt Tiếng Việt): `đồng ý #appr_deploy_prod ghi chú Đã kiểm tra diff an toàn`
  - Thử nghiệm 3 (Từ chối Tiếng Anh): `reject #appr_git_push because test coverage is too low`
  - Thử nghiệm 4 (Từ chối Tiếng Việt): `từ chối #appr_db_migration lý do Thiếu rollback script`
* **Quá trình hệ thống xử lý:**
  - Regex bắt đúng mã approval: `(?:approve|chấp thuận|đồng ý)\s+#?([a-zA-Z0-9_-]+)` $\implies$ `APPROVE_ACTION`.
  - Regex bắt từ chối: `(?:reject|từ chối)\s+#?([a-zA-Z0-9_-]+)` $\implies$ `REJECT_ACTION`.
* **Kết quả kỳ vọng (User kiểm tra):**
  - Thẻ duyệt tương ứng trên giao diện tự động được đánh dấu là `APPROVED` hoặc `REJECTED`.
  - Luồng công việc tiếp tục thực thi theo quyết định của người dùng.

---

### TC-STEER-08: Thanh Gợi Ý Lệnh Theo Lĩnh Vực (Domain-specific Prompt Chips Bar)
* **Mục tiêu:** Kiểm tra các nút chip gợi ý thay đổi tương thích theo `domain_type` của Crew và khi nhấp sẽ tự động điền prompt mẫu vào ô chat.
* **Hình thức:** *Thao tác UI tuần tự*
* **Kiểm tra ma trận 5 lĩnh vực:**
  1. **Software Engineering:**
     - Chip 1: `⚡ Tạo REST API & DB Schema`
     - Chip 2: `🔍 Audit bảo mật và Race Condition`
     - Chip 3: `🧪 Viết kiểm thử tự động toàn diện`
  2. **Finance & Accounting:**
     - Chip 1: `🧾 Đối soát công nợ tháng này`
     - Chip 2: `📊 Lập dự toán chi phí quý tới`
     - Chip 3: `🛡️ Rà soát nghĩa vụ thuế & VAT`
  3. **HR & Recruitment:**
     - Chip 1: `📋 Soạn JD Tuyển Dụng Chuyên Sâu`
     - Chip 2: `🎯 Lọc và chấm điểm hồ sơ CV`
     - Chip 3: `❓ Bộ câu hỏi phỏng vấn tình huống`
  4. **Sales & Outbound:**
     - Chip 1: `💼 Báo giá gói Enterprise`
     - Chip 2: `✉️ Email tiếp cận khách hàng B2B`
     - Chip 3: `💬 Kịch bản xử lý từ chối giá cao`
  5. **Writing Studio:**
     - Chip 1: `📖 Soạn thảo Chương sách mới`
     - Chip 2: `📑 Hoàn thiện dàn ý 10 chương`
     - Chip 3: `✍️ Biên tập & Nâng cao giọng văn`
* **Kết quả kỳ vọng (Pass Criteria):**
  - Khi nhấp vào bất kỳ chip nào, nội dung prompt chi tiết được điền sẵn vào ô nhập tin nhắn và sẵn sàng gửi đi.

---

### TC-STEER-09: Lệnh Truy Vấn Tiến Độ & Thẩm Vấn Tác Nhân (Status Interrogation)
* **Mục tiêu:** Kiểm tra khả năng Chief of Staff tổng hợp tình hình hoạt động của tất cả các bot và báo cáo vắn tắt cho người dùng.
* **Hình thức:** *Prompt-driven*
* **Prompt kiểm thử:**
  > `@chief_of_staff Hãy tóm tắt tiến độ hiện tại của toàn đội: Mỗi bot đang làm gì, artifact nào đã hoàn thành và có blocker nào cần giải quyết không?`
* **Kết quả kỳ vọng (Pass Criteria):**
  - Chief of Staff phản hồi với cấu trúc rõ ràng:
    1. **Tình trạng tổng thể:** (Đang trong giai đoạn nào: PLANNING / WORKING / REVIEW).
    2. **Chi tiết từng thành viên:** (Senior Dev: Trạng thái diff, QA: Trạng thái audit).
    3. **Artifacts hiện có:** (specs.md, diff.patch...).
    4. **Blockers & Đề xuất:** Không có blocker hoặc liệt kê điểm nghẽn.

---

### TC-STEER-10: Lệnh Tinh Chỉnh Tham Số Kỹ Thuật Giữa Chừng (Mid-flight Parameter Tuning)
* **Mục tiêu:** Can thiệp điều chỉnh các thông số cấu hình cụ thể (timeout, batch size, threshold, model) trong quá trình bot đang làm việc.
* **Hình thức:** *Prompt-driven*
* **Prompt kiểm thử:**
  > `@senior_developer Hãy đổi cấu hình pagination: pageSize mặc định từ 20 lên 50 bản ghi, và tăng thời gian cache TTL của Redis lên 3600 giây.`
* **Kết quả kỳ vọng (Pass Criteria):**
  - Senior Developer xác nhận tiếp nhận thông số mới và phản ánh chính xác trong bản vá mã nguồn `diff.patch`.

---

### TC-STEER-11: Lệnh Ép Hoàn Tất Nhanh & Bỏ Qua Bước Không Trọng Yếu (Fast-Forward Sprint)
* **Mục tiêu:** Cho phép người dùng ra lệnh bỏ qua các khâu kiểm thử thứ cấp khi cần tạo prototype nhanh (Spike / POC).
* **Hình thức:** *Prompt-driven*
* **Prompt kiểm thử:**
  > `@chief_of_staff Đây là bản Proof-of-Concept nội bộ gấp. Hãy bỏ qua bước viết e2e test phức tạp, chỉ cần unit test cơ bản và xuất thẳng code diff để demo ngay.`
* **Kết quả kỳ vọng (Pass Criteria):**
  - Chief of Staff đồng ý tinh giản quy trình, yêu cầu Senior Dev tập trung hoàn thành diff và chỉ định QA thực hiện smoke test nhanh thay vì toàn bộ regression test suite.

---

## 6. MODULE 4: LUỒNG GIAO TIẾP ĐA TÁC TỬ (A2A MESSAGE BUS & SPECIALIST COLLABORATION)

### TC-A2A-01: Gửi Lệnh Khởi Động Qua Thẻ Gợi Ý Nhanh Trên Màn Hình Rỗng
* **Mục tiêu:** Kiểm tra thao tác bấm các thẻ gợi ý (Action Cards) khi Crew mới chưa có tin nhắn.
* **Hình thức:** *Prompt-driven qua UI Click*
* **Các bước thực hiện:**
  1. Chọn một Crew mới tạo.
  2. Tại màn hình Empty State, nhấp vào thẻ: **"📋 Tạo Spec Tính Năng"**.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Thẻ gửi prompt điều phối lên A2A Bus: `@chief_of_staff Hãy phân tích yêu cầu và chỉ đạo Senior Developer soạn thảo Technical Spec Sheet (specs.md).`
  - Tin nhắn của người dùng hiển thị bên phải với Avatar xanh dương **OP** / **OPERATOR**.
  - Chief of Staff phản hồi bên trái trong vòng 1-3 giây với Avatar tím **CoS** và tiếp nhận nhiệm vụ.

---

### TC-A2A-02: Phân Biệt Trực Quan Danh Tính Các Tác Nhân (Avatars & Badges)
* **Mục tiêu:** Kiểm tra màu sắc avatar, nhãn badge và định danh đại diện cho từng loại nhân sự AI trong luồng thảo luận.
* **Hình thức:** *Thao tác UI & Prompt-driven*
* **Prompt kiểm tra:**
  > `@senior_developer Báo cáo tiến độ module và @qa_security_reviewer kiểm tra test coverage`
* **Kết quả kỳ vọng (User kiểm tra):**
  | Vai Trò Tác Nhân | Màu Avatar Gradient | Nhãn Badge | Tên Hiển Thị |
  | :--- | :--- | :--- | :--- |
  | **Human Operator** | Xanh dương (`#3b82f6`) | `OPERATOR` | Human Operator |
  | **Chief of Staff** | Tím vi mô (`#8b5cf6`) | `CHIEF OF STAFF` | Project Director / Hermes |
  | **Senior Developer**| Chàm đậm (`#6366f1`) | `SENIOR DEV` | Senior Developer Bot |
  | **QA Reviewer** | Xanh lá ngọc (`#10b981`) | `QA ENGINEER` | QA Security Reviewer |
  | **Figma / UI Spec** | Vàng hổ phách (`#f59e0b`)| `UI/UX BRO` | Figma UI Specialist |
  | **Kế Toán Trưởng** | Xanh cổ vịt (`#0d9488`)| `ACCOUNTANT` | Financial Accountant |
  | **Tuyển Dụng HR** | Hồng cánh sen (`#ec4899`)| `RECRUITER` | HR Talent Scout |
  | **Bán Hàng B2B** | Cam lửa (`#ea580c`)| `SALES REP` | B2B Growth Specialist |

---

### TC-A2A-03: Giao Tiếp Chéo Giữa Các Bot Bằng `@mention` (Bot-to-Bot Discussion)
* **Mục tiêu:** Xác minh các bot có thể tự trò chuyện, bàn giao kết quả và phản biện chéo nhau trên cùng một timeline mà không bị vòng lặp vô tận.
* **Hình thức:** *Prompt-driven*
* **Prompt kiểm tra:**
  > `@chief_of_staff Hãy yêu cầu Senior Developer viết hàm mã hóa mật khẩu bcrypt và yêu cầu QA Reviewer audit an ninh ngay sau đó.`
* **Quá trình hệ thống xử lý:**
  1. Chief of Staff nhận lệnh $\to$ Gửi tin nhắn A2A trực tiếp đến `@senior_developer`.
  2. Senior Developer nhận task $\to$ Báo cáo hoàn thành và tag `@qa_security_reviewer`: *"@qa_security_reviewer Tôi đã cập nhật xong diff.patch, nhờ bạn audit CSRF và timing attack"*.
  3. QA Reviewer lắng nghe sự kiện trên Bus $\to$ Đọc file diff và phản hồi lại: *"@senior_developer Đã audit: Thuật toán an toàn, không có lỗ hổng timing attack"*.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Tất cả tin nhắn hiển thị tuần tự, rõ ràng trên luồng chat.
  - Các thẻ `@mention` hiển thị dạng chip nổi bật có màu riêng.
  - Không có hiện tượng lặp tin nhắn hoặc treo luồng.

---

### TC-A2A-04: Tự Động Cuộn Mượt Xuống Đáy (Smooth Auto-Scroll)
* **Mục tiêu:** Kiểm tra cơ chế tự cuộn màn hình khi có tin nhắn mới hoặc thẻ duyệt mới xuất hiện.
* **Hình thức:** *Thao tác UI tuần tự*
* **Các bước thực hiện:**
  1. Gửi liên tiếp 3 tin nhắn hoặc để bot sinh phản hồi dài vượt quá chiều cao màn hình.
  2. Quan sát chuyển động cuộn của khung chat.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Khung chat tự động cuộn mượt (`smooth`) xuống tin nhắn cuối cùng (`messagesEndRef`).
  - Người dùng không phải dùng chuột cuộn thủ công để thấy câu trả lời mới nhất.

---

### TC-A2A-05: Đồng Bộ Thời Gian Thực Đa Máy Trạm / Đa Tab (Polling & SSE Events)
* **Mục tiêu:** Đảm bảo khi mở 2 tab trình duyệt cùng truy cập 1 Crew, tin nhắn gửi từ tab này sẽ xuất hiện ở tab kia trong tối đa 3 giây.
* **Hình thức:** *Thao tác UI đa tab*
* **Các bước thực hiện:**
  1. Mở Tab A tại `http://localhost:5020` vào Crew hiện tại.
  2. Mở Tab B (cửa sổ ẩn danh hoặc tab mới) cùng vào Crew đó.
  3. Tại Tab A, gửi tin: *"Kiểm thử đồng bộ tin nhắn A2A real-time"*.
  4. Quan sát Tab B mà không bấm F5 tải lại trang.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Trong vòng 1-3 giây, tin nhắn từ Tab A tự động xuất hiện tại Tab B nhờ cơ chế polling interval và Server-Sent Events stream `/api/v1/crews/{crew_id}/events`.

---

### TC-A2A-06: Trạng Thái Gửi Tin Nhắn & Chống Spam Double-Click
* **Mục tiêu:** Đảm bảo nút gửi hiển thị loading, vô hiệu hóa khi ô nhập rỗng và chống bấm đúp gửi trùng tin nhắn.
* **Hình thức:** *Thao tác UI tuần tự*
* **Các bước thực hiện:**
  1. Để trống ô nhập tin nhắn $\to$ Quan sát nút "Gửi".
  2. Nhập một câu lệnh $\to$ Bấm nhanh nút "Gửi" 2 lần liên tiếp.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Ô nhập trống: Nút "Gửi" bị vô hiệu hóa (`disabled`).
  - Khi bấm gửi: Nút chuyển sang trạng thái disabled với chữ **"Đang gửi..."**, ô nhập được làm sạch tức thì.
  - Chỉ có duy nhất 1 tin nhắn được tạo trên cơ sở dữ liệu.

---

## 7. MODULE 5: DUAL-PANE ADAPTIVE WAR ROOM CANVAS & BỘ WIDGETS CHUYÊN BIỆT

### TC-CANVAS-01: Chuyển Đổi Qua Lại Giữa Các Tab Trên Canvas
* **Mục tiêu:** Kiểm tra thanh tab điều hướng trên War Room Canvas (Cột phải).
* **Hình thức:** *Thao tác UI tuần tự*
* **Các bước thực hiện:**
  1. Nhìn sang cột bên phải màn hình Team Workspace.
  2. Lần lượt nhấp chuột vào từng tab:
     - **Code Diff** (có huy hiệu số dòng thêm/bớt, VD: `+3/-0`)
     - **Spec Sheet**
     - **QA & Security**
     - **Git Workspace**
     - Các tab nghiệp vụ động (nếu có): **Spreadsheet**, **Kanban**, **Scorecard**, **Executive Brief**.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Tab đang chọn có đường viền gạch chân màu tím/xanh accent, chữ đậm và sáng.
  - Nội dung khung bên dưới chuyển đổi tức thì không bị giật lag.

---

### TC-CANVAS-02: Widget So Sánh Mã Nguồn Chuẩn GitHub PR (RedlineDiffViewerWidget)
* **Mục tiêu:** Xác minh định dạng hiển thị diff mã nguồn có số dòng, màu sắc và thống kê chuẩn mực.
* **Hình thức:** *Thao tác UI tuần tự*
* **Các bước thực hiện:**
  1. Nhấp vào tab **Code Diff**.
  2. Kiểm tra thanh công cụ trên cùng: Đường dẫn artifact `workspaces/{crewId}/artifacts/diff.patch` và nút "Sao chép Diff".
  3. Kiểm tra bảng hiển thị dòng mã.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Dòng thêm mới (`+`): Nền xanh lá nhạt (`rgba(46, 160, 67, 0.15)`), chữ xanh, số dòng mới hiển thị đúng.
  - Dòng xóa bỏ (`-`): Nền đỏ nhạt (`rgba(248, 81, 73, 0.15)`), chữ đỏ, số dòng cũ hiển thị đúng.
  - Dòng thông tin khối (`@@ -1,3 +1,6 @@`): Nền tím nhạt, font monospace.
  - Nhấp nút **"Sao chép Diff"**: Nút chuyển thành icon tích xanh `Check` và chữ *"Đã chép"*, sau 2 giây trở về trạng thái bình thường.

---

### TC-CANVAS-03: Widget Đặc Tả & Tài Liệu Dài (RichDocEditorWidget)
* **Mục tiêu:** Kiểm tra tài liệu đặc tả kiến trúc kỹ thuật (`specs.md`) hoặc bản thảo (`draft.md`) được hiển thị và định dạng Markdown sắc nét.
* **Hình thức:** *Thao tác UI & Prompt-driven*
* **Prompt kích hoạt:**
  > `@chief_of_staff Hãy cùng Senior Developer cập nhật Technical Spec Sheet cho tính năng User Profile.`
* **Các bước kiểm tra UI:**
  1. Nhấp vào tab **Spec Sheet** trên Canvas.
  2. Quan sát đường dẫn: `workspaces/{crewId}/shared/specs.md` (hoặc trong thư mục goal).
  3. Nhấp nút **"Sao chép Spec"**.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Tài liệu hiển thị đẹp mắt với đầy đủ tiêu đề H1, H2, bảng biểu, danh sách và code blocks.
  - Nút "Sao chép Spec" sao chép toàn bộ nội dung markdown vào Clipboard hệ thống.

---

### TC-CANVAS-04: Widget Bảng Tính Đối Soát Tài Chính (SpreadsheetGridWidget)
* **Mục tiêu:** Kiểm tra bảng tính CSV đối soát công nợ, doanh thu và kiểm toán với cơ chế phòng vệ CSV Formula Injection.
* **Hình thức:** *Thao tác UI & Đối soát dữ liệu*
* **Tiền điều kiện:** Crew domain `FINANCE_ACCOUNTING` đã sinh file `reconciliation.csv`.
* **Các bước kiểm tra:**
  1. Nhấp vào tab **Spreadsheet** (hoặc Đối Soát Doanh Thu).
  2. Quan sát lưới dữ liệu dạng bảng tính Excel.
  3. Nhấp nút **"Tải Xuống Tệp CSV"**.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Dữ liệu hiển thị dạng bảng có tiêu đề cột rõ ràng, các dòng kẻ phân cách ngay ngắn.
  - Các ô có công thức độc hại (bắt đầu bằng `=`, `+`, `-`, `@`) được escape an toàn bằng dấu nháy đơn `'`.
  - Tệp tải xuống mở được bằng Microsoft Excel hoặc Google Sheets mà không bị lỗi font tiếng Việt (chuẩn UTF-8 BOM).

---

### TC-CANVAS-05: Widget Phễu Kanban Tuyển Dụng & Bán Hàng (PipelineKanbanWidget)
* **Mục tiêu:** Kiểm tra bảng Kanban trực quan cho quy trình phễu tuyển dụng ứng viên hoặc deals bán hàng B2B.
* **Hình thức:** *Thao tác UI tương tác*
* **Tiền điều kiện:** Crew domain `HR_RECRUITMENT` hoặc `SALES_OUTBOUND` đã sinh `pipeline.json`.
* **Các bước kiểm tra:**
  1. Nhấp vào tab **Kanban** trên Canvas.
  2. Quan sát 5 cột giai đoạn (VD với Sales: `leads`, `contacted`, `proposal`, `negotiation`, `closed_won`).
  3. Trên một thẻ deal/ứng viên, nhấp vào nút mũi tên chuyển tiếp **`[>]`**.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Thẻ được di chuyển sang cột kế tiếp mượt mà.
  - Backend cập nhật trạng thái mới vào `pipeline.json` ngay tức thì.

---

### TC-CANVAS-06: Widget Ma Trận Đánh Giá Năng Lực (ScorecardMatrixWidget)
* **Mục tiêu:** Kiểm tra ma trận chấm điểm ứng viên hoặc đối tác cung ứng dựa trên file `scorecard.json`.
* **Hình thức:** *Thao tác UI tuần tự*
* **Kết quả kỳ vọng (Pass Criteria):**
  - Hiển thị danh sách các tiêu chí đánh giá kèm trọng số % và điểm số thực tế.
  - Hiển thị thanh tiến trình trực quan (Progress bar) hoặc biểu đồ radar so sánh giữa các ứng viên.
  - Điểm tổng kết được tính toán số học chính xác 100%.

---

### TC-CANVAS-07: Widget Báo Cáo Tóm Tắt Điều Hành (ExecutiveBriefWidget)
* **Mục tiêu:** Kiểm tra widget hiển thị báo cáo tóm tắt điều hành (`executive_brief.md`) dành cho cấp quản lý.
* **Hình thức:** *Thao tác UI tuần tự*
* **Kết quả kỳ vọng (Pass Criteria):**
  - Hiển thị thanh tỷ lệ hoàn thành mục tiêu (Completion %).
  - Hiển thị bảng ma trận rủi ro với các mức: Thấp (Xanh), Trung bình (Vàng), Cao (Đỏ).
  - Liệt kê các mốc công việc tiếp theo (Next Action Items).

---

### TC-CANVAS-08: Tính Độc Lập Giữa Khung Cuộn Chat & Khung Cuộn Canvas
* **Mục tiêu:** Đảm bảo cuộn chuột ở cột chat không làm trôi cột Canvas và ngược lại.
* **Hình thức:** *Thao tác UI tuần tự*
* **Các bước thực hiện:**
  1. Cuộn chuột liên tục bên cột Chat.
  2. Cuộn chuột liên tục bên cột Canvas (khi có file diff hoặc spec dài hơn 500 dòng).
* **Kết quả kỳ vọng (Pass Criteria):**
  - Hai cột cuộn hoàn toàn độc lập (`overflowY: auto`).
  - Chiều cao toàn màn hình cố định trong viewport `100vh - 52px`, không xuất hiện thanh cuộn kép của toàn trang trình duyệt.

---

## 8. MODULE 6: THẺ DUYỆT HÀNH ĐỘNG CON NGƯỜI (HUMAN-IN-THE-LOOP ACTION APPROVAL CARDS)

Mô hình Grok Bot yêu cầu mọi hành động có rủi ro (ghi đè file, chạy lệnh terminal nguy hiểm, git push, gọi external API) phải dừng lại hỏi ý kiến con người bằng **Interactive In-Stream Action Cards**.

### TC-APPR-01: Hiển Thị Thẻ Phê Duyệt Hành Động Rủi Ro Cao
* **Mục tiêu:** Kiểm tra thẻ phê duyệt xuất hiện ngay trong dòng chat khi có hành động chờ duyệt.
* **Hình thức:** *Kiểm tra UI Card & API*
* **Lệnh tạo approval qua API:**
  ```bash
  curl -X POST http://localhost:8050/api/v1/crews/crew_default/approvals \
    -H "Content-Type: application/json" \
    -d '{
      "action_type": "GIT_PUSH_REMOTE",
      "risk_level": "high",
      "action_payload": {"branch": "feature/auth", "remote": "origin", "force": false}
    }'
  ```
* **Kết quả kỳ vọng (Pass Criteria trên UI):**
  - Xuất hiện một thẻ card nổi bật có đường viền trái dày 4px màu vàng hổ phách (`borderLeft: 4px solid #f59e0b`).
  - Tiêu đề card có icon tam giác cảnh báo `AlertTriangle` và dòng chữ: **"Yêu Cầu Duyệt Hành Động: GIT_PUSH_REMOTE"**.
  - Badge trạng thái góc phải: màu vàng nhãn **"CHỜ DUYỆT"**.
  - Khung mã nguồn JSON hiển thị chi tiết payload (branch, remote, force...).
  - Ô nhập liệu: *"Ghi chú phản hồi (tùy chọn)..."*.
  - 2 nút bấm tương tác: nút xanh **[✓ Phê duyệt]** và nút đỏ viền **[✕ Từ chối]**.

---

### TC-APPR-02: Con Người Bấm Nút "Phê Duyệt" (Approve Action)
* **Mục tiêu:** Kiểm tra hành vi khi người dùng chấp thuận hành động.
* **Hình thức:** *Thao tác UI tuần tự*
* **Các bước thực hiện:**
  1. Tại thẻ duyệt, nhập ghi chú: *"Đã kiểm tra kỹ diff, cho phép push"*.
  2. Nhấp nút xanh **"Phê duyệt"**.
* **Quá trình hệ thống xử lý:**
  - Gửi request `POST /api/v1/crews/{crew_id}/approvals/{approval_id}/resolve` với `decision: 'APPROVED'`, `reviewer_id: 'human_operator'`, `notes: '...'`.
  - State machine chuyển trạng thái từ `AWAITING_APPROVAL` sang `COMPLETED` (hoặc thực thi bước tiếp theo).
* **Kết quả kỳ vọng (Pass Criteria):**
  - Thẻ duyệt chuyển sang trạng thái đã duyệt (badge xanh lá "ĐÃ PHÊ DUYỆT").
  - Chief of Staff thông báo: *"Hành động GIT_PUSH_REMOTE đã được phê duyệt bởi Human Operator. Đang tiến hành thực thi..."*.

---

### TC-APPR-03: Con Người Bấm Nút "Từ Chối" (Reject Action)
* **Mục tiêu:** Kiểm tra hành vi khi người dùng từ chối hành động kèm lý do.
* **Hình thức:** *Thao tác UI tuần tự*
* **Các bước thực hiện:**
  1. Tại thẻ duyệt, nhập ghi chú lý do: *"Chưa pass test an ninh, không được push"*.
  2. Nhấp nút đỏ **"Từ chối"**.
* **Quá trình hệ thống xử lý:**
  - Gửi request `decision: 'REJECTED'`.
  - State machine quay trở lại trạng thái `WORKING` để bot sửa đổi theo ghi chú từ chối.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Thẻ duyệt chuyển sang trạng thái `REJECTED` (badge đỏ "ĐÃ TỪ CHỐI").
  - Chief of Staff nhận được tín hiệu từ chối kèm lý do và phản hồi: *"Hành động đã bị từ chối. Đã yêu cầu Senior Developer dừng việc push và tiếp tục hoàn thiện theo góp ý."*

---

### TC-APPR-04: Phê Duyệt Thẻ Trực Tiếp Bằng Câu Chat (Chat-based Approval)
* **Mục tiêu:** Kiểm tra khả năng duyệt thẻ thông qua việc chat tự nhiên thay vì bấm nút.
* **Hình thức:** *Prompt-driven*
* **Prompt thực hiện:**
  > Nhập câu lệnh chat:  
  > `approve #appr_git_push with note LGTM triển khai đi bạn`
* **Kết quả kỳ vọng (User kiểm tra):**
  - `ConversationalSteeringEngine` bắt đúng regex: `action: "APPROVE_ACTION"`, `target_id: "appr_git_push"`.
  - Thẻ duyệt tương ứng được tự động đánh dấu thành công mà người dùng không cần dùng chuột nhấp nút.

---

### TC-APPR-05: Đóng Băng Tiến Trình Khi Chờ Duyệt (Gated Execution State)
* **Mục tiêu:** Xác minh khi có thẻ duyệt đang ở trạng thái `PENDING`, bot không tự ý thực hiện bước tiếp theo cho đến khi có quyết định của con người.
* **Hình thức:** *Automated Verification / State Inspection*
* **Kết quả kỳ vọng (Pass Criteria):**
  - `graph_state.is_gated == True`.
  - Mọi lời gọi API nhạy cảm đều bị chặn ở tầng Middleware.

---

## 9. MODULE 7: PHÂN RÃ TÍNH NĂNG BẰNG AI & TỰ ĐỘNG GIAO VIỆC (KANBAN FEATURE DECOMPOSITION)

### TC-DECOMP-01: Mở Modal Tạo Feature Mới Trong Kanban Board
* **Mục tiêu:** Kiểm tra luồng kích hoạt tính năng phân rã AI từ màn hình Kanban.
* **Hình thức:** *Thao tác UI tuần tự*
* **Các bước thực hiện:**
  1. Từ thanh Sidebar, chọn mục **"Kanban Board"**.
  2. Tại giao diện Kanban, tìm nút **"+ Tạo Feature Mới"** (hoặc nút thêm tác vụ).
  3. Quan sát giao diện Modal hiện lên (`CreateFeatureModal.tsx`).
* **Kết quả kỳ vọng (Pass Criteria):**
  - Modal mở ra gồm các trường: Tên tính năng (Feature Name), Mô tả yêu cầu (Description).
  - Xuất hiện nút bấm có icon tia sét màu tím/accent: **"⚡ Phân Rã AI (Chief of Staff)"**.

---

### TC-DECOMP-02: Kích Hoạt Phân Rã AI Bằng Chief of Staff
* **Mục tiêu:** Kiểm tra Chief of Staff tự động phân rã một yêu cầu lớn thành chuỗi tác vụ có cấu trúc và đúng ranh giới bot templates.
* **Hình thức:** *Thao tác UI & Đối soát dữ liệu*
* **Các bước thực hiện:**
  1. Nhập Tên Feature: `Tích hợp Cổng Thanh Toán Stripe & Webhook`
  2. Nhập Mô tả: `Xây dựng endpoint tạo payment intent, lắng nghe webhook thành công và audit an toàn dữ liệu thẻ`
  3. Nhấp vào nút **"⚡ Phân Rã AI (Chief of Staff)"**.
* **Quá trình hệ thống xử lý:**
  - Hệ thống gọi API `POST /kanban/features/{feature_id}/ai-decompose`.
  - `ChiefOfStaffOrchestrator` duyệt qua catalog 14 Bot Templates, phân tích các trường `responsibilities` và loại trừ `non_goals`.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Nút chuyển sang trạng thái loading với thông báo *"Đang phân tích và phân rã mục tiêu..."*.
  - Modal chuyển sang màn hình **Staging Review Table** (Bảng duyệt trước khi lưu).
  - Sinh ra ít nhất 3 nhiệm vụ tuần tự với cấu trúc:
    1. **Task 1 (Order 1):** Soạn Technical Spec & Interface Schema $\to$ Gán cho: `senior_developer` (Output: `specs.md`).
    2. **Task 2 (Order 2):** Lập trình tính năng & Unit Tests $\to$ Gán cho: `senior_developer` (Input: `specs.md`, Output: `diff.patch`).
    3. **Task 3 (Order 3):** Rà soát an ninh CSRF, Replay Attack & Regression $\to$ Gán cho: `qa_security_reviewer` (Node type: `AUDITOR`).

---

### TC-DECOMP-03: Chỉnh Sửa Trực Tiếp Trên Bảng Staging Review Table Trước Khi Commit
* **Mục tiêu:** Đảm bảo con người có toàn quyền chỉnh sửa tên task, bot phụ trách hoặc thứ tự thực hiện trên bảng Staging.
* **Hình thức:** *Thao tác UI tuần tự*
* **Các bước thực hiện:**
  1. Trên bảng Staging Review Table, nhấp vào ô Tên của Task 1 $\to$ Đổi tên thành: *"Kiến trúc chi tiết Stripe SDK & DB Schemas"*.
  2. Nhấp vào ô chọn Bot gán của Task 3 $\to$ Đổi từ `senior_developer` sang `qa_security_reviewer` (nếu cần).
* **Kết quả kỳ vọng (Pass Criteria):**
  - Giá trị mới được cập nhật vào state `stagedTasks` ngay lập tức mà không gây crash ứng dụng.

---

### TC-DECOMP-04: Xác Nhận Commit Staged Tasks Lên Bảng Kanban
* **Mục tiêu:** Kiểm tra việc lưu toàn bộ các task đã duyệt vào bảng `kanban_tasks` trong cơ sở dữ liệu.
* **Hình thức:** *Thao tác UI tuần tự*
* **Các bước thực hiện:**
  1. Nhấp nút **"Xác nhận tạo Tasks"** (hoặc "Commit to Kanban").
* **Quá trình hệ thống xử lý:**
  - Gọi `POST /kanban/features/{feature_id}/commit-tasks` gửi mảng staged tasks lên backend.
  - Backend ghi các bản ghi vào SQLite với `status: 'todo'`, liên kết đúng `project_id`, `phase_id`, `feature_id`.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Modal đóng lại, hiển thị thông báo thành công: *"Đã tạo thành công N tasks"*.
  - Cột **TODO** trên bảng Kanban xuất hiện đầy đủ các thẻ task vừa được phân rã kèm avatar bot phụ trách.

---

### TC-DECOMP-05: Tuân Thủ Ranh Giới Nghiêm Ngặt Của Bot (Strict Non-Goals Enforcement)
* **Mục tiêu:** Xác minh Chief of Staff không bao giờ gán việc viết mã tính năng cho QA Reviewer hay gán việc audit tài chính cho Developer.
* **Hình thức:** *Kiểm thử thuật toán qua API / Unit Test*
* **Lệnh kiểm tra backend:**
  ```bash
  pytest tests/test_chief_of_staff_orchestrator.py -k "test_chief_of_staff_strict_non_goal_enforcement"
  ```
* **Kết quả kỳ vọng:**
  - Test PASS 100%. Hàm `match_bot_for_task` phủ quyết (`veto: score = -999.0`) các bot nếu công việc vi phạm mục `non_goals` trong định nghĩa template.

---

## 10. MODULE 8: VÒNG LẶP PEER-REVIEW & CƠ CHẾ NGẮT MẠCH (STATE GRAPH & CIRCUIT BREAKER)

### TC-GRAPH-01: Vòng Lặp Peer-Review Thành Công (Happy Path)
* **Mục tiêu:** Kiểm tra chu trình cộng tác: `PLANNING` $\to$ `WORKING` $\to$ `PEER_REVIEW` $\to$ `AWAITING_APPROVAL` $\to$ `COMPLETED`.
* **Hình thức:** *Prompt-driven / Automation Check*
* **Lệnh kiểm tra:**
  ```bash
  pytest tests/test_team_collaboration_graph.py -k "test_team_graph_lifecycle_and_peer_review_loop"
  ```
* **Diễn giải luồng cho User tự quan sát:**
  1. Giai đoạn 1 (`PLANNING`): Chief of Staff duyệt kế hoạch $\to$ Chuyển sang `WORKING`.
  2. Giai đoạn 2 (`WORKING`): Senior Developer hoàn thành code diff $\to$ Gửi hành động `SUBMIT_FOR_REVIEW`.
  3. Giai đoạn 3 (`PEER_REVIEW`): QA Reviewer kiểm thử và xác nhận `REVIEW_PASSED`.
  4. Giai đoạn 4 (`AWAITING_APPROVAL`): Đặt cờ `is_gated = True` chờ người dùng duyệt.
  5. Giai đoạn 5 (`COMPLETED`): Người dùng bấm Phê duyệt $\to$ Hoàn tất nhiệm vụ.
* **Kết quả kỳ vọng:** Test pass 100%, trạng thái chuyển tiếp mượt mà đúng định nghĩa.

---

### TC-GRAPH-02: Vòng Lặp Sửa Lỗi Tự Động Khi QA Phát Hiện Lỗ Hổng (Loop Retry)
* **Mục tiêu:** Khi QA từ chối (`REVIEW_FAILED`), hệ thống tự quay lại `WORKING` để Senior Developer sửa mã mà không cần người dùng can thiệp thủ công.
* **Hình thức:** *Prompt-driven*
* **Prompt thực nghiệm:**
  > `@chief_of_staff Yêu cầu QA Reviewer kiểm tra kỹ lỗ hổng SQL Injection trong file auth.py. Nếu phát hiện thì yêu cầu Dev sửa lại ngay.`
* **Quá trình diễn ra:**
  - QA phát hiện câu truy vấn thô chưa tham số hóa $\to$ Phát hành `REVIEW_FAILED` kèm feedback: *"Phát hiện lỗi SQLi tại dòng 45"*.
  - Biến đếm vòng lặp tăng: `review_loop_count = 1`.
  - State Graph tự động chuyển trạng thái về `WORKING`.
  - Senior Developer tự động đọc feedback và tạo `diff_v2.patch` đã dùng parameterized query rồi gửi lại cho QA.
* **Kết quả kỳ vọng (User kiểm tra):**
  - Trên timeline hiển thị trọn vẹn cuộc đối thoại sửa lỗi giữa QA và Dev.
  - Tab **Code Diff** trên Canvas tự cập nhật phiên bản vá lỗi mới nhất.

---

### TC-GRAPH-03: Kích Hoạt Bộ Ngắt Mạch Khi Vượt Quá 3 Lần Thất Bại (Circuit Breaker Escalation)
* **Mục tiêu:** Đảm bảo hệ thống không lặp vô tận gây tốn chi phí token khi bot không thể tự giải quyết lỗi sau 3 vòng lặp.
* **Hình thức:** *Automated Verification / State Simulation*
* **Lệnh kiểm tra:**
  ```bash
  pytest tests/test_team_collaboration_graph.py -k "test_team_graph_circuit_breaker"
  ```
* **Quá trình xử lý:**
  - Lần 1: QA từ chối $\to$ `review_loop_count = 1`.
  - Lần 2: QA từ chối $\to$ `review_loop_count = 2`.
  - Lần 3: QA từ chối $\to$ Đạt ngưỡng `max_review_loops = 3`.
  - State Graph chuyển sang trạng thái: **`ESCALATED`**.
* **Kết quả kỳ vọng:**
  - Thuộc tính `state.stage == CollaborationStage.ESCALATED`.
  - Xuất hiện thông báo lỗi: *"Exceeded max review loops (3). Escalating to human operator."*
  - Hệ thống dừng lại và yêu cầu con người can thiệp trực tiếp qua thanh Conversational Steering Bar.

---

### TC-GRAPH-04: Xử Lý Xung Đột & Bế Tắc (Blocker Escalation)
* **Mục tiêu:** Khi một bot gặp vấn đề kỹ thuật không thể vượt qua (thiếu API key, mất kết nối mạng), bot có thể phát tín hiệu `BLOCKER`.
* **Hình thức:** *Prompt-driven*
* **Prompt kiểm tra:**
  > Nhập lệnh mô phỏng: `@senior_dev Báo cáo blocker nếu không có kết nối cơ sở dữ liệu.`
* **Kết quả kỳ vọng (User kiểm tra):**
  - Senior Developer phát tín hiệu `BLOCKER`.
  - Chief of Staff tiếp nhận và phát thông báo khẩn cấp lên kênh chung: *"Cảnh báo: Senior Developer đang bị chặn (Blocker). Đề nghị Human Operator hỗ trợ cấu hình biến môi trường DATABASE_URL."*

---

## 11. MODULE 9: CODING HARNESS & CÔ LẬP WORKSPACE 3-ZONE (FILE & GIT CONTAINMENT)

### TC-HARN-01: Kiểm Soát An Toàn Tuyệt Đối Đường Dẫn File (Path Traversal Protection)
* **Mục tiêu:** Đảm bảo không có bất kỳ bot nào có thể ghi file hoặc đọc trộm file ra ngoài thư mục `workspaces/{crew_id}/` (chống lỗ hổng `../../etc/passwd`).
* **Hình thức:** *API Security Test*
* **Lệnh kiểm tra backend:**
  ```bash
  pytest tests/test_coding_harness_bridge.py
  pytest tests/test_workspace_harness.py
  ```
* **Kết quả kỳ vọng:**
  - Nếu cố tình truyền `crew_id: "../../../etc"` hoặc `artifact_type: "../../passwords"`, hàm ném lỗi `ValueError: Access Denied: Path traversal detected`.
  - Không một thao tác nào được phép thoát khỏi cây thư mục an toàn của dự án.

---

### TC-HARN-02: Cấu Trúc Giam Giữ Workspace 3-Zone Của Crew
* **Mục tiêu:** Kiểm tra xem mỗi Crew có được cấp phát đầy đủ các phân vùng tiêu chuẩn hay không.
* **Hình thức:** *Kiểm tra hệ thống tệp cục bộ (Filesystem Check)*
* **Các bước thực hiện:**
  1. Mở Terminal và kiểm tra thư mục:
     ```bash
     ls -la /Users/dmhoang/.gemini/antigravity/scratch/agent-os/workspaces/crew_default/
     ```
* **Kết quả kỳ vọng (Pass Criteria):**
  - Tồn tại các thư mục:
    1. **`repo/`**: Chứa mã nguồn Git của dự án làm việc.
    2. **`shared/`**: Chứa các file trạng thái chia sẻ chung (`specs.md`, `checkpoints.json`).
    3. **`artifacts/`**: Chứa các sản phẩm đầu ra đã hoàn thành (`diff.patch`, `reconciliation.csv`).
    4. **`goals/{goal_id}/`**: Thư mục cách ly dành riêng cho từng mục tiêu cụ thể.

---

### TC-HARN-03: Kiểm Tra Lệnh Git Status Qua Coding Harness Bridge
* **Mục tiêu:** Đảm bảo hệ thống lấy đúng trạng thái Git của kho mã nguồn trong Crew.
* **Hình thức:** *API / CLI Verification*
* **Lệnh kiểm tra:**
  ```bash
  pytest tests/test_coding_harness_bridge.py -k "test_get_git_status"
  ```
* **Kết quả kỳ vọng:**
  - Trả về đúng dictionary: `{"is_git_repo": True, "branch": "...", "is_clean": bool, "modified_files": [...], "untracked_files": [...]}`.
  - Phản ánh chính xác trên Tab **Git Workspace** của Canvas.

---

### TC-HARN-04: Thử Nghiệm Tự Động Tạo Commit Với Metadata Tác Nhân
* **Mục tiêu:** Kiểm tra khả năng tự động gom các thay đổi và commit với tên tác giả rõ ràng.
* **Hình thức:** *API / Unit Test*
* **Lệnh kiểm tra:**
  ```bash
  pytest tests/test_coding_harness_bridge.py -k "test_commit_changes"
  ```
* **Kết quả kỳ vọng:**
  - Hàm `commit_changes(crew_id, message, author="Agent-OS Senior Developer")` thực hiện `git add .` và `git commit -m ...`.
  - Commit log trong repo ghi nhận đúng tên tác giả bot, không làm hỏng git tree.

---

## 12. MODULE 10: KỊCH BẢN THỰC CHIẾN END-TO-END TOÀN DIỆN (E2E WALKTHROUGH SCENARIOS)

---

### KỊCH BẢN E2E 1: TRIỂN KHAI TÍNH NĂNG RATE LIMITING CHO API AUTHENTICATION
* **Mục đích:** Kiểm nghiệm toàn diện sự phối hợp giữa Chief of Staff, Senior Developer, QA Reviewer và Người dùng.
* **Thời gian ước tính:** 5 – 7 phút.

#### Các bước thực hiện tuần tự:
1. **Bước 1 — Khởi Động Không Gian:**
   - Vào Sidebar $\to$ Bấm **"Team Workspace"**.
   - Xác nhận Dropdown đang chọn **"Core Architecture Squad"** và đèn **"A2A ACTIVE"** đang sáng.
2. **Bước 2 — Người Dùng Ra Lệnh Cấp Cao (High-level Objective):**
   - Nhập prompt sau vào ô chat:
     > `@chief_of_staff Chúng ta cần triển khai tính năng Rate Limiting (tối đa 5 requests/phút) cho endpoint /api/auth/login để chống brute-force. Cả team hãy phối hợp thực hiện giúp tôi.`
   - Bấm **Gửi**.
3. **Bước 3 — Đối Soát Phản Ứng Của Chief of Staff:**
   - Chief of Staff phản hồi, phân tích yêu cầu thành 3 giai đoạn:
     1. Giao Senior Developer soạn thảo `specs.md` (thuật toán Token Bucket, lưu Redis/Memory).
     2. Giao Senior Developer viết mã FastAPI middleware và diff.
     3. Giao QA Reviewer audit và viết test suite.
4. **Bước 4 — Kiểm Tra Tab Canvas:**
   - Chuyển sang tab **Spec Sheet** bên phải $\to$ Đọc tài liệu đặc tả kiến trúc vừa được tạo.
   - Bấm **"Sao chép Spec"** để kiểm tra clipboard.
5. **Bước 5 — Senior Developer Bàn Giao Mã Nguồn & QA Audit:**
   - Senior Developer thông báo đã hoàn tất code và ping `@qa_security_reviewer`.
   - Chuyển sang tab **Code Diff** $\to$ Quan sát các dòng mã xanh/đỏ chuẩn GitHub PR.
   - Chuyển sang tab **QA & Security** $\to$ Kiểm tra báo cáo audit: Không có lỗ hổng bypass IP, kiểm thử pass.
6. **Bước 6 — Xử Lý Thẻ Phê Duyệt (Human-in-the-Loop):**
   - Trên dòng chat xuất hiện Thẻ Duyệt: **"Yêu Cầu Duyệt Hành Động: COMMIT_AND_MERGE"**.
   - Nhập ghi chú: *"Phê duyệt triển khai vào main"*.
   - Bấm nút xanh **[✓ Phê duyệt]**.
7. **Bước 7 — Hoàn Tất & Xác Nhận:**
   - Chief of Staff thông báo tính năng đã được hoàn thành 100% và hợp nhất vào Git.
   - Tab **Git Workspace** hiển thị `Clean Working Tree`.

---

### KỊCH BẢN E2E 2: ĐIỀU HƯỚNG BẺ HƯỚNG MỤC TIÊU (MID-EXECUTION PIVOT)
* **Mục đích:** Kiểm tra khả năng xử lý linh hoạt khi người dùng can thiệp thay đổi công nghệ giữa chừng.
* **Thời gian ước tính:** 3 – 5 phút.

#### Các bước thực hiện tuần tự:
1. **Bước 1 — Phát Lệnh Ban Đầu:**
   - Nhập: `@chief_of_staff Hãy yêu cầu Senior Developer viết module lưu trữ file tải lên bằng Local Disk Storage.`
   - Bấm Gửi $\to$ Senior Developer bắt đầu soạn thảo `specs.md` dùng thư mục cục bộ `uploads/`.
2. **Bước 2 — Người Dùng Can Thiệp Đổi Hướng (Pivot):**
   - Khi bot đang chuẩn bị viết code, người dùng bấm chip **"Đổi kiến trúc"** hoặc nhập:
     > `Actually, switch to Cloudflare R2 / AWS S3 storage instead of Local Disk`
   - Bấm Gửi.
3. **Bước 3 — Quan Sát Phản Ứng Của Toàn Đội:**
   - Chief of Staff lập tức nhận diện `PIVOT Intent`.
   - Chief of Staff ra lệnh: *"Dừng luồng Local Disk. Senior Developer hãy chuyển đổi sang dùng AWS S3 SDK (boto3)."*
   - Senior Developer phản hồi xác nhận và cập nhật lại `specs.md`.
4. **Bước 4 — Kiểm Tra Kết Quả:**
   - Nhấp vào tab **Spec Sheet** trên Canvas.
   - Xác nhận tài liệu đã đổi sang cấu hình S3 Bucket, Endpoint URL, Access Key ID thay vì đường dẫn thư mục cục bộ.

---

### KỊCH BẢN E2E 3: TẠO ĐỘI NGŨ BẰNG PROMPT TỰ DO & THỰC THI MỤC TIÊU MỚI
* **Mục đích:** Kiểm tra toàn bộ luồng tạo squad mới từ Markdown/Prompt tự do, tự động cấu hình các bots, tạo mục tiêu đầu tiên và chạy phối hợp.
* **Thời gian ước tính:** 6 – 8 phút.

#### Các bước thực hiện tuần tự:
1. **Bước 1 — Mở Tab 2 Trong Modal Tạo Crew:**
   - Nhấp **"+ Tạo Đội Ngũ Mới"** $\to$ Chọn **Tab 2: "Mô tả Tự do (Prompt / Markdown)"**.
2. **Bước 2 — Nhập Đặc Tả Squad Bằng Markdown:**
   - Nhập prompt:
     ```markdown
     # Fintech Anti-Fraud Squad

     Create a new Bot called "Transaction Monitor".
     Its one job: Phân tích luồng giao dịch ngân hàng theo thời gian thực để phát hiện mẫu gian lận.
     Description: Soát xét giao dịch bất thường; không tự ý khóa tài khoản khách hàng khi chưa duyệt.
     Access: read_file, write_file, terminal.
     Approval rule: Luôn yêu cầu con người phê duyệt trước khi gửi cảnh báo phong tỏa.
     Remember: Chú ý các giao dịch vượt 100 triệu VNĐ vào khung giờ 23h - 5h sáng.

     Create a new Bot called "Risk Assessor".
     Its one job: Chấm điểm rủi ro gian lận (Fraud Score 0-100) và lập báo cáo scorecard.json.
     Description: Đánh giá hồ sơ rủi ro; phối hợp chặt chẽ với Monitor bot.
     Access: read_file, write_file.
     Approval rule: Luôn hỏi trước khi xuất báo cáo.
     ```
3. **Bước 3 — Phân Tích & Xác Nhận Preview:**
   - Nhấp **"⚡ Phân Tích & Trích Xuất Đội Ngũ"**.
   - Kiểm tra Squad Card hiển thị domain `FINANCE_ACCOUNTING` và 2 Bot Cards (`Transaction Monitor` & `Risk Assessor`).
4. **Bước 4 — Khởi Tạo Đội Ngũ:**
   - Nhấp **"🚀 Khởi Tạo Đội Ngũ (2 Bots)"**.
   - Quan sát hệ thống tự tạo bot, tạo crew, gán thành viên và chuyển sang War Room mới.
5. **Bước 5 — Ra Lệnh Thực Thi Mục Tiêu:**
   - Gửi lệnh:
     > `@chief_of_staff Phân tích tập dữ liệu giao dịch mẫu và yêu cầu Risk Assessor lập scorecard.json cho 3 giao dịch nghi vấn.`
6. **Bước 6 — Kiểm Tra Kết Quả:**
   - Tab **Scorecard** trên Canvas tự động hiển thị ma trận điểm rủi ro gian lận.
   - Thẻ phê duyệt cảnh báo phong tỏa xuất hiện trên timeline yêu cầu Human Operator duyệt.

---

## 13. MODULE 11: BỘ TEST CASES NGHIỆP VỤ THEO 14 MÔ HÌNH DOANH NGHIỆP & NGÀNH NGHỀ (14 ENTERPRISE MODELS & JOB TYPES)

Phân vùng này kiểm thử năng lực thực thi Zero-Mock, phân rã mục tiêu tự động và hiển thị trên Adaptive War Room Canvas đối với 14 mô hình kinh doanh và dạng công việc thực tế trong doanh nghiệp:

### TC-ENT-01: [Kế Toán & Quản Trị Doanh Thu] Doanh Nghiệp SaaS B2B — Đối Soát Doanh Thu Định Kỳ (MRR/ARR)
* **Mô hình doanh nghiệp:** Doanh nghiệp Công nghệ SaaS / B2B Subscription Enterprise.
* **Dạng công việc:** Kế toán doanh thu, đối soát thanh toán định kỳ qua cổng thanh toán và phát hiện nợ quá hạn.
* **Mục tiêu:** Xác minh Chief of Staff (`FINANCE_ACCOUNTING`) điều phối `@accountant` tạo bảng kê `reconciliation.csv` phân tích doanh thu đăng ký hàng tháng và `@tax_auditor` kiểm toán đối soát.
* **Hình thức:** *Prompt-driven qua A2A Message Bus*
* **Prompt kiểm thử:**
  > `@chief_of_staff Hãy lập kế hoạch và chỉ đạo kế toán đối soát doanh thu subscription tháng 10 cho 5 khách hàng Enterprise (Vingroup, FPT, Viettel, Techcombank, VPBank). Phân loại rõ MRR, số tiền thanh toán thực tế và chênh lệch nợ quá hạn.`
* **Luồng xử lý hệ thống:**
  1. Chief of Staff nhận diện domain `FINANCE_ACCOUNTING`, kích hoạt phân rã `ExecutiveDecomposition`.
  2. Giao việc cho chuyên viên kế toán (`@accountant`) lập artifact `reconciliation.csv`.
  3. Chuyên viên kế toán chạy công cụ xử lý bảng tính và xuất file CSV so khớp vào `workspaces/{crew_id}/goals/{goal_id}/reconciliation.csv`.
  4. Thuế & Kiểm toán (`@tax_auditor`) chạy vòng lặp Closed-Loop Peer Review đánh giá và xuất `review_report.md`.
* **Kết quả kỳ vọng (User kiểm tra Canvas):**
  - Tab **Spreadsheet / Đối Soát Công Nợ** hiển thị lưới dữ liệu gồm 5 hàng với các cột: `Mã KH`, `Tên Doanh Nghiệp`, `Gói Subscription`, `MRR Phải Thu`, `Thực Nhận`, `Chênh Lệch`.
  - Không có cảnh báo CSV Formula Injection; nút "Tải xuống tệp CSV" xuất file an toàn.
  - Tab **Kiểm Toán & Thuế** hiển thị kết luận thẩm định `PASSED` từ Tax Auditor.

---

### TC-ENT-02: [Kế Toán Kho & Giá Vốn] Chuỗi Bán Lẻ & E-Commerce FMCG — Cân Đối Nhập Xuất Tồn & COGS
* **Mô hình doanh nghiệp:** Chuỗi phân phối bán lẻ / Sàn thương mại điện tử (E-Commerce & Retail Supply Chain).
* **Dạng công việc:** Kế toán kho & giá vốn hàng bán, so khớp hóa đơn nhà cung cấp với phiếu nhập kho ERP.
* **Mục tiêu:** Kiểm tra khả năng phát hiện thất thoát hàng tồn kho và tính toán giá vốn hàng bán (COGS) tự động.
* **Hình thức:** *Prompt-driven qua A2A Message Bus*
* **Prompt kiểm thử:**
  > `@chief_of_staff Đối soát bảng kê nhập xuất tồn kho hàng điện máy tháng này giữa hóa đơn nhà cung cấp LG Electronics, Samsung Vina và tồn kho thực tế. Lập bảng reconciliation.csv chỉ rõ các mã hàng bị lệch tồn kho.`
* **Luồng xử lý hệ thống:**
  1. CoS bóc tách hợp đồng công việc chỉ định `@accountant` trích xuất số liệu ERP và hóa đơn VAT.
  2. `@accountant` gọi tool `parse_reconciliation_csv` xử lý dữ liệu và lưu kết quả vào không gian tệp giam giữ.
  3. Kích hoạt `@tax_auditor` rà soát rủi ro truy thu thuế giá trị gia tăng đầu vào.
* **Kết quả kỳ vọng (User kiểm tra Canvas):**
  - Canvas Spreadsheet hiển thị đúng các dòng sản phẩm, cột số lượng chứng từ vs số lượng thực tế.
  - Các dòng có chênh lệch âm (thiếu hàng) được highlight rõ ràng kèm ghi chú nguyên nhân.

---

### TC-ENT-03: [Nhân Sự & Đánh Giá Năng Lực] Tập Đoàn Sản Xuất & Công Nghiệp — Ma Trận Phỏng Vấn & Scorecard
* **Mô hình doanh nghiệp:** Tập đoàn sản xuất cơ khí chính xác & tự động hóa công nghiệp.
* **Dạng công việc:** Đánh giá ứng viên kỹ thuật cao, lập bảng ma trận điểm năng lực 5 trụ cột (Chuyên môn, An toàn lao động, Quản lý Lean, Ngoại ngữ, Văn hóa doanh nghiệp).
* **Mục tiêu:** Xác minh bot `@recruiter` xây dựng bảng chấm điểm ứng viên `scorecard.json` theo đúng định dạng chuẩn xác thực Pydantic.
* **Hình thức:** *Prompt-driven qua A2A Message Bus*
* **Prompt kiểm thử:**
  > `@chief_of_staff Tuyển dụng vị trí Quản Đốc Phân Xưởng Sản Xuất (Plant Manager). Hãy đánh giá 3 ứng viên hàng đầu: Nguyễn Văn Hùng, Trần Đình Trọng, Lê Bảo Anh trên thang điểm 100 và lập bảng scorecard.json.`
* **Luồng xử lý hệ thống:**
  1. CoS chuyển domain sang `HR_RECRUITMENT`, thiết lập tiêu chí đánh giá trong `specs.md`.
  2. `@recruiter` gọi hàm tính toán `calculate_candidate_scorecard` cho từng ứng viên.
  3. Xuất file `scorecard.json` vào workspace goal directory.
  4. Cán bộ giám sát tuyển dụng (`@talent_evaluator`) thực hiện Peer Review xác nhận xếp hạng.
* **Kết quả kỳ vọng (User kiểm tra Canvas):**
  - Tab **Bảng Điểm Ứng Viên** hiển thị Widget ma trận chấm điểm trực quan (radar/progress bars hoặc breakdown từng tiêu chí).
  - Điểm tổng của 3 ứng viên được tính toán không sai lệch số học.

---

### TC-ENT-04: [Headhunting & Tuyển Dụng Agency] Công Ty Tư Vấn Nhân Sự — Vận Hành Phễu Tuyển Dụng Kanban
* **Mô hình doanh nghiệp:** Executive Search & Headhunting Agency.
* **Dạng công việc:** Quản lý phễu ứng viên cấp cao (C-Level / Director), chuyển giao hồ sơ qua các vòng phỏng vấn.
* **Mục tiêu:** Xác minh tính năng phản ứng nhanh (Reactive State Synchronization) của `PipelineKanbanWidget` khi bot đẩy danh sách ứng viên mới vào `pipeline.json`.
* **Hình thức:** *Thao tác tương tác Kanban UI & A2A Event Stream*
* **Prompt kiểm thử:**
  > `@chief_of_staff Khởi động chiến dịch săn nhân tài vị trí Chief Technology Officer (CTO) cho khách hàng FinTech. Hãy phân rã 5 ứng viên tiềm năng vào các giai đoạn phễu: applied, screening, interview, offer, hired trong pipeline.json.`
* **Luồng xử lý hệ thống:**
  1. Chuyên viên nhân sự phân tích CV và lưu mảng JSON thẻ ứng viên vào `pipeline.json`.
  2. Server phát sự kiện A2A Message qua Server-Sent Events (SSE).
  3. `PipelineKanbanWidget.tsx` kích hoạt hook `useEffect([content])` cập nhật tức thời các thẻ trên 5 cột Kanban mà không cần người dùng tải lại trang.
* **Kết quả kỳ vọng (User kiểm tra Canvas):**
  - Bảng Kanban tự động render 5 thẻ ứng viên trên các cột: `Ứng tuyển mới`, `Sơ loại CV`, `Phỏng vấn`, `Gửi Offer`, `Đã tuyển dụng`.
  - Nút chuyển trạng thái `[>]` trên thẻ hoạt động mượt mà, cập nhật trạng thái ngay lập tức.

---

### TC-ENT-05: [Kinh Doanh B2B & Quản Trị Pipeline] Doanh Nghiệp Công Nghệ & Tích Hợp Hệ Thống — Deals Pipeline
* **Mô hình doanh nghiệp:** System Integrator (SI) & Doanh nghiệp phân phối giải pháp CNTT B2B.
* **Dạng công việc:** Quản lý cơ hội kinh doanh (B2B Deals Funnel), phát hiện cơ hội bị đình trệ tại bước gửi đề xuất.
* **Mục tiêu:** Kiểm tra tính năng lọc, tìm kiếm và phân loại giá trị hợp đồng B2B trên bảng Kanban Deals.
* **Hình thức:** *Prompt-driven & Tương tác UI*
* **Prompt kiểm thử:**
  > `@chief_of_staff Cập nhật phễu bán hàng quý 4 cho đội ngũ kinh doanh giải pháp Cloud ERP. Đưa 4 dự án lớn (Viettel Solutions 620tr, Techcombank 1.2 tỷ, Vingroup 850tr, FPT 450tr) vào pipeline.json theo đúng các giai đoạn bán hàng.`
* **Luồng xử lý hệ thống:**
  1. CoS gán domain `SALES_OUTBOUND`.
  2. `@sales_rep` tạo dữ liệu cơ hội kinh doanh kèm giá trị hợp đồng (VND) và thông tin liên hệ procurement.
  3. Peer-Review do Giám Đốc Kinh Doanh (`@sales_director`) thẩm định tính khả thi của thỏa thuận.
* **Kết quả kỳ vọng (User kiểm tra Canvas):**
  - Tab **Phễu Bán Hàng (Deals)** hiển thị đầy đủ 4 deals với tổng giá trị hơn 3 tỷ VNĐ.
  - Các badge giá trị hợp đồng định dạng tiền tệ rõ ràng, dễ đọc.

---

### TC-ENT-06: [Đấu Thầu & Báo Giá Doanh Nghiệp] Nhà Cung Cấp Giải Pháp AI Enterprise — Bảng Đề Xuất Báo Giá
* **Mô hình doanh nghiệp:** Doanh nghiệp cung cấp nền tảng AI & Chuyển đổi số doanh nghiệp lớn.
* **Dạng công việc:** Xây dựng bảng dự toán chi phí triển khai, chính sách chiết khấu volume và điều khoản thanh toán.
* **Mục tiêu:** Đảm bảo công cụ `calculate_quotation_pricing` tính toán chính xác giá gốc, tỷ lệ chiết khấu, VAT 10% và tổng thanh toán trong `quotation_proposal.md`.
* **Hình thức:** *Prompt-driven qua A2A Message Bus*
* **Prompt kiểm thử:**
  > `@chief_of_staff Lập bảng báo giá chi tiết (quotation_proposal.md) cho gói AI Multi-Agent Enterprise gồm: 20 Agent Licenses (đơn giá 15.000.000₫/năm), 1 gói Setup hạ tầng Dedicated (50.000.000₫) và SLA 24/7 (30.000.000₫). Áp dụng chiết khấu khách hàng thân thiết 10%.`
* **Luồng xử lý hệ thống:**
  1. `@sales_rep` tính toán chi tiết:
     - Tổng thô: $(20 \times 15.000.000) + 50.000.000 + 30.000.000 = 380.000.000₫$
     - Chiết khấu 10%: $-38.000.000₫ \implies$ Sau chiết khấu: $342.000.000₫$
     - Thuế GTGT 10%: $+34.200.000₫ \implies$ Tổng cộng: $376.200.000₫$
  2. Xuất tài liệu đặc tả báo giá chuyên nghiệp vào `quotation_proposal.md`.
* **Kết quả kỳ vọng (User kiểm tra Canvas):**
  - Tab **Bảng Báo Giá Chi Tiết** hiển thị tài liệu định dạng Markdown chỉn chu, bảng biểu chi tiết, số học chính xác 100%.

---

### TC-ENT-07: [Xuất Bản & Giáo Dục] Viện Nghiên Cứu & Nhà Xuất Bản Tri Thức — Soạn Thảo Đề Cương & Bản Thảo Sách
* **Mô hình doanh nghiệp:** Nhà xuất bản học thuật / Tổ chức đào tạo trực tuyến (Digital Publishing House).
* **Dạng công việc:** Thiết kế đề cương sách 10 chương, chấp bút bản thảo chuyên khảo chất lượng cao.
* **Mục tiêu:** Xác minh bot `@book_author` tiếp nhận chỉ đạo từ CoS và viết hoàn chỉnh nội dung chương sách vào `draft.md`.
* **Hình thức:** *Prompt-driven qua A2A Message Bus*
* **Prompt kiểm thử:**
  > `@chief_of_staff Khởi động dự án viết sách chuyên khảo 'Kiến Trúc Multi-Agent Cho Doanh Nghiệp Tương Lai'. Hãy chỉ đạo tác giả viết chi tiết Chương 1: 'Cuộc cách mạng Tác tử tự chủ và sự thoái trào của Chatbot truyền thống' vào draft.md với dung lượng tối thiểu 800 từ.`
* **Luồng xử lý hệ thống:**
  1. CoS gán domain `WRITING_STUDIO`, lưu dàn ý 10 chương vào `specs.md`.
  2. Tác giả (`@book_author`) viết nội dung chương 1 sâu sắc, chuẩn văn phong học thuật, chia đề mục rõ ràng và lưu vào `draft.md`.
  3. Biên tập viên trưởng (`@editor_reviewer`) kiểm tra tính nhất quán văn phong và chấm điểm sát hạch xuất bản.
* **Kết quả kỳ vọng (User kiểm tra Canvas):**
  - Tab **Bản Thảo Chương Sách** hiển thị đầy đủ văn bản chương 1 với định dạng tiêu đề, danh sách, trích dẫn chuyên nghiệp.
  - Bộ đếm từ và thống kê đoạn văn hoạt động trơn tru.

---

### TC-ENT-08: [Biên Tập & Kiểm Định Ngữ Nghĩa] Cơ Quan Báo Chí & Tòa Soạn Số — Sát Hạch Bản Thảo Độc Lập
* **Mô hình doanh nghiệp:** Tòa soạn báo chí điện tử / Agency sản xuất nội dung quy mô lớn.
* **Dạng công việc:** Biên tập nội dung, kiểm tra tính xác thực, đo lường độ mạch lạc và xuất báo cáo phản biện.
* **Mục tiêu:** Kiểm tra vòng lặp Closed-Loop Peer Review sử dụng Pydantic structured output cho ra kết luận chấm điểm (`score / 10`) và danh mục khuyến nghị chỉnh sửa.
* **Hình thức:** *Prompt-driven & Đối soát Artifact*
* **Prompt kiểm thử:**
  > `@editor_reviewer Hãy thực hiện thẩm định và sát hạch độc lập bản thảo Chương 1 vừa viết. Đánh giá độ chặt chẽ của luận điểm, tính hấp dẫn và xuất báo cáo thẩm định review_report.md với điểm số cụ thể.`
* **Luồng xử lý hệ thống:**
  1. Hệ thống nạp nội dung `draft.md` làm ngữ cảnh đầu vào cho LLM với prompt của Biên tập viên trưởng.
  2. Sử dụng `ReviewVerdict` structured output trích xuất: `verdict: "PASSED"`, `score: 8.8`, kèm phân tích ưu nhược điểm.
  3. Ghi báo cáo vào `review_report.md` và bắn thông báo lên dòng chat.
* **Kết quả kỳ vọng (User kiểm tra Canvas):**
  - Tab **Biên Tập & Sát Hạch** hiển thị báo cáo có cấu trúc phân minh: Điểm đánh giá, Kết luận, Điểm mạnh và Điểm cần hoàn thiện.

---

### TC-ENT-09: [Dự Án Mở Rộng Liên Phòng Ban] Tập Đoàn Đa Ngành — Phối Hợp Kế Toán + Kinh Doanh + Kỹ Thuật
* **Mô hình doanh nghiệp:** Tập đoàn Holding đa ngành (Bán lẻ + Công nghệ + Dịch vụ).
* **Dạng công việc:** Điều hành chiến dịch chuyển đổi số toàn diện: CoS phân công đồng thời Kế toán (dự toán chi phí), Kinh doanh (phân khúc thị trường) và Kỹ thuật (đặc tả kiến trúc).
* **Mục tiêu:** Kiểm tra khả năng Chief of Staff phân rã đa nhiệm vụ (`tasks` mảng nhiều phần tử) và ánh xạ đúng từng chỉ đạo cho từng bot chuyên gia.
* **Hình thức:** *Prompt-driven quy mô lớn qua A2A Message Bus*
* **Prompt kiểm thử:**
  > `@chief_of_staff Chúng ta chuẩn bị ra mắt nền tảng thương mại điện tử B2B thế hệ mới. Hãy phân rã công việc cho toàn đội: (1) @accountant dự toán ngân sách hạ tầng vào reconciliation.csv, (2) @sales_rep lập danh sách 5 đối tác thí điểm vào pipeline.json, (3) @senior_developer viết đặc tả kết nối API vào specs.md.`
* **Luồng xử lý hệ thống:**
  1. CoS tạo `ExecutiveDecomposition` với 3 `DelegatedTaskContract` riêng biệt.
  2. Orchestrator Service điều phối tuần tự 3 bot chuyên gia, mỗi bot nhận đúng chỉ đạo và ghi đúng artifact tương ứng mà không bị ghi đè lẫn nhau.
  3. Cả 3 artifacts được bảo vệ giam giữ tuyệt đối trong thư mục của Crew.
* **Kết quả kỳ vọng (User kiểm tra Canvas):**
  - Người dùng có thể chuyển đổi qua lại giữa các tab Canvas và thấy đầy đủ cả 3 sản phẩm: Bảng dự toán, Phễu đối tác và Đặc tả kỹ thuật.

---

### TC-ENT-10: [Chuyển Đổi Mô Hình Nhanh] Doanh Nghiệp Khởi Nghiệp Lean Startup — Dynamic Domain Pivot
* **Mô hình doanh nghiệp:** Startup công nghệ chuyển đổi trọng tâm từ B2C sang B2B Enterprise.
* **Dạng công việc:** Tái cấu trúc không gian War Room giữa chừng (Mid-flight Reconfiguration).
* **Mục tiêu:** Xác minh hệ thống cho phép cập nhật `domain_type` của Crew/Goal mà không làm gián đoạn lịch sử tin nhắn hay gây lỗi màn hình.
* **Hình thức:** *Thao tác API + Kiểm tra phản ứng UI*
* **Các bước thực hiện:**
  1. Khởi tạo Crew ban đầu với domain `WRITING_STUDIO`.
  2. Gửi một số tin nhắn bàn thảo nội dung.
  3. Chuyển đổi mục tiêu sang `SALES_OUTBOUND` bằng cách tạo Goal mới hoặc cập nhật metadata của Crew.
  4. Quan sát các tab trên Adaptive War Room Canvas.
* **Kết quả kỳ vọng (Pass Criteria):**
  - Hệ thống tự động chuyển đổi cấu hình Blueprint từ `WRITING_STUDIO` sang `SALES_OUTBOUND`.
  - Lịch sử trò chuyện A2A trước đó vẫn được giữ nguyên 100%.
  - Widget trên Canvas chuyển đổi mượt mà sang Kanban và Bảng báo giá.

---

### TC-ENT-11: [Chăm Sóc Khách Hàng & Chống Rời Bỏ] Customer Success & Churn Sentinel
* **Mô hình doanh nghiệp:** Doanh nghiệp dịch vụ trực tuyến / Nền tảng Subscription B2C & B2B.
* **Dạng công việc:** Theo dõi hành vi khách hàng có dấu hiệu giảm tần suất sử dụng, tự động cảnh báo nguy cơ rời bỏ (Churn Risk) và đề xuất kịch bản giữ chân.
* **Mục tiêu:** Xác minh bot `@support_bot` phân tích log khiếu nại, tính toán tỷ lệ rủi ro và xuất `churn_matrix.json`.
* **Hình thức:** *Prompt-driven*
* **Prompt kiểm thử:**
  > `@chief_of_staff Phân tích 10 tài khoản khách hàng doanh nghiệp có NPS dưới 6 điểm tháng này. Chỉ đạo Customer Success Bot lập ma trận rủi ro rời bỏ và đề xuất gói quà tặng tái kích hoạt.`
* **Kết quả kỳ vọng (Pass Criteria):**
  - Canvas hiển thị bảng phân loại khách hàng theo mức độ rủi ro (Cao / Trung bình / Thấp).
  - Đề xuất kịch bản tương tác cá nhân hóa cho từng khách hàng.

---

### TC-ENT-12: [Mua Hàng & Đàm Phán Nhà Cung Cấp] Procurement & Vendor Sourcing
* **Mô hình doanh nghiệp:** Tập đoàn phân phối và thương mại quốc tế.
* **Dạng công việc:** So sánh giá chào thầu của 3 nhà cung cấp thiết bị mạng (Cisco, Huawei, Aruba) trên cùng một cấu hình kỹ thuật.
* **Mục tiêu:** Xác minh bot mua hàng (`@procurement_bot`) tạo bảng so sánh tổng chi phí sở hữu (TCO - 3 năm) vào `vendor_comparison.md`.
* **Hình thức:** *Prompt-driven*
* **Prompt kiểm thử:**
  > `@chief_of_staff Lập bảng so sánh chào thầu gói thiết bị Switch mạng Core giữa 3 nhà cung cấp: Cisco Catalyst (45.000$), Huawei CloudEngine (32.000$) và Aruba CX (38.000$) bao gồm bảo hành 3 năm và chi phí bảo trì. Đề xuất lựa chọn tối ưu TCO.`
* **Kết quả kỳ vọng (Pass Criteria):**
  - Tab đặc tả hiển thị bảng đối chiếu đa chiều: Giá thiết bị, Chi phí bảo trì năm, Tiêu thụ điện năng và Điểm đánh giá độ tin cậy.

---

### TC-ENT-13: [Thu Hồi Công Nợ & Quản Lý Rủi Ro Tín Dụng] Credit Risk & Debt Recovery
* **Mô hình doanh nghiệp:** Ngân hàng số & Công ty Tài chính Tiêu dùng (FinTech Lending).
* **Dạng công việc:** Phân loại nợ quá hạn theo nhóm (Nhóm 1 đến Nhóm 5) và soạn thảo thư nhắc nợ chuẩn pháp lý.
* **Mục tiêu:** Xác minh `@credit_auditor` bóc tách danh sách nợ quá hạn và gán đúng kịch bản nhắc nợ theo số ngày chậm trả (DPD).
* **Hình thức:** *Prompt-driven*
* **Prompt kiểm thử:**
  > `@chief_of_staff Phân loại danh sách 5 hợp đồng vay trả góp có DPD từ 15 đến 60 ngày. Soạn thảo thông báo nhắc nợ đợt 2 cho khách hàng có DPD > 30 ngày đảm bảo tuân thủ quy định pháp luật tài chính.`
* **Kết quả kỳ vọng (Pass Criteria):**
  - Canvas hiển thị bảng phân bổ nợ xấu theo từng nhóm tuổi nợ.
  - Văn bản thư nhắc nợ chuẩn mực pháp lý, không vi phạm các điều khoản quấy rối.

---

### TC-ENT-14: [Vận Hành Nội Bộ, IT Helpdesk & Onboarding] Internal Ops & IT Squad
* **Mô hình doanh nghiệp:** Doanh nghiệp quy mô từ 200+ nhân sự với quy trình onboarding nhân sự mới.
* **Dạng công việc:** Tự động tạo checklist cấp phát tài khoản (Google Workspace, Slack, Jira, GitHub) và thiết bị phần cứng cho nhân viên mới.
* **Mục tiêu:** Xác minh `@it_support_bot` sinh checklist `onboarding_checklist.md` và kiểm tra quyền truy cập theo vai trò.
* **Hình thức:** *Prompt-driven*
* **Prompt kiểm thử:**
  > `@chief_of_staff Tiếp nhận nhân sự mới: Trần Minh Quân - Vị trí: Senior DevOps Engineer. Hãy lập checklist cấp phát tài nguyên IT, quyền truy cập cụm AWS EKS Staging và chính sách bảo mật máy trạm.`
* **Kết quả kỳ vọng (Pass Criteria):**
  - Canvas hiển thị bảng Checklist các đầu việc IT, người phê duyệt và trạng thái cấp quyền (Pending / Granted).

---

## 14. MODULE 12: BẢNG TỔNG HỢP TIÊU CHÍ NGHIỆM THU NHANH (MASTER ACCEPTANCE CHECKLIST)

Bảng này dành cho Ban Giám Đốc, Trưởng Dự Án hoặc Đội Ngũ QA đánh dấu nhanh khi nghiệm thu tổng thể hệ thống Team Workspace:

| STT | Hạng Mục Kiểm Tra Cốt Lõi | Tiêu Chuẩn Nghiệm Thu | Trạng Thái | Người Duyệt | Ghi Chú |
| :---: | :--- | :--- | :---: | :---: | :--- |
| **1** | **Khởi Tạo Không Gian Team** | Nút "Team Workspace" mở giao diện Dual-Pane mượt mà, không giật lag | [ ] PASS / FAIL | | |
| **2** | **Tự Động Tạo Crew Mặc Định** | Tự sinh `crew_default` khi DB rỗng, subbar hiển thị CoS Alex | [ ] PASS / FAIL | | |
| **3** | **Maximized Create Crew Modal** | Modal mở rộng đạt `1260px x 880px`, chia 2 tab rõ ràng | [ ] PASS / FAIL | | |
| **4** | **Tạo Crew Qua Presets (Tab 1)** | Chọn 1 trong 5 domain presets, tùy chỉnh bots, tạo thành công | [ ] PASS / FAIL | | |
| **5** | **Tạo Bot Inline Trong Modal** | Nút "+ Tạo Bot mới" lưu thành công vào `/employees` và tự tích chọn | [ ] PASS / FAIL | | |
| **6** | **Snippet Buttons (Tab 2)** | Chèn nhanh "📋 Mẫu Bot chuẩn", "👥 Mẫu Đội ngũ ví dụ", nút "🧹 Xóa" | [ ] PASS / FAIL | | |
| **7** | **Trích Xuất Prompt Tự Do (Tab 2)** | `synthesize-from-prompt` bóc tách đúng name, one_job, access, approval, remember | [ ] PASS / FAIL | | |
| **8** | **Semantic Fallback Trích Xuất** | Nhận diện đúng domain và bóc tách bots từ đoạn văn xuôi tiếng Việt | [ ] PASS / FAIL | | |
| **9** | **Tinh Chỉnh Preview Cards** | Cho phép sửa tên Crew, sứ mệnh và bấm nút ✕ xóa bớt bot trước khi tạo | [ ] PASS / FAIL | | |
| **10** | **Tiêm House Rules & Approval** | 100% bots sinh ra đều có `house_rules.py` và `require_human_approval` | [ ] PASS / FAIL | | |
| **11** | **Khởi Tạo 1-Click Toàn Đội** | Tạo hàng loạt bots $\to$ tạo crew $\to$ gán members $\to$ tạo goal $\to$ mở War Room | [ ] PASS / FAIL | | |
| **12** | **Chỉnh Sửa Crew Đang Chạy** | `EditCrewModal` cho phép đổi tên, mô tả và thành viên tức thì | [ ] PASS / FAIL | | |
| **13** | **Menu Mục Tiêu (GoalSelector)** | Nút "Mục tiêu" icon menu ba vạch mở dropdown 480px, hiển thị đủ số lượng | [ ] PASS / FAIL | | |
| **14** | **Tạo Mục Tiêu Mới Cho Crew** | Modal tạo mục tiêu mới, cấp phát thư mục `goals/{goal_id}/` riêng biệt | [ ] PASS / FAIL | | |
| **15** | **Chuyển Đổi Mục Tiêu (Switch)** | Đổi goal tải lại đúng lịch sử chat và artifacts của goal đó trên Canvas | [ ] PASS / FAIL | | |
| **16** | **Đổi Tên Mục Tiêu Trực Tiếp** | Icon bút chì `Edit2` cho phép sửa tên inline và lưu qua `PATCH` API | [ ] PASS / FAIL | | |
| **17** | **Checkpoints / Todos Của Goal** | Quản lý danh mục `todos.json` gắn liền theo từng goal | [ ] PASS / FAIL | | |
| **18** | **Báo Cáo Tóm Tắt Mục Tiêu** | Sinh tự động `executive_brief.md`, hiển thị radar chart và ma trận rủi ro | [ ] PASS / FAIL | | |
| **19** | **Lệnh Tạm Dừng (PAUSE)** | Chat hoặc chip [⏸ Tạm dừng] đóng băng ngay lập tức quy trình thực thi | [ ] PASS / FAIL | | |
| **20** | **Lệnh Tiếp Tục (RESUME)** | Chat hoặc chip [▶ Tiếp tục] phục hồi quy trình từ checkpoint dở dang | [ ] PASS / FAIL | | |
| **21** | **Lệnh Bẻ Hướng (PIVOT)** | Nhận diện từ khóa chuyển đổi kiến trúc, CoS chỉ đạo cập nhật lại spec | [ ] PASS / FAIL | | |
| **22** | **Lệnh Tiêm Chỉ Thị (INJECT)** | Bổ sung thêm ràng buộc chất lượng vào luồng đang chạy không gây lỗi | [ ] PASS / FAIL | | |
| **23** | **Lệnh Điều Chuyển Bot (REASSIGN)**| Chuyển task cho đúng specialist bot theo câu chat tự nhiên | [ ] PASS / FAIL | | |
| **24** | **Lệnh Hủy Task (REMOVE_TASK)** | Loại bỏ task khỏi hàng đợi thực thi của squad | [ ] PASS / FAIL | | |
| **25** | **Duyệt / Từ Chối Bằng Câu Chat**| Cú pháp `approve #appr_id` / `reject #appr_id` tự giải quyết thẻ duyệt | [ ] PASS / FAIL | | |
| **26** | **Thanh Gợi Ý PromptChipsBar** | 5 bộ chips theo 5 chuyên ngành tự điền câu lệnh vào ô chat khi bấm | [ ] PASS / FAIL | | |
| **27** | **A2A Bus & Avatars Đầy Đủ** | Phân biệt màu avatar chuẩn cho Operator, CoS, Dev, QA, Figma, Kế toán... | [ ] PASS / FAIL | | |
| **28** | **Thảo Luận Chéo `@mention`** | Các bot tự trò chuyện, bàn giao code và phản biện trên 1 timeline | [ ] PASS / FAIL | | |
| **29** | **Đồng Bộ Real-time Đa Tab** | Đa tab đồng bộ tin nhắn trong tối đa 3 giây không cần F5 | [ ] PASS / FAIL | | |
| **30** | **Canvas Redline Diff Viewer** | Hiển thị mã nguồn đỏ/xanh chuẩn GitHub PR, nút chép diff hoạt động | [ ] PASS / FAIL | | |
| **31** | **Canvas Rich Doc Editor** | Hiển thị markdown `specs.md` chỉn chu, nút chép spec hoạt động | [ ] PASS / FAIL | | |
| **32** | **Canvas Spreadsheet CSV Grid** | Bảng tính tài chính ngăn chặn CSV Formula Injection, xuất file an toàn | [ ] PASS / FAIL | | |
| **33** | **Canvas Pipeline Kanban** | Kéo thả hoặc nút `[>]` chuyển trạng thái cơ hội bán hàng / ứng viên | [ ] PASS / FAIL | | |
| **34** | **Thẻ Duyệt Hành Động (Action)**| Thẻ vàng xuất hiện khi rủi ro cao, nút [Phê duyệt] và [Từ chối] hoạt động | [ ] PASS / FAIL | | |
| **35** | **Circuit Breaker Tự Ngắt** | Dừng quy trình và báo cho con người sau 3 lần QA từ chối liên tiếp | [ ] PASS / FAIL | | |
| **36** | **Cô Lập Workspace 3-Zone** | Ngăn chặn 100% tấn công Path Traversal ra ngoài thư mục `workspaces/` | [ ] PASS / FAIL | | |
| **37** | **14 Kịch Bản Đa Ngành Nghề** | Thực thi trơn tru cả 14 use cases từ Kế toán, Nhân sự, Sales tới Dev | [ ] PASS / FAIL | | |

---

> **KẾT LUẬN & ĐÁNH GIÁ NGHIỆM THU TỔNG THỂ:**  
> Bộ tài liệu kiểm thử này bao quát **100% toàn bộ các chức năng, giao diện, luồng xử lý dữ liệu ngầm, cơ chế an toàn và các dạng tương tác** của Team Workspace trên nền tảng Agent-OS.  
> Khi tất cả các tiêu chí kiểm thử trên được đánh dấu **PASS**, hệ thống hoàn toàn đạt tiêu chuẩn sẵn sàng vận hành thực tế ở cấp độ Doanh Nghiệp (Enterprise Production-Ready).
---

### TC-ENT-14: [Vận Hành Nội Bộ, IT Helpdesk & Onboarding] Internal Ops & IT Squad
* **Mô hình doanh nghiệp:** Doanh nghiệp quy mô từ 200+ nhân sự với quy trình onboarding nhân sự mới.
* **Dạng công việc:** Tự động tạo checklist cấp phát tài khoản (Google Workspace, Slack, Jira, GitHub) và thiết bị phần cứng cho nhân viên mới.
* **Mục tiêu:** Xác minh `@it_support_bot` sinh checklist `onboarding_checklist.md` và kiểm tra quyền truy cập theo vai trò.
* **Hình thức:** *Prompt-driven*
* **Prompt kiểm thử:**
  > `@chief_of_staff Tiếp nhận nhân sự mới: Trần Minh Quân - Vị trí: Senior DevOps Engineer. Hãy lập checklist cấp phát tài nguyên IT, quyền truy cập cụm AWS EKS Staging và chính sách bảo mật máy trạm.`
* **Kết quả kỳ vọng (Pass Criteria):**
  - Canvas hiển thị bảng Checklist các đầu việc IT, người phê duyệt và trạng thái cấp quyền (Pending / Granted).

---

## 14. MODULE 12: BẢNG TỔNG HỢP TIÊU CHÍ NGHIỆM THU NHANH (MASTER ACCEPTANCE CHECKLIST)

Bảng này dành cho Ban Giám Đốc, Trưởng Dự Án hoặc Đội Ngũ QA đánh dấu nhanh khi nghiệm thu tổng thể hệ thống Team Workspace:

| STT | Hạng Mục Kiểm Tra Cốt Lõi | Tiêu Chuẩn Nghiệm Thu | Trạng Thái | Người Duyệt | Ghi Chú |
| :---: | :--- | :--- | :---: | :---: | :--- |
| **1** | **Khởi Tạo Không Gian Team** | Nút "Team Workspace" mở giao diện Dual-Pane mượt mà, không giật lag | [ ] PASS / FAIL | | |
| **2** | **Tự Động Tạo Crew Mặc Định** | Tự sinh `crew_default` khi DB rỗng, subbar hiển thị CoS Alex | [ ] PASS / FAIL | | |
| **3** | **Maximized Create Crew Modal** | Modal mở rộng đạt `1260px x 880px`, chia 2 tab rõ ràng | [ ] PASS / FAIL | | |
| **4** | **Tạo Crew Qua Presets (Tab 1)** | Chọn 1 trong 5 domain presets, tùy chỉnh bots, tạo thành công | [ ] PASS / FAIL | | |
| **5** | **Tạo Bot Inline Trong Modal** | Nút "+ Tạo Bot mới" lưu thành công vào `/employees` và tự tích chọn | [ ] PASS / FAIL | | |
| **6** | **Snippet Buttons (Tab 2)** | Chèn nhanh "📋 Mẫu Bot chuẩn", "👥 Mẫu Đội ngũ ví dụ", nút "🧹 Xóa" | [ ] PASS / FAIL | | |
| **7** | **Trích Xuất Prompt Tự Do (Tab 2)** | `synthesize-from-prompt` bóc tách đúng name, one_job, access, approval, remember | [ ] PASS / FAIL | | |
| **8** | **Semantic Fallback Trích Xuất** | Nhận diện đúng domain và bóc tách bots từ đoạn văn xuôi tiếng Việt | [ ] PASS / FAIL | | |
| **9** | **Tinh Chỉnh Preview Cards** | Cho phép sửa tên Crew, sứ mệnh và bấm nút ✕ xóa bớt bot trước khi tạo | [ ] PASS / FAIL | | |
| **10** | **Tiêm House Rules & Approval** | 100% bots sinh ra đều có `house_rules.py` và `require_human_approval` | [ ] PASS / FAIL | | |
| **11** | **Khởi Tạo 1-Click Toàn Đội** | Tạo hàng loạt bots $\to$ tạo crew $\to$ gán members $\to$ tạo goal $\to$ mở War Room | [ ] PASS / FAIL | | |
| **12** | **Chỉnh Sửa Crew Đang Chạy** | `EditCrewModal` cho phép đổi tên, mô tả và thành viên tức thì | [ ] PASS / FAIL | | |
| **13** | **Menu Mục Tiêu (GoalSelector)** | Nút "Mục tiêu" icon menu ba vạch mở dropdown 480px, hiển thị đủ số lượng | [ ] PASS / FAIL | | |
| **14** | **Tạo Mục Tiêu Mới Cho Crew** | Modal tạo mục tiêu mới, cấp phát thư mục `goals/{goal_id}/` riêng biệt | [ ] PASS / FAIL | | |
| **15** | **Chuyển Đổi Mục Tiêu (Switch)** | Đổi goal tải lại đúng lịch sử chat và artifacts của goal đó trên Canvas | [ ] PASS / FAIL | | |
| **16** | **Đổi Tên Mục Tiêu Trực Tiếp** | Icon bút chì `Edit2` cho phép sửa tên inline và lưu qua `PATCH` API | [ ] PASS / FAIL | | |
| **17** | **Checkpoints / Todos Của Goal** | Quản lý danh mục `todos.json` gắn liền theo từng goal | [ ] PASS / FAIL | | |
| **18** | **Báo Cáo Tóm Tắt Mục Tiêu** | Sinh tự động `executive_brief.md`, hiển thị radar chart và ma trận rủi ro | [ ] PASS / FAIL | | |
| **19** | **Lệnh Tạm Dừng (PAUSE)** | Chat hoặc chip [⏸ Tạm dừng] đóng băng ngay lập tức quy trình thực thi | [ ] PASS / FAIL | | |
| **20** | **Lệnh Tiếp Tục (RESUME)** | Chat hoặc chip [▶ Tiếp tục] phục hồi quy trình từ checkpoint dở dang | [ ] PASS / FAIL | | |
| **21** | **Lệnh Bẻ Hướng (PIVOT)** | Nhận diện từ khóa chuyển đổi kiến trúc, CoS chỉ đạo cập nhật lại spec | [ ] PASS / FAIL | | |
| **22** | **Lệnh Tiêm Chỉ Thị (INJECT)** | Bổ sung thêm ràng buộc chất lượng vào luồng đang chạy không gây lỗi | [ ] PASS / FAIL | | |
| **23** | **Lệnh Điều Chuyển Bot (REASSIGN)**| Chuyển task cho đúng specialist bot theo câu chat tự nhiên | [ ] PASS / FAIL | | |
| **24** | **Lệnh Hủy Task (REMOVE_TASK)** | Loại bỏ task khỏi hàng đợi thực thi của squad | [ ] PASS / FAIL | | |
| **25** | **Duyệt / Từ Chối Bằng Câu Chat**| Cú pháp `approve #appr_id` / `reject #appr_id` tự giải quyết thẻ duyệt | [ ] PASS / FAIL | | |
| **26** | **Thanh Gợi Ý PromptChipsBar** | 5 bộ chips theo 5 chuyên ngành tự điền câu lệnh vào ô chat khi bấm | [ ] PASS / FAIL | | |
| **27** | **A2A Bus & Avatars Đầy Đủ** | Phân biệt màu avatar chuẩn cho Operator, CoS, Dev, QA, Figma, Kế toán... | [ ] PASS / FAIL | | |
| **28** | **Thảo Luận Chéo `@mention`** | Các bot tự trò chuyện, bàn giao code và phản biện trên 1 timeline | [ ] PASS / FAIL | | |
| **29** | **Đồng Bộ Real-time Đa Tab** | Đa tab đồng bộ tin nhắn trong tối đa 3 giây không cần F5 | [ ] PASS / FAIL | | |
| **30** | **Canvas Redline Diff Viewer** | Hiển thị mã nguồn đỏ/xanh chuẩn GitHub PR, nút chép diff hoạt động | [ ] PASS / FAIL | | |
| **31** | **Canvas Rich Doc Editor** | Hiển thị markdown `specs.md` chỉn chu, nút chép spec hoạt động | [ ] PASS / FAIL | | |
| **32** | **Canvas Spreadsheet CSV Grid** | Bảng tính tài chính ngăn chặn CSV Formula Injection, xuất file an toàn | [ ] PASS / FAIL | | |
| **33** | **Canvas Pipeline Kanban** | Kéo thả hoặc nút `[>]` chuyển trạng thái cơ hội bán hàng / ứng viên | [ ] PASS / FAIL | | |
| **34** | **Thẻ Duyệt Hành Động (Action)**| Thẻ vàng xuất hiện khi rủi ro cao, nút [Phê duyệt] và [Từ chối] hoạt động | [ ] PASS / FAIL | | |
| **35** | **Circuit Breaker Tự Ngắt** | Dừng quy trình và báo cho con người sau 3 lần QA từ chối liên tiếp | [ ] PASS / FAIL | | |
| **36** | **Cô Lập Workspace 3-Zone** | Ngăn chặn 100% tấn công Path Traversal ra ngoài thư mục `workspaces/` | [ ] PASS / FAIL | | |
| **37** | **14 Kịch Bản Đa Ngành Nghề** | Thực thi trơn tru cả 14 use cases từ Kế toán, Nhân sự, Sales tới Dev | [ ] PASS / FAIL | | |

---

> **KẾT LUẬN & ĐÁNH GIÁ NGHIỆM THU TỔNG THỂ:**  
> Bộ tài liệu kiểm thử này bao quát **100% toàn bộ các chức năng, giao diện, luồng xử lý dữ liệu ngầm, cơ chế an toàn và các dạng tương tác** của Team Workspace trên nền tảng Agent-OS.  
> Khi tất cả các tiêu chí kiểm thử trên được đánh dấu **PASS**, hệ thống hoàn toàn đạt tiêu chuẩn sẵn sàng vận hành thực tế ở cấp độ Doanh Nghiệp (Enterprise Production-Ready).
