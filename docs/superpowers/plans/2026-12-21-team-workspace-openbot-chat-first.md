# Team Workspace OpenBot Chat-First Integration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Tích hợp các năng lực cốt lõi của OpenBot vào module **Team Workspace** của `agent-os` theo mô hình **Chat-first Control Plane** — mọi thao tác phê duyệt, lập lịch Routine, duyệt Skill/Memory, điều khiển Computer/Takeover và xử lý "Needs You" đều diễn ra ngay trong luồng chat của `TeamRoom.tsx` bằng các thẻ tương tác chuẩn hóa.

**Architecture:**
- Đặt lớp `ActionPolicyGateway` (`src/safety/policy_gateway.py`) làm cổng kiểm soát duy nhất (fail-closed) trước mọi tool call nhạy cảm, ghi `action_audit_logs` có `initiator_kind`.
- Mở rộng `src/agents/action_guard.py` với **Loop Detector**, **Pre-send Grounding Check** và **Unattended Continuation Check**.
- Nâng cấp `cron_router.py` với **Draft → Test (`simulate_writes`) → Enable**, ràng buộc **15 phút / 20 routines**, và **Fatigue Rule (10 lỗi liên tiếp tự tắt)**.
- Tách UI mới thành các module độc lập (`ChatCardRenderer`, `UnifiedComposer`, `ComputerCanvasTab`, `NeedsYouSheet`, `BotInspectorDrawer`) để không làm phình `TeamRoom.tsx`.

**Spec:** [2026-12-21-team-workspace-openbot-chat-first-design.md](../specs/2026-12-21-team-workspace-openbot-chat-first-design.md)

**Tech Stack:** Python 3.11+, FastAPI, SQLite/PostgreSQL (`src/database/migrations/schema.py`), Pytest, Next.js / React (TypeScript), Lucide Icons, CSS variables (`--panel-bg`, `--border-color`, `--text-primary`, `--text-secondary`).

## Global Constraints
- Không phá vỡ các endpoint hiện có (`/api/v1/crews`, `/api/v1/cron`, `/api/v1/sandbox`, `/api/v1/mcp`, `/api/v1/skills`, `/api/v1/learning`).
- Mọi thay đổi DB phải idempotent (`CREATE TABLE IF NOT EXISTS` / kiểm tra cột trước `ALTER TABLE`).
- Fail-closed: lỗi đánh giá policy hoặc timeout safety check phải giữ/từ chối hành động, không tự động cho qua.
- Không log giá trị bí mật (API key, token, mật khẩu, nội dung file) vào `action_audit_logs`.
- Không viết thêm logic phức tạp trực tiếp vào `TeamRoom.tsx`; đặt vào các component con độc lập.
- Chạy test tương ứng bằng `pytest` sau mỗi task backend và `cd web && npx tsc --noEmit` sau mỗi task frontend.

---

## GIAI ĐOẠN 1 — Nền Tảng Chat-First, Policy Gateway & Audit Ledger

### Task 1: Database Migration cho Policy, Audit Ledger & Needs You

**Files:**
- Modify: `src/database/migrations/schema.py`
- Test: `tests/test_policy_audit_schema.py` (create)

**Interfaces:**
- Produces tables: `tool_permissions`, `approval_rules`, `action_audit_logs`, `needs_you_items`.
- Adds columns to `cron_tasks` (idempotent): `consecutive_failures`, `only_if_rule`, `is_draft`, `last_simulated_at`.

- [ ] **Step 1: Viết test schema trước (`tests/test_policy_audit_schema.py`)**
  Kiểm tra sau khi chạy migration 2 lần liên tiếp (idempotent), cả 4 bảng mới và 4 cột mới của `cron_tasks` đều tồn tại đầy đủ cùng index `idx_action_audit_crew_time`, `idx_needs_you_status`.
- [ ] **Step 2: Chạy test xác nhận fail**
  Run: `pytest tests/test_policy_audit_schema.py -v`
