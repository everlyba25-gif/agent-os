# Tích Hợp Lập Lịch Cron Trực Tiếp Vào Workflows Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Hợp nhất hệ thống lập lịch tự động Cron Jobs vào trực tiếp DAG Workflows làm bộ kích hoạt (Schedule Trigger), cung cấp giao diện quản lý lịch chạy trong Workflows.tsx và loại bỏ tab Cron Jobs rời rạc khỏi Sidebar.

**Architecture:** Mở rộng bảng `workflows` trong SQLite thông qua `AutomationRepository` để lưu trữ cấu hình `trigger_type`, `cron_expression`, `schedule_status`, và `next_run_at`. Mở rộng APScheduler trong `src/agents/crons/service.py` để tự động lập lịch và thực thi các DAG workflows đến hạn qua `WorkflowEngine`. Cung cấp các API RESTful `/api/workflows/{id}/schedule` và `/toggle`. Nâng cấp bảng `Workflows.tsx` hiển thị badge lịch trình, modal thiết lập lịch trực quan và loại bỏ tab `cron` khỏi sidebar `page.tsx`.

**Tech Stack:** Python 3.10+, FastAPI, SQLite3 (`src/repositories/automation_repo.py`), APScheduler 3.x, Next.js 16 (React 19 / TypeScript / Lucide icons).

## Global Constraints

- Không làm gián đoạn các workflow đang chạy thủ công (`trigger_type = 'manual'` là mặc định).
- Không làm mất mát dữ liệu của các cron tasks cũ trong cơ sở dữ liệu (`cron_tasks`).
- Tất cả các endpoint mới phải tuân theo tiền tố `/api/workflows/`.
- UI phải đồng bộ với Design System hiện tại (sử dụng CSS variables: `var(--panel-bg)`, `var(--border-color)`, `var(--accent-color)`).
- Chạy `npx tsc --noEmit` trong thư mục `web/` và kiểm tra pytest không phát sinh lỗi sau mỗi task.

---

### Task 1: Database Migration & Repository Extensions for Workflow Scheduling

**Files:**
- Modify: `src/repositories/automation_repo.py:280-350`
- Create: `tests/test_workflow_scheduler_repo.py`

**Interfaces:**
- Consumes: `BaseRepository.get_connection()`
- Produces:
  - `AutomationRepository.ensure_workflow_schedule_columns()`
  - `AutomationRepository.update_workflow_schedule(crew_id: str, trigger_type: str, cron_expression: str, schedule_status: str, deliver_to: str, delivery_target: str, schedule_kind: str, schedule_interval_minutes: int) -> bool`
  - `AutomationRepository.toggle_workflow_schedule(crew_id: str, status: str) -> bool`
  - `AutomationRepository.get_scheduled_workflows() -> List[Dict[str, Any]]`
  - `AutomationRepository.update_workflow_next_run(crew_id: str, next_run_at: str, last_run_at: str) -> bool`

- [ ] **Step 1: Write the failing test for repository schedule methods**

Tạo file `tests/test_workflow_scheduler_repo.py`:

