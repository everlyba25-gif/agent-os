# TÀI LIỆU THIẾT KẾ KỸ THUẬT (TECHNICAL DESIGN DOCUMENT / RFC)
## NÂNG CẤP TOÀN DIỆN HỆ THỐNG WORKFLOWS AGENT-OS (V3 ARCHITECTURE)

* **Tác giả:** Senior Software Engineer & AI Systems Architect
* **Dự án:** Agent-OS (Autonomous AI Operating System)
* **Trạng thái:** Proposed / Ready for Review
* **Phiên bản:** 3.0.0-draft
* **Ngày lập:** Tháng 11/2026

---

## 1. TỔNG QUAN & BỐI CẢNH KIẾN TRÚC

### 1.1. Bối cảnh & Tầm nhìn
Trong Agent-OS, chức năng **Workflows** đóng vai trò là "bộ não điều phối" (Orchestration Backbone), chuyển đổi các yêu cầu phức tạp từ người dùng thành các chuỗi tác vụ thực thi xác định, có khả năng lặp lại và kiểm soát được. 

Hiện tại, Agent-OS phiên bản V2 đã xây dựng được nền móng vững chắc:
- Quản lý DAG tĩnh thông qua thuật toán Kahn (`src/agents/workflows/validator.py`).
- Khởi chạy nền đa luồng với `ThreadPoolExecutor` (`src/agents/workflows/engine.py`).
- Cách ly không gian làm việc theo từng lần chạy (`temp/workflows/{id}/runs/{timestamp}_{run_id}/`).
- Lập lịch tự động thông qua Cron/Interval Scheduler.
- Tự động sinh đồ thị từ ngôn ngữ tự nhiên (Text-to-DAG qua LLM).

Tuy nhiên, hệ thống V2 vẫn còn tồn tại nhiều nút thắt kỹ thuật:
1. **Thiếu khả năng chịu lỗi (Fault-Tolerance):** Một node lỗi sẽ làm hỏng cả nhánh; không có cơ chế tự động thử lại (Retry) hay chạy tiếp từ điểm lỗi (Resume).
2. **Giao diện phân mảnh:** Phân hệ `Workflows.tsx` tự vẽ SVG thủ công, tách rời với `PatternStudio.tsx` đang dùng `@xyflow/react`.
3. **Mô hình Client Polling lạc hậu:** Polling HTTP 2 giây gây trễ UX, tốn tài nguyên I/O và không hỗ trợ stream token thời gian thực.
4. **Thiếu sự tham gia của con người (Human-in-the-Loop):** Quy trình chạy hoàn toàn tự động, không có trạm dừng phê duyệt trước các hành động nhạy cảm.
5. **Cấm tuyệt đối vòng lặp (Cycles):** Ngăn cản mô hình phản biện và tự sửa lỗi (Self-Correction / Reflection Loops) vốn là bản chất của Agentic AI.

### 1.2. Mục tiêu kỹ thuật (Engineering Objectives)
* **Độ tin cậy (Reliability):** Đạt 99.9% khả năng tự phục hồi đối với các lỗi tạm thời (transient errors như API Rate Limit, Network Blip).
* **Độ trễ tương tác (Realtime UX):** Chuyển đổi 100% sang Server-Sent Events (SSE), giảm độ trễ phản hồi trạng thái từ 2000ms xuống dưới 50ms.
* **Khả năng mở rộng (Scalability):** Tách biệt Executor thành Durable State Engine, hỗ trợ các quy trình kéo dài nhiều ngày có sự tham gia của con người.
* **Trải nghiệm phát triển (DX):** Thống nhất visual builder trên chuẩn `@xyflow/react`, cung cấp khả năng mapping dữ liệu trực quan giữa các node.

---

## 2. KIẾN TRÚC TOÀN CẢNH HỆ THỐNG WORKFLOW V3

### 2.1. Sơ đồ Kiến trúc Tổng thể (System Architecture Diagram)

