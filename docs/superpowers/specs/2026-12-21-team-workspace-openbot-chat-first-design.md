# Đặc Tả Thiết Kế: Tích Hợp Chức Năng OpenBot Vào Team Workspace Theo Hướng Chat-First Control Plane

- **Mã định danh:** `SPEC-2026-TEAM-WORKSPACE-OPENBOT-CHAT-FIRST`
- **Ngày ban hành:** 21/12/2026
- **Trạng thái:** Chờ phê duyệt (Draft for Review)
- **Tác giả:** Kiến trúc sư Hệ thống (Senior Software Architect)
- **Tài liệu tham chiếu:** [openbot.md](../../../openbot.md), [2026-11-11-unified-team-workspace-kanban-design.md](./2026-11-11-unified-team-workspace-kanban-design.md)
- **Phạm vi tác động:** `agent-os` Core (`src/safety/`, `src/agents/`, `src/api/`, `src/database/migrations/schema.py`, `web/src/components/crews/`, `web/src/components/chat/`)

---

## 1. Bối Cảnh & Mục Tiêu Kiến Trúc

### 1.1. Hiện Trạng Trong `agent-os`
Module **Team Workspace** của `agent-os` đã sở hữu nền tảng đa tác tử mạnh mẽ:
- Điều phối theo mô hình Chief of Staff (`src/agents/collaboration/chief_of_staff.py`) và A2A Message Bus (`src/agents/collaboration/orchestrator_service.py`).
- Điều hướng hội thoại giữa chừng (`src/agents/collaboration/steering.py`).
- Giao diện War Room 2 cột (`web/src/components/crews/TeamRoom.tsx` + `AdaptiveWarRoomCanvas.tsx` + `TeamExecutionBoard.tsx`).
- Các module chức năng độc lập: `cron_router.py`, `skills_router.py`, `learning_router.py`, `mcp_router.py`, `sandbox_router.py`, `pty_server.py`, `safety_router.py`, `src/agents/action_guard.py`, `src/safety/gatekeeper.py`.

**Vấn đề cốt lõi cần giải quyết:**
1. **Phân mảnh bề mặt quản trị:** Người dùng phải rời khỏi phòng chat War Room để mở nhiều màn hình quản lý rời (`McpManager`, `CronManager`, `SkillsManager`, `LearningSkillsModal`, `TakeoverModal`, `ModelsManager`, `EnvManager`).
2. **Kiểm soát an toàn chưa thống nhất:** `request_action_approval` còn cơ bản; thiếu cơ chế phân loại 6 nhóm hành động nhạy cảm, chế độ `Manual / Auto`, quyền chi tiết từng tool, ngoại lệ thông minh cho Read-only và tài nguyên mới tạo trong phiên.
3. **Thiếu rào chắn runtime cho tác vụ dài/ngầm:** `action_guard.py` mới kiểm tra JSON thô và file tồn tại; chưa có **Loop Detection**, **Pre-send Grounding Check**, **Message Queueing**, **Budget/Pause Card**, và **Fatigue Rule** cho routines.
4. **Thiếu trung tâm xử lý tập trung ("Needs You"):** Chưa có một điểm gom duy nhất cho tất cả approvals, câu hỏi cần trả lời, tác vụ tạm dừng và cảnh báo chủ động từ Chief of Staff.

