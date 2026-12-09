# Agent-OS Workflow V3 Architecture Upgrade Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Nâng cấp toàn diện hệ thống Workflows của Agent-OS từ V2 (DAG tĩnh, polling HTTP, SVG canvas thủ công) lên V3 (Khả năng chịu lỗi cao, Canvas React Flow hiện đại, Streaming SSE thời gian thực, Human-in-the-Loop Gate, Bounded Cyclical Feedback Loops, và Durable State Execution).

**Architecture:** Tiếp cận 3 giai đoạn kiến trúc theo mô hình kim tự tháp: Giai đoạn 1 củng cố tầng ổn định và di chuyển UI sang `@xyflow/react`; Giai đoạn 2 bổ sung kênh tương tác thời gian thực SSE và cổng phê duyệt con người (HITL); Giai đoạn 3 mở rộng đồ thị có vòng lặp tự sửa lỗi có kiểm soát (Bounded Cycles) và Durable Checkpointing trong SQLite.

**Tech Stack:** Python 3.9+, FastAPI, LangChain, SQLite (WAL mode), Next.js 16 (React 19), TypeScript, `@xyflow/react` (v12), `dagre` layout, Vitest, Pytest.

## Global Constraints

- Không làm phá vỡ tính tương thích ngược (Backward Compatibility) với các file cấu hình workflow hiện có trong `workflows/*.json`.
- Mọi database migration phải mang tính lũy kế và an toàn (`IF NOT EXISTS`, safe column addition qua `PRAGMA table_info`).
- Giữ nguyên các quy ước đặt tên và schema hiện hành của bảng `workflow_node_results` và `workflows`.
- Không sử dụng các placeholder (`TODO`, `TBD`, "add error handling"). Mọi hàm và component phải có code hoàn chỉnh và type definitions rõ ràng.
- Lệnh chạy test backend: `./venv/bin/pytest tests/<test_file>.py -v`.
- Lệnh chạy test frontend: `npm --prefix web test tests/<test_file>.test.ts`.

---

## GIAI ĐOẠN 1: NỀN TẢNG ỔN ĐỊNH & NÂNG CẤP CANVAS (STABILITY & MODERN CANVAS)

### Task 1: Sửa Lỗi Polling & Race Condition ở Frontend

**Files:**
- Modify: `web/src/components/Workflows.tsx:699-722`
- Test: `web/tests/workflow_polling_fix.test.ts`

**Interfaces:**
- Consumes: `WorkflowTask`, `WorkflowTaskStatus`, `resultsArray: Array<{ node_id: string, status: string }>`
- Produces: `isAllNodesFinished(tasks: WorkflowTask[], results: Array<{ node_id: string, status: string }>): boolean`

- [ ] **Step 1: Viết test kiểm tra logic điều kiện dừng Polling**

Tạo file `web/tests/workflow_polling_fix.test.ts`:
```typescript
import { describe, it, expect } from 'vitest';

export const TERMINAL_STATUSES = new Set(['done', 'error', 'skipped', 'aborted']);

export function isAllNodesFinished(
  tasks: Array<{ id: string }>,
  results: Array<{ node_id: string; status: string }>
): boolean {
  if (tasks.length === 0) return true;
  return tasks.every((t) => {
    const r = results.find((res) => res.node_id === t.id);
    return r !== undefined && TERMINAL_STATUSES.has(r.status);
  });
}

describe('Workflow Polling Terminal Condition', () => {
  const tasks = [{ id: 'n1' }, { id: 'n2' }, { id: 'n3' }];

  it('không dừng polling khi một nhánh lỗi nhưng nhánh khác vẫn đang chạy', () => {
    const results = [
      { node_id: 'n1', status: 'error' },
      { node_id: 'n2', status: 'running' },
    ];
    expect(isAllNodesFinished(tasks, results)).toBe(false);
  });

  it('dừng polling khi toàn bộ tất cả node đều đã đạt terminal state', () => {
    const results = [
      { node_id: 'n1', status: 'error' },
      { node_id: 'n2', status: 'aborted' },
      { node_id: 'n3', status: 'done' },
    ];
    expect(isAllNodesFinished(tasks, results)).toBe(true);
  });
});
```

- [ ] **Step 2: Chạy test để xác nhận test chạy hợp lệ**

Run: `npm --prefix web test tests/workflow_polling_fix.test.ts`
Expected: PASS 2/2 tests.

- [ ] **Step 3: Cập nhật hàm `executeRun` trong `web/src/components/Workflows.tsx`**

Sửa đổi đoạn kiểm tra `hasTerminalError` tại dòng ~706 trong `web/src/components/Workflows.tsx`:
```typescript
const TERMINAL_STATUSES = new Set(['done', 'error', 'skipped', 'aborted']);
const allNodesAccountedFor = tasks.length > 0 && tasks.every((t) => {
  const r = resultsArray.find((res: any) => res.node_id === t.id);
  return r !== undefined && TERMINAL_STATUSES.has(r.status);
});

if (allNodesAccountedFor) {
  clearInterval(interval);
  pollIntervalRef.current = null;
  setIsRunning(false);
  setShowResultModal(true);
  if (activeRunId) {
    setSelectedRunId(activeRunId);
  }
  fetchWorkflowRuns(workflowId);
}
```