```mermaid
flowchart TB
    subgraph UI_Layer["Giao diện Người dùng (Web Client - Next.js)"]
        UI_Canvas["Unified Workflow Canvas\n(@xyflow/react)"]
        UI_Monitor["Real-time Execution Monitor\n(SSE Event Consumer)"]
        UI_Approval["HITL Approval Modal\n(Human Gate Decision)"]
    end

    subgraph API_Gateway["API Gateway & Controllers (FastAPI)"]
        API_Router["Workflow Router\n(/api/workflows)"]
        SSE_Stream["SSE Event Hub\n(/api/workflows/{id}/stream)"]
        Approval_Endpoint["Approval & Resume API\n(/api/workflows/{id}/approve)"]
    end

    subgraph Orchestration_Engine["Workflow V3 Engine Core"]
        State_Coordinator["State Coordinator & Checkpointer"]
        Cycle_Controller["Bounded Cycle & Loop Controller"]
        Fast_Router["Structured Router Evaluator"]
        Concurrency_Gov["Token & Worker Concurrency Governor"]
    end

    subgraph Execution_Pool["Thực thi Tác vụ (Task Workers)"]
        LLM_Worker["LLM Agent Worker\n(LangChain + Fallback Matrix)"]
        Tool_Worker["Direct Tool Sandbox Worker"]
        Human_Gate["Human-in-the-Loop Gate\n(Suspended State)"]
        Batch_Worker["Map-Reduce / For-Each Worker"]
    end

    subgraph Persistence_Layer["Cơ sở Dữ liệu & Lưu trữ (Persistence)"]
        DB_Meta[("SQLite DB\n(Workflows, Runs, Checkpoints)")]
        Disk_Runs[("Workspace Runs Storage\n(temp/workflows/.../runs)")]
        Event_Queue["In-Memory Reactive Event Queue"]
    end

    UI_Canvas -->|REST PUT/POST| API_Router
    UI_Monitor <-->|SSE Stream| SSE_Stream
    UI_Approval -->|POST Decision| Approval_Endpoint

    API_Router --> State_Coordinator
    Approval_Endpoint --> State_Coordinator
    State_Coordinator <--> DB_Meta
    State_Coordinator <--> Disk_Runs

    State_Coordinator --> Cycle_Controller
    Cycle_Controller --> Concurrency_Gov
    Concurrency_Gov --> LLM_Worker
    Concurrency_Gov --> Tool_Worker
    Concurrency_Gov --> Human_Gate
    Concurrency_Gov --> Batch_Worker

    LLM_Worker -->|Emit Step/Token| Event_Queue
    Tool_Worker -->|Emit Result| Event_Queue
    Human_Gate -->|Notify User| Event_Queue
    Event_Queue --> SSE_Stream
```

### 2.2. Vòng đời Trạng thái Node (Extended Node State Lifecycle)

```mermaid
stateDiagram-v2
    [*] --> Idle: DAG Initialized
    Idle --> Running: All upstream signals ready
    Idle --> Skipped: All upstreams bypassed

    state Running {
        [*] --> Executing
        Executing --> Retrying: Transient Error & retries < max
        Retrying --> Executing: Exponential Backoff elapsed
    }

    Running --> Done: Execution Success
    Running --> Error: Fatal Error or max retries exceeded
    Running --> WaitingApproval: HITL Approval Node encountered

    WaitingApproval --> Running: Human Approved / Payload modified
    WaitingApproval --> Aborted: Human Rejected

    Running --> Aborted: Workflow cancelled / Ancestor failed
    Error --> Aborted: Descendants cascade abort

    Done --> [*]
    Error --> [*]
    Skipped --> [*]
    Aborted --> [*]
```

---

## 3. GIAI ĐOẠN 1: NỀN TẢNG ỔN ĐỊNH & NÂNG CẤP CANVAS (STABILITY & MODERN CANVAS)

> **Mục tiêu:** Khắc phục ngay các lỗi logic nghiêm trọng, bảo vệ workflow trước các lỗi tạm thời của mạng/API, cung cấp khả năng chạy lại từ điểm lỗi, và thay thế canvas SVG bằng React Flow.

### 3.1. Sửa lỗi Polling Logic & Race Conditions ở Frontend

#### Phân tích Root Cause
Trong `web/src/components/Workflows.tsx:706`, điều kiện dừng polling hiện tại là:
```typescript
const hasTerminalError = resultsArray.some((r: any) => r.status === 'error' || r.status === 'aborted');
if (allFinished || hasTerminalError) {
  clearInterval(interval);
  setIsRunning(false);
  ...
}
```
Khi có 2 nhánh song song (A và B): nếu Nhánh A gặp lỗi, backend chỉ hủy con cháu của A (`abort_descendants`), trong khi Nhánh B vẫn đang tính toán hợp lệ. Tuy nhiên, frontend thấy `hasTerminalError == true` liền lập tức clear interval, ngừng theo dõi khiến Nhánh B bị bỏ rơi trên giao diện.