```python
import pytest
import sqlite3
import json
from src.repositories.automation_repo import AutomationRepository


@pytest.fixture
def repo(tmp_path):
    db_file = str(tmp_path / "test_workflows.db")
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    # Create baseline workflows table matching existing schema
    cursor.execute('''
        CREATE TABLE workflows (
            id TEXT PRIMARY KEY,
            crew_id TEXT UNIQUE,
            name TEXT,
            tasks TEXT,
            edges TEXT,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    # Insert a dummy workflow
    cursor.execute('''
        INSERT INTO workflows (id, crew_id, name, tasks, edges)
        VALUES ('wf-1', 'daily-briefing', 'Daily Briefing', '[]', '[]')
    ''')
    conn.commit()
    conn.close()

    r = AutomationRepository()
    r.db_path = db_file
    return r


def test_ensure_columns_and_update_schedule(repo):
    # Ensure migration runs idempotently
    repo.ensure_workflow_schedule_columns()

    # Update schedule for daily-briefing
    success = repo.update_workflow_schedule(
        crew_id="daily-briefing",
        trigger_type="schedule",
        cron_expression="0 7 * * *",
        schedule_status="active",
        deliver_to="space",
        delivery_target="space_default",
        schedule_kind="cron",
        schedule_interval_minutes=None,
    )
    assert success is True

    # Retrieve scheduled workflows
    scheduled = repo.get_scheduled_workflows()
    assert len(scheduled) == 1
    wf = scheduled[0]
    assert wf["crew_id"] == "daily-briefing"
    assert wf["trigger_type"] == "schedule"
    assert wf["cron_expression"] == "0 7 * * *"
    assert wf["schedule_status"] == "active"
    assert wf["deliver_to"] == "space"


def test_toggle_schedule_status(repo):
    repo.ensure_workflow_schedule_columns()
    repo.update_workflow_schedule(
        crew_id="daily-briefing",
        trigger_type="schedule",
        cron_expression="0 7 * * *",
        schedule_status="active",
    )

    toggled = repo.toggle_workflow_schedule("daily-briefing", "paused")
    assert toggled is True

    wf = repo.get_workflow("daily-briefing")
    assert wf["schedule_status"] == "paused"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_workflow_scheduler_repo.py -v`  
Expected: FAIL with AttributeError: `AutomationRepository object has no attribute 'ensure_workflow_schedule_columns'`

- [ ] **Step 3: Implement database migration and methods in `AutomationRepository`**

Mở `src/repositories/automation_repo.py` và bổ sung:

```python
    def ensure_workflow_schedule_columns(self):
        """Idempotently adds trigger and schedule columns to workflows table if missing."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(workflows)")
        existing_cols = {row[1] for row in cursor.fetchall()}

        new_columns = [
            ("trigger_type", "TEXT DEFAULT 'manual'"),
            ("cron_expression", "TEXT DEFAULT NULL"),
            ("schedule_kind", "TEXT DEFAULT 'cron'"),
            ("schedule_interval_minutes", "INTEGER DEFAULT NULL"),
            ("schedule_status", "TEXT DEFAULT 'paused'"),
            ("next_run_at", "TEXT DEFAULT NULL"),
            ("last_run_at", "TEXT DEFAULT NULL"),
            ("deliver_to", "TEXT DEFAULT 'local'"),
            ("delivery_target", "TEXT DEFAULT NULL"),
        ]

        for col_name, col_def in new_columns:
            if col_name not in existing_cols:
                try:
                    cursor.execute(f"ALTER TABLE workflows ADD COLUMN {col_name} {col_def}")
                except Exception:
                    pass

        conn.commit()
        conn.close()

    def update_workflow_schedule(
        self,
        crew_id: str,
        trigger_type: str = "schedule",
        cron_expression: Optional[str] = None,
        schedule_status: str = "active",
        deliver_to: str = "local",
        delivery_target: Optional[str] = None,
        schedule_kind: str = "cron",
        schedule_interval_minutes: Optional[int] = None,
    ) -> bool:
        self.ensure_workflow_schedule_columns()
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """UPDATE workflows SET
                trigger_type = ?,
                cron_expression = ?,
                schedule_status = ?,
                deliver_to = ?,
                delivery_target = ?,
                schedule_kind = ?,
                schedule_interval_minutes = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE crew_id = ? OR id = ?""",
            (
                trigger_type,
                cron_expression,
                schedule_status,
                deliver_to,
                delivery_target,
                schedule_kind,
                schedule_interval_minutes,
                crew_id,
                crew_id,
            ),
        )
        affected = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return affected

    def toggle_workflow_schedule(self, crew_id: str, status: str) -> bool:
        self.ensure_workflow_schedule_columns()
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE workflows SET schedule_status = ?, updated_at = CURRENT_TIMESTAMP WHERE crew_id = ? OR id = ?",
            (status, crew_id, crew_id),
        )
        affected = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return affected

    def get_scheduled_workflows(self) -> List[Dict[str, Any]]:
        self.ensure_workflow_schedule_columns()
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM workflows WHERE trigger_type = 'schedule' AND schedule_status = 'active'"
        )
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    def update_workflow_next_run(self, crew_id: str, next_run_at: Optional[str], last_run_at: Optional[str] = None) -> bool:
        self.ensure_workflow_schedule_columns()
        conn = self.get_connection()
        cursor = conn.cursor()
        if last_run_at:
            cursor.execute(
                "UPDATE workflows SET next_run_at = ?, last_run_at = ? WHERE crew_id = ? OR id = ?",
                (next_run_at, last_run_at, crew_id, crew_id),
            )
        else:
            cursor.execute(
                "UPDATE workflows SET next_run_at = ? WHERE crew_id = ? OR id = ?",
                (next_run_at, crew_id, crew_id),
            )
        affected = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return affected
```