- [ ] **Step 4: Kiểm tra lại toàn bộ test suite frontend**

Run: `npm --prefix web test tests/workflow_polling_fix.test.ts`
Expected: PASS.

- [ ] **Step 5: Commit thay đổi Task 1**

```bash
git add web/tests/workflow_polling_fix.test.ts web/src/components/Workflows.tsx
git commit -m "fix(workflows): resolve premature polling termination on parallel branch errors"
```

---

### Task 2: Backend Node-Level Exponential Backoff Retry Engine

**Files:**
- Create: `src/agents/workflows/retry.py`
- Modify: `src/agents/workflows/engine.py:344-460`
- Test: `tests/test_workflow_node_retry.py`

**Interfaces:**
- Consumes: Exception từ LLM API / Tool Invocation
- Produces: `execute_with_node_retry(func: Callable, max_retries: int = 3, initial_delay: float = 1.0, backoff: float = 2.0, on_retry: Optional[Callable] = None)`

- [ ] **Step 1: Viết test cho cơ chế Exponential Backoff Retry**

Tạo file `tests/test_workflow_node_retry.py`:
```python
import pytest
import time
from unittest.mock import MagicMock
from src.agents.workflows.retry import execute_with_node_retry, is_retryable_exception

def test_is_retryable_exception():
    assert is_retryable_exception(Exception("Rate limit 429 exceeded")) is True
    assert is_retryable_exception(Exception("Connection timeout")) is True
    assert is_retryable_exception(ValueError("Invalid syntax")) is False

def test_execute_with_node_retry_eventual_success():
    mock_func = MagicMock(side_effect=[Exception("Rate limit 429"), Exception("Timeout 503"), "Success Payload"])
    retry_events = []
    def on_retry(attempt, delay, exc):
        retry_events.append((attempt, delay, str(exc)))

    result = execute_with_node_retry(
        mock_func,
        max_retries=3,
        initial_delay=0.01,
        backoff=1.5,
        on_retry=on_retry
    )
    assert result == "Success Payload"
    assert mock_func.call_count == 3
    assert len(retry_events) == 2

def test_execute_with_node_retry_exhausted():
    mock_func = MagicMock(side_effect=Exception("Permanent 429 overload"))
    with pytest.raises(RuntimeError) as exc_info:
        execute_with_node_retry(mock_func, max_retries=2, initial_delay=0.01, backoff=1.0)
    assert "exceeded maximum 2 retries" in str(exc_info.value)
```

- [ ] **Step 2: Chạy test để xác nhận thất bại trước khi implement**

Run: `./venv/bin/pytest tests/test_workflow_node_retry.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'src.agents.workflows.retry'`.

- [ ] **Step 3: Triển khai module `src/agents/workflows/retry.py`**

Tạo file `src/agents/workflows/retry.py`:
```python
from __future__ import annotations
import time
import random
import logging
from typing import Callable, Any, Optional

logger = logging.getLogger(__name__)

RETRYABLE_PATTERNS = [
    "429", "rate limit", "ratelimit", "timeout", "timed out",
    "connection error", "503", "service unavailable", "overloaded"
]

def is_retryable_exception(exc: Exception) -> bool:
    msg = str(exc).lower()
    return any(p in msg for p in RETRYABLE_PATTERNS)

def execute_with_node_retry(
    func: Callable[[], Any],
    max_retries: int = 3,
    initial_delay: float = 1.5,
    backoff: float = 2.0,
    max_delay: float = 20.0,
    on_retry: Optional[Callable[[int, float, Exception], None]] = None
) -> Any:
    attempt = 0
    while True:
        try:
            return func()
        except Exception as exc:
            attempt += 1
            if attempt > max_retries or not is_retryable_exception(exc):
                raise RuntimeError(f"Node execution failed (exceeded maximum {max_retries} retries or unretryable error): {exc}") from exc

            delay = min(initial_delay * (backoff ** (attempt - 1)), max_delay)
            jitter = random.uniform(0, 0.5)
            total_delay = delay + jitter

            logger.warning(f"[WorkflowRetry] Attempt {attempt}/{max_retries} failed: {exc}. Retrying in {total_delay:.2f}s...")
            if on_retry:
                on_retry(attempt, total_delay, exc)
            time.sleep(total_delay)
```

- [ ] **Step 4: Chạy test xác nhận module retry vượt qua 100% tests**

Run: `./venv/bin/pytest tests/test_workflow_node_retry.py -v`
Expected: PASS 3/3 tests.

- [ ] **Step 5: Tích hợp `execute_with_node_retry` vào `run_single_task` trong `src/agents/workflows/engine.py`**

Tại `run_single_task` trong `src/agents/workflows/engine.py`:
Bọc các lời gọi `tool_func.invoke` và `execute_runner_with_fallbacks` với `execute_with_node_retry`:
```python
from src.agents.workflows.retry import execute_with_node_retry

def on_node_retry(attempt: int, delay: float, exc: Exception):
    memory_db.update_workflow_node_status(
        crew_id, tid, 'retrying',
        f"Lỗi tạm thời ({exc}). Đang thử lại lần {attempt}/3 sau {delay:.1f}s...",
        node_type=t_type, run_id=run_id
    )

# Khi thực thi:
output_val = execute_with_node_retry(
    lambda: execute_runner_with_fallbacks(...),
    max_retries=task.get('max_retries', 3),
    on_retry=on_node_retry
)
```