### 1.2. Tầm Nhìn Kiến Trúc Đích
Biến **khung chat của Team Workspace (`TeamRoom.tsx`) thành trung tâm điều khiển duy nhất (Chat-first Control Plane)** theo triết lý của OpenBot, trong khi vẫn giữ nguyên thế mạnh cốt lõi của `agent-os` (A2A multi-agent, Peer Review, Kanban tự hành, 3-Zone Workspace):
- **Mọi cấu hình và vận hành đều đi qua Chatbot** kèm **Thẻ tương tác có cấu trúc (Interactive Control Cards)** hiển thị ngôn ngữ tự nhiên (không đổ JSON thô).
- **Quản trị tại Gateway:** Chính sách phê duyệt, ranh giới an toàn và nhật ký kiểm toán được cưỡng chế tập trung trước khi tool thực thi (fail-closed).
- **8 nguyên lý theo thứ tự cố định:** `Conversations → Routines → Memory → Skills → Apps → Computer → Approvals → Activity` được chuẩn hóa trong slide-over `BotInspectorDrawer` ngay trong War Room.
- **Không sao chép phần hạ tầng nặng không cần thiết:** Chưa đưa Kubernetes Helm, SCIM 2.0, hay CopilotKit Intelligence cloud vào phạm vi đợt này; giữ kiến trúc gọn nhẹ FastAPI + SQLite/Postgres + Next.js hiện có.

---

## 2. Kiến Trúc Tổng Thể (Chat-First Team Workspace)

```mermaid
flowchart TB
    subgraph UI["Team Workspace UI (TeamRoom.tsx)"]
        Header["Top HUD: Crew • Goal • Needs You (badge) • Inspector"]
        Chat["Unified Chat Stream<br/>Text + @Bot + /Skill + Queueing<br/>+ Interactive Control Cards"]
        Canvas["AdaptiveWarRoomCanvas<br/>Specs • Diff • Kanban • Computer (Screen/Terminal/Activity) • Artifacts"]
        Inspector["Slide-over: BotInspectorDrawer<br/>(8 Primitives Order)"]
    end

    subgraph Control["Unified Control Plane (Mới / Nâng cấp)"]
        CmdRouter["Chat Command & Intent Router<br/>(nâng cấp steering.py)"]
        Policy["Action Policy Gateway<br/>(src/safety/policy_gateway.py)"]
        Guard["Runtime Guardrails<br/>(Loop Detector + Grounding Check + Budget Pause)"]
        Audit["Unified Audit Ledger<br/>(initiator_kind, outcome, CSV Export)"]
        ToolIdx["Deferred Tool Registry<br/>(search_tools / call_found_tool)"]
    end

    subgraph Core["agent-os Modules Hiện Có"]
        CoS["ChiefOfStaffOrchestrator & A2A Bus"]
        Cron["cron_router (Routines/Triggers)"]
        Skills["skills_router & learning_router"]
        MCP["mcp_router (Apps)"]
        Sandbox["sandbox_router & pty_server"]
        Kanban["kanban_router (TeamExecutionBoard)"]
    end

    UI <-->|SSE + REST| Control
    Chat --> CmdRouter
    CmdRouter --> CoS
    CoS --> ToolIdx
    ToolIdx --> Policy
    Policy -->|Need approval / ask| Chat
    Policy -->|Allow + Audit| Core
    Policy --> Audit
    Guard --> CoS
    Guard --> Chat
    Sandbox --> Canvas
    Kanban --> Canvas
```

---

## 3. Thiết Kế Chi Tiết Các Thành Phần

### 3.1. Unified Composer & Message Queueing (`UnifiedComposer.tsx`)
- **`@` Mention Menu:** Chọn `CoS`, Bot thành viên cụ thể trong Crew, hoặc `@team`.
- **`/` Slash Command Menu:** Hiển thị danh sách Skill khả dụng (tên + mô tả ngắn 1 dòng) và các lệnh hệ thống nhanh:
  - `/routine`: tạo/lên lịch routine bằng ngôn ngữ tự nhiên.
  - `/skill`: tạo hoặc chỉnh sửa skill qua hội thoại.
  - `/approve-mode`: chuyển nhanh `Manual` ↔ `Auto`.
  - `/move`: chuyển hội thoại (và routine đi kèm) sang Crew/Bot khác.
- **Message Queueing (Xếp hàng tin nhắn khi Bot đang chạy):**
  - Tin nhắn gửi lúc Bot đang làm được đưa vào hàng đợi **Queued** ngay trên ô nhập.
  - Tin văn bản thuần được `orchestrator_service` tiêm vào vòng lặp kế tiếp để điều hướng giữa chừng (giống `STEER`).
  - Hỗ trợ nút **Send now** (dừng lượt hiện tại và gửi ngay) và **Remove**.

