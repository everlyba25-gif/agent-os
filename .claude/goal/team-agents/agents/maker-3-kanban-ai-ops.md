# Maker Agent: maker-3-kanban-ai-ops

`maker-3-kanban-ai-ops` chịu trách nhiệm tích hợp trí tuệ nhân tạo vào Kanban (AI Feature Decomposition & Pre-Commit Task Staging) và xây dựng API Router cho toàn bộ hệ thống Đội ngũ Tác tử (Crews API Router).

---

## 1. Phạm Vi Công Việc (Tasks Assigned)
- **Task 6**: AI Feature Decomposition & Pre-Commit Task Staging in Kanban
- **Task 7**: Team Crews API Router & Realtime Event Integration

---

## 2. Chi Tiết Kỹ Thuật Cần Triển Khai

### A. AI Feature Decomposition & Pre-Commit Task Staging (`src/api/kanban/ai_ops.py`)
1. **Endpoint `POST /api/v1/kanban/features/{feature_id}/ai-decompose`**:
   - Truy vấn thông tin Feature (`name`, `description`, `project_id`, `phase_id`) từ `kanban_features`.
   - Nạp 14 Bot Templates từ `src.agents.bot_templates.registry.BotTemplateRegistry`.
   - Sử dụng `ChiefOfStaffOrchestrator` để phân tích mô tả của feature và sinh danh sách công việc dự kiến:
     ```json
     {
       "staged_tasks": [
         {
           "title": "Technical Specification & Interface Schema",
           "description": "...",
           "assigned_template_id": "senior_developer",
           "node_type": "WORKER",
           "input_artifacts": [],
           "output_artifact_path": "specs.md",
           "order": 1,
           "depends_on": []
         },
         {
           "title": "Implementation & Unit Testing",
           "description": "...",
           "assigned_template_id": "senior_developer",
           "node_type": "WORKER",
           "input_artifacts": ["specs.md"],
           "output_artifact_path": "diff.patch",
           "order": 2,
           "depends_on": [1]
         },
         {
           "title": "Security & Regression Verification",
           "description": "...",
           "assigned_template_id": "qa_security_reviewer",
           "node_type": "AUDITOR",
           "input_artifacts": ["diff.patch"],
           "output_artifact_path": "qa_report.md",
           "order": 3,
           "depends_on": [2]
         }
       ]
     }
     ```
   - Đảm bảo trường `assigned_template_id` luôn được gán tự động cho đúng bot (không để null).
2. **Endpoint `POST /api/v1/kanban/features/{feature_id}/commit-tasks`**:
   - Nhận mảng `tasks` từ người dùng sau khi đã kiểm tra/chỉnh sửa trên UI.
   - Thêm các task vào bảng `kanban_tasks` với đầy đủ liên kết: `project_id`, `phase_id`, `feature_id`, `assigned_agent = task["assigned_template_id"]`, `input_artifact_paths`, `output_artifact_path`, `status = 'todo'`.
   - Trả về: `{"status": "success", "tasks_created_count": len(inserted)}`.

### B. Crews API Router (`src/api/crews_router.py` & `src/api/main.py`)
Tạo router FastAPI và gắn vào ứng dụng tại prefix `/api/v1/crews`:
1. `POST /api/v1/crews`: Tạo mới một Crew (nhận `name`, `chief_of_staff_id`, `description`, `linked_repo_path`, `allowed_plugins`).
2. `GET /api/v1/crews`: Liệt kê tất cả các Crew trong hệ thống.
3. `GET /api/v1/crews/{crew_id}`: Chi tiết một Crew kèm danh sách thành viên hiện tại.
4. `POST /api/v1/crews/{crew_id}/members`: Thêm nhân sự vào Crew (`employee_id`, `role_in_crew`).
5. `GET /api/v1/crews/{crew_id}/members`: Danh sách nhân sự trong Crew.
6. `POST /api/v1/crews/{crew_id}/messages`: Đăng tin nhắn vào luồng trao đổi của Crew, tự động chuyển tiếp qua `A2AMessageBus` và lưu vào bảng `team_messages`.
7. `GET /api/v1/crews/{crew_id}/messages`: Truy vấn lịch sử tin nhắn của Crew.
8. `POST /api/v1/crews/{crew_id}/approvals/{approval_id}/resolve`: Phê duyệt (`approved`) hoặc từ chối (`rejected`) một hành động rủi ro cao từ nhân sự AI.

Gắn router vào `src/api/main.py`:
```python
from src.api.crews_router import crews_router
app.include_router(crews_router, prefix="/api/v1/crews", tags=["Crews"])
```

---

## 3. Danh Sách Tệp Tác Động
1. `src/api/kanban/ai_ops.py` (Bổ sung 2 endpoint `ai-decompose` và `commit-tasks`)
2. `src/api/crews_router.py` (Tạo mới)
3. `src/api/main.py` (Mount router)
4. `tests/test_kanban_ai_decomposition.py` (Tạo mới bộ test)
5. `tests/api/test_crews_router.py` (Tạo mới bộ test)

---

## 4. Tiêu Chuẩn Nghiệm Thu & Kiểm Thử
```bash
./venv/bin/pytest tests/test_kanban_ai_decomposition.py tests/api/test_crews_router.py -v
```
- Endpoint AI decompose sinh ra đầy đủ các bước có template bot tương ứng.
- Commit tasks ghi nhận chính xác dữ liệu vào SQLite `kanban_tasks`.
- Crews API CRUD hoạt động chuẩn chỉ, HTTP 200 OK.
