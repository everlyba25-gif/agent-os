# Implementation Plan: Phase 3 - Realtime WebRTC Voice & Compute Bridge

> **Date:** 2026-10-12  
> **Status:** Pending User Approval  
> **Spec Reference:** `docs/superpowers/specs/2026-10-12-realtime-voice-and-compute-bridge-design.md`  
> **Guiding Philosophy:** Test-Driven Development, Zero Regression on Existing Chat/Telegram/Slack/Spaces, OpenDots-Inspired Quality.

---

## 1. Mục tiêu Triển khai (Implementation Objectives)
1. Xây dựng tầng lưu trữ cơ sở dữ liệu cho các cuộc gọi thoại (`voice_calls`), biên bản cuộc gọi (`voice_call_receipts`) và bảng phân quyền tính toán (`agent_compute_permissions`).
2. Phát triển **Compute Bridge Engine** (`src/compute/bridge.py`) kết nối voice model với các công cụ Agent-OS, khống chế tối đa 6 compute turns và bảo vệ an toàn bằng Permissions Guard.
3. Phát triển **Voice Service Engine** (`src/voice/service.py`) quản lý vòng đời cuộc gọi WebRTC, SDP negotiation, session timeout (15 phút), và tự động tổng hợp Voice Receipt.
4. Xây dựng các REST Endpoints (`src/api/voice_router.py` & `src/api/compute_router.py`) và đăng ký vào FastAPI `src/api/main.py`.
5. Xây dựng Client hook `web/src/hooks/useVoiceCall.ts` và Component `web/src/components/CallViewModal.tsx` với giao diện đàm thoại thời gian thực, live captions, mascot phản hồi âm thanh và hiển thị Voice Receipt.
6. Thiết lập bộ kiểm thử tự động toàn diện và kiểm tra hồi quy 100% các tính năng hiện có.

---

## 2. Kế hoạch Chi tiết Từng Tác vụ (Detailed Tasks)

### Task 1: Cơ sở dữ liệu & CRUD cho Voice & Compute (`src/memory/db.py`)
- **Mục tiêu**: Bổ sung các bảng SQLite và các phương thức CRUD cần thiết mà không ảnh hưởng cấu trúc DB hiện tại.
- **Tệp chỉnh sửa**:
  - `src/memory/db.py`
- **Chi tiết công việc**:
  - Cập nhật `init_db()` và `ensure_schema()` tạo 3 bảng:
    - `voice_calls` (id, session_id, agent_id, status, started_at, ended_at, duration_seconds, transcript, error)
    - `voice_call_receipts` (id, call_id, session_id, agent_id, duration_seconds, summary, confirmed_decisions, action_items)
    - `agent_compute_permissions` (agent_id, enabled, allow_browser, allow_files, allow_shell)
  - Thêm các methods:
    - `create_voice_call(call_id, session_id, agent_id)`
    - `get_voice_call(call_id)`
    - `update_voice_call_status(call_id, status, duration_seconds, transcript, error)`
    - `save_voice_call_receipt(receipt_id, call_id, session_id, agent_id, duration_seconds, summary, confirmed_decisions, action_items)`
    - `get_voice_call_receipt(call_id)`
    - `get_agent_compute_permissions(agent_id)`
    - `set_agent_compute_permissions(agent_id, enabled, allow_browser, allow_files, allow_shell)`
- **Kiểm thử**: Viết test kiểm tra CRUD trong `tests/test_voice_db.py`.

---

### Task 2: Compute Bridge Engine & Permissions Guard (`src/compute/bridge.py`)
- **Mục tiêu**: Xây dựng cầu nối thực thi tính toán an toàn trong cuộc gọi thoại, khống chế số lượt compute và kiểm tra quyền trước khi chạy.
- **Tệp tạo mới**:
  - `src/compute/__init__.py`
  - `src/compute/bridge.py`
- **Chi tiết công việc**:
  - `ComputeBridge` class:
    - Theo dõi số lượt compute per call (tối đa 6 turns).
    - `check_permission(agent_id, capability)` (kiểm tra `browser`, `files`, `shell`).
    - `execute_action(call_id, agent_id, request, capability)`:
      - Tự động nhận diện ý định (Intent): tra cứu tài liệu trong Living Space, xem danh sách task trên Kanban, đọc file trong workspace, hoặc tìm kiếm thông tin web.
      - Gọi vào `spaces_service`, `memory_db`, `io_tools`, hoặc `web_tools`.
      - Bọc lỗi bằng cơ chế `safe_failure` kế thừa từ OpenDots.
- **Kiểm thử**: Viết test `tests/test_compute_bridge.py`.

---