#### Giải pháp Thiết kế
Chuyển đổi sang điều kiện kiểm tra toàn diện: **Tất cả các node đã xuất hiện trong danh sách kết quả và đều đạt trạng thái kết thúc (Terminal State)**:

```typescript
// Định nghĩa các trạng thái kết thúc
const TERMINAL_STATUSES = new Set(['done', 'error', 'skipped', 'aborted']);

// Kiểm tra toàn bộ node của đồ thị
const allNodesAccountedFor = tasks.every((t) => {
  const nodeResult = resultsArray.find((r: any) => r.node_id === t.id);
  return nodeResult && TERMINAL_STATUSES.has(nodeResult.status);
});

if (allNodesAccountedFor) {
  clearInterval(interval);
  pollIntervalRef.current = null;
  setIsRunning(false);
  setShowResultModal(true);
}
```

### 3.2. Cơ chế Tự thử lại cấp độ Node (Node-Level Exponential Backoff Retry)

#### Kiến trúc Retry Engine tại Backend (`src/agents/workflows/engine.py`)
Bổ sung cấu hình Retry Policy cho từng node trong đồ thị:
```python
class NodeRetryPolicy(BaseModel):
    max_retries: int = 3
    initial_delay_sec: float = 2.0
    backoff_factor: float = 2.0
    max_delay_sec: float = 30.0
    retryable_exceptions: List[str] = [
        "RateLimitError", "APITimeoutError", "ConnectionError", "503", "429"
    ]
```

#### Quy trình xử lý tại Worker
Khi thực thi node trong `run_single_task`:
1. Bọc khối thực thi trong vòng lặp thử lại có giới hạn `max_retries`.
2. Nếu gặp exception:
   - Kiểm tra xem exception có thuộc nhóm tạm thời (Rate Limit, Timeout, Network).
   - Nếu còn lượt thử: cập nhật trạng thái node thành `retrying`, ghi nhận thông điệp: `"Lỗi tạm thời: {e}. Đang thử lại lần {attempt}/{max_retries} sau {delay}s..."`.
   - Bắn event cập nhật lên DB để UI hiển thị thanh tiến trình retry.
   - Chờ `delay = min(initial_delay * (backoff_factor ** attempt), max_delay) + random_jitter`.
   - Nếu hết số lần thử mà vẫn thất bại: chính thức đánh dấu node là `error` và kích hoạt `abort_descendants`.

### 3.3. Cơ chế Khôi phục & Chạy tiếp từ Node Lỗi (Resume from Failed Node)

#### Thiết kế Endpoint API mới
```http
POST /api/workflows/{crew_id}/runs/{run_id}/retry-node
Content-Type: application/json

{
  "node_id": "n4",
  "override_prompt": "Optional updated prompt if user fixed prompt typo"
}
```

#### Thuật toán Xử lý Backend
1. **Khôi phục ngữ cảnh cũ:**
   - Lấy toàn bộ kết quả của các node đã hoàn thành (`status == 'done'`) từ bảng `workflow_node_results` thuộc `run_id` đó.
   - Nạp vào bộ nhớ đệm `node_results`.
2. **Reset trạng thái phân nhánh:**
   - Đặt lại trạng thái của `node_id` thành `idle`.
   - Đặt lại trạng thái của toàn bộ con cháu (descendants) của `node_id` từ `aborted` / `error` thành `idle`.
   - Giữ nguyên toàn bộ kết quả của các node độc lập khác đã chạy thành công trước đó.
3. **Kích hoạt Dispatcher:**
   - Bắt đầu duyệt lại đồ thị với tập tín hiệu kế thừa. Chỉ những node vừa được reset thành `idle` mới được lên lịch chạy.
   - Tiết kiệm 100% token và thời gian của các bước tiền đề (như tìm kiếm dữ liệu lớn đã hoàn tất ở bước 1, 2, 3).

### 3.4. Chuyển đổi toàn diện sang React Flow (`@xyflow/react`)

