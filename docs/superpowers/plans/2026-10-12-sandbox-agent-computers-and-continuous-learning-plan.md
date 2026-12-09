# Sandbox Agent Computers & Local Continuous Learning: Phase 4 Implementation Plan

> **Date:** 2026-10-12  
> **Status:** Draft / Ready for Execution  
> **Design Reference:** [`docs/superpowers/specs/2026-10-12-sandbox-agent-computers-and-continuous-learning-design.md`](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/docs/superpowers/specs/2026-10-12-sandbox-agent-computers-and-continuous-learning-design.md)  
> **Target Subsystems:** `src/sandbox/`, `src/learning/`, `src/api/sandbox_router.py`, `src/api/learning_router.py`, `src/memory/db.py`, `web/src/components/`, `web/src/hooks/`

---

## 1. Mục tiêu Kế hoạch & Nguyên tắc Cốt lõi (Plan Objectives)
1. **Cô lập Môi trường Thực thi (Sandbox Computers)**:
   - Cung cấp không gian làm việc an toàn tại `data/sandboxes/{agent_id}/`.
   - Ngăn chặn tuyệt đối việc xâm nhập ra ngoài qua kỹ thuật Path Traversal Guard.
   - Giao thức **Human Takeover & Handover**: Cho phép con người tạm dừng Agent, can thiệp terminal/file trực tiếp, sau đó trả quyền cho Agent tiếp tục công việc.
2. **Tự Động Học hỏi & Tiến hóa Kỹ năng Cục bộ (Local Continuous Learning)**:
   - Module Self-Reflection tự động phân tích các phiên làm việc và tác vụ thành công.
   - Tự động đóng gói phát hiện thành Draft Skills (`skills_drafts/{name}.md`) với YAML frontmatter chuẩn.
   - Cơ chế Human-in-the-Loop: Người dùng duyệt và nạp kỹ năng mới vào hệ thống mà không cần restart server.
3. **Bảo toàn 100% Hệ thống Cũ (Zero Regression)**:
   - Không phá vỡ bất kỳ tính năng nào của Living Spaces, Slack Gateway, Voice Realtime, Whisper Offline, hay Chat Engine.
   - Kiểm thử tự động bằng TDD (Test-Driven Development) trên toàn bộ các lớp kiến trúc.

---

## 2. Kế hoạch Hành động Từng Bước (Step-by-Step Task Breakdown)

### Task 1: Mở rộng Database Schema & Persistent Models (`src/memory/db.py`)
- **Mục tiêu**: Bổ sung bảng lưu trữ sandbox và learning proposals mà không làm ảnh hưởng dữ liệu cũ.
- **Hành động cụ thể**:
  1. Thêm bảng `agent_sandboxes` (`agent_id`, `sandbox_path`, `status`, `takeover_by`, `takeover_started_at`, `last_handover_note`, `created_at`, `updated_at`).
  2. Thêm bảng `sandbox_audit_logs` (`id`, `agent_id`, `actor_type`, `action_type`, `detail`, `result`, `created_at`).
  3. Thêm bảng `learned_skills_proposals` (`id`, `skill_name`, `title`, `category`, `description`, `draft_file_path`, `source_session_ids`, `confidence_score`, `status`, `review_note`, `created_at`, `reviewed_at`).
  4. Viết các hàm CRUD helper trong `src/memory/db.py`.
- **Kiểm thử (TDD)**: Viết `tests/test_sandbox_db.py` kiểm tra khởi tạo schema và các thao tác CRUD.

---

### Task 2: Xây dựng Sandbox Manager & Path Traversal Guard (`src/sandbox/manager.py`)
- **Mục tiêu**: Xây dựng nhân điều phối sandbox cục bộ, bảo vệ an toàn đường dẫn và hỗ trợ Human Takeover.
- **Hành động cụ thể**:
  1. Tạo module `src/sandbox/manager.py` với class `SandboxManager`.
  2. Tạo thư mục `data/sandboxes/{agent_id}/` tự động khi agent khởi tạo.
  3. Xây dựng hàm `validate_path(agent_id: str, subpath: str) -> str`: Phân giải đường dẫn thực tế, chặn triệt để mọi ký tự `..` hoặc symlink trỏ ra ngoài sandbox root.
  4. Xây dựng hàm `execute_command(agent_id: str, command: str, timeout: int = 30) -> str`: Thực thi lệnh trong context của sandbox, từ chối thực thi nếu đang ở trạng thái `HUMAN_CONTROL`.
  5. Xây dựng hàm `takeover(agent_id: str, user_id: str) -> Dict[str, Any]` và `release(agent_id: str, handover_note: str) -> Dict[str, Any]`.
  6. Ghi log kiểm toán tự động vào `sandbox_audit_logs`.
