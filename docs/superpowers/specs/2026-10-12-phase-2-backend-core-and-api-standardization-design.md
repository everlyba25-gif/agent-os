# Phase 2 Specification: Backend Core Modularization & API Standardization

> **Date:** 2026-10-12  
> **Status:** Draft Spec / Ready for Implementation  
> **Target Subsystems:** `src/memory/db.py`, `src/database/`, `src/repositories/`, `src/api/main.py`, `src/api/v1/`, `src/api/common/`  
> **Deliverable:** Phase 2 of Agent-OS Architectural Refactoring & Backend Hardening

---

## 1. Mục tiêu & Phạm vi Giai đoạn 2 (Phase 2 Goals & Scope)

### 1.1 Bối cảnh & Vấn đề Cốt lõi
Sau khi hoàn tất **Giai đoạn 1** (Tinh gọn Sidebar và Hợp nhất Giao diện Quản trị Agent qua `WorkforceStudio`), giao diện người dùng đã đạt độ tinh giản và trực quan. Tuy nhiên, tầng Backend của Agent-OS hiện đang tồn tại 3 món nợ kỹ thuật (technical debt) lớn cản trở khả năng mở rộng, kiểm thử và chịu tải:

1. **Monolithic God Class (`src/memory/db.py` - hơn 3.500 dòng code, ~150KB):**
   - Quản lý toàn bộ 12+ domain nghiệp vụ khác nhau trong một class duy nhất: từ `agent_profiles`, `sessions`, `messages`, `knowledge_graph`, `smart_notes`, `cron_tasks`, `kanban_tasks`, `ai_employees`, `employee_routines`, đến `spaces`, `space_pages`, `revisions`, `locks` và `agent_computers`.
   - Vi phạm nghiêm trọng nguyên lý Đơn trách nhiệm (Single Responsibility Principle). Khó viết unit tests cô lập, nguy cơ race condition và lock SQLite cao khi mở rộng.

2. **Mount Router Tản mát & Xung đột Định tuyến (`src/api/main.py`):**
   - Các router được mount lộn xộn: vừa mount ở root `/`, vừa mount ở `/api/`, vừa mount ở `/api/v1/` (ví dụ: `/employees` và `/api/v1/employees`, `/chat` và `/api/chat`).
   - `main.py` ôm đồm hơn 400 dòng cấu hình, chứa các hàm logic chắp vá như `_auto_heal_missing_claimed_files` can thiệp thô bạo vào kết quả trả về của LLM.

3. **Cấu trúc Response & Xử lý Lỗi Bất nhất (Inconsistent API Contract):**
   - Mỗi endpoint trả về một kiểu: endpoint thì trả về `{"ok": True, "active_profile": "..."}`, endpoint trả về `{"status": "success", "data": ...}`, endpoint trả về raw dictionary, endpoint trả về list thuần.
   - Xử lý lỗi không đồng bộ giữa `HTTPException`, raw dict `{"error": "..."}`, và log âm thầm `except Exception: pass`.

### 1.2 Kết quả Bàn giao của Giai đoạn 2 (Deliverables)
1. **Kiến trúc Repositories Đa tầng (Layered Domain Repositories):**
   - Tách `src/memory/db.py` thành các Domain Repositories chuyên biệt trong thư mục `src/repositories/`:
     - `AgentRepository`: Quản lý profiles, employees, bot templates, routines.
     - `SessionRepository`: Quản lý sessions, chat messages, token tracking.
     - `SpaceRepository`: Quản lý spaces, pages, revisions, concurrent editing locks.
     - `KanbanRepository`: Quản lý projects, categories, tasks.
     - `AutomationRepository`: Quản lý cron tasks, cron runs, workflows.
     - `KnowledgeRepository`: Quản lý knowledge graph, documents, smart notes.
   - Giữ lại lớp **`MemoryDBFacade`** tương thích ngược 100%: Mọi file hiện tại import `from src.memory.db import memory_db` đều tiếp tục hoạt động hoàn hảo mà không cần sửa code cũ.