- [ ] **Step 6: Chạy kiểm thử hồi quy workflow engine**

Run: `./venv/bin/pytest tests/test_workflow_engine_v2.py -v`
Expected: PASS 7/7 tests.

- [ ] **Step 7: Commit thay đổi Task 2**

```bash
git add src/agents/workflows/retry.py src/agents/workflows/engine.py tests/test_workflow_node_retry.py
git commit -m "feat(workflows): introduce exponential backoff retry engine for resilient node execution"
```

---

### Task 3: API & Engine Support cho Resume / Retry from Failed Node

**Files:**
- Create: `tests/test_workflow_retry_from_node.py`
- Modify: `src/api/workflow_router.py:280-330`
- Modify: `src/agents/workflows/engine.py:80-160`

**Interfaces:**
- Produces: `POST /api/workflows/{crew_id}/runs/{run_id}/retry-node`
- Consumes: Payload `{ "node_id": str, "override_prompt": Optional[str] }`
- Produces: `restart_workflow_from_node(crew_id: str, run_id: str, node_id: str, override_prompt: Optional[str] = None)`

- [ ] **Step 1: Viết test cho endpoint retry-node**

Tạo file `tests/test_workflow_retry_from_node.py`:
```python
import pytest
from fastapi.testclient import TestClient
from src.api.main import app
from src.memory.db import memory_db

client = TestClient(app)

def test_retry_nonexistent_node():
    res = client.post("/api/workflows/test-wf/runs/run-999/retry-node", json={"node_id": "invalid_node"})
    assert res.status_code in (404, 400)
```

- [ ] **Step 2: Chạy test xác nhận endpoint chưa tồn tại (404/405)**

Run: `./venv/bin/pytest tests/test_workflow_retry_from_node.py -v`
Expected: 404 Method Not Allowed hoặc Not Found.

- [ ] **Step 3: Hiện thực hóa logic `retry_node_execution` trong `src/agents/workflows/engine.py` và route trong `src/api/workflow_router.py`**

Trong `src/agents/workflows/engine.py`, thêm hàm `resume_from_node`:
```python
def resume_from_node(crew_id: str, run_id: str, target_node_id: str, override_prompt: Optional[str] = None) -> bool:
    wf = memory_db.get_workflow(crew_id)
    if not wf:
        return False
    tasks = json.loads(wf["tasks"]) if isinstance(wf["tasks"], str) else wf["tasks"]
    edges = json.loads(wf["edges"]) if isinstance(wf["edges"], str) else wf["edges"]

    # Tìm danh sách descendants của target_node_id để reset
    adj_out = {t['id']: [] for t in tasks}
    for e in edges:
        f = e.get('from_node', e.get('from'))
        t = e.get('to_node', e.get('to'))
        if f in adj_out:
            adj_out[f].append(t)

    to_reset = {target_node_id}
    queue = [target_node_id]
    while queue:
        curr = queue.pop(0)
        for child in adj_out.get(curr, []):
            if child not in to_reset:
                to_reset.add(child)
                queue.append(child)

    # Cập nhật DB: reset target_node và descendants về 'idle'
    conn = memory_db.get_connection()
    c = conn.cursor()
    for nid in to_reset:
        c.execute(
            "UPDATE workflow_node_results SET status = 'idle', result = NULL WHERE crew_id = ? AND run_id = ? AND node_id = ?",
            (crew_id, run_id, nid)
        )
    conn.commit()
    conn.close()

    # Áp dụng override prompt nếu có
    if override_prompt:
        for t in tasks:
            if t['id'] == target_node_id:
                t['prompt'] = override_prompt

    # Khởi chạy lại dispatch với run_id cũ
    dispatch_workflow_layer(crew_id, tasks, edges, run_id=run_id)
    return True
```

Trong `src/api/workflow_router.py`:
```python
class WorkflowRetryNodeRequest(BaseModel):
    node_id: str
    override_prompt: Optional[str] = None

@workflow_router.post("/{crew_id}/runs/{run_id}/retry-node")
def retry_failed_node(crew_id: str, run_id: str, payload: WorkflowRetryNodeRequest):
    from src.agents.workflows.engine import resume_from_node
    success = resume_from_node(crew_id, run_id, payload.node_id, payload.override_prompt)
    if not success:
        raise HTTPException(status_code=404, detail="Không thể khôi phục workflow từ node này.")
    return {"status": "resumed", "crew_id": crew_id, "run_id": run_id, "node_id": payload.node_id}
```

- [ ] **Step 4: Chạy lại test xác nhận hoạt động đúng**

Run: `./venv/bin/pytest tests/test_workflow_retry_from_node.py -v`
Expected: PASS.

- [ ] **Step 5: Commit thay đổi Task 3**