### Task 3: Voice Service Engine & Voice Receipt Summarizer (`src/voice/service.py`)
- **Mục tiêu**: Điều phối vòng đời WebRTC cuộc gọi và tổng hợp biên bản cuộc gọi.
- **Tệp tạo mới**:
  - `src/voice/__init__.py`
  - `src/voice/service.py`
- **Chi tiết công việc**:
  - `VoiceService` class:
    - Quản lý phiên gọi (active call sessions Map: controller, deadline, compute_calls).
    - `begin_call(session_id, agent_id, sdp_offer)`: Đóng gói System Prompt, tools definition (`ask_compute`), đàm phán SDP với WebRTC provider hoặc trả về SDP answer mô phỏng/chính thức.
    - `activate_call(call_id)`: Chuyển trạng thái sang `active`, bắt đầu đếm giờ 15 phút timeout.
    - `delegate_compute(call_id, tool_call_id, request)`: Gọi vào Compute Bridge, trả kết quả string súc tích cho Realtime model.
    - `end_call(call_id, transcript)`: Đóng cuộc gọi, tính thời lượng, gọi LLM tổng hợp Voice Receipt (summary, confirmed decisions, action items), lưu vào SQLite.
- **Kiểm thử**: Viết test `tests/test_voice_service.py`.

---

### Task 4: Voice & Compute API Routers (`src/api/voice_router.py` & `src/api/compute_router.py`)
- **Mục tiêu**: Cung cấp REST endpoints cho Frontend và WebRTC data channel.
- **Tệp tạo mới / chỉnh sửa**:
  - `src/api/voice_router.py`
  - `src/api/compute_router.py`
  - `src/api/main.py` (mount 2 routers mới)
- **Chi tiết endpoints**:
  - `POST /api/voice/calls/begin`
  - `POST /api/voice/calls/{id}/activate`
  - `POST /api/voice/calls/{id}/compute`
  - `POST /api/voice/calls/{id}/end`
  - `GET /api/voice/calls/{id}`
  - `GET /api/voice/receipts/{call_id}`
  - `GET /api/compute/permissions/{agent_id}`
  - `PUT /api/compute/permissions/{agent_id}`
- **Kiểm thử**: Viết test `tests/test_voice_api.py`.

---

### Task 5: Client WebRTC Hook & Realtime Call View Modal (Next.js)
- **Mục tiêu**: Giao diện đàm thoại âm thanh hai chiều trực quan với mascot phản ứng âm lượng, live captions, và thẻ Voice Receipt.
- **Tệp tạo mới / chỉnh sửa**:
  - `web/src/hooks/useVoiceCall.ts`: Quản lý RTCPeerConnection, getUserMedia, DataChannel events (`ask_compute`), audio stream.
  - `web/src/components/CallViewModal.tsx`: Giao diện modal Glassmorphism/Dark mode cho cuộc gọi, live captions, nút Mute Mic/Loa, nút End Call, và hiển thị Voice Receipt Card.
  - Tích hợp nút gọi "Bắt đầu cuộc gọi" vào giao diện Chat hoặc Employee Profile.
- **Kiểm thử**: Chạy `npm run build` trong `web/` để xác nhận biên dịch không có lỗi.

---

### Task 6: Kiểm thử Toàn diện & Xác thực Tiêu chí Chất lượng
- **Mục tiêu**: Đảm bảo 100% tiêu chí nghiệm thu được kiểm chứng bằng thực nghiệm trước khi công bố.
- **Chi tiết kiểm tra**:
  1. Chạy toàn bộ tests mới cho Voice & Compute: `pytest tests/test_voice_*.py tests/test_compute_bridge.py -v`.
  2. Chạy toàn bộ 67+ tests hồi quy (Slack, Telegram, Living Spaces, Memory, Tools, API endpoints).
  3. Kiểm tra các trường hợp biên: từ chối mic, SDP timeout, giới hạn 6 compute turns, timeout 15 phút, bảo mật quyền shell.
  4. Xác minh không rò rỉ secret trong Voice Receipt hoặc log hệ thống.

---

## 3. Tiêu chuẩn Hoàn thành (Definition of Done)
- [ ] Mọi bảng DB và migration schema hoạt động trơn tru.
- [ ] Compute Bridge thực thi an toàn, tuân thủ chặt chẽ quyền hạn `agent_compute_permissions`.
- [ ] Cuộc gọi WebRTC kết nối được hai chiều, hỗ trợ `ask_compute` và tự động sinh Voice Receipt.
- [ ] Frontend biên dịch Turbopack sạch sẽ, 0 lỗi TypeScript.
- [ ] Toàn bộ test suite vượt qua 100% với exit code 0.