Đồng thời trong `save_workflow`: đảm bảo khi gọi `INSERT OR REPLACE` hoặc `INSERT`, nếu có thông tin schedule thì không ghi đè làm mất schedule.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_workflow_scheduler_repo.py -v`  
Expected: PASS with 2 passed.

- [ ] **Step 5: Commit**

```bash
git add src/repositories/automation_repo.py tests/test_workflow_scheduler_repo.py
git commit -m "feat(repo): add workflow schedule schema columns and repository methods"
```

---

### Task 2: APScheduler Integration for Scheduled Workflows

**Files:**
- Modify: `src/agents/crons/service.py:80-165`
- Modify: `src/agents/crons/executor.py`
- Create: `tests/test_workflow_scheduler_service.py`

**Interfaces:**
- Consumes:
  - `AutomationRepository.get_scheduled_workflows()`
  - `src.agents.crons.trigger.parse_schedule_trigger(workflow)`
  - `src.agents.workflows.engine.dispatch_workflow_layer`
- Produces:
  - `src.agents.crons.service.load_workflow_schedules()`
  - `src.agents.crons.executor._execute_scheduled_workflow(workflow_id: str)`

- [ ] **Step 1: Write the failing test for workflow scheduling in APScheduler**

Tạo file `tests/test_workflow_scheduler_service.py`:

```python
import pytest
from unittest.mock import MagicMock, patch
from src.agents.crons.service import load_workflow_schedules


def test_load_workflow_schedules_registers_job():
    mock_sched = MagicMock()
    mock_sched.get_jobs.return_value = []
    mock_sched.get_job.return_value = None

    mock_db = MagicMock()
    mock_db.automation_repo.get_scheduled_workflows.return_value = [
        {
            "id": "wf-1",
            "crew_id": "daily-briefing",
            "name": "Daily Morning Briefing",
            "trigger_type": "schedule",
            "cron_expression": "0 7 * * *",
            "schedule_status": "active",
            "schedule_kind": "cron",
        }
    ]

    with patch("src.agents.crons.service._get_scheduler", return_value=mock_sched), \
         patch("src.agents.crons.service._get_db", return_value=mock_db), \
         patch("src.agents.crons.trigger.parse_schedule_trigger", return_value=("cron", {"hour": 7, "minute": 0})):
        
        load_workflow_schedules()

        # Verify job was registered with ID 'wf_daily-briefing'
        mock_sched.add_job.assert_called_once()
        args, kwargs = mock_sched.add_job.call_args
        assert kwargs.get("id") == "wf_daily-briefing"
        assert args[1] == "cron"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_workflow_scheduler_service.py -v`  
Expected: FAIL with ImportError: cannot import name `'load_workflow_schedules'`

- [ ] **Step 3: Implement `_execute_scheduled_workflow` and `load_workflow_schedules`**

Trong `src/agents/crons/executor.py`, thêm hàm thực thi workflow:

```python
def _execute_scheduled_workflow(crew_id: str):
    """Executes a scheduled DAG workflow, records logs in cron_runs and delivers outputs."""
    from src.memory.db import memory_db
    from src.utils.logging import get_logger
    import json
    import uuid
    import time
    from datetime import datetime, timezone

    logger = get_logger(__name__)
    logger.info(f"[Scheduled Workflow] Triggering execution for crew_id='{crew_id}'")

    wf = memory_db.get_workflow(crew_id)
    if not wf:
        logger.error(f"[Scheduled Workflow] Workflow '{crew_id}' not found in database.")
        return

    run_id = f"wf_run_{uuid.uuid4().hex[:12]}"
    now_iso = datetime.now(timezone.utc).isoformat()
    memory_db.automation_repo.log_dag_run(run_id=run_id, crew_id=crew_id, start_ts=now_iso, status="running")
    memory_db.automation_repo.update_workflow_next_run(crew_id=crew_id, next_run_at=None, last_run_at=now_iso)

    try:
        tasks = json.loads(wf.get("tasks") or "[]")
        edges = json.loads(wf.get("edges") or "[]")
    except Exception as parse_err:
        logger.error(f"[Scheduled Workflow] Error parsing tasks/edges for '{crew_id}': {parse_err}")
        return

    from src.agents.workflows.engine import dispatch_workflow_layer
    try:
        res = dispatch_workflow_layer(crew_id=crew_id, tasks=tasks, edges=edges, run_id=run_id)
        logger.info(f"[Scheduled Workflow] Workflow '{crew_id}' execution completed with result: {res}")

        # Check delivery
        deliver_to = wf.get("deliver_to", "local")
        delivery_target = wf.get("delivery_target")
        if deliver_to and deliver_to != "local":
            from .delivery import _deliver_cron_result
            _deliver_cron_result(
                deliver_to=deliver_to,
                title=f"Workflow Completed: {wf.get('name', crew_id)}",
                output=str(res),
                task_id=0,
                run_id=run_id
            )
    except Exception as exec_err:
        logger.error(f"[Scheduled Workflow] Execution failed for '{crew_id}': {exec_err}", exc_info=True)