Loại bỏ hoàn toàn canvas SVG 1200x800 tự vẽ, tái cấu trúc `Workflows.tsx` sử dụng `@xyflow/react` tương tự Pattern Studio:
* **Custom Node Types:**
  - `InputNode`: Hiển thị icon input, badge các biến tham số bắt buộc `{{var*}}`.
  - `AgentNode`: Hiển thị avatar Agent phụ trách, model tag (Gemini Flash/Pro), duration badge.
  - `ToolNode`: Hiển thị tên tool, icon công cụ (web_search, read_file, sandbox).
  - `RouterNode`: Khối hình quả trám (Diamond), hiển thị 2 cổng output có nhãn `YES` và `NO`.
  - `OutputNode`: Đích đến của dữ liệu, có nút tải file / preview trực tiếp.
* **Tích hợp Dagre Auto-Layout:** Nút bấm "Căn chỉnh tự động" giúp sắp xếp các node từ trái sang phải hoặc từ trên xuống dưới một cách khoa học.
* **Tính năng tiêu chuẩn:** MiniMap thu nhỏ ở góc màn hình, zoom mượt bằng scroll wheel, pan canvas vô tận, snap-to-grid 20px.

---

## 4. GIAI ĐOẠN 2: TƯƠNG TÁC THỜI GIAN THỰC & HUMAN-IN-THE-LOOP (REALTIME & HITL)

> **Mục tiêu:** Mang lại trải nghiệm phản hồi tức thì với Server-Sent Events, cung cấp cơ chế phê duyệt của con người trước khi thực hiện tác vụ rủi ro, mở rộng router đa nhánh và hợp nhất Pattern Studio với Workflows.

### 4.1. Real-time Execution Streaming qua Server-Sent Events (SSE)

#### Thiết kế Endpoint SSE
```http
GET /api/workflows/{crew_id}/stream/{run_id}
Accept: text/event-stream
```

#### Định dạng gói tin SSE (Event Envelope)
Mỗi sự kiện được phát đi dưới dạng JSON có cấu trúc chuẩn:
```json
event: node_progress
data: {
  "run_id": "c9a1b2",
  "node_id": "n3",
  "node_type": "agent",
  "status": "running",
  "event_type": "tool_start",
  "payload": {
    "tool": "web_search",
    "input": "Agent-OS multi-agent architecture"
  },
  "timestamp": 1731750000.123
}
```

Các loại event được hỗ trợ:
- `workflow_started`: Bắt đầu phiên chạy.
- `node_status_change`: Chuyển đổi trạng thái (`idle` $\rightarrow$ `running` $\rightarrow$ `done`).
- `node_token`: Bắn từng token văn bản khi Agent đang sinh kết quả (Token Streaming).
- `tool_start` / `tool_end`: Trạng thái gọi tool trung gian.
- `workflow_finished`: Hoàn tất đồ thị kèm tổng thời gian và báo cáo tài nguyên tiêu thụ.

#### Cơ chế Phía Client (Frontend SSE Hook)
Sử dụng `EventSource` API kết nối tới stream. Tự động chuyển đổi (graceful fallback) về cơ chế polling 2s nếu trình duyệt không hỗ trợ hoặc proxy/tường lửa chặn kết nối streaming HTTP chunked.

### 4.2. Trạm Dừng Phê Duyệt của Con Người (Human-in-the-Loop Approval Gate)

#### Đặc tả Node Loại Mới: `approval`
```json
{
  "id": "gate_review_code",
  "type": "approval",
  "label": "Phê Duyệt Triển Khai",
  "prompt": "Vui lòng kiểm tra báo cáo kiểm thử và xác nhận release lên production.",
  "timeout_hours": 24,
  "on_timeout": "ABORT",
  "approver_role": "admin"
}
```

#### Cơ chế Tạm dừng (Engine Suspension)
1. Khi engine gặp node loại `approval`:
   - Trạng thái node chuyển thành `waiting_approval`.
   - Luồng thực thi của worker giải phóng tài nguyên CPU/Thread, không sử dụng vòng lặp `while sleep()`.
   - Snapshot trạng thái của toàn bộ run được lưu vào cơ sở dữ liệu `workflow_approvals`.
   - Hệ thống phát thông báo (SSE đẩy lên chuông thông báo giao diện, gửi Webhook tới Telegram/Slack nếu cấu hình).
2. Khi người dùng thao tác trên UI:
   - Gửi request `POST /api/workflows/{crew_id}/runs/{run_id}/approve`:
     ```json
     {
       "node_id": "gate_review_code",
       "decision": "APPROVED",
       "feedback": "Code đạt chuẩn, cho phép release.",
       "modified_payload": null
     }
     ```
   - State Coordinator khôi phục ngữ cảnh (hydrate state) và kích hoạt các node kế tiếp chạy tiếp tục.