- [ ] **Step 3: Bổ sung DDL vào `src/database/migrations/schema.py`**
  Thêm 4 bảng theo đúng đặc tả trong Mục 4 của spec và helper `_ensure_column()` cho `cron_tasks`.
- [ ] **Step 4: Chạy lại test xác nhận pass**
  Run: `pytest tests/test_policy_audit_schema.py -v`
- [ ] **Step 5: Commit**
  ```bash
  git add src/database/migrations/schema.py tests/test_policy_audit_schema.py
  git commit -m "feat(db): add policy, audit ledger, needs-you, and routine guardrail schema"
  ```

---

### Task 2: Xây dựng `ActionPolicyGateway` (Fail-Closed)

**Files:**
- Create: `src/safety/policy_gateway.py`
- Test: `tests/test_policy_gateway.py` (create)

**Interfaces:**
- Produces:
  - `RISK_CATEGORIES = ("payment", "credentials_security", "delete", "send", "share", "publish")`
  - `classify_risk(tool_name: str, args: dict, mcp_destructive: bool = False) -> Optional[str]`
  - `is_read_only_action(tool_name: str, command: Optional[str] = None) -> bool`
  - `evaluate_action(ctx: ActionContext) -> PolicyDecision` (`outcome`: `allow` | `ask` | `deny` | `simulate`, `rule`, `risk_category`, `allowed_choices`)

- [ ] **Step 1: Viết unit test bao phủ đầy đủ thứ tự ưu tiên**
  Kiểm thử:
  1. Read-only (`ls`, `cat`, `grep`, `git status/diff/log`) không bao giờ hỏi dù ở chế độ `manual`.
  2. 6 nhóm hành động nhạy cảm bị phân loại đúng từ động từ đầu tên tool và cờ `destructive`.
  3. Quy tắc chặt nhất luôn thắng (`org` `always_ask` thắng `user` `always_allow`).
  4. Tài nguyên trong `created_artifact_ids` được tự sửa/xóa trong cùng hội thoại mà không hỏi.
  5. Nới lỏng an toàn từ `initiator_kind != 'person'` bị từ chối cứng (`deny`).
  6. `simulate_writes=True` trả về `outcome='simulate'` cho mọi hành động ghi.
  7. Rule lỗi cú pháp / exception → `deny` (fail-closed).
- [ ] **Step 2: Triển khai `src/safety/policy_gateway.py`**
- [ ] **Step 3: Chạy test**
  Run: `pytest tests/test_policy_gateway.py -v`
- [ ] **Step 4: Commit**
  ```bash
  git add src/safety/policy_gateway.py tests/test_policy_gateway.py
  git commit -m "feat(safety): implement fail-closed ActionPolicyGateway with risk classification"
  ```

---

### Task 3: Unified Audit Ledger & CSV Export an toàn

**Files:**
- Create: `src/safety/audit_ledger.py`
- Create: `src/api/audit_router.py`
- Modify: `src/api/router_registry.py` (đăng ký `audit_router`)
- Test: `tests/test_audit_ledger.py` (create)

**Interfaces:**
- Produces:
  - `record_audit_event(...)` (tự redact khóa nhạy cảm: `password`, `token`, `secret`, `api_key`, `authorization`)
  - `GET /api/v1/audit-logs` (filter: `crew_id`, `bot_id`, `initiator_kind`, `outcome`, `search`, `limit`, `cursor`)
  - `GET /api/v1/audit-logs/export` (RFC 4180 CSV, tối đa 5.000 dòng, header `OpenBot-Export-Truncated`, escape công thức `=`, `+`, `-`, `@` bằng dấu `'`, tự ghi sự kiện `audit.exported`)

- [ ] **Step 1: Viết test cho redaction, filtering và chống CSV formula injection**
- [ ] **Step 2: Triển khai `audit_ledger.py` và `audit_router.py`, đăng ký router**
- [ ] **Step 3: Chạy test**
  Run: `pytest tests/test_audit_ledger.py -v`
