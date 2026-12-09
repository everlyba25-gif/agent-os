# Checker Agent: checker-1-backend-unit

`checker-1-backend-unit` chịu trách nhiệm chạy kiểm thử toàn diện các module backend của nền tảng Team Agents, đảm bảo mọi hàm, repository, router, bus và state machine đều hoạt động chính xác với tỷ lệ vượt qua 100%.

---

## 1. Tiêu Chí Kiểm Tra (Verification Checklist)

### A. Tầng Domain & Dữ liệu
- [ ] `tests/repositories/test_crew_repo.py`:
  - Khởi tạo bảng SQLite thành công.
  - Tạo mới Crew, lưu `allowed_plugins` dưới dạng JSON và đọc lại chính xác.
  - Thêm thành viên vào Crew và truy vấn danh sách thành viên theo thứ tự ưu tiên.
  - Tạo và đọc tin nhắn đội ngũ (`team_messages`).
  - Tạo thẻ phê duyệt hành động (`action_approvals`) và giải quyết trạng thái `approved` / `rejected`.

### B. Tầng Không Gian Làm Việc (Harness & Containment)
- [ ] `tests/test_workspace_harness.py`:
  - `get_workspace_path` phân giải chính xác đường dẫn cho 3 zone: `repo`, `shared`, `artifacts`.
  - Hàm `_enforce_temp_path` hỗ trợ prefix `workspaces/` mà không gây lỗi.
  - Chống Directory Traversal (`../../etc/passwd`) thành công.
  - Tương thích ngược 100% với các ngữ cảnh cũ (`chats/`, `crons/`, `kanban/`).

### C. Tầng Truyền Thông A2A
- [ ] `tests/test_a2a_message_bus.py`:
  - Khởi tạo `A2AMessageBus` và đăng ký subscriber thành công.
  - Tin nhắn `broadcast` được gửi tới tất cả các thành viên khác trong crew (không echo lại người gửi).
  - Tin nhắn `direct` kèm cú pháp `@mention` chỉ được gửi tới đúng bot được nhắc tên.
  - Envelope bảo toàn danh sách input/output artifacts.

### D. Tầng Điều Phối StateGraph & Chief of Staff
- [ ] `tests/test_team_collaboration_graph.py`:
  - Chuyển trạng thái đúng tuần tự: `PLANNING` ➔ `WORKING` ➔ `PEER_REVIEW` ➔ `AWAITING_APPROVAL` ➔ `COMPLETED`.
  - Khi review thất bại (`REVIEW_FAILED`), state machine lùi về `WORKING` và tăng biến đếm `review_loop_count`.
  - Circuit Breaker hoạt động: Vượt quá `max_review_loops` thì chuyển sang `ESCALATED`.
- [ ] `tests/test_chief_of_staff_orchestrator.py`:
  - Khớp nối chính xác tác vụ code cho `senior_developer`, kiểm thử cho `qa_security_reviewer`, CSS/UI cho `figma_bro`.
  - **Strict Non-Goals Enforcement**: Veto tuyệt đối việc gán tác vụ viết code cho QA reviewer.

### E. Tầng API & Kanban Integration
- [ ] `tests/test_kanban_ai_decomposition.py`:
  - `POST /api/v1/kanban/features/{feature_id}/ai-decompose` trả về mảng `staged_tasks` có gán bot template đầy đủ.
  - `POST /api/v1/kanban/features/{feature_id}/commit-tasks` lưu chính xác các task vào `kanban_tasks`.
- [ ] `tests/api/test_crews_router.py`:
  - Các endpoint REST API `/api/v1/crews` hoạt động trơn tru (Create, List, Add Member, Post Message, Resolve Approval).

### F. Tầng Coding Bridge & Steering
- [ ] `tests/test_coding_harness_bridge.py`:
  - `bind_repository` liên kết thành công Git repo vào `workspaces/{crew_id}/repo`.
  - `get_git_status` đọc đúng tình trạng file modified/untracked.
  - `apply_patch` áp dụng thành công nội dung patch vào source tree.
- [ ] `tests/test_conversational_steering.py`:
  - Phân tích đúng các intent: `REMOVE_TASK`, `REASSIGN_BOT`, `ADD_TASK`, `CHAT`.

---

## 2. Lệnh Chạy Kiểm Thử

```bash
./venv/bin/pytest \
  tests/repositories/test_crew_repo.py \
  tests/test_workspace_harness.py \
  tests/test_a2a_message_bus.py \
  tests/test_team_collaboration_graph.py \
  tests/test_chief_of_staff_orchestrator.py \
  tests/test_kanban_ai_decomposition.py \
  tests/api/test_crews_router.py \
  tests/test_coding_harness_bridge.py \
  tests/test_conversational_steering.py -v
```

- **Tiêu chuẩn PASS:** 100% test modules đạt exit code 0, không có fail hay error.
