# Slack Enterprise Gateway Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Triển khai Giai đoạn 2 từ OpenDots vào Agent-OS: Xây dựng Slack Enterprise Gateway hỗ trợ duy trì ngữ cảnh hội thoại qua Thread Subscription (không cần tag bot liên tục), xác thực chữ ký doanh nghiệp HMAC-SHA256, thẻ duyệt tương tác Block Kit (Interactive Review Cards cho Living Spaces & Kanban), và định tuyến thông minh theo kênh / Laya Triage.

**Architecture:** Sử dụng cấu trúc module tách biệt hoàn toàn trong `src/gateway/slack/`:
- `security.py`: Xác thực chữ ký `X-Slack-Signature`, kiểm tra Replay Attack, định danh Workspace `SLACK_TEAM_ID`, Whitelist người dùng `SLACK_ALLOWED_USERS`, và hàm cô lập lỗi an toàn `safe_failure`.
- `thread_manager.py`: Quản lý trạng thái đăng ký luồng `slack_subscribed_threads` trong SQLite, cho phép hội thoại nhiều lượt liên tục mà không cần lặp lại tag `@bot`.
- `blocks.py`: Chuyển đổi bản nháp Living Space (`page-review`) và Kanban task thành Slack Block Kit chuyên nghiệp với các nút hành động tương tác.
- `interactive.py`: Xử lý tương tác từ Slack (`/webhook/slack/interactive`), phê duyệt/từ chối trực tiếp qua `spaces_service` và cập nhật thông báo tại chỗ.
- `router.py`: Endpoint chính `/webhook/slack` xử lý `url_verification`, `app_mention`, `message`, phản hồi 200 OK tức thì và chạy Agent ngầm (async background task).
- `channels_router.py` & `ChannelsManager.tsx`: Đồng bộ thông tin cấu hình an toàn vào `.env` và giao diện quản trị kênh.

**Tech Stack:** Python 3.9+/FastAPI, SQLite, httpx, Slack Block Kit, Next.js 16/React 19, Pytest.

---

## Global Constraints

- **Non-breaking Guarantee:** Giữ nguyên 100% tính năng và endpoint hiện có của Telegram Webhook (`/webhook/telegram`), DocumentHub RAG, Kanban, và Living Spaces (Phase 1).
- **Security First:** Tuyệt đối không gửi token, credentials hoặc internal stack traces về kênh Slack (tuân thủ nguyên tắc `safe_failure` của OpenDots).
- **Fast Acknowledge:** Phản hồi Slack Event API trong vòng < 1 giây để tránh retry loop của Slack.
- **Test Runner:** Sử dụng `./venv/bin/pytest` cho backend Python tests và `npm run build` cho frontend type-check.

---

### Task 1: Security & Identity Layer (`src/gateway/slack/security.py`)

**Files:**
- Create: `src/gateway/slack/__init__.py`
- Create: `src/gateway/slack/security.py`
- Test: `tests/test_slack_security.py`

**Interfaces:**
- `verify_slack_signature(signing_secret: str, timestamp: str, raw_body: bytes, signature: str) -> bool`
- `verify_slack_identity(team_id: str, user_id: str, allowed_team_id: Optional[str], allowed_users: Optional[List[str]]) -> bool`
- `safe_failure(error: Exception) -> str`

- [ ] **Step 1: Write the failing test**
  Tạo `tests/test_slack_security.py` kiểm thử:
  - Xác thực chữ ký HMAC-SHA256 đúng và sai.
  - Chống Replay attack khi timestamp lệch > 300 giây.
  - Kiểm tra allowlist team_id và user_id.
  - Hàm `safe_failure` cô lập lỗi nhạy cảm.

- [ ] **Step 2: Run test to verify failure**
  Chạy `./venv/bin/pytest tests/test_slack_security.py` và xác nhận test fail do chưa có module.

- [ ] **Step 3: Implement `src/gateway/slack/security.py`**
  Cài đặt logic HMAC-SHA256, kiểm tra timestamp, lọc danh tính OpenDots và hàm `safe_failure`.

- [ ] **Step 4: Run test to verify pass**
  Chạy `./venv/bin/pytest tests/test_slack_security.py` và xác nhận pass 100%.

---

### Task 2: Thread Subscription Engine (`src/gateway/slack/thread_manager.py` & DB)

**Files:**
- Modify: `src/memory/db.py` (Thêm bảng `slack_subscribed_threads` và helper methods).
- Create: `src/gateway/slack/thread_manager.py`
- Test: `tests/test_slack_thread_manager.py`

**Interfaces:**
- `memory_db.subscribe_slack_thread(channel_id, thread_ts, session_id, employee_id)`
- `memory_db.is_slack_thread_subscribed(channel_id, thread_ts) -> dict | None`
- `memory_db.unsubscribe_slack_thread(channel_id, thread_ts)`
- `SlackThreadManager.subscribe(channel_id, thread_ts, session_id, employee_id)`
- `SlackThreadManager.is_subscribed(channel_id, thread_ts) -> bool`

- [ ] **Step 1: Write the failing test**
  Tạo `tests/test_slack_thread_manager.py` kiểm thử việc đăng ký luồng, tra cứu trạng thái đăng ký và hủy đăng ký.

- [ ] **Step 2: Run test to verify failure**
  Chạy `./venv/bin/pytest tests/test_slack_thread_manager.py`.

- [ ] **Step 3: Implement Database & Thread Manager**
  Thêm DDL bảng `slack_subscribed_threads` vào `init_db()` trong `src/memory/db.py` và cài đặt `SlackThreadManager` trong `src/gateway/slack/thread_manager.py`.

- [ ] **Step 4: Run test to verify pass**
  Chạy `./venv/bin/pytest tests/test_slack_thread_manager.py` và xác nhận pass 100%.