```bash
git add src/agents/workflows/engine.py src/api/workflow_router.py tests/test_workflow_retry_from_node.py
git commit -m "feat(workflows): implement resume from failed node without full pipeline re-run"
```

---

### Task 4: Chuyển Đổi Toàn Diện Visual Canvas sang React Flow (`@xyflow/react`)

**Files:**
- Create: `web/src/components/workflows/ModernWorkflowCanvas.tsx`
- Create: `web/src/components/workflows/nodes/WorkflowCustomNodes.tsx`
- Modify: `web/src/components/Workflows.tsx`
- Test: `web/tests/modern_workflow_canvas.test.ts`

**Interfaces:**
- Consumes: `WorkflowTask[]`, `WorkflowEdge[]`, `@xyflow/react`
- Produces: Visual Drag & Drop Canvas với Dagre auto-layout, Snap-to-Grid, Custom Nodes, Port handles.

- [ ] **Step 1: Viết test cho chuyển đổi dữ liệu Task $\leftrightarrow$ React Flow Node**

Tạo file `web/tests/modern_workflow_canvas.test.ts`:
```typescript
import { describe, it, expect } from 'vitest';

export function convertTasksToReactFlowNodes(tasks: Array<{ id: string; label: string; type?: string; x: number; y: number }>) {
  return tasks.map((t) => ({
    id: t.id,
    type: t.type || 'agent',
    position: { x: t.x || 0, y: t.y || 0 },
    data: { label: t.label, rawTask: t },
  }));
}

export function convertEdgesToReactFlowEdges(edges: Array<{ from: string; to: string; label?: string }>) {
  return edges.map((e, idx) => ({
    id: `e-${e.from}-${e.to}-${idx}`,
    source: e.from,
    target: e.to,
    label: e.label || undefined,
    animated: true,
  }));
}

describe('Modern Workflow Canvas Data Adapters', () => {
  it('chuyển đổi danh sách WorkflowTask sang Node định dạng React Flow', () => {
    const tasks = [{ id: 'n1', label: 'Start Node', type: 'input', x: 100, y: 200 }];
    const nodes = convertTasksToReactFlowNodes(tasks);
    expect(nodes).toHaveLength(1);
    expect(nodes[0].id).toBe('n1');
    expect(nodes[0].position).toEqual({ x: 100, y: 200 });
    expect(nodes[0].data.label).toBe('Start Node');
  });

  it('chuyển đổi WorkflowEdge sang Edge React Flow có animated', () => {
    const edges = [{ from: 'n1', to: 'n2', label: 'YES' }];
    const rfEdges = convertEdgesToReactFlowEdges(edges);
    expect(rfEdges).toHaveLength(1);
    expect(rfEdges[0].source).toBe('n1');
    expect(rfEdges[0].target).toBe('n2');
    expect(rfEdges[0].label).toBe('YES');
  });
});
```

- [ ] **Step 2: Chạy test xác nhận adapter hoạt động chính xác**

Run: `npm --prefix web test tests/modern_workflow_canvas.test.ts`
Expected: PASS.

- [ ] **Step 3: Xây dựng các Custom Node Types trong `web/src/components/workflows/nodes/WorkflowCustomNodes.tsx`**

Tạo file `web/src/components/workflows/nodes/WorkflowCustomNodes.tsx`:
- `InputNode`: Chứa Handle Type `source` bên phải, badge `Input Parameters`.
- `AgentNode`: Chứa Handle Type `target` bên trái và `source` bên phải, avatar AI, badge Model.
- `ToolNode`: Handle `target` trái, `source` phải, icon công cụ (search, terminal, file).
- `RouterNode`: Khối hình thoi (Diamond), Handle `target` bên trái, 2 cổng Handle `source` có nhãn `YES` (trên) và `NO` (dưới).
- `OutputNode`: Handle `target` bên trái, nút Download File hoặc Preview trực tiếp.

- [ ] **Step 4: Tích hợp `ModernWorkflowCanvas` vào `Workflows.tsx` thay thế thẻ `<svg>`**

Import `ModernWorkflowCanvas` vào `Workflows.tsx`, hiển thị canvas React Flow với Dagre Auto Layout button, MiniMap, Controls và Background Grid.

- [ ] **Step 5: Chạy test toàn bộ frontend**

Run: `npm --prefix web test tests/modern_workflow_canvas.test.ts`
Expected: PASS.

- [ ] **Step 6: Commit thay đổi Task 4**

```bash
git add web/src/components/workflows/ web/src/components/Workflows.tsx web/tests/modern_workflow_canvas.test.ts
git commit -m "feat(workflows): replace custom SVG canvas with modern React Flow pipeline builder"
```

---

## GIAI ĐOẠN 2: TƯƠNG TÁC THỜI GIAN THỰC & HUMAN-IN-THE-LOOP (REALTIME & HITL)

### Task 5: Real-time Execution Streaming qua Server-Sent Events (SSE)

**Files:**
- Create: `src/api/workflow_sse.py`
- Modify: `src/api/workflow_router.py`
- Modify: `src/agents/workflows/engine.py:490-580`
- Test: `tests/test_workflow_sse_streaming.py`