### 3.2. Danh Mục Thẻ Tương Tác (`web/src/components/chat/cards/`)
Mọi thẻ đều dùng chung wrapper `ChatCardRenderer.tsx`, tương thích light/dark mode bằng CSS variables hiện có (`--panel-bg`, `--border-color`, `--text-primary`, `--text-secondary`).

| Card Type | Trigger | Nội dung chính | Hành động |
| --- | --- | --- | --- |
| `ActionApprovalCard` | Tool call cần phê duyệt | Bot nào, app/máy nào, đích đến, nội dung/câu lệnh, lý do hỏi | `Allow once` · `Allow for this conversation` · `Always allow for this Bot` · `Deny` |
| `AskPersonCard` | Bot gọi `ask_person` | Câu hỏi ngắn, bối cảnh, lựa chọn gợi ý | Chọn / nhập trả lời |
| `RoutineDraftCard` | `/routine` hoặc ý định lập lịch | 4 phần: **What · Starts · Does · Until** (+ `Only if`) | `Test (Simulate writes)` · `Enable` · `Edit` · `Undo` |
| `SkillDraftCard` | Đề xuất từ chat hoặc `learning_router` | Tên, mô tả khi nào dùng, diff trước/sau của `SKILL.md` | `Approve & Save` · `Edit` · `Reject` |
| `MemoryReviewCard` | Bot tự đúc kết bộ nhớ mới | Nội dung ngắn, nguồn, phạm vi (`This Bot` / `Team`) | `Confirm` · `Edit` · `Decline` |
| `AppConnectCard` | Bot thiếu kết nối/quyền MCP | Trạng thái 8 mức (`not_connected`, `reconnect`, `not_granted`…) | `Connect` · `Request access` · `Continue without it` |
| `BotConfigDiffCard` | Thay đổi cấu hình Bot/quyền/mode qua chat | Bảng **Trước → Sau** | `Apply` · `Cancel` |
| `PauseBudgetCard` | Chạm giới hạn chi phí hoặc nghi lặp vòng | Số bước, chẩn đoán tiến triển / có kết quả / lặp vòng | `Keep going` · `Stop here` |
| `MoveConversationCard` | `/move` hoặc yêu cầu đổi Bot/Crew | Bot/Crew đích, số routine đi theo | `Move to` · `Cancel` |
| `TakeoverPromptCard` | Sandbox gặp login/2FA/CAPTCHA | Lý do + snapshot màn hình hiện tại | `Take control` (mở tab Computer) |

**Quy tắc an toàn 1 chiều khi cấu hình qua Chatbot:**
- **Đọc (Read):** Trả lời ngay, không cần thẻ xác nhận.
- **Siết chặt (Tighten):** Áp dụng theo chế độ hiện tại.
- **Nới lỏng (Loosen)** (đổi `Manual → Auto`, mở `Always allow`, xóa rule chặn, bật lại proactivity): **Luôn hiện `BotConfigDiffCard`** với `Allow once / Deny` và **cấm tuyệt đối thực thi trong Routine/Goal chạy ngầm**.

### 3.3. Action Policy Gateway (`src/safety/policy_gateway.py`)
Thứ tự đánh giá (First-match wins, fail-closed):
1. **6 nhóm hành động nhạy cảm:** `payment`, `credentials_security`, `delete`, `send`, `share`, `publish` (nhận diện qua action verb đầu tiên trong tên tool, cờ `destructive` từ MCP, và nhãn nút/form).
2. **Rules tường minh:** Org/Crew rule → Bot rule → Conversation allow tạm thời (nghiêm ngặt nhất luôn thắng).
3. **Tool Permission 4 mức:** `always_allow`, `needs_approval` (mặc định), `always_ask`, `blocked`.
4. **Approval Mode:**
   - `manual`: Luôn tạo `ActionApprovalCard`.
   - `auto`: Chạy bước kiểm tra an toàn nhanh; cho phép các sửa/gửi thông thường, giữ lại thao tác rủi ro. Sau **3 lần giữ liên tiếp** hoặc **20 lần/hội thoại** sẽ tự rơi về hỏi người dùng.