2. **Chuẩn hóa API Gateway & Định tuyến Đồng nhất (`/api/v1/`):**
   - Toàn bộ API nghiệp vụ chính thức được quy về tiền tố chuẩn: `/api/v1/<domain>/...`.
   - Cung cấp cơ chế Backward-Compatibility Redirect / Fallback Mount cho các endpoint cũ, đảm bảo Web Frontend và CLI hiện tại không bị gián đoạn.
   - Dọn dẹp `src/api/main.py` thành clean entrypoint (< 150 dòng), loại bỏ các logic vá víu (`_auto_heal_missing_claimed_files`).

3. **Chuẩn hóa API Response Envelope & Global Exception Handler:**
   - Xây dựng schema trả về chuẩn hóa dạng Pydantic: `ApiResponse[T]` với cấu trúc:
     ```json
     {
       "success": true,
       "data": { ... },
       "error": null,
       "meta": { "timestamp": 1728734500, "version": "v1" }
     }
     ```
   - Xây dựng Global Exception Handler bắt lỗi tập trung (`AppException`, `NotFoundError`, `ValidationError`, `ConflictError`).

4. **Zero Regression & Toàn vẹn Dữ liệu 100%:**
   - Bảo toàn toàn bộ dữ liệu SQLite hiện có.
   - Vượt qua toàn bộ regression test suite hiện tại và bộ test mới cho Repositories.

---

## 2. Kiến trúc Hiện tại vs. Kiến trúc Đích (Architecture Blueprint)

### 2.1 Sơ đồ Kiến trúc Chuyển đổi

```mermaid
graph TD
    subgraph "HIỆN TẠI (Monolithic God Class)"
        OldClient[FastAPI Endpoints / CLI / Services] -->|Trực tiếp gọi| OldDB["src/memory/db.py\n(MemoryDB Class: ~3500 lines)\nProfiles + Sessions + Kanban + Spaces + Cron + Knowledge"]
        OldDB --> SQLite[(SQLite memory.db)]
    end

    subgraph "GIAI ĐOẠN 2 (Layered Domain Repositories & Facade)"
        NewClient[FastAPI V1 Routers] -->|Gọi trực tiếp| RepoLayer
        LegacyClient[Legacy Code / External Plugins] -->|Gọi qua Facade| Facade["src/memory/db.py (MemoryDBFacade)"]
        Facade -->|Delegate| RepoLayer

        subgraph RepoLayer ["Domain Repositories (src/repositories/)"]
            AgentRepo["AgentRepository\n(Profiles, Employees, Routines)"]
            SessionRepo["SessionRepository\n(Sessions, Messages, Prompts)"]
            SpaceRepo["SpaceRepository\n(Spaces, Pages, Revisions, Locks)"]
            KanbanRepo["KanbanRepository\n(Projects, Tasks, Categories)"]
            AutoRepo["AutomationRepository\n(Cron, Runs, Workflows)"]
            KnowRepo["KnowledgeRepository\n(Graph, Docs, SmartNotes)"]
        end

        RepoLayer --> ConnMgr["DatabaseConnectionManager\n(WAL Mode, Busy Timeout, Transactions)"]
        ConnMgr --> SQLite2[(SQLite memory.db)]
    end
```

---

## 3. Thiết kế Chi tiết Tầng Repositories (Repositories Design)

### 3.1 Cấu trúc Thư mục Backend Mới

```
src/
├── database/
│   ├── __init__.py
│   ├── connection.py        # Connection manager, WAL mode, transaction decorator
│   └── migrations/          # SQLite schema initializers & alter scripts
├── repositories/
│   ├── __init__.py          # Export tất cả repositories
│   ├── base.py              # BaseRepository chứa common query helpers
│   ├── agent_repo.py        # AgentRepository (profiles, employees, bot templates)
│   ├── session_repo.py      # SessionRepository (sessions, messages, session tokens)
│   ├── space_repo.py        # SpaceRepository (spaces, pages, revisions, locks)
│   ├── kanban_repo.py       # KanbanRepository (projects, tasks, categories)
│   ├── automation_repo.py   # AutomationRepository (cron tasks, cron runs, workflows)
│   └── knowledge_repo.py    # KnowledgeRepository (knowledge graph, smart notes, docs)
├── memory/
│   ├── db.py                # Backward-compatible MemoryDB Facade chuyển tiếp về Repositories
│   └── ...
```