- [ ] **Step 4: Commit**
  ```bash
  git add src/safety/audit_ledger.py src/api/audit_router.py src/api/router_registry.py tests/test_audit_ledger.py
  git commit -m "feat(audit): add unified audit ledger with initiator tracking and safe CSV export"
  ```

---

### Task 4: Tích hợp `ActionPolicyGateway` & `resolve_approval` mở rộng vào Orchestrator

**Files:**
- Modify: `src/agents/collaboration/orchestrator_service.py` (`request_action_approval`, `resolve_pending_approval`, `_handle_steering_command`)
- Modify: `src/api/crews_router.py` (`resolve_crew_approval_api`, thêm endpoint policy & tool-permissions)
- Test: `tests/test_crew_orchestrator_service.py`

**Interfaces:**
- `resolve_crew_approval_api` hỗ trợ `decision`: `allow_once` | `allow_conversation` | `always_allow_bot` | `deny`.
- `allow_conversation` tạo bản ghi `approval_rules(scope='conversation', scope_id=session_id)`.
- `always_allow_bot` tạo bản ghi `approval_rules(scope='bot', scope_id=bot_id)`.
- `GET/PUT /api/v1/approvals/policy` và `GET/PUT /api/v1/approvals/tool-permissions`.

- [ ] **Step 1: Viết test kiểm chứng 4 loại quyết định phê duyệt và ghi audit log**
- [ ] **Step 2: Nối `policy_gateway.evaluate_action` vào `orchestrator_service.py` và cập nhật `crews_router.py`**
- [ ] **Step 3: Chạy test hồi quy**
  Run: `pytest tests/test_crew_orchestrator_service.py -v`
- [ ] **Step 4: Commit**
  ```bash
  git add src/agents/collaboration/orchestrator_service.py src/api/crews_router.py tests/test_crew_orchestrator_service.py
  git commit -m "feat(crews): wire ActionPolicyGateway and scoped approval decisions into orchestrator"
  ```

---

### Task 5: Xây dựng `ChatCardRenderer` & 3 Thẻ Cốt Lõi (Frontend)

**Files:**
- Create: `web/src/components/chat/cards/types.ts`
- Create: `web/src/components/chat/cards/ActionApprovalCard.tsx`
- Create: `web/src/components/chat/cards/AskPersonCard.tsx`
- Create: `web/src/components/chat/cards/BotConfigDiffCard.tsx`
- Create: `web/src/components/chat/cards/ChatCardRenderer.tsx`
- Modify: `web/src/components/crews/TeamRoom.tsx` (render card thông qua `ChatCardRenderer`)

- [ ] **Step 1: Định nghĩa schema TypeScript cho các Card trong `types.ts`**
- [ ] **Step 2: Triển khai `ActionApprovalCard.tsx`**
  Hiển thị rõ Bot, đích đến, nội dung/lệnh (ngôn ngữ tự nhiên, không JSON thô), lý do hỏi, 4 nút theo `allowed_choices` từ server (`Allow once`, `Allow for this conversation`, `Always allow for this Bot`, `Deny`).
- [ ] **Step 3: Triển khai `AskPersonCard.tsx` và `BotConfigDiffCard.tsx`**
  `BotConfigDiffCard` hiển thị bảng Trước → Sau rõ ràng, chỉ bật khi user chủ động duyệt.
- [ ] **Step 4: Tạo `ChatCardRenderer.tsx` và tích hợp vào luồng tin nhắn của `TeamRoom.tsx`**
- [ ] **Step 5: Kiểm tra TypeScript**
  Run: `cd web && npx tsc --noEmit`
- [ ] **Step 6: Commit**
  ```bash
  git add web/src/components/chat/cards/ web/src/components/crews/TeamRoom.tsx
  git commit -m "feat(ui): add ChatCardRenderer with ActionApproval, AskPerson, and BotConfigDiff cards"
  ```

---

### Task 6: Nâng cấp `UnifiedComposer` với Message Queueing & Slash Commands

