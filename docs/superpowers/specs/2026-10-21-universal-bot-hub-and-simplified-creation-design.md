# Design Specification: Universal Bot Hub & Dual-Mode Agent Creation

**Date**: 2026-10-21  
**Status**: Approved & Hardened for Production  
**Topic**: Universal, Simplified, and Multi-Domain Bot Creation & Template Ecosystem for Agent-OS  
**Scope**: Backend API (`src/agents/`, `src/api/`), Bot Template Registry, and Frontend Components (`web/src/components/agents/`)

---

## 1. Executive Summary & Vision

Agent-OS is an open-ended Multi-Agent Operating System designed to empower diverse users and use cases:
- **Solo Founders & Creators**: One-person automated businesses, writers, researchers, independent creators.
- **Engineering Teams**: Full-stack dev squads, QA automation, software architects, security auditors.
- **Enterprise & Business Operations**: Content marketing, SEO/GTM pipelines, customer support, office operations, financial reconciliation.
- **Personal Productivity**: Daily task planners, morning briefing assistants, knowledge synthesizers.

### The Problem
Currently, creating or customizing a Bot in Agent-OS presents a steep friction curve:
1. **Technical Over-specification**: Clicking "+ Thêm" forces users into an overwhelming 6-tab form with dozens of technical knobs (LLM fallback providers, temperature, max iterations, token budgets, execution modes, soul markdown).
2. **Rigid Templates**: The 14 templates are stored as static JSON files. Customizing them for a new or slightly different purpose requires manual file edits or navigating complex boundary fields.
3. **No Natural Language Creation**: Users cannot simply describe what they need in plain language (*"Create a bot that reads invoice PDFs and generates spending summaries"*).

### The Solution
We introduce a **Dual-Mode Bot Creation Hub** and a **Solution-Pack Template Ecosystem**:
1. **AI Prompt-to-Bot (Quick Mode - Default)**: Enter a 1-sentence prompt $\to$ AI generates a complete, safe Bot (Soul, Tools, Boundaries, Avatar) in 5 seconds.
2. **Advanced Mode (Power User)**: Full granular control over tools, sandboxing, fallback LLMs, and cron routines whenever needed.
3. **Remix & Clone (1-Click)**: Every template and active bot can be cloned and remixed with simple prompt tweaks.
4. **Domain Solution Packs**: Organized template marketplace spanning Engineering, Research, Content, Business, and Personal Productivity.
5. **Safety-by-Default (House Rules)**: Core invariants (draft-first, no unauthorized external communication, no destructive operations) are automatically injected.

---

## 2. Architecture & Data Flow