### 3.2 Lớp Quản lý Kết nối: `DatabaseConnectionManager` (`src/database/connection.py`)

Đảm bảo an toàn đa luồng và tối ưu hóa truy cập SQLite:
- Kích hoạt chế độ `PRAGMA journal_mode = WAL;` và `PRAGMA synchronous = NORMAL;`.
- Đặt `PRAGMA busy_timeout = 5000;` để chống lỗi `database is locked`.
- Cung cấp context manager `@contextmanager def get_cursor():` tự động commit hoặc rollback khi có ngoại lệ.

```python
class DatabaseConnectionManager:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or os.getenv("DB_PATH", "memory.db")

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    @contextmanager
    def transaction(self):
        conn = self.get_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
```

### 3.3 Phân rã Chức năng giữa các Repositories

| Repository | Bảng SQLite Quản lý | Phương thức Chính |
| :--- | :--- | :--- |
| **`AgentRepository`** | `agent_profiles`, `ai_employees`, `employee_routines`, `collaboration_patterns` | `get_profiles()`, `get_active_profile()`, `set_active_profile()`, `create_profile()`, `delete_profile()`, `get_employees()`, `save_employee()`, `delete_employee()`, `get_routines()` |
| **`SessionRepository`** | `sessions`, `messages` | `create_session()`, `get_session()`, `list_sessions()`, `delete_session()`, `add_message()`, `get_messages()`, `rename_session()`, `pin_session()` |
| **`SpaceRepository`** | `spaces`, `space_pages`, `space_page_revisions`, `space_page_locks` | `create_space()`, `get_spaces()`, `create_page()`, `get_page()`, `save_revision()`, `acquire_lock()`, `release_lock()` |
| **`KanbanRepository`** | `kanban_projects`, `kanban_categories`, `kanban_tasks` | `get_projects()`, `create_project()`, `get_tasks()`, `create_task()`, `update_task_status()`, `delete_task()` |
| **`AutomationRepository`** | `cron_tasks`, `cron_runs`, `workflows` | `list_cron_tasks()`, `save_cron_task()`, `record_cron_run()`, `get_workflows()`, `save_workflow()` |
| **`KnowledgeRepository`** | `knowledge`, `smart_notes`, `documents` | `query_knowledge()`, `save_knowledge()`, `get_smart_notes()`, `save_smart_note()`, `delete_note()` |

### 3.4 Lớp Tương thích Ngược: `MemoryDBFacade` (`src/memory/db.py`)

Để đảm bảo không phá vỡ bất kỳ dòng code hay test nào trong 50+ file test hiện tại:
- `src/memory/db.py` vẫn giữ nguyên class `MemoryDB` và singleton `memory_db`.
- Bên trong `MemoryDB`, các phương thức sẽ khởi tạo hoặc delegate trực tiếp vào các repositories tương ứng:

```python
class MemoryDB:
    def __init__(self, db_path: Optional[str] = None):
        self.conn_mgr = DatabaseConnectionManager(db_path)
        self.agents = AgentRepository(self.conn_mgr)
        self.sessions = SessionRepository(self.conn_mgr)
        self.spaces = SpaceRepository(self.conn_mgr)
        self.kanban = KanbanRepository(self.conn_mgr)
        self.automations = AutomationRepository(self.conn_mgr)
        self.knowledge = KnowledgeRepository(self.conn_mgr)

    # Delegate Profiles & Employees
    def get_profiles(self, include_tests=False):
        return self.agents.get_profiles(include_tests=include_tests)

    def get_active_profile(self):
        return self.agents.get_active_profile()

    def set_active_profile(self, name: str):
        return self.agents.set_active_profile(name)

    def get_employees(self):
        return self.agents.get_employees()

    def save_employee(self, data: dict):
        return self.agents.save_employee(data)

    def delete_employee(self, emp_id: str):
        return self.agents.delete_employee(emp_id)

    # Delegate Sessions
    def get_sessions(self, profile_name=None):
        return self.sessions.list_sessions(profile_name=profile_name)

    def create_session(self, session_id: str, title: str = "", profile_name: str = "default"):
        return self.sessions.create_session(session_id, title, profile_name)

    # ... các method khác tiếp tục delegate 100% tương thích
```