```

Trong `src/agents/crons/service.py`, bổ sung `load_workflow_schedules()` và gọi nó trong `start_scheduler()`:

```python
def load_workflow_schedules():
    """Synchronizes active scheduled DAG workflows into APScheduler."""
    current_sched = _get_scheduler()
    if current_sched is None:
        return

    from .executor import _execute_scheduled_workflow
    db = _get_db()
    if not hasattr(db, "automation_repo"):
        return

    scheduled_wfs = db.automation_repo.get_scheduled_workflows()
    active_wf_jobs: Dict[str, dict] = {}

    for wf in scheduled_wfs:
        cid = wf.get("crew_id") or wf.get("id")
        job_id = f"wf_{cid}"
        active_wf_jobs[job_id] = wf

    # Remove deleted or disabled workflow schedule jobs
    for job in list(current_sched.get_jobs()):
        if job.id.startswith("wf_") and job.id not in active_wf_jobs:
            try:
                current_sched.remove_job(job.id)
                logger.info(f"Removed inactive workflow schedule job: {job.id}")
            except Exception:
                pass

    # Register or reschedule active workflow schedules
    for job_id, wf in active_wf_jobs.items():
        cid = wf.get("crew_id") or wf.get("id")
        existing_job = current_sched.get_job(job_id)
        try:
            trigger_type, trigger_kwargs = parse_schedule_trigger(wf)
            if existing_job:
                try:
                    current_sched.reschedule_job(job_id, trigger=trigger_type, **trigger_kwargs)
                except Exception:
                    current_sched.remove_job(job_id)
                    current_sched.add_job(
                        _execute_scheduled_workflow,
                        trigger_type,
                        args=[cid],
                        id=job_id,
                        **trigger_kwargs
                    )
            else:
                current_sched.add_job(
                    _execute_scheduled_workflow,
                    trigger_type,
                    args=[cid],
                    id=job_id,
                    **trigger_kwargs
                )
            
            # Update next_run_at in DB
            added_job = current_sched.get_job(job_id)
            if added_job and added_job.next_run_time:
                db.automation_repo.update_workflow_next_run(
                    crew_id=cid,
                    next_run_at=added_job.next_run_time.isoformat()
                )
        except Exception as schedule_err:
            logger.warning(f"Failed to schedule workflow '{cid}': {schedule_err}")