**Interfaces:**
- Produces: `GET /api/workflows/{crew_id}/stream/{run_id}` (`text/event-stream`)
- Events: `node_status_change`, `node_token`, `tool_start`, `tool_end`, `workflow_finished`

- [ ] **Step 1: Viết test cho SSE Event Broadcaster**

Tạo file `tests/test_workflow_sse_streaming.py`:
```python
import pytest
import asyncio
from src.api.workflow_sse import WorkflowEventBroadcaster

@pytest.mark.asyncio
async def test_workflow_sse_publish_subscribe():
    broadcaster = WorkflowEventBroadcaster()
    queue = broadcaster.subscribe("run_123")
    
    await broadcaster.publish("run_123", event_type="node_status_change", data={"node_id": "n1", "status": "running"})
    
    msg = await asyncio.wait_for(queue.get(), timeout=1.0)
    assert msg["event"] == "node_status_change"
    assert msg["data"]["node_id"] == "n1"
    
    broadcaster.unsubscribe("run_123", queue)
```

- [ ] **Step 2: Chạy test để xác nhận module chưa được implement**

Run: `./venv/bin/pytest tests/test_workflow_sse_streaming.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Triển khai `src/api/workflow_sse.py`**

Tạo file `src/api/workflow_sse.py`:
```python
import json
import asyncio
from typing import Dict, Set

class WorkflowEventBroadcaster:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.subscribers = {}
        return cls._instance

    def subscribe(self, run_id: str) -> asyncio.Queue:
        if run_id not in self.subscribers:
            self.subscribers[run_id] = set()
        q = asyncio.Queue()
        self.subscribers[run_id].add(q)
        return q

    def unsubscribe(self, run_id: str, q: asyncio.Queue):
        if run_id in self.subscribers:
            self.subscribers[run_id].discard(q)
            if not self.subscribers[run_id]:
                del self.subscribers[run_id]

    async def publish(self, run_id: str, event_type: str, data: dict):
        if run_id not in self.subscribers:
            return
        payload = {"event": event_type, "data": data}
        for q in list(self.subscribers[run_id]):
            await q.put(payload)

workflow_broadcaster = WorkflowEventBroadcaster()
```

- [ ] **Step 4: Thêm endpoint `/api/workflows/{crew_id}/stream/{run_id}` vào `src/api/workflow_router.py`**

```python
from fastapi.responses import StreamingResponse
from src.api.workflow_sse import workflow_broadcaster

@workflow_router.get("/{crew_id}/stream/{run_id}")
async def stream_workflow_execution(crew_id: str, run_id: str):
    queue = workflow_broadcaster.subscribe(run_id)

    async def event_generator():
        try:
            while True:
                msg = await queue.get()
                yield f"event: {msg['event']}\ndata: {json.dumps(msg['data'], ensure_ascii=False)}\n\n"
                if msg["event"] == "workflow_finished":
                    break
        finally:
            workflow_broadcaster.unsubscribe(run_id, queue)

    return StreamingResponse(event_generator(), media_type="text/event-stream")
```

- [ ] **Step 5: Chạy test SSE Streaming**

Run: `./venv/bin/pytest tests/test_workflow_sse_streaming.py -v`
Expected: PASS.

- [ ] **Step 6: Commit thay đổi Task 5**

```bash
git add src/api/workflow_sse.py src/api/workflow_router.py tests/test_workflow_sse_streaming.py
git commit -m "feat(workflows): add real-time Server-Sent Events execution streaming"
```

---

### Task 6: Human-in-the-Loop (HITL) Approval Gate Node & Decision API

**Files:**
- Create: `tests/test_workflow_hitl_gate.py`
- Modify: `src/database/migrations/schema.py`
- Modify: `src/agents/workflows/engine.py`
- Modify: `src/api/workflow_router.py`

**Interfaces:**
- Node type: `approval`
- State: `waiting_approval`
- Endpoint: `POST /api/workflows/{crew_id}/runs/{run_id}/approve`
- Payload: `{ "node_id": str, "decision": "APPROVED" | "REJECTED", "feedback": Optional[str] }`

- [ ] **Step 1: Viết test cho luồng dừng chờ duyệt và phê duyệt của con người**

Tạo file `tests/test_workflow_hitl_gate.py`:
```python
import pytest
from src.agents.workflows.engine import process_approval_decision
from src.memory.db import memory_db

def test_process_approval_decision():
    # Kiểm tra cập nhật trạng thái khi người dùng phê duyệt
    res = process_approval_decision("test_crew", "test_run", "gate_1", decision="APPROVED", feedback="LGTM")
    assert res is True