---

### Task 3: Block Kit Formatter & Interactive Handler (`src/gateway/slack/blocks.py` & `interactive.py`)

**Files:**
- Create: `src/gateway/slack/blocks.py`
- Create: `src/gateway/slack/interactive.py`
- Test: `tests/test_slack_interactive.py`

**Interfaces:**
- `build_space_review_block(review_data: dict) -> list[dict]`
- `build_kanban_approval_block(task_data: dict) -> list[dict]`
- `handle_slack_interaction(payload: dict) -> dict`

- [ ] **Step 1: Write the failing test**
  Tạo `tests/test_slack_interactive.py` kiểm thử:
  - Tạo cấu trúc Block Kit chứa action button `approve_space_review` và `decline_space_review`.
  - Giả lập bấm nút duyệt -> Gọi `spaces_service.approve_review()` thành công và cập nhật trạng thái.

- [ ] **Step 2: Run test to verify failure**
  Chạy `./venv/bin/pytest tests/test_slack_interactive.py`.

- [ ] **Step 3: Implement `blocks.py` and `interactive.py`**
  Xây dựng định dạng Block Kit theo chuẩn Slack API và xử lý payload `block_actions` kết nối trực tiếp với Phase 1 `spaces_service`.

- [ ] **Step 4: Run test to verify pass**
  Chạy `./venv/bin/pytest tests/test_slack_interactive.py` và xác nhận pass 100%.

---

### Task 4: Slack Webhook & Events Router (`src/gateway/slack/router.py`)

**Files:**
- Create: `src/gateway/slack/router.py`
- Modify: `src/gateway/router.py` (Include Slack routes: `/webhook/slack` và `/webhook/slack/interactive`).
- Test: `tests/test_slack_gateway_router.py`

**Interfaces:**
- `POST /webhook/slack`: Xử lý `url_verification`, `app_mention`, và `message` trong subscribed thread.
- `POST /webhook/slack/interactive`: Xử lý Block Kit button clicks.
- `POST /webhook/slack/commands`: Xử lý Slash commands (`/agent`, `/review`, `/spaces`).

- [ ] **Step 1: Write the failing test**
  Tạo `tests/test_slack_gateway_router.py` kiểm thử:
  - Slack URL verification challenge request.
  - Sự kiện `app_mention` nhận diện câu hỏi, subscribe thread và kích hoạt Agent.
  - Sự kiện `message` trong thread đã subscribe tiếp tục duy trì ngữ cảnh không cần tag.
  - Phản hồi HTTP 200 tức thì.

- [ ] **Step 2: Run test to verify failure**
  Chạy `./venv/bin/pytest tests/test_slack_gateway_router.py`.

- [ ] **Step 3: Implement `src/gateway/slack/router.py` & integrate into `src/gateway/router.py`**
  Cài đặt logic router, xử lý async background execution, gọi Slack API `chat.postMessage` và mount vào FastAPI gateway.

- [ ] **Step 4: Run test to verify pass**
  Chạy `./venv/bin/pytest tests/test_slack_gateway_router.py` và xác nhận pass 100%.

---

### Task 5: Channels Configuration & Web UI Integration

**Files:**
- Modify: `src/api/channels_router.py` (Mở rộng `sync_channels_to_env` hỗ trợ biến Slack).
- Modify: `web/src/components/ChannelsManager.tsx` (Thêm trường cấu hình Slack chuyên biệt).
- Test: `tests/test_channels_slack_sync.py` & Frontend build.

**Interfaces:**
- `sync_channels_to_env()`: Lưu `SLACK_BOT_TOKEN`, `SLACK_SIGNING_SECRET`, `SLACK_TEAM_ID`, `SLACK_ALLOWED_USERS` vào `.env`.
- `ChannelsManager.tsx`: Hiển thị form cấu hình riêng cho Slack và hiển thị Webhook URL để tiện cấu hình trên Slack Dashboard.

- [ ] **Step 1: Write test for Slack channel config sync**
  Tạo `tests/test_channels_slack_sync.py` kiểm thử đồng bộ cấu hình Slack từ DB ra `.env`.

- [ ] **Step 2: Update `channels_router.py`**
  Cập nhật hàm `sync_channels_to_env` để xử lý các biến Slack mà không chạm đến các biến Telegram hay Zalo.

- [ ] **Step 3: Update `ChannelsManager.tsx`**
  Cung cấp UI mượt mà, trực quan với hướng dẫn copy Webhook URL vào Slack App Manifest.

- [ ] **Step 4: Run frontend build verification**
  Chạy `npm run build` trong thư mục `web/` để đảm bảo không có lỗi TypeScript hay JSX.

---

### Task 6: Full Verification & Regression Testing

**Files:**
- Toàn bộ test suite liên quan.

- [ ] **Step 1: Run all Slack tests**
  `./venv/bin/pytest tests/test_slack_*.py tests/test_channels_slack_sync.py -v`

- [ ] **Step 2: Run core regression test suite**
  `./venv/bin/pytest tests/test_spaces_*.py tests/test_memory_db.py tests/test_tools.py tests/test_tools_io.py tests/test_api_endpoints.py`
  Xác nhận 100% test cũ và mới đều pass.

- [ ] **Step 3: Run Next.js production build**
  `npm run build` trong `web/`.

- [ ] **Step 4: Final verification audit**
  Kiểm tra các trường hợp biên:
  - Khả năng xử lý khi Slack Bot Token chưa được cấu hình.
  - Khả năng xử lý khi người dùng ấn nút phê duyệt lần thứ hai trên Slack (idempotency).
  - Khả năng tự động ngắt kết nối an toàn khi có lỗi mạng từ phía Slack API.