**Files:**
- Create: `web/src/components/crews/UnifiedComposer.tsx`
- Modify: `web/src/components/crews/TeamRoom.tsx`

- [ ] **Step 1: Tạo `UnifiedComposer.tsx`**
  Hỗ trợ:
  - `@` menu (chọn CoS, Bot thành viên, `@team`).
  - `/` menu (danh sách Skill + lệnh `/routine`, `/skill`, `/approve-mode`, `/move`).
  - Dải **Queued** khi Bot đang chạy: hiển thị các tin nhắn xếp hàng, nút **Send now** và **Remove**.
- [ ] **Step 2: Kết nối queue với `POST /api/v1/crews/{crew_id}/messages` (kèm cờ `intent: 'STEER'` khi có lượt đang chạy)**
- [ ] **Step 3: Kiểm tra TypeScript**
  Run: `cd web && npx tsc --noEmit`
- [ ] **Step 4: Commit**
  ```bash
  git add web/src/components/crews/UnifiedComposer.tsx web/src/components/crews/TeamRoom.tsx
  git commit -m "feat(ui): add UnifiedComposer with message queueing and slash commands"
  ```

---

## GIAI ĐOẠN 2 — Guardrails & Embedded Computer Panel

### Task 7: Bổ sung Loop Detector, Grounding Check & Continuation Check vào `action_guard.py`

**Files:**
- Modify: `src/agents/action_guard.py`
- Create: `src/agents/grounding_check.py`
- Test: `tests/test_action_guard_openbot.py` (create)

- [ ] **Step 1: Viết test cho 3 guardrails mới**
  1. Loop Detector: 2 lần gọi lặp cùng `(tool, args, result_hash)` → `LOOP_WARNING`; lần 3 → `LOOP_STOP`.
  2. Grounding Check: Draft email/báo cáo chứa URL/email/số tiền không có trong tập nguồn đã đọc → `HELD_FOR_CHECK` kèm danh sách mục thiếu nguồn.
  3. Continuation Check: Tác vụ ngầm kết thúc bằng câu hứa (*"tôi sẽ kiểm tra tiếp"*) không kèm tool call → yêu cầu chạy tiếp (tối đa 2 lần).
- [ ] **Step 2: Triển khai `src/agents/grounding_check.py` và mở rộng `src/agents/action_guard.py`**
- [ ] **Step 3: Chạy test**
  Run: `pytest tests/test_action_guard_openbot.py -v`
- [ ] **Step 4: Commit**
  ```bash
  git add src/agents/grounding_check.py src/agents/action_guard.py tests/test_action_guard_openbot.py
  git commit -m "feat(guard): add loop detector, pre-send grounding check, and continuation check"
  ```

---

### Task 8: Nhúng Tab `Computer` (`Screen` / `Terminal` / `Activity`) vào `AdaptiveWarRoomCanvas.tsx`

**Files:**
- Create: `web/src/components/crews/ComputerCanvasTab.tsx`
- Create: `web/src/components/chat/cards/TakeoverPromptCard.tsx`
- Create: `web/src/components/chat/cards/PauseBudgetCard.tsx`
- Modify: `web/src/components/crews/AdaptiveWarRoomCanvas.tsx`
- Modify: `src/api/sandbox_router.py` (từ chối lệnh Bot khi đang ở trạng thái takeover với HTTP `409`)

- [ ] **Step 1: Cập nhật `sandbox_router.py` để trả `409 Conflict` khi Bot gọi `exec` trong lúc user đang giữ quyền điều khiển**
- [ ] **Step 2: Tạo `ComputerCanvasTab.tsx`**
  3 sub-tab: **Screen** (kèm nút *Take control / Release control*), **Terminal** (kết nối `pty_server.py`), **Activity** (chỉ hiện đường dẫn và dung lượng file đã lưu, không đổ nội dung file).