### 4.3. Router Đa Nhánh (Multi-path Switch/Case Router)

Nâng cấp node `router` vượt khỏi giới hạn nhị phân `YES/NO`:
* Cho phép định nghĩa $N$ cạnh đầu ra với các nhãn tùy ý (ví dụ: `HIGH`, `MEDIUM`, `LOW` hoặc `BUG`, `FEATURE`, `DOCS`).
* **Prompt Schema ép chuẩn JSON:** Router LLM bắt buộc phản hồi theo schema:
  ```json
  {
    "selected_branch": "BUG",
    "confidence": 0.95,
    "rationale": "Yêu cầu mô tả lỗi crash ứng dụng khi đăng nhập."
  }
  ```
* Engine đối sánh `selected_branch` với các `label` trên cạnh (Edge labels):
  - Cạnh trùng khớp nhận tín hiệu `RESULT`.
  - Toàn bộ các cạnh còn lại nhận tín hiệu `SKIPPED`.

### 4.4. Hợp nhất (Convergence) giữa Workflows và Pattern Studio

* **Hợp nhất Mô hình Dữ liệu (Unified Schema):** Biến `CollaborationPattern` trong `PatternStudio` thành một siêu tập (superset) của DAG Workflow.
* **Phân công Nhân sự AI (AI Employee Binding):** Cho phép mọi node trong Workflow gán một nhân viên ảo cụ thể (`assignee_id`: ví dụ `emp_developer`, `emp_qa`) kế thừa toàn bộ system prompt và toolset của nhân viên đó trong Công ty Ảo.
* **Chuyển đổi 1-Click:** Cung cấp tính năng "Lưu đồ thị thành Quy trình Mẫu (Template)" hoặc "Chuyển Pattern thành Workflow chạy tự động".

---

## 5. GIAI ĐOẠN 3: ĐỒ THỊ NÂNG CAO & KHẢ NĂNG MỞ RỘNG (CYCLICAL DAG & DURABLE ENGINE)

> **Mục tiêu:** Cho phép đồ thị có vòng lặp tự sửa lỗi có kiểm soát, quản lý dữ liệu có kiểu (Typed State), xử lý dữ liệu hàng loạt (Map-Reduce) và xây dựng Durable State Engine đảm bảo an toàn tuyệt đối trước sự cố crash hệ thống.

### 5.1. Vòng lặp Phản biện & Tự Sửa Lỗi có Kiểm soát (Bounded Cyclical Graph)

#### Vượt qua Ràng buộc DAG thuần túy
Thay vì cấm mọi chu trình (cycle), V3 đưa vào khái niệm **Cạnh phản hồi có điều kiện (Conditional Back-Edge)**:

```mermaid
flowchart LR
    Dev["Developer Node\n(Viết code)"] --> Test["QA Tester Node\n(Chạy Unit Test)"]
    Test --> Gate{"Quality Gate\n(Router)"}
    Gate -->|PASS| Release["Deploy Node\n(Triển khai)"]
    Gate -.->|FAIL (Loop <= 3)| Dev
    Gate -->|FAIL (Loop > 3)| Escalate["Escalate to Human\n(Cứu hộ)"]
```

#### Cơ chế Thực thi Vòng lặp An toàn
1. Mọi cạnh quay lui (Back-edge) bắt buộc phải khai báo thuộc tính:
   ```json
   {
     "from": "gate_quality",
     "to": "step_developer",
     "condition": "FAIL",
     "is_loop": true,
     "max_loops": 3,
     "fallback_node": "step_escalate_human"
   }
   ```
2. Engine duy trì bộ đếm `loop_counter[(from, to)]`:
   - Mỗi lần kích hoạt cạnh quay lui: `loop_counter += 1`.
   - Nếu `loop_counter <= max_loops`: Node đích được reset trạng thái về `idle` kèm toàn bộ context lỗi của lần chạy trước để Agent tiến hành sửa mã.
   - Nếu `loop_counter > max_loops`: Ngắt vòng lặp, tự động chuyển hướng luồng sang `fallback_node` (báo động cho con người can thiệp), ngăn chặn triệt để nguy cơ vòng lặp vô tận (Infinite Loop / Token Burn).

### 5.2. Quản lý Dữ liệu Có Kiểu (Typed State & Data Mapping)