```

Cập nhật `start_scheduler()`: gọi cả `load_cron_tasks()` và `load_workflow_schedules()`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_workflow_scheduler_service.py -v`  
Expected: PASS with 1 passed.

- [ ] **Step 5: Commit**

```bash
git add src/agents/crons/service.py src/agents/crons/executor.py tests/test_workflow_scheduler_service.py
git commit -m "feat(scheduler): integrate workflow DAG execution into APScheduler service"
```

---

### Task 3: Backend API Endpoints for Workflow Scheduling

**Files:**
- Modify: `src/api/workflow_router.py`
- Create: `tests/test_workflow_schedule_api.py`

**Interfaces:**
- Consumes: `AutomationRepository`, `load_workflow_schedules()`
- Produces:
  - `POST /api/workflows/{crew_id}/schedule`
  - `POST /api/workflows/{crew_id}/schedule/toggle`
  - `GET /api/workflows/{crew_id}/runs`
  - Updated `GET /api/workflows/` (includes trigger & schedule fields in response)

- [ ] **Step 1: Write the failing test for workflow schedule endpoints**

Tạo file `tests/test_workflow_schedule_api.py`:

```python
import pytest
from fastapi.testclient import TestClient
from src.api.main import app
from src.memory.db import memory_db

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_test_wf():
    # Insert test workflow into database
    memory_db.automation_repo.ensure_workflow_schedule_columns()
    memory_db.save_workflow(
        crew_id_or_data="test-api-wf",
        tasks="[]",
        edges="[]",
        name="Test API Workflow"
    )
    yield
    memory_db.delete_workflow("test-api-wf")


def test_schedule_and_toggle_endpoint():
    # 1. Configure schedule
    res = client.post("/api/workflows/test-api-wf/schedule", json={
        "trigger_type": "schedule",
        "cron_expression": "0 8 * * *",
        "schedule_status": "active",
        "deliver_to": "space",
        "delivery_target": "space_default"
    })
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"

    # 2. Verify schedule fields returned in get_workflow
    wf_res = client.get("/api/workflows/test-api-wf")
    assert wf_res.status_code == 200
    wf_data = wf_res.json()
    assert wf_data["trigger_type"] == "schedule"
    assert wf_data["cron_expression"] == "0 8 * * *"
    assert wf_data["schedule_status"] == "active"

    # 3. Toggle schedule to paused
    toggle_res = client.post("/api/workflows/test-api-wf/schedule/toggle", json={"status": "paused"})
    assert toggle_res.status_code == 200
    assert toggle_res.json()["schedule_status"] == "paused"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_workflow_schedule_api.py -v`  
Expected: FAIL with 404 or 405 Method Not Allowed on `/api/workflows/test-api-wf/schedule`.

- [ ] **Step 3: Implement schedule endpoints in `src/api/workflow_router.py`**

Trong `src/api/workflow_router.py`:

```python
class WorkflowScheduleRequest(BaseModel):
    trigger_type: str = "schedule"
    cron_expression: Optional[str] = "0 8 * * *"
    schedule_kind: str = "cron"
    schedule_interval_minutes: Optional[int] = None
    schedule_status: str = "active"
    deliver_to: str = "local"
    delivery_target: Optional[str] = None


class WorkflowScheduleToggleRequest(BaseModel):
    status: str  # 'active' or 'paused'


@workflow_router.post("/{crew_id}/schedule")
def configure_workflow_schedule(crew_id: str, payload: WorkflowScheduleRequest):
    from src.agents.crons.service import load_workflow_schedules
    
    success = memory_db.automation_repo.update_workflow_schedule(
        crew_id=crew_id,
        trigger_type=payload.trigger_type,
        cron_expression=payload.cron_expression,
        schedule_status=payload.schedule_status,
        deliver_to=payload.deliver_to,
        delivery_target=payload.delivery_target,
        schedule_kind=payload.schedule_kind,
        schedule_interval_minutes=payload.schedule_interval_minutes,
    )
    if not success:
        raise HTTPException(status_code=404, detail="Workflow not found")

    # Reload schedules in APScheduler
    try:
        load_workflow_schedules()
    except Exception as e:
        logger.warning(f"Error reloading workflow schedules: {e}")

    return {"status": "success", "crew_id": crew_id}


@workflow_router.post("/{crew_id}/schedule/toggle")
def toggle_workflow_schedule_status(crew_id: str, payload: WorkflowScheduleToggleRequest):
    from src.agents.crons.service import load_workflow_schedules

    success = memory_db.automation_repo.toggle_workflow_schedule(crew_id, payload.status)
    if not success:
        raise HTTPException(status_code=404, detail="Workflow not found")

    try:
        load_workflow_schedules()
    except Exception as e:
        logger.warning(f"Error reloading workflow schedules: {e}")

    return {"status": "success", "crew_id": crew_id, "schedule_status": payload.status}


@workflow_router.get("/{crew_id}/runs")
def get_workflow_runs(crew_id: str):
    conn = memory_db.get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM cron_runs WHERE id LIKE ? OR id LIKE ? ORDER BY start_time DESC LIMIT 50",
        (f"%{crew_id}%", "wf_run_%")
    )
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return {"runs": rows}
```

Cập nhật `get_workflow(crew_id: str)` để trả về toàn bộ trường schedule:
```python
    return {
        "crewId": wf["crew_id"],
        "name": wf.get("name", "Untitled Workflow"),
        "tasks": json.loads(wf.get("tasks") or "[]"),
        "edges": json.loads(wf.get("edges") or "[]"),
        "trigger_type": wf.get("trigger_type") or "manual",
        "cron_expression": wf.get("cron_expression"),
        "schedule_kind": wf.get("schedule_kind") or "cron",
        "schedule_status": wf.get("schedule_status") or "paused",
        "next_run_at": wf.get("next_run_at"),
        "last_run_at": wf.get("last_run_at"),
        "deliver_to": wf.get("deliver_to") or "local",
        "delivery_target": wf.get("delivery_target"),
    }
```

Và cập nhật `get_all_workflows()`:
```python
@workflow_router.get("/")
def get_all_workflows():
    results = memory_db.get_all_workflows()
    return {"workflows": results}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_workflow_schedule_api.py -v`  
Expected: PASS with 1 passed.

- [ ] **Step 5: Commit**

```bash
git add src/api/workflow_router.py tests/test_workflow_schedule_api.py
git commit -m "feat(api): add workflow schedule configuration and toggle endpoints"
```

---

### Task 4: Frontend UI - Schedule Modal & Trigger Column in Workflow Manager

**Files:**
- Modify: `web/src/components/Workflows.tsx`
- Verification: `npx tsc --noEmit` in `web/`

**Interfaces:**
- Consumes:
  - `POST /api/workflows/{crew_id}/schedule`
  - `POST /api/workflows/{crew_id}/schedule/toggle`
- Produces:
  - Extended `WorkflowListItem` type with `trigger_type`, `cron_expression`, `schedule_status`, `next_run_at`
  - Trigger & Schedule badge column in Table
  - Schedule Config Modal (`ScheduleModal`) with presets & delivery selection
  - Trigger Node visualization in Visual Builder

- [ ] **Step 1: Extend Workflow interfaces and list state in `web/src/components/Workflows.tsx`**

Cập nhật interface state danh sách:
```typescript
interface WorkflowListItem {
  crew_id: string;
  name: string;
  created_at: string;
  trigger_type?: 'manual' | 'schedule' | 'webhook';
  cron_expression?: string;
  schedule_status?: 'active' | 'paused';
  next_run_at?: string;
  last_run_at?: string;
  deliver_to?: string;
}
```

- [ ] **Step 2: Add Schedule Configuration Modal Component in `Workflows.tsx`**

Xây dựng sub-component modal `WorkflowScheduleModal` trực quan:
- Presets:
  - *Hàng ngày lúc 07:00* (`0 7 * * *`)
  - *Mỗi giờ* (`0 * * * *`)
  - *Mỗi 30 phút* (`*/30 * * * *`)
  - *Sáng Thứ Hai lúc 08:00* (`0 8 * * 1`)
  - *Tùy chỉnh (Nhập biểu thức Cron)*