- [ ] **Step 3: Thêm `TakeoverPromptCard` & `PauseBudgetCard` vào `ChatCardRenderer.tsx`**
- [ ] **Step 4: Gắn tab `Computer` vào `AdaptiveWarRoomCanvas.tsx`**
- [ ] **Step 5: Kiểm tra TypeScript & backend test**
  Run: `cd web && npx tsc --noEmit`
- [ ] **Step 6: Commit**
  ```bash
  git add web/src/components/crews/ComputerCanvasTab.tsx web/src/components/crews/AdaptiveWarRoomCanvas.tsx web/src/components/chat/cards/ src/api/sandbox_router.py
  git commit -m "feat(computer): embed Screen/Terminal/Activity tab in AdaptiveWarRoomCanvas with takeover lock"
  ```

---

## GIAI ĐOẠN 3 — Unified Routines & Chief of Staff "Needs You"

### Task 9: Nâng cấp `cron_router.py` (Parse NL, Draft/Test Simulate Writes, Floor/Cap & Fatigue Rule)

**Files:**
- Modify: `src/api/cron_router.py`
- Test: `tests/test_cron_routines_openbot.py` (create)

- [ ] **Step 1: Viết test cho:**
  - `POST /api/v1/cron/parse` trả đúng `ready` | `needsMore` | `refused` | `notRoutine` (không ghi DB).
  - Ràng buộc tối thiểu **15 phút/lần** và tối đa **20 routines đang bật**.
  - **Fatigue Rule:** tăng `consecutive_failures` khi fail, đạt **10** tự chuyển `paused`; reset về `0` khi thành công hoặc bật lại.
  - `POST /api/v1/cron/{id}/test` với `simulate_writes=True` trả danh sách các thao tác ghi giả lập.
- [ ] **Step 2: Triển khai các endpoint và guardrails trong `cron_router.py`**
- [ ] **Step 3: Chạy test**
  Run: `pytest tests/test_cron_routines_openbot.py -v`
- [ ] **Step 4: Commit**
  ```bash
  git add src/api/cron_router.py tests/test_cron_routines_openbot.py
  git commit -m "feat(routines): add NL parse, simulate-writes test mode, 15m floor, 20 cap, and fatigue rule"
  ```

---

### Task 10: Xây dựng `RoutineDraftCard` & `NeedsYouSheet` (Chief of Staff Inbox)

**Files:**
- Create: `src/api/needs_you_router.py`
- Modify: `src/api/router_registry.py`
- Create: `web/src/components/chat/cards/RoutineDraftCard.tsx`
- Create: `web/src/components/crews/NeedsYouSheet.tsx`
- Modify: `web/src/components/crews/TeamRoom.tsx` (thêm nút **Needs You** kèm badge count duy nhất trên Header)

- [ ] **Step 1: Tạo `needs_you_router.py`** (`GET /api/v1/needs-you`, `POST /api/v1/needs-you/{id}/feedback`, `POST /api/v1/needs-you/{id}/dismiss`)
- [ ] **Step 2: Tạo `RoutineDraftCard.tsx`** (hiển thị 4 phần `What / Starts / Does / Until`, nút `Test (Simulate writes)`, `Enable`, `Undo`)
- [ ] **Step 3: Tạo `NeedsYouSheet.tsx`** (phân nhóm `Now` / `Today`, hành động `Review`, `Answer`, `Work on it`, `Useful`, `Not useful`, `Dismiss`)
- [ ] **Step 4: Kiểm tra TypeScript**
  Run: `cd web && npx tsc --noEmit`
- [ ] **Step 5: Commit**
  ```bash
  git add src/api/needs_you_router.py src/api/router_registry.py web/src/components/chat/cards/RoutineDraftCard.tsx web/src/components/crews/NeedsYouSheet.tsx web/src/components/crews/TeamRoom.tsx
  git commit -m "feat(cos): add NeedsYouSheet inbox and RoutineDraftCard in Team Workspace"
  ```

---

## GIAI ĐOẠN 4 — Skills/Memory Trong Chat, Deferred Tools & Bot Inspector 8 Nguyên Lý