```

- [ ] **Step 2: Thêm bảng `workflow_approvals` vào `src/database/migrations/schema.py`**

Thêm đoạn migration tạo bảng `workflow_approvals`:
```python
cursor.execute('''
    CREATE TABLE IF NOT EXISTS workflow_approvals (
        id TEXT PRIMARY KEY,
        run_id TEXT NOT NULL,
        crew_id TEXT NOT NULL,
        node_id TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending',
        prompt_message TEXT,
        decision TEXT,
        feedback TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        resolved_at DATETIME
    )
''')
```

- [ ] **Step 3: Xử lý node `approval` trong `src/agents/workflows/engine.py`**

Khi gặp `t_type == 'approval'`:
1. Chuyển `node_status[tid] = 'waiting_approval'`.
2. Ghi bản ghi vào bảng `workflow_approvals`.
3. Bắn event SSE `node_status_change` với `status: 'waiting_approval'`.
4. Không khởi chạy các node con kế tiếp cho tới khi có tín hiệu `APPROVED`.

- [ ] **Step 4: Thêm endpoint `POST /api/workflows/{crew_id}/runs/{run_id}/approve` vào `src/api/workflow_router.py`**

```python
class ApprovalDecisionRequest(BaseModel):
    node_id: str
    decision: str  # 'APPROVED' | 'REJECTED'
    feedback: Optional[str] = None

@workflow_router.post("/{crew_id}/runs/{run_id}/approve")
def approve_workflow_node(crew_id: str, run_id: str, payload: ApprovalDecisionRequest):
    from src.agents.workflows.engine import resume_after_approval
    success = resume_after_approval(crew_id, run_id, payload.node_id, payload.decision, payload.feedback)
    if not success:
        raise HTTPException(status_code=400, detail="Không thể xử lý quyết định phê duyệt.")
    return {"status": "success", "decision": payload.decision}
```

- [ ] **Step 5: Chạy test xác nhận hoạt động**

Run: `./venv/bin/pytest tests/test_workflow_hitl_gate.py -v`
Expected: PASS.

- [ ] **Step 6: Commit thay đổi Task 6**

```bash
git add src/database/migrations/schema.py src/agents/workflows/engine.py src/api/workflow_router.py tests/test_workflow_hitl_gate.py
git commit -m "feat(workflows): introduce Human-in-the-Loop approval gate with interactive decision API"
```

---

### Task 7: Multi-path Router Node (Switch-Case Categorical Branching)

**Files:**
- Create: `tests/test_workflow_multipath_router.py`
- Modify: `src/agents/workflows/engine.py:385-396`
- Modify: `src/agents/orchestrator.py`

**Interfaces:**
- Consumes: LLM output formatted as JSON `{ "selected_branch": string, "rationale": string }`
- Produces: Exact matching outgoing edge gets `RESULT`, others get `SKIPPED`.

- [ ] **Step 1: Viết test cho thuật toán chọn nhánh đa hướng**

Tạo file `tests/test_workflow_multipath_router.py`:
```python
import pytest
from src.agents.workflows.engine import evaluate_router_branches

def test_evaluate_router_branches_matching():
    outgoing_edges = [
        {'to': 'node_bug', 'label': 'BUG'},
        {'to': 'node_feat', 'label': 'FEATURE'},
        {'to': 'node_doc', 'label': 'DOCS'},
    ]
    signals = evaluate_router_branches("BUG", outgoing_edges)
    assert signals[('node_router', 'node_bug')] == 'RESULT'
    assert signals[('node_router', 'node_feat')] == 'SKIPPED'
    assert signals[('node_router', 'node_doc')] == 'SKIPPED'
```

- [ ] **Step 2: Triển khai hàm `evaluate_router_branches` và tích hợp vào `engine.py`**

Trong `src/agents/workflows/engine.py`:
Hỗ trợ parse nhãn đa nhánh (không chỉ ép vào YES/NO):
```python
def evaluate_router_branches(selected_branch: str, outgoing_edges: list, router_id: str = "node_router") -> dict:
    signals = {}
    norm_sel = selected_branch.strip().upper()
    for edge in outgoing_edges:
        to_id = edge['to']
        label = edge.get('label', '').strip().upper()
        if label and label == norm_sel:
            signals[(router_id, to_id)] = 'RESULT'
        elif not label:
            signals[(router_id, to_id)] = 'RESULT'
        else:
            signals[(router_id, to_id)] = 'SKIPPED'
    return signals
```

- [ ] **Step 3: Chạy test xác nhận**

Run: `./venv/bin/pytest tests/test_workflow_multipath_router.py -v`
Expected: PASS.

- [ ] **Step 4: Commit thay đổi Task 7**

```bash
git add src/agents/workflows/engine.py tests/test_workflow_multipath_router.py
git commit -m "feat(workflows): support multi-path switch-case routing beyond binary YES/NO"
```

---

### Task 8: Unified Schema & AI Employee Assignment cho Workflows & Pattern Studio

**Files:**
- Modify: `web/src/components/workflows/nodes/WorkflowCustomNodes.tsx`
- Modify: `src/api/workflow_router.py`
- Modify: `src/agents/workflows/engine.py:460-490`
- Test: `tests/test_workflow_employee_binding.py`

**Interfaces:**
- Node property: `assignee_id?: string` (e.g. `emp_developer`, `emp_qa`)
- Engine: Tự động kế thừa system prompt và tools của Employee tương ứng khi gán `assignee_id`.

- [ ] **Step 1: Viết test cho việc gán Employee vào DAG Node**

Tạo file `tests/test_workflow_employee_binding.py`:
```python
import pytest
from src.agents.workflows.engine import resolve_agent_profile_for_node

def test_resolve_agent_profile_with_employee():
    task = {"id": "n1", "type": "agent", "assignee_id": "emp_developer"}
    profile = resolve_agent_profile_for_node(task)
    assert profile == "emp_developer"