---

## 4. Chuẩn hóa API Gateway & Định tuyến (`/api/v1/`)

### 4.1 Bảng Ánh xạ API: Legacy -> Chuẩn hóa V1

| Domain | Tuyến đường Cũ (Legacy) | Tuyến đường Chuẩn hóa Mới (V1) | Tình trạng & Chuyển giao |
| :--- | :--- | :--- | :--- |
| **Workforce** | `/employees`, `/employees/templates`, `/api/workforce` | `/api/v1/workforce/agents`, `/api/v1/workforce/templates` | V1 là chuẩn chính, legacy hỗ trợ qua router adapter |
| **Chat & Sessions** | `/chat`, `/api/chat`, `/sessions`, `/api/sessions` | `/api/v1/chat/completions`, `/api/v1/chat/sessions` | Tự động proxy hoặc redirect về V1 |
| **Living Spaces** | `/spaces`, `/api/spaces` | `/api/v1/spaces`, `/api/v1/spaces/{id}/pages` | Giữ tương thích đồng thời mount tại `/api/v1/spaces` |
| **Kanban** | `/kanban`, `/projects`, `/api/kanban` | `/api/v1/kanban/projects`, `/api/v1/kanban/tasks` | Mount song song `/api/v1/kanban` |
| **Automation & Cron** | `/cron`, `/workflows` | `/api/v1/automations/cron`, `/api/v1/automations/workflows` | Chuẩn hóa prefix `/api/v1/automations` |
| **Settings & Systems** | `/settings`, `/system`, `/models`, `/env`, `/mcp` | `/api/v1/settings/models`, `/api/v1/settings/env`, `/api/v1/settings/mcp` | Tích hợp vào `/api/v1/settings` |

### 4.2 Tái cấu trúc `src/api/main.py`
`main.py` được tối giản chỉ làm đúng 3 việc:
1. **Khởi tạo FastAPI Application** (CORS middleware, lifespan handler, logging).
2. **Mount Gateway Router Tổng hợp (`api_v1_router`)**:
   ```python
   api_v1_router = APIRouter(prefix="/api/v1")
   api_v1_router.include_router(workforce_router, prefix="/workforce", tags=["Workforce"])
   api_v1_router.include_router(chat_router, prefix="/chat", tags=["Chat"])
   api_v1_router.include_router(spaces_router, prefix="/spaces", tags=["Spaces"])
   api_v1_router.include_router(kanban_router, prefix="/kanban", tags=["Kanban"])
   api_v1_router.include_router(settings_router, prefix="/settings", tags=["Settings"])
   app.include_router(api_v1_router)
   ```
3. **Đăng ký Global Exception Handlers & Mount Legacy Compatibility Proxy**:
   - Tự động chuyển tiếp yêu cầu từ URL cũ sang URL V1 mà không gây lỗi 404 cho client chưa cập nhật.

---

## 5. Chuẩn hóa API Response Envelope & Error Handling

### 5.1 Cấu trúc Response Envelope (`src/api/common/response.py`)

Tất cả các API mới của V1 sẽ tuân thủ cấu trúc đồng nhất:

```python
from typing import Generic, TypeVar, Optional, Any
from pydantic import BaseModel, Field
import time

T = TypeVar("T")

class ApiMeta(BaseModel):
    timestamp: float = Field(default_factory=time.time)
    version: str = "v1"

class ApiError(BaseModel):
    code: str
    message: str
    details: Optional[Any] = None

class ApiResponse(BaseModel, Generic[T]):
    success: bool = True
    data: Optional[T] = None
    error: Optional[ApiError] = None
    meta: ApiMeta = Field(default_factory=ApiMeta)

    @classmethod
    def ok(cls, data: T) -> "ApiResponse[T]":
        return cls(success=True, data=data, error=None)

    @classmethod
    def fail(cls, code: str, message: str, details: Optional[Any] = None) -> "ApiResponse[T]":
        return cls(success=False, data=None, error=ApiError(code=code, message=message, details=details))
```