- **Kiểm thử (TDD)**: Viết `tests/test_sandbox_manager.py` kiểm tra path traversal attack, command execution, takeover flow.

---

### Task 3: Xây dựng Local Continuous Learning Engine (`src/learning/engine.py`)
- **Mục tiêu**: Phân tích lịch sử hội thoại thành công, trích xuất quy trình mẫu và sinh Draft Skill.
- **Hành động cụ thể**:
  1. Tạo module `src/learning/engine.py` với class `ContinuousLearningEngine`.
  2. Quét các session hoàn tất trong `chat_sessions`, `agent_runs` hoặc `kanban_tasks`.
  3. Tạo Prompt suy ngẫm (Self-Reflection Prompt) để LLM trích xuất quy trình/kỹ năng tái sử dụng.
  4. Sinh file Draft Skill chuẩn Markdown + YAML frontmatter lưu tại `skills_drafts/{skill_name}.md`.
  5. Tích hợp với `SkillManager` (`src/skills/manager.py`) để hỗ trợ duyệt và chuyển draft vào `skills/`.
  6. Xây dựng hàm `approve_skill(proposal_id: str)` và `reject_skill(proposal_id: str)`.
- **Kiểm thử (TDD)**: Viết `tests/test_learning_engine.py` kiểm tra reflection logic, draft generation, deploy transition.

---

### Task 4: Triển khai REST API Routers (`src/api/sandbox_router.py` & `src/api/learning_router.py`)
- **Mục tiêu**: Cung cấp giao diện API đầy đủ cho Web UI và tích hợp vào `src/api/main.py`.
- **Hành động cụ thể**:
  1. `src/api/sandbox_router.py`:
     - `GET /api/sandbox/list`
     - `GET /api/sandbox/{agent_id}/status`
     - `POST /api/sandbox/{agent_id}/takeover`
     - `POST /api/sandbox/{agent_id}/release`
     - `GET /api/sandbox/{agent_id}/logs`
     - `GET /api/sandbox/{agent_id}/files`
  2. `src/api/learning_router.py`:
     - `POST /api/learning/reflect`
     - `GET /api/learning/proposals`
     - `POST /api/learning/proposals/{proposal_id}/approve`
     - `POST /api/learning/proposals/{proposal_id}/reject`
  3. Đăng ký 2 router vào `src/api/main.py`.
- **Kiểm thử (TDD)**: Viết `tests/test_sandbox_and_learning_api.py` kiểm thử toàn bộ endpoint.

---

### Task 5: Triển khai Giao diện Người dùng Web Frontend (Next.js)
- **Mục tiêu**: Cung cấp giao diện trực quan cho việc Chiếm quyền Terminal (Takeover) và Phê duyệt Kỹ năng Tự học.
- **Hành động cụ thể**:
  1. Tạo component `web/src/components/TakeoverModal.tsx`:
     - Hiển thị terminal PTY gắn vào sandbox của agent.
     - Nút **"🎮 Take Control"** và **"✅ Release to Agent"** kèm ô nhập Handover Note.
  2. Tạo component `web/src/components/LearningSkillsModal.tsx`:
     - Danh sách các Draft Skills được đề xuất.
     - Xem trước nội dung Markdown và YAML frontmatter.
     - Nút **"Approve & Deploy"** và **"Decline"**.
  3. Cập nhật `web/src/components/Chat.tsx` và Header để hiển thị nút mở 2 Modal này.
  4. Biên dịch Frontend: Chạy `npm run build` trong `web/` để đảm bảo 0 lỗi TypeScript.

---

### Task 6: Kiểm thử Toàn diện & Xác thực 5 Tiêu chuẩn Nghiêm ngặt
- **Mục tiêu**: Bảo đảm chất lượng tuyệt đối trước khi kết luận.
- **Hành động cụ thể**:
  1. Chạy toàn bộ pytest suite (bao gồm tests của Phase 1, Phase 2, Phase 3 và Phase 4).
  2. Kiểm tra các trường hợp biên: Path traversal, command injection, concurrent takeover, invalid YAML frontmatter.
  3. Tự kiểm tra lại theo 5 tiêu chí bắt buộc của người dùng.