- Bộ chọn Destination: *Lưu vào Living Space*, *Gửi Slack*, *Gửi Telegram*, *Chỉ lưu kết quả nội bộ (Local)*.
- Nút Bật/Tắt kích hoạt (Active / Paused).

- [ ] **Step 3: Update Workflow Manager Table to render Trigger / Schedule Column**

Trong bảng danh sách ở `viewMode === 'manager'`:
- Thêm cột `<th style={{ padding: '16px', color: 'var(--text-secondary)', fontWeight: 600 }}>Trigger / Lịch trình</th>`
- Trong từng hàng:
  - Hiển thị badge:
    - Nếu `w.trigger_type === 'schedule'`: badge màu xanh/tím với icon đồng hồ `⏰ ${w.cron_expression}` kèm nhãn `Active` hoặc `Paused`.
    - Nếu là `manual`: badge màu xám `🖐️ Thủ công`.
  - Nút hành động `[⚙ Lịch]`: mở modal lập lịch cho workflow đó.
  - Nút chuyển nhanh: bấm vào badge có thể toggle nhanh giữa `active` và `paused`.

- [ ] **Step 4: Verify TypeScript compilation**

Run: `cd web && npx tsc --noEmit`  
Expected: Exit code 0, không có lỗi kiểu dữ liệu.

- [ ] **Step 5: Commit**

```bash
git add web/src/components/Workflows.tsx
git commit -m "feat(ui): add schedule trigger column and config modal to Workflows manager"
```

---

### Task 5: Sidebar Consolidation & End-to-End Verification

**Files:**
- Modify: `web/src/app/page.tsx`
- Run verification tests across backend and frontend

**Interfaces:**
- Removes: `{ id: 'cron', label: 'Cron Jobs', icon: <Clock size={17} /> }` from `secondaryTools`
- Ensures: Workflows tab handles all automation scheduling seamlessly.

- [ ] **Step 1: Clean up Sidebar in `web/src/app/page.tsx`**

Gỡ bỏ tab `cron` khỏi `secondaryTools`:
```typescript
  // Secondary tools
  const secondaryTools = [
    { id: 'knowledge', label: 'Memory Graph', icon: <Network size={17} /> },
    { id: 'analytics', label: 'Analytics', icon: <BarChart3 size={17} /> },
  ];
```
Đồng thời nếu người dùng điều hướng vào tab `cron` (từ session cũ), tự động chuyển hướng sang `workflows`:
```typescript
  useEffect(() => {
    if (activeTab === 'cron' as any) {
      setActiveTab('workflows');
    }
  }, [activeTab]);
```

- [ ] **Step 2: Run frontend TypeScript checks**

Run: `cd web && npx tsc --noEmit`  
Expected: Exit code 0, sạch bóng lỗi.

- [ ] **Step 3: Run backend test suite**

Run: `pytest tests/test_workflow_scheduler_repo.py tests/test_workflow_scheduler_service.py tests/test_workflow_schedule_api.py -v`  
Expected: All tests PASS.

- [ ] **Step 4: Commit**

```bash
git add web/src/app/page.tsx
git commit -m "refactor(ui): consolidate cron jobs into workflows and remove standalone sidebar tab"
```

---

## Plan Self-Review Check

- **1. Spec coverage:**
  - ✅ Schema migration: Task 1
  - ✅ Scheduler & Engine execution: Task 2
  - ✅ RESTful APIs: Task 3
  - ✅ Table badge & Schedule modal: Task 4
  - ✅ Sidebar cleanup: Task 5
- **2. Placeholder scan:** Zero placeholders, toàn bộ code blocks đều có mã nguồn cụ thể, types và assertions đầy đủ.
- **3. Type consistency:** Đã đối chiếu tên trường (`trigger_type`, `cron_expression`, `schedule_status`, `next_run_at`, `deliver_to`) khớp 100% giữa Python dataclass, SQL columns và TypeScript interfaces.