5. **Ngoại lệ giảm nhiễu:**
   - **Read-only** (kể cả `ls`, `cat`, `grep`, `git status/diff/log`) không bao giờ hỏi.
   - **Tài nguyên mới tạo trong cùng hội thoại** (`created_artifact_ids`) được phép tự sửa/xóa mà không hỏi lại.
6. **Dry-run / Simulate writes:** Khi `simulate_writes=True`, mọi tool ghi trả về kết quả giả lập có cờ `simulated: true` và không gọi tác dụng phụ thật.

### 3.4. Runtime Guardrails (Mở rộng `src/agents/action_guard.py`)
- **Loop Detector:** Theo dõi chữ ký `(tool_name, args_hash, result_hash)` theo từng lượt chạy. Lặp 2 lần không sinh thông tin mới → chèn system reminder cảnh báo 1 lần; lặp tiếp → dừng an toàn, tổng hợp kết quả hiện có và hiện nút **Continue**.
- **Pre-send Grounding Check:** Trước khi gửi/lưu sản phẩm ra ngoài hoặc vào `artifacts/`, đối chiếu URL, ID, email và con số tiền tệ với tập nguồn Bot đã thực sự đọc trong phiên. Nếu thiếu nguồn → tạm giữ bước (`held_for_check`) để Bot đọc lại hoặc bỏ dữ liệu bịa.
- **Unattended Continuation Check:** Với tác vụ chạy ngầm kết thúc bằng câu hứa hẹn (*"tôi sẽ làm bước tiếp theo"*) mà không gọi tool → gửi lại 1 lượt nhắc (tối đa 2 lần).

### 3.5. Unified Routines & Chief of Staff "Needs You"
- **Mở rộng `cron_router.py`:**
  - Chuẩn hóa 4 phần (`what`, `starts`, `does`, `until`) + điều kiện lọc `only_if` (rule trường dữ liệu hoặc AI judge nhanh < 5s).
  - Ràng buộc an toàn: tối thiểu **15 phút/lần**, tối đa **20 routines đang bật/crew hoặc user**.
  - **Fatigue Rule:** Báo lỗi lần đầu sau chuỗi thành công; **10 lỗi liên tiếp** tự chuyển `paused` và đăng thông báo cuối vào phòng chat.
  - **Draft → Test (`simulate_writes=True`) → Enable.**
  - **Missed windows:** Bỏ qua các lượt bị lỡ khi server tắt (chỉ chạy bù tối đa 1 lần nếu trễ < 7 ngày trên môi trường local).
- **`NeedsYouSheet.tsx`:**
  - Nút **Needs You** kèm số đếm duy nhất trên Top HUD của `TeamRoom.tsx`.
  - Gom 4 mục: Approvals đang chờ, Questions (`ask_person`), Pause/Budget cards, và Proactive Findings từ `ChiefOfStaffOrchestrator`.
  - Hỗ trợ ưu tiên **`Now`** / **`Today`**, nút **`Look now`**, **`Work on it`** (mở chat riêng cho finding), **`Useful` / `Not useful` / `Dismiss`**.

### 3.6. Embedded Computer Panel (`ComputerCanvasTab.tsx`)
Thay thế luồng mở modal rời [TakeoverModal.tsx](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/web/src/components/TakeoverModal.tsx) bằng tab **`Computer`** trong [AdaptiveWarRoomCanvas.tsx](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/web/src/components/crews/AdaptiveWarRoomCanvas.tsx):
- **Screen:** Luồng xem trực tiếp trình duyệt/sandbox + nút **Take control / Release control**. Khi người dùng đang điều khiển, `sandbox_router` trả về `409 Conflict` cho lệnh mới từ Bot (từ chối chứ không xếp hàng).
- **Terminal:** Nhúng terminal trực tiếp qua `pty_server.py`.
- **Activity:** Danh sách lệnh và thao tác file trong phiên; file đã lưu **chỉ hiện đường dẫn và dung lượng, không hiển thị nội dung bí mật**.

