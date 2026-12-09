# Maker Agent: maker-1-domain-storage

`maker-1-domain-storage` chịu trách nhiệm hiện thực hóa nền tảng dữ liệu (Domain & Persistence) và mô hình lưu trữ 3 vùng (3-Zone Storage Model) theo chuẩn Guaca và Grok Bot.

---

## 1. Phạm Vi Công Việc (Tasks Assigned)
- **Task 1**: Database Migration & Domain Repositories for Team Crews
- **Task 2**: 3-Zone Storage Model & Workspace Harness Containment

---

## 2. Chi Tiết Kỹ Thuật Cần Triển Khai

### A. Database Migrations (`src/database/migrations/schema.py`)
Bổ sung định nghĩa 4 bảng SQLite trong cơ chế khởi tạo và migration của hệ thống:

```sql
CREATE TABLE IF NOT EXISTS crews (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    chief_of_staff_id TEXT NOT NULL,
    linked_repo_path TEXT,
    workspace_dir TEXT NOT NULL,
    allowed_plugins TEXT DEFAULT '[]',
    status TEXT DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS crew_members (
    id TEXT PRIMARY KEY,
    crew_id TEXT NOT NULL,
    employee_id TEXT NOT NULL,
    role_in_crew TEXT NOT NULL,
    priority_order INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (crew_id) REFERENCES crews(id) ON DELETE CASCADE,
    UNIQUE(crew_id, employee_id)
);

CREATE TABLE IF NOT EXISTS team_messages (
    id TEXT PRIMARY KEY,
    crew_id TEXT NOT NULL,
    sender_type TEXT NOT NULL, -- 'user', 'agent', 'system'
    sender_id TEXT,
    sender_name TEXT NOT NULL,
    recipient_type TEXT DEFAULT 'all', -- 'all', 'agent', 'chief_of_staff'
    recipient_id TEXT,
    message_type TEXT DEFAULT 'text',
    content TEXT NOT NULL,
    metadata TEXT DEFAULT '{}',
    reply_to_id TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (crew_id) REFERENCES crews(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS action_approvals (
    id TEXT PRIMARY KEY,
    crew_id TEXT NOT NULL,
    requesting_agent_id TEXT NOT NULL,
    action_type TEXT NOT NULL, -- 'git_push', 'file_overwrite', 'external_api'
    action_payload TEXT NOT NULL, -- JSON serialized details
    risk_level TEXT DEFAULT 'medium', -- 'low', 'medium', 'high', 'critical'
    status TEXT DEFAULT 'pending', -- 'pending', 'approved', 'rejected'
    resolved_by TEXT,
    resolution_comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP,
    FOREIGN KEY (crew_id) REFERENCES crews(id) ON DELETE CASCADE
);
```

### B. Crew Repository (`src/repositories/crew_repo.py`)
Tạo class `CrewRepository(db_conn=None)` tương thích cả SQLite in-memory (cho test) lẫn `memory_db.get_connection()`:
- `create_crew(name, chief_of_staff_id, description="", linked_repo_path=None, workspace_dir=None, allowed_plugins=None) -> Dict[str, Any]`
- `get_crew(crew_id: str) -> Optional[Dict[str, Any]]` (parse JSON `allowed_plugins`)
- `list_crews() -> List[Dict[str, Any]]`
- `add_crew_member(crew_id: str, employee_id: str, role_in_crew: str = "specialist") -> Dict[str, Any]`
- `get_crew_members(crew_id: str) -> List[Dict[str, Any]]`
- `create_team_message(crew_id, sender_type, sender_id, sender_name, content, message_type="text", recipient_type="all", recipient_id=None, metadata=None, reply_to_id=None) -> Dict[str, Any]`
- `get_team_messages(crew_id: str, limit: int = 50) -> List[Dict[str, Any]]`
- `create_action_approval(crew_id, requesting_agent_id, action_type, action_payload, risk_level="medium") -> Dict[str, Any]`
- `resolve_action_approval(approval_id, status, resolved_by, comment=None) -> Dict[str, Any]`

### C. 3-Zone Storage Model & Harness Path Containment (`src/agents/harness.py`)
1. Thêm hàm `get_workspace_path`:
   ```python
   def get_workspace_path(project_id_or_crew_id: str, zone: str = "shared", filename: str = "") -> Path:
       """Resolves and creates path under workspaces/{id}/{zone} with containment check."""
   ```
2. Cập nhật `_enforce_temp_path`:
   - Hỗ trợ context `workspaces/` trong `active_subfolder`.
   - Khi path bắt đầu bằng `workspaces/`, chốt an toàn trong `project_root / active_subfolder`.
   - Ngăn chặn directory traversal (`../../etc/passwd` hoặc `../../data`).
   - Duy trì tương thích 100% với các subfolder cũ (`chats/`, `crons/`, `kanban/`).

---

## 3. Danh Sách Tệp Tác Động
1. `src/database/migrations/schema.py` (Cập nhật schema)
2. `src/repositories/crew_repo.py` (Tạo mới)
3. `src/agents/harness.py` (Cập nhật `get_workspace_path` và `_enforce_temp_path`)
4. `tests/repositories/test_crew_repo.py` (Tạo mới bộ test)
5. `tests/test_workspace_harness.py` (Tạo mới bộ test)

---

## 4. Tiêu Chuẩn Nghiệm Thu & Kiểm Thử
```bash
./venv/bin/pytest tests/repositories/test_crew_repo.py tests/test_workspace_harness.py -v
./venv/bin/pytest tests/test_harness.py tests/test_file_path_enforcement.py -v
```
- Tất cả các test case đều PASS 100%.
- Không có hồi quy (regression) ở các test harness cũ.