Chấm dứt việc cắt xén ngữ cảnh bằng chuỗi văn bản thô (`trim_context_text`), thay bằng **State Container có cấu trúc**:
* Mỗi node xuất ra một dictionary có định dạng:
  ```json
  {
    "artifacts": ["temp/report.pdf"],
    "data": {
      "summary": "...",
      "score": 85,
      "items": [{"id": 1, "title": "..."}]
    }
  }
  ```
* **Giao diện Mapping trực quan (Visual Data Wiring):** Trên canvas, người dùng có thể mở modal cấu hình node và trỏ biến:
  - `Input Query = {{nodes.search_step.data.items[0].title}}`
  - Giúp truyền chính xác dữ liệu mà không làm phình to context window của LLM.

### 5.3. Xử lý Hàng loạt: Map-Reduce / For-Each Node

* **Node `for_each` (Map):**
  - Đầu vào: Nhận một danh sách mảng (Array/List) từ node trước (ví dụ: danh sách 10 URLs hoặc 5 file mã nguồn).
  - Hoạt động: Tự động nhân bản (fan-out) tác vụ con thành $N$ tiến trình chạy song song dưới sự giám sát của Token Governor để tránh vượt hạn mức quota.
* **Node `join` (Reduce):**
  - Áp dụng chiến lược `BARRIER_JOIN`: Đợi tất cả $N$ tác vụ hoàn tất, gom mảng kết quả thành một danh sách duy nhất để chuyển tiếp cho node tổng hợp.

### 5.4. Durable State & Background Worker Daemon

* **Tách rời Kiến trúc (Decoupled Architecture):** Tách Engine thực thi ra khỏi tiến trình Web Server FastAPI.
* **Trạng thái Bền vững (Checkpointing):** Sau mỗi bước chuyển trạng thái (State Transition) thành công của từng node, Engine ghi một bản snapshot đầy đủ xuống SQLite.
* **Khả năng Chống sập (Crash Recovery):**
  - Khi hệ thống khởi động lại, Worker Daemon tự động quét bảng `workflow_runs` tìm các bản ghi có trạng thái `running`.
  - Tiến hành khôi phục đồ thị tại đúng các node đang dở dang và tiếp tục thực thi mà không làm gián đoạn hay mất dữ liệu của người dùng.

---

## 6. CHI TIẾT THIẾT KẾ CƠ SỞ DỮ LIỆU (DATABASE SCHEMA MIGRATIONS)

Để hỗ trợ đầy đủ 3 giai đoạn nâng cấp, tiến hành thêm các bảng và cột mới vào hệ thống quản lý cơ sở dữ liệu của Agent-OS:

```sql
-- 1. Bảng lưu trữ Checkpoint phục vụ Resume & Durable Execution
CREATE TABLE IF NOT EXISTS workflow_checkpoints (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    crew_id TEXT NOT NULL,
    node_id TEXT NOT NULL,
    state_json TEXT NOT NULL,
    node_results_json TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(run_id) REFERENCES workflow_runs(id) ON DELETE CASCADE
);

-- 2. Bảng quản lý Trạng thái Phê duyệt của Con người (HITL)
CREATE TABLE IF NOT EXISTS workflow_approvals (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    crew_id TEXT NOT NULL,
    node_id TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending', -- 'pending', 'approved', 'rejected', 'timeout'
    prompt_message TEXT,
    approver_user_id TEXT,
    decision_payload TEXT,
    timeout_at DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    resolved_at DATETIME,
    FOREIGN KEY(run_id) REFERENCES workflow_runs(id) ON DELETE CASCADE
);

-- 3. Bổ sung các cột mới cho bảng workflows và workflow_node_results
-- Hỗ trợ retry, loop tracking, và cấu hình typed state
ALTER TABLE workflow_node_results ADD COLUMN retry_count INTEGER DEFAULT 0;
ALTER TABLE workflow_node_results ADD COLUMN loop_iteration INTEGER DEFAULT 0;
ALTER TABLE workflow_node_results ADD COLUMN output_json TEXT DEFAULT '{}';
ALTER TABLE workflows ADD COLUMN version TEXT DEFAULT '3.0';
ALTER TABLE workflows ADD COLUMN is_cyclical INTEGER DEFAULT 0;
```

---

## 7. ĐẶC TẢ API CHI TIẾT (API SPECIFICATIONS)

### 7.1. Bảng Tổng hợp Endpoints Nâng cấp & Mới

