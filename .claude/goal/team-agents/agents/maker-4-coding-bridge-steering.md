# Maker Agent: maker-4-coding-bridge-steering

`maker-4-coding-bridge-steering` chịu trách nhiệm xây dựng Cầu nối Môi trường Thực thi Lập trình (Coding Harness Bridge & Git Repository Binding) và Bộ phân tích Điều hướng Tự nhiên bằng Hội thoại (Conversational Steering Engine).

---

## 1. Phạm Vi Công Việc (Tasks Assigned)
- **Task 8**: Coding Harness Bridge & Linked Git Repository Binding
- **Task 9**: Conversational Steering Engine with Chief of Staff

---

## 2. Chi Tiết Kỹ Thuật Cần Triển Khai

### A. Coding Harness Bridge (`src/agents/collaboration/coding_bridge.py`)
Lấy cảm hứng từ Guaca (`madebywelch/guaca`): Cho phép liên kết một Git Repository cục bộ vào không gian làm việc của Crew (`workspaces/{crew_id}/repo`):

1. **`bind_repository(crew_id: str, repo_path: str) -> Dict[str, Any]`**:
   - Kiểm tra `repo_path` có phải là Git repository hợp lệ (tồn tại thư mục `.git`).
   - Tạo thư mục workspace của crew `workspaces/{crew_id}`.
   - Tạo symlink hoặc liên kết an toàn từ `repo_path` tới `workspaces/{crew_id}/repo`.
   - Trả về thông tin trạng thái: `{"crew_id": crew_id, "linked_repo_path": str(target_repo), "workspace_repo_path": str(crew_repo), "status": "bound"}`.
2. **`get_git_status(crew_id: str) -> Dict[str, Any]`**:
   - Thực thi `git status --porcelain` trong thư mục `workspaces/{crew_id}/repo`.
   - Trả về: `{"is_clean": bool, "modified_count": int, "files": List[str]}`.
3. **`apply_patch(crew_id: str, patch_file_path: str) -> bool`**:
   - Kiểm tra sự tồn tại của file patch `diff.patch`.
   - Thực thi `git apply <patch_file_path>` trong thư mục `workspaces/{crew_id}/repo`.
   - Bắt log lỗi nếu có xung đột (conflict) và trả về `True` (thành công) hoặc `False` (thất bại).

### B. Conversational Steering Engine (`src/agents/collaboration/steering.py`)
Cho phép người dùng tương tác tự nhiên trong luồng chat của Crew (Chief of Staff War Room) để điều chỉnh nhiệm vụ mà không cần thao tác chuột trên Kanban:

1. **`parse_steering_intent(text: str) -> Dict[str, Any]`**:
   - Phân tích câu nói của người dùng thành các Intent cụ thể:
     * **`REMOVE_TASK`**: Khi người dùng bảo *"bỏ task thiết kế figma đi"*, *"xóa task test"*, *"hủy task này"* ➔ Trích xuất từ khóa mục tiêu (`target_keyword`).
     * **`REASSIGN_BOT`**: Khi người dùng bảo *"gán task 2 cho Senior Developer"*, *"chuyển việc này cho QA"* ➔ Trích xuất bot template mục tiêu (`target_bot`).
     * **`ADD_TASK`**: Khi người dùng bảo *"thêm task viết tài liệu Swagger"*, *"bổ sung thêm việc audit bảo mật"* ➔ Trích xuất tiêu đề công việc (`task_title`).
     * **`CHAT`**: Tin nhắn trò chuyện thông thường hoặc yêu cầu giải thích.
2. **`apply_steering_action(crew_id: str, intent_data: Dict[str, Any]) -> Dict[str, Any]`**:
   - Thực thi điều chỉnh trên đồ thị công việc hoặc cập nhật danh sách task của Crew.

---

## 3. Danh Sách Tệp Tác Động
1. `src/agents/collaboration/coding_bridge.py` (Tạo mới)
2. `src/agents/collaboration/steering.py` (Tạo mới)
3. `tests/test_coding_harness_bridge.py` (Tạo mới bộ test)
4. `tests/test_conversational_steering.py` (Tạo mới bộ test)

---

## 4. Tiêu Chuẩn Nghiệm Thu & Kiểm Thử
```bash
./venv/bin/pytest tests/test_coding_harness_bridge.py tests/test_conversational_steering.py -v
```
- Git operations (bind, status, apply patch) hoạt động chính xác trong sandbox.
- Parser nhận diện đúng 100% các câu chỉ đạo tiếng Việt của người dùng.