### 3.7. Deferred Tool Loading & Bot Inspector Drawer
- **Deferred Tool Registry (`src/agents/deferred_tools.py`):** Khi tổng tool MCP của một Crew vượt ngưỡng (mặc định 30), chỉ nạp bộ tool cốt lõi kèm `search_tools` và `call_found_tool`. Bot tìm theo từ khóa để nạp schema đúng lúc, giảm token và cải thiện độ chính xác.
- **`BotInspectorDrawer.tsx`:** Drawer trượt bên phải theo đúng thứ tự 8 nguyên lý: `Conversations → Routines → Memory → Skills → Apps → Computer → Approvals → Activity`.

---

## 4. Thay Đổi Dữ Liệu (`src/database/migrations/schema.py`)

Sử dụng migration an toàn (`CREATE TABLE IF NOT EXISTS` / `ALTER TABLE` idempotent):

```sql
-- 1. Quyền tool chi tiết 4 mức & chế độ phê duyệt theo crew/bot
CREATE TABLE IF NOT EXISTS tool_permissions (
    id TEXT PRIMARY KEY,
    scope TEXT NOT NULL,              -- 'org' | 'crew' | 'bot' | 'user'
    scope_id TEXT NOT NULL,
    app_id TEXT NOT NULL,
    tool_name TEXT NOT NULL,
    level TEXT NOT NULL DEFAULT 'needs_approval', -- 'always_allow' | 'needs_approval' | 'always_ask' | 'blocked'
    updated_by TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(scope, scope_id, app_id, tool_name)
);

CREATE TABLE IF NOT EXISTS approval_rules (
    id TEXT PRIMARY KEY,
    scope TEXT NOT NULL,              -- 'org' | 'crew' | 'bot' | 'conversation'
    scope_id TEXT NOT NULL,
    effect TEXT NOT NULL,             -- 'allow' | 'ask' | 'deny'
    category TEXT,                    -- 'payment' | 'credentials_security' | 'delete' | 'send' | 'share' | 'publish' | NULL
    tool_pattern TEXT,
    created_by TEXT,
    expires_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Nhật ký kiểm toán thống nhất có initiator_kind
CREATE TABLE IF NOT EXISTS action_audit_logs (
    id TEXT PRIMARY KEY,
    crew_id TEXT,
    session_id TEXT,
    bot_id TEXT,
    actor_id TEXT,
    initiator_kind TEXT NOT NULL DEFAULT 'person', -- 'person' | 'routine' | 'goal' | 'handoff' | 'memory' | 'deployment' | 'unknown'
    initiator_id TEXT,
    credential_kind TEXT,             -- 'session' | 'api_key' | 'app_token'
    tool_name TEXT NOT NULL,
    risk_category TEXT,
    outcome TEXT NOT NULL,            -- 'allowed' | 'refused' | 'paused_for_approval' | 'simulated' | 'failed'
    policy_rule TEXT,
    payload_summary TEXT,             -- Đã redacted bí mật
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Bổ sung phản hồi cho Needs You / Proactive Findings
CREATE TABLE IF NOT EXISTS needs_you_items (
    id TEXT PRIMARY KEY,
    crew_id TEXT,
    bot_id TEXT,
    kind TEXT NOT NULL,               -- 'approval' | 'question' | 'pause' | 'finding'
    priority TEXT NOT NULL DEFAULT 'today', -- 'now' | 'today'
    title TEXT NOT NULL,
    summary TEXT,
    status TEXT NOT NULL DEFAULT 'open', -- 'open' | 'resolved' | 'dismissed'
    feedback TEXT,                    -- 'useful' | 'not_useful' | NULL
    ref_id TEXT,
    conversation_id TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP
);

-- 4. Bổ sung cột cho cron_tasks (Routines & Fatigue Rule)
-- consecutive_failures INTEGER DEFAULT 0
-- only_if_rule TEXT DEFAULT NULL
-- is_draft INTEGER DEFAULT 0
-- last_simulated_at TIMESTAMP DEFAULT NULL
```