### Task 11: Deferred Tool Registry (`search_tools` / `call_found_tool`)

**Files:**
- Create: `src/agents/deferred_tools.py`
- Modify: `src/agents/collaboration/orchestrator_service.py`
- Test: `tests/test_deferred_tools.py` (create)

- [ ] **Step 1: Viết test:** Khi Crew có >30 tools MCP, prompt ban đầu chỉ gửi core tools + `search_tools` + `call_found_tool`; tìm từ khóa trả đúng tool schema và gọi qua `ActionPolicyGateway` bình thường.
- [ ] **Step 2: Triển khai `src/agents/deferred_tools.py` và nối vào `orchestrator_service.py`**
- [ ] **Step 3: Chạy test**
  Run: `pytest tests/test_deferred_tools.py -v`
- [ ] **Step 4: Commit**
  ```bash
  git add src/agents/deferred_tools.py src/agents/collaboration/orchestrator_service.py tests/test_deferred_tools.py
  git commit -m "feat(tools): add deferred tool loading via search_tools and call_found_tool"
  ```

---

### Task 12: Các thẻ `SkillDraftCard`, `MemoryReviewCard`, `AppConnectCard`, `MoveConversationCard` & Move API

**Files:**
- Modify: `src/api/crews_router.py` (`POST /api/v1/crews/{crew_id}/conversations/{session_id}/move`)
- Create: `web/src/components/chat/cards/SkillDraftCard.tsx`
- Create: `web/src/components/chat/cards/MemoryReviewCard.tsx`
- Create: `web/src/components/chat/cards/AppConnectCard.tsx`
- Create: `web/src/components/chat/cards/MoveConversationCard.tsx`
- Modify: `web/src/components/chat/cards/ChatCardRenderer.tsx`

- [ ] **Step 1: Thêm endpoint chuyển hội thoại (kèm cập nhật `crew_id` / `bot_id` cho routines gắn với session đó)**
- [ ] **Step 2: Tạo 4 thẻ tương tác và đăng ký vào `ChatCardRenderer.tsx`**
- [ ] **Step 3: Kiểm tra TypeScript**
  Run: `cd web && npx tsc --noEmit`
- [ ] **Step 4: Commit**
  ```bash
  git add src/api/crews_router.py web/src/components/chat/cards/
  git commit -m "feat(ui): add Skill, Memory, AppConnect, and MoveConversation chat cards"
  ```

---

### Task 13: Xây dựng `BotInspectorDrawer` theo đúng thứ tự 8 nguyên lý

**Files:**
- Create: `web/src/components/crews/BotInspectorDrawer.tsx`
- Modify: `web/src/components/crews/TeamRoom.tsx`

- [ ] **Step 1: Tạo `BotInspectorDrawer.tsx`**
  Hiển thị 8 mục đúng thứ tự cố định:
  1. `Conversations`
  2. `Routines`
  3. `Memory`
  4. `Skills` (phân tách `determined/` vs `learned/`)
  5. `Apps` (hiển thị quyền 4 mức từng tool)
  6. `Computer` (mở thẳng tab `Computer` trong Canvas phải)
  7. `Approvals` (chuyển `Manual` / `Auto` + danh sách rule)
  8. `Activity` (lọc `Nobody watching` + nút **Export CSV**)
- [ ] **Step 2: Kiểm tra full build & toàn bộ test suite liên quan**
  Run:
  ```bash
  pytest tests/test_policy_audit_schema.py tests/test_policy_gateway.py tests/test_audit_ledger.py tests/test_action_guard_openbot.py tests/test_cron_routines_openbot.py tests/test_deferred_tools.py -v
  cd web && npx tsc --noEmit && npm run build
  ```
- [ ] **Step 3: Commit**
  ```bash
  git add web/src/components/crews/BotInspectorDrawer.tsx web/src/components/crews/TeamRoom.tsx
  git commit -m "feat(crews): add BotInspectorDrawer aligned with OpenBot 8 primitives"
  ```