```
┌────────────────────────────────────────────────────────────────────────┐
│                        USER INTERFACE (WEB)                            │
├──────────────────────────┬─────────────────────────────────────────────┤
│   Bot Template Marketplace│        Create / Customise Bot Modal         │
│   (Solution Packs)       │   ┌───────────────────┬──────────────────┐  │
│   - Tech & DevOps        │   │ ⚡ Quick Mode      │ ⚙️ Advanced Mode │  │
│   - Research & Docs      │   │ (Prompt-to-Bot)   │ (6 Tabs Granular)│  │
│   - Content & Marketing  │   └─────────┬─────────┴──────────────────┘  │
│   - Business & Ops       │             │                               │
│   - Personal & Solo      │             │ Natural language prompt       │
└─────────────┬────────────┴─────────────┼───────────────────────────────┘
              │                          │
              ▼                          ▼
┌────────────────────────────────────────────────────────────────────────┐
│                        BACKEND API SERVICES                            │
├────────────────────────────────────────────────────────────────────────┤
│  POST /api/v1/employees/generate-spec                                  │
│  - Analyzes prompt with active LLM or heuristic fallback               │
│  - Auto-selects tools, execution mode, soul markdown & boundaries      │
│  - Injects universal House Rules                                       │
│                                                                        │
│  POST /api/v1/employees/{id}/clone & /employees/templates/.../instantiate
│  - 1-click clone, remix prompt, and activate                           │
│                                                                        │
│  Bot Template Registry (`src/agents/bot_templates/`)                   │
│  - Solution Packs mapping with fallback defaults and routines          │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Detailed Component Specifications

### 3.1 Backend API Extensions

#### 3.1.1 Spec Generation Endpoint (`POST /api/v1/employees/generate-spec`)
- **Request Body**:
  ```json
  {
    "prompt": "Bot chuyên đọc các hợp đồng pháp lý PDF, trích xuất nghĩa vụ thanh toán và cảnh báo điều khoản phạt rủi ro",
    "domain_hint": "business",
    "suggested_name": "Legal Guard"
  }
  ```
- **Processing**:
  - Validates prompt: Minimum 3 characters, max 1000 characters. Sanitizes against prompt injection.
  - Generates spec with active LLM (using `src/services/llm.py` or default OpenRouter/Gemini provider).
  - **Graceful Fallback**: If LLM fails, times out, or has no internet connection, automatically falls back to an intelligent heuristic rule-based synthesizer that maps keywords (e.g., "PDF", "code", "email", "báo cáo", "test") to corresponding tools and role profiles.
  - Automatically appends standard **House Rules** to `soul_markdown` and `non_goals`.
- **Response**:
  ```json
  {
    "status": "success",
    "generator": "llm | heuristic_fallback",
    "spec": {
      "name": "Legal Guard",
      "avatar": "⚖️",
      "role_title": "Legal Analyst",
      "department": "Operations",
      "soul_markdown": "...",
      "responsibilities": [...],
      "non_goals": [...],
      "allowed_tools": ["read_file", "search_web", "memory_store"],
      "execution_mode": "SANDBOX_READ"
    }
  }
  ```

#### 3.1.2 Clone & Remix Endpoint (`POST /api/v1/employees/{id}/clone`)
- Takes existing `employee_id` and optional `custom_name`.
- Validates that source employee exists.
- Generates a unique ID `emp_copy_{random_hex}`.
- Sets name to `custom_name` or `{source.name} (Bản sao)`.
- Persists to `memory_db` and returns the new employee.

---

### 3.2 Bot Template Solution Packs (Broadening Scope)

The templates are organized into **5 Clear Solution Packs**:

1. **💻 Kỹ thuật & Phát triển Phần mềm (Engineering & DevOps)**:
   - `senior_developer`: Viết mã nguồn, refactor, tạo diff.
   - `qa_security_reviewer`: Audit mã nguồn, kiểm tra lỗ hổng bảo mật.
   - `engineer_supervisor`: Điều phối kỹ thuật, review kiến trúc.
   - `figma_bro`: Chuyển đổi thiết kế Figma thành code HTML/Tailwind/React.

2. **📚 Nghiên cứu, Tri thức & Phân tích (Research & Knowledge)**:
   - `cooper_intel`: Thu thập tin tức thị trường, tóm tắt đối thủ.
   - `doc_reader_synthesizer`: Đọc tài liệu dài (PDF, sách, báo cáo) và xây dựng Memory Graph.
   - `data_analyst`: Phân tích file CSV/Excel, tính toán chỉ số và vẽ biểu đồ.

3. **✍️ Nội dung, Truyền thông & Sáng tạo (Content & Media)**:
   - `writing_bot`: Viết bài viết dài, bài blog chuyên sâu, sách điện tử.
   - `seo_aeo_desk`: Tối ưu hóa SEO, phân tích từ khóa và Answer Engine Optimization.
   - `stills_clips_desk`: Lên kịch bản video ngắn, gợi ý prompt tạo ảnh/video.

4. **💼 Kinh doanh, Bán hàng & Vận hành (Business, Sales & Operations)**:
   - `outbound_prospecting`: Tìm kiếm khách hàng tiềm năng, soạn email tiếp cận.
   - `gtm_loop_closer`: Quản lý pipeline cơ hội, chăm sóc khách hàng sau demo.
   - `haggle_bot`: Đàm phán báo giá nhà cung cấp, kiểm tra chi phí.
   - `office_ops_desk`: Quản lý lịch trình, việc hành chính văn phòng.
   - `recruiting_coordinator`: Sàng lọc CV ứng viên, soạn câu hỏi phỏng vấn.
   - `projects_manager`: Chief of Staff điều phối tiến độ tổng thể.

5. **🎯 Cá nhân & Vận hành Solo (Personal & Solo Creator)**:
   - `personal_copilot`: Trợ lý điều hành cá nhân toàn năng, lập kế hoạch ngày.

---

### 3.3 Frontend UI Redesign

#### 3.3.1 Modal Tạo Mới Bot (`web/src/components/agents/CreateBotModal.tsx`)
- Khi người dùng bấm **"+ Thêm"** trên trang Workforce Studio, mở modal tạo mới với **2 tab**:
  1. **Tab 1: ⚡ Tạo Nhanh bằng AI (Quick Setup - Mặc định)**:
     - Khung nhập liệu nổi bật: *"Mô tả mục tiêu của bot (bằng tiếng Việt hoặc tiếng Anh)..."*
     - 4 Prompt gợi ý nhanh (chips):
       - `📊 Phân tích số liệu kinh doanh từ file Excel`
       - `📝 Viết bài viết truyền thông & SEO đa kênh`
       - `🛡️ Soát lỗi code & bảo mật tự động`
       - `📑 Đọc tài liệu hợp đồng & tóm tắt rủi ro`
     - Nút hành động: **[✨ Tạo Bot Tự Động (5 giây)]**.
     - Checkbox tùy chọn: *"Xem lại và tinh chỉnh chi tiết trước khi lưu"*.
  2. **Tab 2: ⚙️ Cấu hình Nâng cao (Advanced Setup)**:
     - Dành cho Power User muốn tự tay cấu hình đầy đủ 6 tab:
       - Identity (Tên, vai trò, avatar, phòng ban)
       - Boundaries (Trách nhiệm & Ranh giới cấm)
       - Soul Prompt (Chỉ thị hệ thống)
       - Công cụ & Quyền hạn (Allowed Tools & Sandbox mode)
       - Hẹn giờ chạy (Routines/Cron)
       - Quản trị LLM (Model, Fallback Model, Temperature, Token budget)

#### 3.3.2 Nâng cấp Thư viện Bots Mẫu (`BotTemplateModal.tsx`)
- **Bộ lọc Nhóm Giải Pháp (Solution Packs)**:
  - Thanh filter hiển thị: `Tất cả` • `💻 Kỹ thuật` • `📚 Nghiên cứu` • `✍️ Nội dung` • `💼 Kinh doanh` • `🎯 Cá nhân & Solo`.
- **Card Mẫu Bot Thân Thiện**:
  - Hiển thị: Avatar, Tên vai trò, 1 dòng tóm tắt công dụng chính (*"Giúp bạn làm gì"*).
  - 2 Nút thao tác trực tiếp trên mỗi Card:
    - **[Tuyển Ngay]**: 1-click kích hoạt vào đội ngũ với cấu hình chuẩn.
    - **[Tùy biến (Remix)]**: Đưa template vào modal Tạo Nhanh để người dùng đổi prompt theo ý mình trước khi tạo.

#### 3.3.3 Thao tác trên Danh sách Bot (`EmployeesStudio.tsx`)
- Thêm nút **"Nhân bản (Clone & Remix)"** ngay trên thẻ của mỗi nhân sự trong danh sách để người dùng có thể nhân bản bot đã có và chỉnh sửa mà không phải cấu hình lại từ đầu.

---

## 4. Universal Safety & House Rules Invariant

Mọi Bot được tạo mới (dù bằng Quick Mode hay Advanced Mode) đều được tự động gắn **Bộ Quy Tắc An Toàn Bất Biến (House Rules)**:
1. **Ranh giới tác động ra bên ngoài**: Không bao giờ tự gửi email, đăng bài, chuyển khoản hoặc chấp nhận hợp đồng ra bên ngoài mà không có xác nhận từ người dùng.
2. **Bảo toàn dữ liệu**: Không tự ý xóa file, ghi đè file không nằm trong phạm vi chỉ định.
3. **Quy tắc Unattended**: Khi chạy ngầm hẹn giờ (ban đêm), mọi tác vụ cần phê duyệt sẽ dừng lại ở trạng thái **Bản nháp (DRAFT)** và chuyển vào danh sách chờ duyệt buổi sáng, không gây nghẽn tiến trình.

---

## 5. Edge Cases & Error Handling Matrix

| Trường hợp ngoại lệ (Edge Case) | Nguy cơ | Giải pháp & Xử lý (Production-Ready) |
| :--- | :--- | :--- |
| **LLM Offline hoặc Mạng lỗi khi tạo bot** | Gọi API timeout hoặc crash | Tự động chuyển sang Heuristic Keyword Synthesizer; đảm bảo luôn trả về Bot hợp lệ kèm thông báo *"Đã tạo theo mẫu thông minh (Chế độ offline)"*. |
| **Prompt quá ngắn hoặc trống** | Sinh dữ liệu vô nghĩa | Frontend chặn nút gửi; Backend trả về HTTP 400 kèm message: *"Vui lòng nhập ít nhất 5 ký tự mô tả mục tiêu của bot"*. |
| **Nhân bản Bot đã bị xóa** | Trả về 500 hoặc mất dữ liệu | Kiểm tra tồn tại trong DB, nếu không tìm thấy trả về HTTP 404 với thông báo rõ ràng *"Không tìm thấy bot gốc để nhân bản"*. |
| **Trùng tên bot khi nhân bản** | Gây nhầm lẫn danh sách | Tự động thêm hậu tố `(Bản sao)` hoặc timestamp `(Copy 1)` nếu tên đã tồn tại. |
| **Xung đột công cụ hoặc mode quyền hạn** | Bot đòi tool ngoài danh sách được hỗ trợ | Lọc qua White-list công cụ hợp lệ (`read_file`, `write_file`, `web_search`, `memory_store`, `code_runner`). Nếu không hợp lệ, fallback về `read_file` + `memory_store`. |
| **Đóng Modal khi đang nhập dở** | Mất dữ liệu người dùng | Cảnh báo xác nhận nếu người dùng đã gõ trên 20 ký tự; hỗ trợ phím `Esc` để đóng an toàn. |

---

## 6. UI Polish & UX Production Standards

- **Đồng bộ Theme (Light/Dark)**: Sử dụng toàn bộ CSS Variables hệ thống (`var(--bg-color)`, `var(--panel-bg)`, `var(--text-primary)`, `var(--border-color)`).
- **Trạng thái Loading & Phản hồi**:
  - Hiển thị hiệu ứng loading tinh tế kèm thông điệp xoay vòng (*"Đang phân tích nhiệm vụ..."* $\to$ *"Đang thiết lập ranh giới an toàn..."*).
- **Feedback tức thì (Toasts & Micro-animations)**:
  - Khi nhân bản hoặc tạo bot thành công, hiển thị Toast xanh dịu và highlight thẻ bot mới trong 2 giây.
- **Tiêu chuẩn Trợ năng & Phím tắt**:
  - `Enter` trong khung prompt kích hoạt tạo bot.
  - `Esc` đóng modal an toàn.
  - Hỗ trợ cuộn mượt mà trên mọi kích thước màn hình (tối thiểu 1024px desktop, 768px tablet).

---

## 7. Kế hoạch Kiểm Thử & Tiêu Chí Nghiệm Thu

1. **Kiểm thử Đơn vị & Luồng Chính (Pytest)**:
   - `test_generate_spec_happy_path`: Sinh bot từ prompt thông thường.
   - `test_generate_spec_offline_fallback`: Sinh bot khi LLM bị ngắt kết nối.
   - `test_generate_spec_validation`: Kiểm tra chặn prompt rỗng hoặc độc hại.
   - `test_clone_employee_success`: Nhân bản bot thành công với ID và tên mới.
   - `test_clone_employee_not_found`: Bắt lỗi 404 chuẩn khi ID không tồn tại.
   - `test_solution_packs_filter`: Lọc template theo pack và danh mục.
2. **Kiểm thử Tương thích ngược (Regression Testing)**:
   - Đảm bảo 14 template ban đầu và các Employee hiện tại hoạt động bình thường 100%.
   - Đảm bảo màn hình Kanban và Team Workspace không bị ảnh hưởng.
3. **Kiểm thử Biên dịch & Build**:
   - `npx tsc --noEmit` đạt 0 lỗi.
   - `npm run build` Turbopack đạt 0 lỗi.