---

## 5. Đặc Tả API Chính

| Endpoint | Mục đích |
| --- | --- |
| `GET /api/v1/approvals/policy` & `PUT /api/v1/approvals/policy` | Đọc/cập nhật Approval Mode (`manual`/`auto`) và luật theo scope. |
| `GET /api/v1/approvals/tool-permissions` & `PUT /api/v1/approvals/tool-permissions` | Quản lý quyền 4 mức cho từng `(app, tool)`. |
| `POST /api/v1/crews/{crew_id}/approvals/{approval_id}/resolve` | Mở rộng nhận `decision`: `allow_once` · `allow_conversation` · `always_allow_bot` · `deny`. |
| `GET /api/v1/audit-logs` & `GET /api/v1/audit-logs/export` | Lọc theo `initiator_kind`, `outcome`, `bot_id`, `search`; xuất CSV chuẩn RFC 4180 (chống formula injection, tối đa 5.000 dòng). |
| `POST /api/v1/cron/parse` | Phân tích câu tự nhiên → trả `{ outcome: 'ready' \| 'needsMore' \| 'refused' \| 'notRoutine', draft, missing, detail }` (không ghi DB). |
| `POST /api/v1/cron/{id}/test` | Chạy thử routine với `{ simulate_writes: true }`, không gửi dữ liệu thật. |
| `GET /api/v1/needs-you` & `POST /api/v1/needs-you/{id}/feedback` | Lấy danh sách `Needs You` (kèm count), đánh dấu `useful` / `not_useful` / `dismiss`. |
| `POST /api/v1/crews/{crew_id}/conversations/{session_id}/move` | Chuyển hội thoại (kèm routines) sang Crew/Bot khác. |

---

## 6. Ràng Buộc An Toàn & Phi Chức Năng
- **Không phá vỡ API hiện có:** Mọi endpoint cũ dưới `/api/v1/crews`, `/api/v1/cron`, `/api/v1/sandbox`, `/api/v1/mcp`, `/api/v1/skills` giữ nguyên tương thích ngược.
- **Không lộ bí mật:** `payload_summary` và `Activity` tab tuyệt đối không ghi nội dung mật khẩu, API key, token hay nội dung file người dùng.
- **Fail-closed:** Mọi lỗi đánh giá policy hoặc timeout safety check đều giữ hành động lại chứ không tự động cho qua.
- **Tách nhỏ `TeamRoom.tsx`:** Toàn bộ UI mới phải đặt thành module độc lập dưới `web/src/components/chat/cards/` và `web/src/components/crews/` để tránh phình thêm `TeamRoom.tsx` (>3.500 dòng).

---

## 7. Tiêu Chí Nghiệm Thu (Acceptance Criteria)
1. Người dùng có thể **phê duyệt hành động nhạy cảm, trả lời `ask_person`, tạo & test Routine (`simulate_writes`), duyệt Skill/Memory, xem/takeover Computer** mà không cần rời màn hình `TeamRoom`.
2. Đổi chế độ từ `Manual → Auto` hoặc mở rộng quyền qua chat luôn bật `BotConfigDiffCard` và bị từ chối khi `initiator_kind != 'person'`.
3. Bot lặp gọi tool 3 lần không tiến triển tự dừng an toàn kèm nút **Continue**.
4. Hành động ghi ra ngoài thiếu nguồn trong phiên bị **Pre-send Grounding Check** giữ lại (`held_for_check`).
5. Routine lỗi 10 lần liên tiếp tự chuyển `paused` và đăng thông báo duy nhất vào hội thoại.
6. File CSV xuất từ Audit Ledger tự động prefix `'` cho các ô bắt đầu bằng `=`, `+`, `-`, `@`.