### 5.2 Xử lý Lỗi Toàn cục (`src/api/common/exceptions.py`)

Định nghĩa hệ thống phân cấp lỗi ứng dụng rõ ràng thay cho việc ném generic `Exception`:

```python
class AgentOSException(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400, details: Any = None):
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details
        super().__init__(message)

class ResourceNotFoundError(AgentOSException):
    def __init__(self, resource: str, identifier: str):
        super().__init__(
            code="RESOURCE_NOT_FOUND",
            message=f"{resource} '{identifier}' không tồn tại.",
            status_code=404
        )

class ResourceConflictError(AgentOSException):
    def __init__(self, message: str):
        super().__init__(code="RESOURCE_CONFLICT", message=message, status_code=409)

class ValidationFailedError(AgentOSException):
    def __init__(self, message: str, details: Any = None):
        super().__init__(code="VALIDATION_FAILED", message=message, status_code=422, details=details)
```

FastAPI Handler bắt lỗi tự động đóng gói về `ApiResponse`:
```python
@app.exception_handler(AgentOSException)
async def agent_os_exception_handler(request: Request, exc: AgentOSException):
    return JSONResponse(
        status_code=exc.status_code,
        content=ApiResponse.fail(code=exc.code, message=exc.message, details=exc.details).dict()
    )
```

---

## 6. Kế hoạch Kiểm thử & Ma trận Nghiệm thu (Testing & Verification Matrix)

Để đảm bảo tuân thủ nghiêm ngặt nguyên tắc **"Không khẳng định bất kỳ điều gì hoạt động tốt nếu chưa tự mình kiểm chứng"**, Giai đoạn 2 yêu cầu 4 lớp kiểm thử độc lập:

### 6.1 Ma trận Kiểm thử

| Lớp Kiểm thử | File Test Mục tiêu | Nội dung Kiểm chứng |
| :--- | :--- | :--- |
| **1. Unit Tests Repositories** | `tests/repositories/test_agent_repo.py`<br>`tests/repositories/test_session_repo.py`<br>`tests/repositories/test_space_repo.py` | Kiểm tra độc lập từng repository với isolated test DB: CRUD profiles, employees, sessions, space pages, transaction rollback khi có lỗi. |
| **2. Facade Parity Tests** | `tests/test_memory_db_facade_parity.py` | Kiểm chứng `memory_db` gọi qua `MemoryDBFacade` trả về kết quả 100% đồng nhất so với implementation cũ. |
| **3. API Gateway & Routing** | `tests/api/test_v1_gateway_routing.py` | Kiểm chứng tất cả endpoint `/api/v1/...` trả về đúng status, header và response envelope chuẩn. Kiểm tra backward compatibility cho URL cũ. |
| **4. Regression Suite** | `tests/test_workforce_api.py`<br>`tests/test_phase1_e2e.py`<br>`npm --prefix web run test` | Chạy toàn bộ test suites của Giai đoạn 1 và toàn bộ frontend test để đảm bảo 0% regression. |

### 6.2 Tiêu chí Hoàn thành Giai đoạn 2 (Definition of Done)
1. Thư mục `src/repositories/` được triển khai hoàn chỉnh với 6 domain repositories và kế thừa `BaseRepository`.
2. `src/memory/db.py` đóng vai trò Facade mỏng, chuyển tiếp toàn bộ truy vấn về các repositories tương ứng.
3. `src/api/main.py` được dọn dẹp, mount `api_v1_router` làm cổng API chính.
4. Xóa bỏ hoàn toàn hàm vá víu `_auto_heal_missing_claimed_files`.
5. 100% tests mới và cũ (cả backend lẫn frontend) vượt qua thành công với kết quả `PASSED`.