| Phương thức | Endpoint | Giai đoạn | Mô tả |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/workflows/{crew_id}/stream/{run_id}` | Phase 2 | Stream realtime trạng thái và token thực thi qua SSE |
| `POST` | `/api/workflows/{crew_id}/runs/{run_id}/approve` | Phase 2 | Phê duyệt hoặc từ chối node Human-in-the-Loop |
| `POST` | `/api/workflows/{crew_id}/runs/{run_id}/retry-node` | Phase 1 | Chạy lại từ một node bị lỗi mà không reset toàn bộ đồ thị |
| `GET` | `/api/workflows/{crew_id}/runs/{run_id}/checkpoint` | Phase 3 | Lấy snapshot dữ liệu chi tiết của từng bước chạy |
| `POST` | `/api/workflows/{crew_id}/validate` | Phase 1/3 | Kiểm tra tính hợp lệ của đồ thị (DAG hoặc Bounded Cycle) |

---

## 8. KẾ HOẠCH KIỂM THỬ & ĐẢM BẢO CHẤT LƯỢNG (TESTING STRATEGY)

Hệ thống kiểm thử được thiết kế toàn diện theo kim chỉ nam: **Evidence before assertions**:

1. **Unit Tests (`tests/test_workflow_engine_v3.py`):**
   - Kiểm thử thuật toán Bounded Cycle phát hiện vòng lặp hợp lệ và bắt lỗi vòng lặp vô tận.
   - Kiểm thử cơ chế Exponential Backoff tính toán đúng delay và jitter.
   - Kiểm thử logic Fast-path Router đa nhánh với các mock LLM output.
2. **Integration Tests (`tests/test_workflow_hitl_and_sse.py`):**
   - Khởi tạo workflow có node `approval`, kiểm tra trạng thái chuyển thành `waiting_approval` và worker giải phóng thread.
   - Gọi endpoint approve và xác minh workflow chạy tiếp đến node `output`.
   - Kết nối client SSE giả lập, nhận đủ các event `node_status_change` và `workflow_finished`.
3. **Resilience & Fault-Tolerance Tests:**
   - Giả lập lỗi API 429 và kiểm tra node tự thử lại 3 lần thành công.
   - Giả lập crash tiến trình và kiểm tra tính năng phục hồi state từ `workflow_checkpoints`.

---

## 9. LỘ TRÌNH TRIỂN KHAI & PHÂN KỲ DỰ ÁN (ROLLOUT ROADMAP)

```mermaid
gantt
    title Lộ trình Triển khai Nâng cấp Workflows V3
    dateFormat  YYYY-MM-DD
    section Phase 1 (Tuần 1 - 2)
    Fix Frontend Polling Bug           :p1_1, 2026-11-17, 3d
    Node-level Retry & Backoff        :p1_2, after p1_1, 4d
    Resume from Failed Node API       :p1_3, after p1_2, 4d
    React Flow Canvas Migration       :p1_4, after p1_1, 7d
    section Phase 2 (Tuần 3 - 4)
    Server-Sent Events (SSE) Stream   :p2_1, after p1_4, 5d
    Human-in-the-Loop Gate            :p2_2, after p2_1, 5d
    Multi-path Router Upgrade         :p2_3, after p1_3, 4d
    Pattern Studio & Workflow Merge   :p2_4, after p2_2, 5d
    section Phase 3 (Tuần 5 - 6)
    Bounded Cyclical Graphs           :p3_1, after p2_4, 6d
    Typed State & Data Mapping        :p3_2, after p3_1, 5d
    Map-Reduce / For-Each Node        :p3_3, after p3_2, 4d
    Durable Background Worker Daemon  :p3_4, after p3_3, 5d
```

### Chiến lược Tương thích Ngược (Backward Compatibility)
* Toàn bộ các file workflow JSON hiện hữu (`workflows/*.json`) tiếp tục hoạt động 100% bình thường. Các thuộc tính mới (`retry_policy`, `is_loop`, `mapping`) được thiết lập giá trị mặc định tương thích.
* Cơ chế Polling cũ tiếp tục được hỗ trợ song song như phương án dự phòng (fallback) khi client không thiết lập được kết nối SSE.

---
*Tài liệu thiết kế đã sẵn sàng để đội ngũ kỹ thuật tiến hành review và lập kế hoạch thực hiện mã hóa chi tiết.*
