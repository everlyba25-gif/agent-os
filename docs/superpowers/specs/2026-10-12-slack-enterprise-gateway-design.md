# Slack Enterprise Gateway: Phase 2 Technical Specification

> **Date:** 2026-10-12  
> **Status:** Draft / Ready for User Review  
> **Target Subsystems:** `src/gateway/slack/`, `src/gateway/router.py`, `src/api/channels_router.py`, `src/spaces/`, `web/src/components/ChannelsManager.tsx`  
> **Inspiration:** OpenDots Slack Channel & Thread Subscription Architecture ([OpenDots Reference](https://github.com/CopilotKit/OpenDots))

---

## 1. Executive Summary & Problem Statement

### 1.1 Hiện trạng & Vấn đề trong Agent-OS (The Problem)
1. **Thiếu kênh giao tiếp doanh nghiệp tiêu chuẩn (Lack of Slack Integration)**:
   - Hiện tại, Agent-OS mới chỉ hỗ trợ Webhook cho Telegram (`src/gateway/router.py`) với các tính năng cơ bản.
   - Giao diện `ChannelsManager.tsx` có tuỳ chọn Slack nhưng Backend chưa có Gateway xử lý Slack Event API, Block Kit, hay OAuth/Signing Secret.
2. **Trải nghiệm tương tác gián đoạn (Broken Thread Context)**:
   - Các bot thông thường trên Slack buộc người dùng phải tag `@Bot` ở **mỗi tin nhắn** trả lời. Nếu người dùng quên tag trong luồng trao đổi (thread), bot sẽ bỏ qua, gây ức chế và đứt gãy ngữ cảnh.
3. **Thiếu cơ chế phê duyệt trực tiếp trên Slack (No Interactive Approval in Slack)**:
   - Khi Agent tạo bản nháp tài liệu (Phase 1 Living Spaces) hoặc cần phê duyệt Task quan trọng trên Kanban, người dùng phải mở Web Dashboard để duyệt. Không thể ấn nút **Phê duyệt** hay **Từ chối** ngay trong kênh Slack.
4. **Nguy cơ rò rỉ thông tin bí mật (Security & Credential Leakage)**:
   - Các lỗi runtime hoặc exception trace nếu gửi thẳng về Slack có thể để lộ thông tin đường dẫn hệ thống, API keys hoặc stack traces nội bộ.

### 1.2 Giải pháp kế thừa từ OpenDots (The Solution)
Chuyển hóa kiến trúc **Slack Channel** từ OpenDots (`/Users/dmhoang/OpenDots/src/server/slack-channel.ts`) vào Agent-OS với 5 trụ cột:
1. **Thread Subscription & Continuity (Ngữ cảnh hội thoại liền mạch)**:
   - Khi Bot được `@mention` lần đầu trong một Thread, Bot tự động **Subscribe** vào Thread đó.
   - Các tin nhắn tiếp theo của người dùng trong cùng Thread sẽ tự động chuyển tiếp tới Agent mà **không cần phải gõ lại `@Bot`**.
2. **Interactive Block Kit Review Cards (Đồng bộ Living Spaces Phase 1)**:
   - Khi Agent gọi `review_space_page`, Gateway gửi về Slack một **Block Kit Card** chuyên nghiệp: Tiêu đề trang, Tên Space, Trích đoạn nội dung, kèm 2 nút tương tác: **[✅ Phê duyệt & Lưu vào Space]** và **[❌ Từ chối]**.
   - Khi người dùng bấm nút trong Slack, Webhook tương tác (`/webhook/slack/interactive`) gọi trực tiếp `spaces_service.approve_review()` và cập nhật tin nhắn trên Slack thành công mà không cần mở trình duyệt.
3. **Enterprise Security & Identity Guard (Bảo mật cấp doanh nghiệp)**:
   - Xác thực chữ ký `X-Slack-Signature` bằng thuật toán HMAC-SHA256 với cơ chế chống Replay Attack (timestamp chênh lệch < 5 phút).
   - Kiểm tra định danh Workspace (`team_id`) và danh sách người dùng được phép (`allowed_users`) theo mẫu `slackIdentity` của OpenDots.
   - Kế thừa hàm `safe_failure` từ OpenDots: Cách ly và chuẩn hóa lỗi, tuyệt đối không gửi token, credentials hay stack trace về Slack.
4. **Channel-to-Employee Mapping & Laya System 1 Triage**:
   - Cho phép gán từng kênh Slack cố định cho một AI Employee cụ thể (ví dụ: `#dev-room` -> `emp_developer`, `#product` -> `emp_lead_pm`).
   - Các kênh thông thường sẽ tự động phân loại bằng **Laya System 1 Triage** và chấm điểm mức độ khẩn cấp (`urgency`).
5. **Non-blocking Fast Acknowledge & Async Execution**:
   - Slack yêu cầu phản hồi HTTP 200 trong vòng 3 giây để tránh retry spam.
   - Gateway nhận sự kiện, xác thực, phản hồi ngay lập tức `200 OK`, sau đó chạy Agent trong background task và đẩy câu trả lời về Slack qua `chat.postMessage`.

### 1.3 Cam kết Bảo toàn Hệ thống Cũ (Non-breaking Guarantees)
- **Zero-impact on Telegram Webhook**: Endpoint `/webhook/telegram` và toàn bộ logic xử lý Telegram giữ nguyên 100%.
- **Zero-impact on Living Spaces & Kanban**: Không sửa đổi cấu trúc bảng của Spaces hay Kanban, chỉ mở rộng thêm kênh gọi vào `spaces_service` và `hand_off_task_api`.
- **Zero-impact on Existing Channels API**: Router `channels_router.py` giữ nguyên tương thích ngược; bổ sung xử lý đồng bộ biến môi trường Slack (`SLACK_BOT_TOKEN`, `SLACK_SIGNING_SECRET`, `SLACK_TEAM_ID`, `SLACK_ALLOWED_USERS`) an toàn vào `.env`.

---

## 2. Kiến trúc Tổng thể & Luồng Dữ liệu (Architecture & Data Flow)

### 2.1 Sơ đồ Thành phần (Component Architecture)

```
┌──────────────────────────────────────────────────────────────────────────────────┐
│                                 SLACK WORKSPACE                                  │
│  User @mention in #channel  │  Follow-up reply in Thread  │  Interactive Click   │
└───────────────┬──────────────────────────────┬─────────────────────────┬─────────┘
                │                              │                         │
                ▼                              ▼                         ▼
   POST /webhook/slack (Events)   POST /webhook/slack (Events)   POST /webhook/slack/interactive
┌──────────────────────────────────────────────────────────────────────────────────┐
│                           AGENT-OS SLACK GATEWAY                                 │
│  ┌────────────────────────────────────────────────────────────────────────────┐  │
│  │ 1. Security Guard: HMAC-SHA256 Signature + Timestamp + Team/User Allowlist │  │
│  └─────────────────────────────────────┬──────────────────────────────────────┘  │
│                                        ▼                                         │
│  ┌────────────────────────────────────────────────────────────────────────────┐  │
│  │ 2. Thread Subscription Engine (In-Memory / SQLite tracking)                │  │
│  │    - Is thread subscribed? Yes -> Process message even without @mention     │  │
│  │    - If new @mention -> Subscribe thread & bind session_id                  │  │
│  └─────────────────────────────────────┬──────────────────────────────────────┘  │
│                                        ▼                                         │
│  ┌────────────────────────────────────────────────────────────────────────────┐  │
│  │ 3. Router & Triage: Channel Mapping || Laya System 1 Triage                │  │
│  └─────────────────────────────────────┬──────────────────────────────────────┘  │
│                                        ▼                                         │
│  ┌────────────────────────────────────────────────────────────────────────────┐  │
│  │ 4. Background Agent Runner & Safe Failure Guard                            │  │
│  │    - Run Agent with session_id = slack_{channel}_{thread_ts}               │  │
│  │    - Catch output: text OR page-review card                                │  │
│  └─────────────────────────────────────┬──────────────────────────────────────┘  │
└────────────────────────────────────────┼─────────────────────────────────────────┘
                                         ▼
┌──────────────────────────────────────────────────────────────────────────────────┐
│                       SLACK API (chat.postMessage / update)                      │
│   - Standard Markdown response                                                   │
│   - Interactive Block Kit Review Card with [Approve] / [Decline] buttons         │
└──────────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 Luồng Hội thoại Liền mạch qua Thread (Thread Continuity Sequence)

```mermaid
sequenceDiagram
    autonumber
    actor User as Người dùng Slack
    participant SlackAPI as Slack Events API
    participant Gateway as Slack Gateway (/webhook/slack)
    participant Sec as Security & Identity Guard
    participant SubEngine as Thread Subscription Engine
    participant Runner as Agent Runner / LLM
    participant SlackBot as Slack Bot (chat.postMessage)

    Note over User,SlackAPI: Lần 1: Người dùng tag Bot trong một Thread mới
    User->>SlackAPI: "@AgentOS hãy lập kế hoạch ra mắt tính năng X"
    SlackAPI->>Gateway: POST /webhook/slack (app_mention)
    Gateway->>Sec: Verify Signature + Team ID + User
    Sec-->>Gateway: Hợp lệ
    Gateway->>SubEngine: Subscribe thread (channel_id, thread_ts)
    Gateway-->>SlackAPI: HTTP 200 OK (ngay lập tức trong 500ms)
    
    Gateway->>Runner: Kích hoạt Agent (Session: slack_C123_T456)
    Runner-->>SlackBot: Trả về câu trả lời
    SlackBot->>User: Đăng câu trả lời vào Thread

    Note over User,SlackAPI: Lần 2: Người dùng trả lời tiếp TRONG THREAD mà KHÔNG CẦN tag @AgentOS
    User->>SlackAPI: "Thêm giai đoạn kiểm thử bảo mật nữa nhé" (Không tag @)
    SlackAPI->>Gateway: POST /webhook/slack (message)
    Gateway->>Sec: Verify Signature
    Sec-->>Gateway: Hợp lệ
    Gateway->>SubEngine: Kiểm tra: Thread này đã subscribe chưa?
    SubEngine-->>Gateway: Đã subscribe!
    Gateway-->>SlackAPI: HTTP 200 OK
    Gateway->>Runner: Kích hoạt Agent tiếp nối ngữ cảnh phiên họp
    Runner-->>SlackBot: Phản hồi bổ sung kiểm thử bảo mật
    SlackBot->>User: Đăng câu trả lời vào Thread
```

### 2.3 Luồng Duyệt Thẩm định Trực tiếp trên Slack (Block Kit Interactive Sequence)

```mermaid
sequenceDiagram
    autonumber
    actor User as Quản lý / Reviewer
    participant SlackAPI as Slack Interactive API
    participant SlackInt as /webhook/slack/interactive
    participant SpacesSvc as Living Spaces Service
    participant SlackChat as Slack API (chat.update)

    Note over User,SpacesSvc: Agent vừa soạn xong bản nháp Living Space và gửi Card vào Slack
    User->>SlackAPI: Bấm nút "[✅ Phê duyệt & Lưu vào Space]"
    SlackAPI->>SlackInt: POST /webhook/slack/interactive (payload block_actions)
    SlackInt->>SlackInt: Verify Signature + Parse action_id: "approve_space_review:rev_123"
    SlackInt->>SpacesSvc: spaces_service.approve_review("rev_123", reviewer=user_name)
    SpacesSvc-->>SlackInt: { status: "approved", page: { id, revision: 1 } }
    
    SlackInt->>SlackChat: chat.update (thay thế nút bằng badge "✅ Đã phê duyệt và lưu vào Space")
    SlackChat-->>User: Giao diện Slack cập nhật trạng thái đã phê duyệt tức thì
```

---

## 3. Thiết kế Chi tiết các Module Kỹ thuật

### 3.1 Module Xác thực & Bảo mật (`src/gateway/slack/security.py`)
Áp dụng tiêu chuẩn bảo mật chính thức của Slack kết hợp nguyên lý an toàn từ OpenDots:
1. **Chữ ký điện tử HMAC-SHA256**:
   - Header `X-Slack-Request-Timestamp` và `X-Slack-Signature`.
   - Chuỗi ký: `f"v0:{timestamp}:{raw_body}"`.
   - Tính toán `hmac.new(signing_secret, base_string, hashlib.sha256).hexdigest()`.
   - Kiểm tra `abs(time.time() - int(timestamp)) > 300` -> Từ chối yêu cầu (chống Replay Attack).
2. **Xác thực Định danh Workspace & Whitelist Người dùng**:
   - Kiểm tra `team_id == SLACK_TEAM_ID` (nếu cấu hình).
   - Kiểm tra `user_id in SLACK_ALLOWED_USERS` (nếu cấu hình danh sách hạn chế).
3. **OpenDots `safe_failure` Pattern**:
   - Không ném exception traceback thô ra Slack.
   - Hàm `safe_failure(err: Exception) -> str`: Rút trích mã lỗi an toàn (ví dụ: `"TimeoutError"`, `"HTTP 502"`, `"AgentExecutionFailed"`), ghi log chi tiết vào hệ thống cục bộ (`logger.error`) nhưng chỉ gửi thông điệp thân thiện về Slack.

### 3.2 Module Quản lý Đăng ký Thread (`src/gateway/slack/thread_manager.py`)
Kế thừa cơ chế `subscribe()` / `isSubscribed()` của OpenDots:
- **Lưu trữ**: Bảng SQLite `slack_subscribed_threads` (hoặc in-memory cache kết hợp DB để duy trì trạng thái khi restart).
- **Cấu trúc bảng**:
  ```sql
  CREATE TABLE IF NOT EXISTS slack_subscribed_threads (
      channel_id TEXT NOT NULL,
      thread_ts TEXT NOT NULL,
      session_id TEXT NOT NULL,
      assigned_employee TEXT,
      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
      updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
      PRIMARY KEY (channel_id, thread_ts)
  );
  ```
- **Hành vi**:
  - Khi bắt gặp sự kiện `app_mention`: Tự động gọi `subscribe_thread(channel_id, thread_ts or message_ts, employee)`.
  - Khi bắt gặp sự kiện `message` (trong thread): Kiểm tra `is_subscribed(channel_id, thread_ts)`. Nếu có, kích hoạt Agent xử lý.
  - Hỗ trợ lệnh `/unsubscribe` hoặc `@AgentOS dừng theo dõi` để hủy đăng ký khi người dùng muốn đóng luồng.

### 3.3 Module Block Kit Generator & Interactive Handler (`src/gateway/slack/blocks.py` & `interactive.py`)
1. **Định dạng Interactive Review Card**:
   - Sử dụng Slack Block Kit để tạo giao diện tương đồng 100% với `PageReviewCard.tsx` của Web UI:
     - Section Block: Tiêu đề Markdown, Icon Space, Revision tag.
     - Section Block: Nội dung trích dẫn hoặc tóm tắt kế hoạch.
     - Actions Block:
       - Button `[✅ Phê duyệt & Lưu vào Space]`: `action_id: "approve_space_review"`, `value: review_id`.
       - Button `[❌ Từ chối]`: `action_id: "decline_space_review"`, `value: review_id`.
2. **Xử lý Tương tác (`/webhook/slack/interactive`)**:
   - Khi người dùng click nút, Slack gửi payload `type: block_actions`.
   - Gateway trích xuất `action_id` và `value` (chính là `review_id`).
   - Gọi `spaces_service.approve_review(review_id, reviewer=user_name)` hoặc `spaces_service.decline_review(review_id)`.
   - Gọi Slack Web API `chat.update` để cập nhật khối tin nhắn cũ: Loại bỏ các nút bấm, thay thế bằng thông báo kết quả: `✅ Đã phê duyệt và lưu vào Space lúc HH:mm bởi @User`.

### 3.4 Module Định tuyến Kênh & Laya Triage (`src/gateway/slack/router.py`)
1. **Ánh xạ Kênh -> Nhân viên AI (Channel-to-Employee Mapping)**:
   - Cho phép cấu hình qua JSON hoặc biến môi trường `SLACK_CHANNEL_MAPPINGS` (ví dụ: `{"C08ABCDEF": "emp_developer", "C08GHIJKL": "emp_lead_pm"}`).
2. **Laya System 1 Triage tự động**:
   - Nếu kênh chưa được ánh xạ tĩnh, tin nhắn sẽ đi qua `triage_incoming_message(text)` của Laya Engine (tương tự luồng Telegram hiện có) để phân bổ cho nhân viên thích hợp nhất (`emp_researcher`, `emp_developer`, `emp_qa`, `emp_lead_pm`).
3. **Session ID Mapping**:
   - Quy ước: `session_id = f"slack_{channel_id}_{thread_ts or event_ts}"`.
   - Giúp toàn bộ lịch sử trao đổi trong cùng một Thread được lưu trữ nhất quán trong bảng `chat_history` và tích hợp mượt mà với bộ nhớ ngữ cảnh RAG / SmartNotes.

---

## 4. Tích hợp với Cấu hình Hệ thống & UI Agent-OS

### 4.1 Mở rộng `channels_router.py` & `.env`
Bổ sung các biến cấu hình chuẩn cho Slack:
- `SLACK_BOT_TOKEN`: Token `xoxb-...` của Slack App.
- `SLACK_SIGNING_SECRET`: Khóa bí mật dùng để xác thực chữ ký Webhook.
- `SLACK_TEAM_ID`: ID của Slack Workspace được phép truy cập (Tùy chọn, để trống = mở cho mọi workspace có cài app).
- `SLACK_ALLOWED_USERS`: Danh sách User ID (`U12345,U67890`) được phép (Tùy chọn).

### 4.2 Cập nhật Giao diện `ChannelsManager.tsx`
Khi người dùng chọn platform **"Slack"**:
- Hiển thị các trường cấu hình chuyên dụng:
  - **Bot User OAuth Token** (`xoxb-...`)
  - **Signing Secret**
  - **Workspace Team ID (Optional)**
  - **Webhook Request URL** (Hiển thị sẵn URL: `http://<your-host>:8050/webhook/slack` để người dùng copy vào Slack App Dashboard).

---

## 5. Kế hoạch Kiểm thử & Kiểm chứng Edge Cases

1. **Kiểm thử Xác thực Chữ ký (Signature Security)**:
   - Request hợp lệ: Pass.
   - Request có timestamp lệch > 300s: Reject 403.
   - Request sai signing secret: Reject 403.
2. **Kiểm thử URL Verification của Slack**:
   - Request có payload `{"type": "url_verification", "challenge": "xyz123"}`: Trả về `{"challenge": "xyz123"}` mã HTTP 200.
3. **Kiểm thử Đăng ký Thread (Thread Continuity)**:
   - Lần 1: Tag `@Bot` -> Bot phản hồi và ghi nhận thread vào DB.
   - Lần 2: Trả lời trong thread không tag `@Bot` -> Bot vẫn nhận diện và trả lời tiếp.
   - Lần 3: Trả lời ở ngoài channel không tag `@Bot` -> Bot bỏ qua.
4. **Kiểm thử Interactive Review Card**:
   - Khi Agent trả về `page-review`: Bot đăng tin nhắn Block Kit lên Slack.
   - Người dùng click "Phê duyệt" trên Slack: Bản ghi `page_reviews` đổi sang `approved`, trang được lưu vào `space_pages`, tin nhắn trên Slack cập nhật thành công.
5. **Kiểm thử Hồi quy Toàn diện (Zero-Regression)**:
   - Chạy toàn bộ test suite của Telegram, Living Spaces, Memory DB, Tools IO để đảm bảo không có bất kỳ hư hại nào.