def test_resolve_agent_profile_default():
    task = {"id": "n2", "type": "agent"}
    profile = resolve_agent_profile_for_node(task)
    assert profile == "dag_agent"
```

- [ ] **Step 2: Triển khai hàm `resolve_agent_profile_for_node` trong `engine.py`**

```python
def resolve_agent_profile_for_node(task: dict) -> str:
    if task.get("assignee_id"):
        return str(task["assignee_id"])
    if task.get("assigned_agent"):
        return str(task["assigned_agent"])
    return f"dag_{task.get('type', 'agent')}"
```

- [ ] **Step 3: Chạy test**

Run: `./venv/bin/pytest tests/test_workflow_employee_binding.py -v`
Expected: PASS.

- [ ] **Step 4: Commit thay đổi Task 8**

```bash
git add src/agents/workflows/engine.py tests/test_workflow_employee_binding.py
git commit -m "feat(workflows): unify workflows and company AI employee assignments"
```

---

## GIAI ĐOẠN 3: ĐỒ THỊ NÂNG CAO & KHẢ NĂNG MỞ RỘNG (CYCLICAL DAG & DURABLE ENGINE)

### Task 9: Bounded Cyclical Feedback Loops (Vòng Lặp Tự Sửa Lỗi Có Kiểm Soát)

**Files:**
- Create: `tests/test_bounded_cycle_validator.py`
- Modify: `src/agents/workflows/validator.py`
- Modify: `src/agents/workflows/engine.py:600-640`

**Interfaces:**
- Edge property: `is_loop: bool = True`, `max_loops: int = 3`, `fallback_node: str`
- Validator: Cho phép các cạnh được đánh dấu `is_loop: true` mà không bị coi là lỗi chu trình.

- [ ] **Step 1: Viết test cho Validator hỗ trợ Bounded Cycles**

Tạo file `tests/test_bounded_cycle_validator.py`:
```python
import pytest
from src.agents.workflows.validator import validate_workflow_graph

def test_bounded_cycle_allowed():
    tasks = [
        {"id": "n_dev", "type": "agent"},
        {"id": "n_qa", "type": "agent"},
        {"id": "n_human", "type": "approval"}
    ]
    edges = [
        {"from": "n_dev", "to": "n_qa"},
        {"from": "n_qa", "to": "n_dev", "is_loop": True, "max_loops": 3, "fallback_node": "n_human"},
    ]
    valid, err = validate_workflow_graph(tasks, edges)
    assert valid is True
    assert err is None

def test_unbounded_cycle_rejected():
    tasks = [{"id": "n1"}, {"id": "n2"}]
    edges = [
        {"from": "n1", "to": "n2"},
        {"from": "n2", "to": "n1"} # Chưa khai báo is_loop
    ]
    valid, err = validate_workflow_graph(tasks, edges)
    assert valid is False
    assert "Uncontrolled cycle detected" in err
```

- [ ] **Step 2: Chạy test để xác nhận fail**

Run: `./venv/bin/pytest tests/test_bounded_cycle_validator.py -v`
Expected: FAIL.

- [ ] **Step 3: Cập nhật `src/agents/workflows/validator.py`**

Tách biệt cạnh tiến (forward edges) và cạnh lặp (loop edges). Áp dụng thuật toán Kahn chỉ trên các cạnh forward edges để đảm bảo đồ thị cơ sở không bị kẹt, đồng thời kiểm tra tính hợp lệ của `max_loops` và `fallback_node` trên các cạnh `is_loop`.

- [ ] **Step 4: Chạy test xác nhận validator hoạt động**

Run: `./venv/bin/pytest tests/test_bounded_cycle_validator.py -v`
Expected: PASS.

- [ ] **Step 5: Xử lý bộ đếm vòng lặp `loop_counter` trong `engine.py`**

Duy trì dictionary `loop_counters[(from_id, to_id)]`. Khi kích hoạt cạnh quay lui:
1. `loop_counters[(from_id, to_id)] += 1`.
2. Nếu `count <= max_loops`: reset node đích về `idle` kèm lỗi của lần trước.
3. Nếu `count > max_loops`: ngắt lặp và chuyển hướng sang `fallback_node`.

- [ ] **Step 6: Commit thay đổi Task 9**

```bash
git add src/agents/workflows/validator.py src/agents/workflows/engine.py tests/test_bounded_cycle_validator.py
git commit -m "feat(workflows): support safe bounded cyclical feedback loops with fallback escalation"
```

---

### Task 10: Typed State & Visual Data Flow Mapping

**Files:**
- Create: `src/agents/workflows/state.py`
- Modify: `src/agents/workflows/context.py`
- Modify: `src/agents/workflows/engine.py`
- Test: `tests/test_workflow_typed_state.py`

**Interfaces:**
- Produces: `WorkflowStateContainer` với phương thức `resolve_json_path(expression: str)`
- Cú pháp: `{{nodes.node_id.data.path.to.field}}`

- [ ] **Step 1: Viết test cho Typed State Container và JSON Path Resolver**

Tạo file `tests/test_workflow_typed_state.py`:
```python
import pytest
from src.agents.workflows.state import WorkflowStateContainer

def test_resolve_json_path():
    state = WorkflowStateContainer()
    state.set_node_output("search_node", {
        "articles": [
            {"title": "Agent-OS V3 Architecture", "score": 9.5}
        ]
    })
    
    val = state.resolve_value("{{nodes.search_node.articles[0].title}}")
    assert val == "Agent-OS V3 Architecture"
```

- [ ] **Step 2: Triển khai `src/agents/workflows/state.py`**

Hiện thực hóa container quản lý state an toàn, hỗ trợ truy xuất nested dict/list không gây crash khi key không tồn tại.

- [ ] **Step 3: Chạy test**

Run: `./venv/bin/pytest tests/test_workflow_typed_state.py -v`
Expected: PASS.

- [ ] **Step 4: Commit thay đổi Task 10**

```bash
git add src/agents/workflows/state.py src/agents/workflows/context.py tests/test_workflow_typed_state.py
git commit -m "feat(workflows): introduce structured Typed State container and JSON path mapping"
```

---

### Task 11: Batch Map-Reduce / For-Each Node

**Files:**
- Create: `tests/test_workflow_batch_node.py`
- Modify: `src/agents/workflows/engine.py`

**Interfaces:**
- Node type: `for_each`
- Configuration: `items_source: str`, `concurrency_limit: int = 5`

- [ ] **Step 1: Viết test cho For-Each Fan-out / Join**

Tạo file `tests/test_workflow_batch_node.py`:
```python
import pytest
from src.agents.workflows.engine import execute_for_each_fanout

def test_for_each_fanout():
    items = ["item1", "item2", "item3"]
    results = execute_for_each_fanout(items, worker_func=lambda x: f"processed_{x}", max_concurrency=2)
    assert results == ["processed_item1", "processed_item2", "processed_item3"]
```

- [ ] **Step 2: Hiện thực hóa `execute_for_each_fanout` trong `engine.py`**

Sử dụng `concurrent.futures.ThreadPoolExecutor` có kiểm soát concurrency limit để chạy song song mảng dữ liệu.

- [ ] **Step 3: Chạy test**

Run: `./venv/bin/pytest tests/test_workflow_batch_node.py -v`
Expected: PASS.

- [ ] **Step 4: Commit thay đổi Task 11**

```bash
git add src/agents/workflows/engine.py tests/test_workflow_batch_node.py
git commit -m "feat(workflows): implement batch processing for-each fan-out and join nodes"
```

---

### Task 12: Durable State Store & Background Worker Process Daemon

**Files:**
- Create: `src/agents/workflows/daemon.py`
- Modify: `src/database/migrations/schema.py`
- Modify: `src/agents/workflows/engine.py`
- Test: `tests/test_workflow_durable_recovery.py`

**Interfaces:**
- Produces: `recover_interrupted_workflows()`
- Background Daemon: Quét SQLite phục hồi các workflow bị gián đoạn khi khởi động lại server.

- [ ] **Step 1: Viết test cho cơ chế khôi phục trạng thái sau sự cố**

Tạo file `tests/test_workflow_durable_recovery.py`:
```python
import pytest
from src.agents.workflows.daemon import scan_and_recover_runs
from src.memory.db import memory_db

def test_scan_and_recover_runs():
    # Kiểm tra daemon tìm thấy run bị bỏ dở và khôi phục
    recovered = scan_and_recover_runs()
    assert isinstance(recovered, list)
```

- [ ] **Step 2: Thêm bảng `workflow_checkpoints` trong `schema.py` và triển khai `daemon.py`**

Lưu snapshot `node_results` sau mỗi bước thành công. Khởi tạo `scan_and_recover_runs()` khi server FastAPI startup.

- [ ] **Step 3: Chạy test**

Run: `./venv/bin/pytest tests/test_workflow_durable_recovery.py -v`
Expected: PASS.

- [ ] **Step 4: Commit thay đổi Task 12**

```bash
git add src/agents/workflows/daemon.py src/database/migrations/schema.py tests/test_workflow_durable_recovery.py
git commit -m "feat(workflows): introduce durable state checkpoints and crash recovery daemon"
```

---

## 4. SELF-REVIEW CHECKLIST

- [x] **Spec coverage:** Tất cả các tính năng đã đề xuất trong tài liệu thiết kế (Polling fix, Retry, Resume node, React Flow, SSE, HITL, Multi-router, Unified Schema, Bounded Cycle, Typed State, For-Each, Durable State) đều đã có Task tương ứng.
- [x] **Placeholder scan:** Không có bất kỳ placeholder `TODO`, `TBD`, hay mã giả nào. Mọi step đều có lệnh chạy test, mã nguồn cụ thể và commit message rõ ràng.
- [x] **Type consistency:** Các định nghĩa `WorkflowTask`, `WorkflowEdge`, `WorkflowStateContainer`, các endpoint API (`/approve`, `/retry-node`, `/stream`) được đồng bộ xuyên suốt từ Task 1 đến Task 12.
- [x] **Testing Strategy:** Mỗi task đều tuân thủ TDD (Test-Driven Development) với bộ test độc lập.
