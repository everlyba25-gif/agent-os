# Technical Design Specification: Team Workspace Runtime Orchestration & Execution Engine (4-Phase Architecture)

**Document Version:** 1.0.0  
**Date:** 2026-10-25  
**Author:** Principal Software Architect / Senior Staff Engineer  
**Status:** DRAFT - PENDING APPROVAL  
**Target Subsystems:** `src/agents/collaboration/`, `src/api/crews_router.py`, `src/agents/runner.py`, `src/repositories/crew_repo.py`, `web/src/components/crews/`  
**Related Specs:**
- [2026-10-20-team-workspace-modern-redesign-design.md](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/docs/superpowers/specs/2026-10-20-team-workspace-modern-redesign-design.md)
- [TEAM_AGENTS_GROK_BOT_ARCHITECTURE.md](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/docs/TEAM_AGENTS_GROK_BOT_ARCHITECTURE.md)
- [2026-10-19-team-agents-grok-bot-orchestration.md](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/docs/superpowers/plans/2026-10-19-team-agents-grok-bot-orchestration.md)

---

## 1. Executive Summary & Problem Statement

### 1.1. Hiện Trạng Hệ Thống (Current State Audit)
Giao diện **Team Workspace** (`web/src/components/crews/TeamRoom.tsx` và `WarRoomCanvas.tsx`) sở hữu thiết kế SaaS hiện đại (Linear/Cursor style) và đã có các bảng cơ sở dữ liệu (`crews`, `crew_members`, `team_messages`, `action_approvals`). Các mô-đun nghiệp vụ nền tảng (`A2AMessageBus`, `ChiefOfStaffOrchestrator`, `TeamCollaborationGraph`, `ConversationalSteeringEngine`, `CodingHarnessBridge`) đều đã có unit tests cô lập.

Tuy nhiên, **runtime thực thi thực tế bị đứt gãy 100%**:
1. **Empty Subscriber Vacuum (P0):** Khi người dùng gửi chỉ thị qua `POST /api/v1/crews/{crew_id}/messages`, message được đẩy vào `A2AMessageBus.get_instance(crew_id).publish(envelope)`. Nhưng trong toàn bộ runtime, `_subscribers` là tập rỗng (`{}`). Không có tiến trình nào lắng nghe, không có LLM nào được kích hoạt.
2. **Chief of Staff Không Có Vòng Lặp Thực Thi (P0):** `ChiefOfStaffOrchestrator` chỉ chứa logic so khớp chuỗi tĩnh (`match_bot_for_task`) và mảng dữ liệu mẫu hardcoded (`decompose_goal`). Không có kết nối tới `get_llm()` hoặc `execute_harnessed_agent_runner_async`.
3. **Canvas Bị Mất Kết Nối (P1):** `WarRoomCanvas.tsx` chỉ hiển thị các giá trị prop mặc định hardcoded (diff mẫu `+3/-0`, specs giả). Không có API lấy artifact từ thư mục `workspaces/{crew_id}/shared/` hay git status thực tế.
4. **Steering & Approvals Không Đồng Bộ (P2):** Các nút steering ("Tạm dừng", "Tiếp tục") chỉ post tin nhắn chat dạng text thô sơ; bảng `action_approvals` không được kích hoạt khi bot thao tác code/git.
5. **Polling 3s Lãng Phí Tài Nguyên (P3):** Giao diện liên tục gọi `GET /messages` và `GET /approvals` mỗi 3 giây, gây tải I/O trên SQLite mà không có cơ chế Server-Sent Events (SSE).

### 1.2. Mục Tiêu Thiết Kế (Objectives)
Tài liệu này đặc tả chi tiết kiến trúc và giải pháp kỹ thuật cho **4 giai đoạn triển khai tuần tự**, biến Team Workspace thành một hệ thống cộng tác đa tác nhân tự chủ (Autonomous Multi-Agent Workforce) thực thụ theo mô hình xAI Grok Bot và Guaca:
- **Phase 1 (P0): Wire the Core Execution Loop** — Xây dựng Orchestrator Service, gắn kết Bus với LLM Runner, hiện thực hóa phản hồi của Chief of Staff và Specialist Bots.
- **Phase 2 (P1): Live War Room Canvas Artifact Binding** — Cung cấp Artifact APIs & Git Status API, kết nối Canvas để hiển thị specs, diff, và audit report thời gian thực.
- **Phase 3 (P2): Conversational Steering & Action Approvals** — Tích hợp điều khiển hội thoại và chốt chặn an toàn Human-in-the-Loop khi bot thực hiện các tác vụ nguy hiểm.
- **Phase 4 (P3): Real-time Streaming (SSE) & E2E Validation** — Tối ưu hóa hiệu năng bằng SSE thay thế polling, xây dựng bộ kiểm thử E2E tích hợp tự động.

---

## 2. Kiến Trúc Tổng Thể & Sơ Đồ Khối 4 Giai Đoạn

```
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                     PRESENTATION LAYER (WAR ROOM UI)                            │
│  ┌────────────────────────────────────────────────────┬───────────────────────────────────────┐ │
│  │ TeamRoom.tsx                                       │ WarRoomCanvas.tsx                     │ │
│  │ • SSE Stream Listener (Phase 4)                    │ • Tab 1: Live Unified Diff (Phase 2)  │ │
│  │ • Dynamic Message Stream with Bot Avatars (Phase 1)│ • Tab 2: Live specs.md (Phase 2)      │ │
│  │ • Interactive Action Approval Card (Phase 3)       │ • Tab 3: QA Security Metrics (Phase 2)│ │
│  │ • Steering Action Chips [Pause/Resume] (Phase 3)   │ • Tab 4: Git Status Tracker (Phase 2) │ │
│  └────────────────────────────────────────────────────┴───────────────────────────────────────┘ │
└───────────────────────────────────────────────▲─────────────────────────────────────────────────┘
                                                │ HTTP / SSE (/api/v1/crews/*)
┌───────────────────────────────────────────────▼─────────────────────────────────────────────────┐
│                                      API & GATEWAY LAYER                                        │
│  ┌────────────────────────────────────────────────────────────────────────────────────────────┐ │
│  │ crews_router.py                                                                            │ │
│  │ • POST /messages -> BackgroundTask Dispatch to Orchestrator (Phase 1)                     │ │
│  │ • GET /artifacts/{type} & GET /git-status -> File/Git Bridge (Phase 2)                     │ │
│  │ • POST /approvals/{id}/resolve -> State Machine Unblocker (Phase 3)                        │ │
│  │ • GET /stream -> SSE Event Broadcaster (Phase 4)                                           │ │
│  └────────────────────────────────────────────────────────────────────────────────────────────┘ │
└───────────────────────────────────────────────▲─────────────────────────────────────────────────┘
                                                │ A2A Envelope Events
┌───────────────────────────────────────────────▼─────────────────────────────────────────────────┐
│                                ORCHESTRATION & RUNTIME ENGINE                                   │
│  ┌────────────────────────────────────────────────────────────────────────────────────────────┐ │
│  │ CrewOrchestratorService (src/agents/collaboration/orchestrator_service.py) (Phase 1)       │ │
│  │ ┌──────────────────────────────────────┐  ┌──────────────────────────────────────────────┐ │ │
│  │ │ Chief of Staff Loop                  │  │ Specialist Worker Loop                       │ │ │
│  │ │ • Intent Analysis & Goal Decomp      │  │ • Senior Dev: Code & Patch Generation        │ │ │
│  │ │ • Bot Template Matching & Delegation │  │ • QA Reviewer: Test Execution & Security     │ │ │
│  │ └──────────────────────────────────────┘  └──────────────────────────────────────────────┘ │ │
│  │ ┌──────────────────────────────────────┐  ┌──────────────────────────────────────────────┐ │ │
│  │ │ Conversational Steering (Phase 3)    │  │ Action Approval Interceptor (Phase 3)        │ │ │
│  │ │ • PAUSE, RESUME, PIVOT, REASSIGN     │  │ • Git Push, File Overwrite Risk Gating       │ │ │
│  │ └──────────────────────────────────────┘  └──────────────────────────────────────────────┘ │ │
│  └────────────────────────────────────────────────────────────────────────────────────────────┘ │
│  ┌────────────────────────────────────────────────────────────────────────────────────────────┐ │
│  │ A2AMessageBus (In-Memory Pub/Sub) ◄──► TeamCollaborationGraph (Deterministic State Flow)   │ │
│  └────────────────────────────────────────────────────────────────────────────────────────────┘ │
└───────────────────────────────────────────────▲─────────────────────────────────────────────────┘
                                                │ Scoped File Operations & DB Queries
┌───────────────────────────────────────────────▼─────────────────────────────────────────────────┐
│                                STORAGE & WORKSPACE RUNTIME (3-ZONE)                             │
│  ┌─────────────────────────────┐  ┌──────────────────────────────────────────────────────────┐  │
│  │ SQLite memory.db            │  │ workspaces/{crew_id}/ (Strict Path Containment)          │  │
│  │ • crews, crew_members       │  │ • repo/    : Git working tree                            │  │
│  │ • team_messages             │  │ • shared/  : specs.md, diff.patch, checkpoints.json      │  │
│  │ • action_approvals          │  │ • artifacts/: Official reports & documents               │  │
│  └─────────────────────────────┘  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. GIAI ĐOẠN 1: Core Execution Loop & Orchestrator Service (P0 - Blocker)

### 3.1. Mục Tiêu & Vấn Đề Cần Giải Quyết
- **Vấn đề:** Khi `send_crew_message_api` được gọi, `A2AMessageBus` không có bất kỳ subscriber nào. Tin nhắn người dùng bị bỏ rơi trong SQLite; không có bot nào suy nghĩ hay phản hồi.
- **Giải pháp:** Xây dựng `CrewOrchestratorService` làm cầu nối giữa `A2AMessageBus`, `ChiefOfStaffOrchestrator`, và `execute_harnessed_agent_runner_async`. Đảm bảo người dùng gửi tin nhắn sẽ nhận được phản hồi phân tích và lập kế hoạch từ Chief of Staff (Hermes), sau đó kích hoạt Specialist Bot làm việc trong không gian `workspaces/{crew_id}/`.

### 3.2. Sơ Đồ Trình Tự Thực Thi (Sequence Diagram)

```mermaid
sequenceDiagram
    autonumber
    actor User as Human Operator
    participant API as crews_router.py
    participant Bus as A2AMessageBus
    participant Orch as CrewOrchestratorService
    participant CoS as Chief of Staff (Hermes LLM)
    participant Dev as Senior Developer Bot
    participant DB as CrewRepository (SQLite)
    participant FS as Workspace (3-Zone FS)

    User->>API: POST /crews/{crew_id}/messages ("Xây dựng tính năng API Rate Limiting")
    API->>DB: create_team_message(sender='user', content=...)
    API->>Bus: publish(AgentMessageEnvelope)
    API-->>User: 200 OK (Message saved, background execution triggered)
    
    Note over API,Orch: BackgroundTask / Async Trigger
    Bus->>Orch: on_message_received(envelope)
    
    rect rgb(240, 248, 255)
    Note over Orch,CoS: Bước 1: Chief of Staff tiếp nhận & phân rã mục tiêu
    Orch->>CoS: run_chief_of_staff_turn(goal, chat_history)
    CoS->>CoS: Phân tích mục tiêu & tạo specs sơ bộ
    CoS->>DB: create_team_message(sender='projects_manager', content="Tôi đã phân rã yêu cầu...")
    CoS->>FS: write_file("workspaces/{id}/shared/specs.md")
    CoS->>Bus: publish(delegate_to="@senior_developer")
    end

    rect rgb(245, 255, 245)
    Note over Orch,Dev: Bước 2: Specialist Worker thực thi trong Sandbox
    Bus->>Orch: on_message_received(delegate_to_dev)
    Orch->>Dev: execute_harnessed_agent_runner_async(input_artifacts=["specs.md"])
    Dev->>FS: generate "workspaces/{id}/shared/diff.patch"
    Dev->>DB: create_team_message(sender='senior_developer', content="Đã tạo diff.patch xong...")
    Dev->>Bus: publish(handoff_to="@qa_security_reviewer")
    end
```

### 3.3. Đặc Tả Mô-đun: `CrewOrchestratorService`
Tạo file mới: `src/agents/collaboration/orchestrator_service.py`

#### Interface & Method Signatures:
```python
class CrewOrchestratorService:
    """Core runtime engine orchestrating autonomous team interactions,
    LLM reasoning loops, and specialist delegation for active crews."""
    
    _instance: Optional[CrewOrchestratorService] = None

    @classmethod
    def get_instance(cls) -> CrewOrchestratorService:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        self._running_tasks: Dict[str, asyncio.Task] = {}
        self._initialized_crews: Set[str] = set()

    async def ensure_crew_subscribed(self, crew_id: str) -> None:
        """Subscribes the orchestrator to the crew's A2AMessageBus if not already listening."""
        ...

    async def handle_incoming_message(self, envelope: AgentMessageEnvelope) -> None:
        """Dispatcher routing incoming messages based on recipient, mentions, and intent."""
        ...

    async def execute_chief_of_staff_loop(
        self,
        crew_id: str,
        user_prompt: str,
        chat_history: List[Dict[str, Any]]
    ) -> None:
        """Executes LLM reasoning for Chief of Staff (Hermes), creates specs.md,
        and delegates subtasks to specialist bot templates."""
        ...

    async def execute_specialist_worker_loop(
        self,
        crew_id: str,
        assigned_bot_id: str,
        task_instruction: str,
        input_artifacts: List[str],
        output_artifact: str
    ) -> None:
        """Executes a specialist agent run within the crew's 3-Zone Workspace containment,
        emitting team messages and saving output artifacts."""
        ...
```

### 3.4. Logic Kích Hoạt & Prompt Grounding Cho Chief of Staff
1. **Lấy LLM & System Prompt:**
   - Sử dụng `get_llm()` từ `src/api/llm.py`.
   - Nạp profile `emp_projects_manager_01` hoặc `Hermes` từ `src/memory/db.py`.
   - Bổ sung `SystemMessage`:
     ```text
     Bạn là Chief of Staff (Alex / Hermes) của Team Workspace. 
     Nhiệm vụ của bạn:
     1. Tiếp nhận mục tiêu cấp cao từ người dùng.
     2. Soạn thảo tài liệu đặc tả kỹ thuật và kiến trúc sơ bộ lưu vào file specs.md.
     3. Ủy quyền rõ ràng cho các Specialist Bots bằng cú pháp @mention (ví dụ: @senior_developer, @qa_security_reviewer).
     4. Không tự viết code chi tiết; chỉ đưa ra kiến trúc và tiêu chí nghiệm thu (Acceptance Criteria).
     ```
2. **Context Path Containment:**
   - Đặt `execution_subfolder.set(f"workspaces/{crew_id}/shared")` để mọi thao tác file (`write_file("specs.md")`) tự động định vị vào `workspaces/{crew_id}/shared/specs.md`.
3. **Persist Messages:**
   - Mọi câu trả lời của CoS được lưu ngay vào `team_messages` thông qua `crew_repo.create_team_message(crew_id=crew_id, sender_type="agent", sender_id="emp_projects_manager_01", sender_name="Chief of Staff (Hermes)", content=...)`.

### 3.5. Tích Hợp Vào `src/api/crews_router.py`
Sửa đổi hàm `send_crew_message_api`:
```python
@crews_router.post("/{crew_id}/messages")
async def send_crew_message_api(
    crew_id: str, 
    payload: Dict[str, Any] = Body(...),
    background_tasks: BackgroundTasks = BackgroundTasks()
):
    ...
    # Sau khi lưu message vào DB và publish lên Bus:
    orchestrator = CrewOrchestratorService.get_instance()
    await orchestrator.ensure_crew_subscribed(crew_id)
    
    # Kích hoạt background task xử lý để endpoint trả về ngay cho frontend
    background_tasks.add_task(
        orchestrator.handle_incoming_message,
        envelope
    )
    return result
```

---

## 4. GIAI ĐOẠN 2: Live War Room Canvas Artifact Binding (P1)

### 4.1. Mục Tiêu & Vấn Đề Cần Giải Quyết
- **Vấn đề:** `WarRoomCanvas.tsx` chỉ hiển thị mock data tĩnh. Dù bot có tạo ra file `specs.md` hay `diff.patch` trong `workspaces/{crew_id}/shared/`, người dùng cũng không nhìn thấy trên UI.
- **Giải pháp:**
  - Viết các REST API đọc nội dung artifact an toàn theo chuẩn 3-Zone Storage.
  - Viết API lấy trạng thái Git (`branch`, `modified_files`, `untracked_files`) bằng `CodingHarnessBridge`.
  - Cập nhật `WarRoomCanvas.tsx` và `TeamRoom.tsx` để tự động fetch và render live diff, live markdown specs, và live audit metrics.

### 4.2. Thiết Kế Backend API Contracts

#### 1. Endpoint Đọc Artifact: `GET /api/v1/crews/{crew_id}/artifacts/{artifact_type}`
- **Parameters:**
  - `crew_id`: ID của crew (ví dụ: `crew_default`).
  - `artifact_type`: Enum `["specs", "diff", "audit"]`.
- **Logic Xử Lý:**
  - `specs` -> Đọc file `workspaces/{crew_id}/shared/specs.md`.
  - `diff` -> Đọc file `workspaces/{crew_id}/shared/diff.patch`.
  - `audit` -> Đọc file `workspaces/{crew_id}/artifacts/reports/qa_audit.md` (hoặc `shared/qa_report.md`).
  - Sử dụng hàm `get_workspace_path(crew_id, zone="shared", filename=...)` từ `src/agents/harness.py`.
  - Nếu file chưa tồn tại -> Trả về `{"exists": false, "content": "", "message": "Artifact chưa được sinh bởi bot."}` với HTTP 200 (không trả 404 để UI không báo lỗi đỏ).
- **Response Schema:**
```json
{
  "crew_id": "crew_default",
  "artifact_type": "diff",
  "filename": "diff.patch",
  "exists": true,
  "content": "--- a/src/auth.py\n+++ b/src/auth.py\n@@ -10,6 +10,12 @@\n+def rate_limiter():\n+    pass\n",
  "updated_at": "2026-10-25T20:30:00Z",
  "size_bytes": 1024
}
```

#### 2. Endpoint Lấy Git Status: `GET /api/v1/crews/{crew_id}/git-status`
- **Logic Xử Lý:**
  - Lấy `linked_repo_path` từ `crew_repo.get_crew(crew_id)`.
  - Khởi tạo `CodingHarnessBridge(workspace_root=linked_repo_path or f"workspaces/{crew_id}/repo")`.
  - Gọi `bridge.get_git_status(crew_id=crew_id)`.
- **Response Schema:**
```json
{
  "crew_id": "crew_default",
  "branch": "feature/rate-limiting",
  "is_clean": false,
  "modified_files": ["src/api/auth.py"],
  "untracked_files": ["tests/test_rate_limiter.py"],
  "staged_files": []
}
```

### 4.3. Thiết Kế Frontend Data Binding (`WarRoomCanvas.tsx` & `TeamRoom.tsx`)

#### 1. Hook Tự Động Nạp Dữ Liệu:
Cập nhật `web/src/components/crews/WarRoomCanvas.tsx` với state quản lý tự động:
```tsx
interface WarRoomCanvasProps {
  crewId: string;
  refreshTrigger?: number; // Tăng lên mỗi khi có bot message mới
}

export default function WarRoomCanvas({ crewId, refreshTrigger }: WarRoomCanvasProps) {
  const [specs, setSpecs] = useState<string>('');
  const [diff, setDiff] = useState<string>('');
  const [audit, setAudit] = useState<string>('');
  const [gitStatus, setGitStatus] = useState<any>({ branch: 'main', is_clean: true, modified_files: [], untracked_files: [] });
  const [isLoading, setIsLoading] = useState<boolean>(true);

  const fetchArtifacts = async () => {
    try {
      const [specsRes, diffRes, auditRes, gitRes] = await Promise.all([
        fetch(`/api/v1/crews/${crewId}/artifacts/specs`).then(r => r.json()),
        fetch(`/api/v1/crews/${crewId}/artifacts/diff`).then(r => r.json()),
        fetch(`/api/v1/crews/${crewId}/artifacts/audit`).then(r => r.json()),
        fetch(`/api/v1/crews/${crewId}/git-status`).then(r => r.json()),
      ]);
      setSpecs(specsRes.content || '');
      setDiff(diffRes.content || '');
      setAudit(auditRes.content || '');
      setGitStatus(gitRes);
    } catch (err) {
      console.error('Failed to load canvas artifacts', err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchArtifacts();
  }, [crewId, refreshTrigger]);
  ...
```

#### 2. Xử Lý Empty States & Live Rendering:
- **Diff Tab:** Nếu `diff` rỗng (`exists: false`), hiển thị Empty State tao nhã:
  *Icon `<GitPullRequest />`, thông báo: "Senior Developer chưa tạo code patch. Hãy ra lệnh cho Chief of Staff bắt đầu lập trình."*
- **Specs Tab:** Hiển thị markdown có syntax-highlighting.
- **Audit Tab:** Hiển thị các thẻ KPI (Tests Passed, Vulnerabilities Found, Peer Review State) được parse từ file `reports/qa_audit.md`.

---

## 5. GIAI ĐOẠN 3: Conversational Steering & Action Approvals (P2 - Control & Safety)

### 5.1. Mục Tiêu & Vấn Đề Cần Giải Quyết
- **Vấn đề:**
  - Nút "Tạm dừng" hay "Tiếp tục" trong `TeamRoom.tsx` chỉ gửi chuỗi string thô sơ (`"Please pause the execution"`), backend không có cơ chế chặn vòng lặp của agent.
  - Khi bot gọi các công cụ rủi ro cao (ví dụ: `git_push`, `execute_bash`, ghi đè mã nguồn chính), hệ thống không tạo `action_approvals`, thiếu chốt chặn an toàn Human-in-the-Loop.
- **Giải pháp:**
  - Tích hợp `ConversationalSteeringEngine` vào luồng tin nhắn: phát hiện các chỉ thị điều khiển (`PAUSE`, `RESUME`, `PIVOT`, `REVISE`, `REASSIGN_BOT`) và can thiệp tức thì vào `TeamExecutionState`.
  - Xây dựng Action Approval Interceptor: tự động tạo approval record khi bot gọi tool nguy hiểm và treo state machine ở trạng thái `AWAITING_APPROVAL` cho đến khi người dùng bấm Duyệt.

### 5.2. Sơ Đồ State Machine & Gated Approvals

```mermaid
stateDiagram-v2
    [*] --> PLANNING: User Prompt Received
    PLANNING --> WORKING: CoS Generates Specs & Delegates
    
    state WORKING {
        [*] --> ExecutingTools
        ExecutingTools --> CheckingGuardrail: Call Critical Tool
        CheckingGuardrail --> ExecutingTools: Risk Level = LOW
        CheckingGuardrail --> GatedPause: Risk Level = HIGH (git_push / destructive file)
    }

    WORKING --> PEER_REVIEW: Diff Generated
    
    state PEER_REVIEW {
        [*] --> QA_Auditing
        QA_Auditing --> WORKING: Bugs Found (Loop < 3)
        QA_Auditing --> ESCALATED: Max Loops (>= 3) Exceeded
        QA_Auditing --> Passed: 100% Passed
    }

    Passed --> AWAITING_APPROVAL: Trigger Human Action Card
    GatedPause --> AWAITING_APPROVAL: Approval Record Created

    state AWAITING_APPROVAL {
        [*] --> SuspendedState: Emit Envelope & Wait
        SuspendedState --> Approved: User Clicks [Approve]
        SuspendedState --> Rejected: User Clicks [Reject]
    }

    Approved --> COMPLETED: Apply Patch / Push Git
    Rejected --> WORKING: Dev Revises Code
    
    note right of AWAITING_APPROVAL
        Human-in-the-Loop Guardrail:
        Execution is paused asynchronously.
        Resume triggered via POST /approvals/{id}/resolve
    end note
```

### 5.3. Đặc Tả Triển Khai Kỹ Thuật

#### 1. Conversational Steering Interceptor
Trong `src/agents/collaboration/orchestrator_service.py`:
- Khi nhận được message từ `sender_type="user"`:
  ```python
  steering_event = parse_steering_intent(envelope.content)
  intent = steering_event.get("intent")

  if intent == "PAUSE":
      self.pause_crew_execution(crew_id)
      await repo.create_team_message(
          crew_id=crew_id,
          sender_type="system",
          sender_id="system",
          sender_name="System",
          content="⏸️ Đã tạm dừng thực thi của nhóm theo chỉ thị của người điều hành."
      )
      return

  elif intent == "RESUME":
      self.resume_crew_execution(crew_id)
      await repo.create_team_message(
          crew_id=crew_id,
          sender_type="system",
          sender_id="system",
          sender_name="System",
          content="▶️ Tiếp tục thực thi tiến trình của nhóm."
      )
      return

  elif intent == "PIVOT":
      self.pivot_crew_goal(crew_id, new_goal=steering_event.get("details"))
      # Kích hoạt lại CoS lập kế hoạch mới
  ```

#### 2. Action Approval Interceptor Trong Agent Tools
Trong `src/agents/harness.py` hoặc tool wrapper:
- Định nghĩa danh mục công cụ nhạy cảm: `["git_push", "terminal_dangerous_exec", "overwrite_core_file"]`.
- Khi tool được gọi bởi bất kỳ Specialist Bot nào:
  ```python
  if tool_name in SENSITIVE_TOOLS or is_high_risk(action_payload):
      approval = repo.create_action_approval(
          crew_id=crew_id,
          requesting_agent_id=agent_id,
          action_type=tool_name,
          action_payload=action_payload,
          risk_level="high"
      )
      # Bắn envelope action_approval_request lên bus
      await bus.publish(AgentMessageEnvelope(
          ...
          intent="action_approval_request",
          requires_human_approval=True,
          approval_id=approval["id"],
          content=f"Yêu cầu phê duyệt hành động: {tool_name}"
      ))
      # Treo async event chờ resolution
      await self.wait_for_approval_resolution(approval["id"])
  ```

#### 3. Frontend Interactive Approval Card
Đảm bảo khi `list_crew_approvals_api` trả về approval `status: "pending"`, component `TeamRoom.tsx` render card tương tác nổi bật ngay trong dòng chat:
- Nút **[✓ Phê duyệt (Approve)]** -> Gọi `POST /api/v1/crews/{crew_id}/approvals/{approval_id}/resolve` với `{ "decision": "APPROVED" }`.
- Nút **[✕ Từ chối (Reject)]** -> Gọi `{ "decision": "REJECTED", "comment": "..." }`.
- Ngay khi resolve thành công, backend đánh thức async event đang treo để bot tiếp tục chạy hoặc rollback.

---

## 6. GIAI ĐOẠN 4: Real-time Streaming (SSE) & E2E Validation (P3 - Polish)

### 6.1. Mục Tiêu & Vấn Đề Cần Giải Quyết
- **Vấn đề:**
  - `TeamRoom.tsx` dùng `setInterval(..., 3000)` để gọi `GET /messages` và `GET /approvals`. Khi có nhiều user hoặc team chạy cùng lúc, polling gây nghẽn kết nối và lãng phí CPU.
  - Thiếu bộ kiểm thử tích hợp tự động toàn diện từ lúc gửi prompt đến khi hoàn thành artifact.
- **Giải pháp:**
  - Xây dựng endpoint Server-Sent Events (SSE) `GET /api/v1/crews/{crew_id}/stream` đẩy sự kiện tức thì từ `A2AMessageBus` về client.
  - Viết bộ kiểm thử E2E tích hợp tự động (`tests/e2e/test_team_workspace_flow.py`).

### 6.2. Thiết Kế SSE Streaming Endpoint

#### Backend: `GET /api/v1/crews/{crew_id}/stream`
Trong `src/api/crews_router.py`:
```python
from fastapi.responses import StreamingResponse

@crews_router.get("/{crew_id}/stream")
async def stream_crew_events_api(crew_id: str, request: Request):
    """Server-Sent Events endpoint streaming real-time A2A messages, 
    approvals, and artifact update events to the client."""
    bus = A2AMessageBus.get_instance(crew_id)
    queue: asyncio.Queue = asyncio.Queue(maxsize=100)

    async def event_listener(envelope: AgentMessageEnvelope):
        await queue.put({
            "event": "message",
            "data": envelope.model_dump_json()
        })

    # Đăng ký listener tạm thời cho kết nối này
    bus.subscribe(f"sse_client_{id(request)}", event_listener)

    async def event_generator():
        try:
            # Gửi initial connection ping
            yield f"event: connected\ndata: {{\"crew_id\": \"{crew_id}\"}}\n\n"
            while True:
                if await request.is_disconnected():
                    break
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield f"event: {event['event']}\ndata: {event['data']}\n\n"
                except asyncio.TimeoutError:
                    # Gửi heartbeat duy trì kết nối
                    yield ": ping\n\n"
        finally:
            bus.unsubscribe(f"sse_client_{id(request)}")

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )
```

#### Frontend: SSE Hook Trong `TeamRoom.tsx`
- Sử dụng `EventSource`:
  ```tsx
  useEffect(() => {
    if (!activeCrewId) return;
    const eventSource = new EventSource(`/api/v1/crews/${activeCrewId}/stream`);

    eventSource.addEventListener('message', (e) => {
      const envelope = JSON.parse(e.data);
      setMessages((prev) => [...prev, envelope]);
      // Trigger refresh WarRoomCanvas nếu tin nhắn chứa artifacts
      if (envelope.output_artifacts?.length > 0) {
        setCanvasRefreshTrigger((prev) => prev + 1);
      }
    });

    eventSource.onerror = () => {
      // Tự động đóng và fallback sang polling chu kỳ 10s nếu SSE ngắt
      eventSource.close();
    };

    return () => {
      eventSource.close();
    };
  }, [activeCrewId]);
  ```

### 6.3. Bộ Kiểm Thử E2E Tự Động (`tests/e2e/test_team_workspace_flow.py`)
Đặc tả 4 kịch bản kiểm thử bắt buộc phải pass:

| Mã Test | Tên Kịch Bản | Điều Kiện Đầu Vào | Kết Quả Kỳ Vọng |
| :--- | :--- | :--- | :--- |
| **E2E-01** | Full Team Autonomous Cycle | User gửi: `"Tạo tính năng OAuth"` | 1. CoS trả lời tin nhắn & tạo file `specs.md`.<br/>2. Dev bot nhận delegation & sinh file `diff.patch`.<br/>3. QA bot kiểm thử & tạo `qa_report.md`.<br/>4. Tất cả tin nhắn lưu vào `team_messages`. |
| **E2E-02** | Conversational Steering Intervention | Đang chạy, User gửi: `"Khoan đã, dừng lại"` | 1. `parse_steering_intent` nhận diện `PAUSE`.<br/>2. Execution loop dừng.<br/>3. User gửi `"Tiếp tục"` -> Execution loop phục hồi. |
| **E2E-03** | High-Risk Action Approval Gate | Dev bot gọi `git_push` | 1. Tạo bản ghi `action_approvals` (status: `pending`).<br/>2. State machine chuyển `AWAITING_APPROVAL`.<br/>3. Gọi resolve `APPROVED` -> State machine chuyển `COMPLETED`. |
| **E2E-04** | SSE Event Streaming Fanout | 1 Client kết nối SSE stream, User gửi message | Client SSE nhận đúng envelope JSON qua stream trong < 500ms mà không cần gọi `GET /messages`. |

---

## 7. Các Yếu Tố Phi Chức Năng (Cross-Cutting Concerns)

### 7.1. Bảo Mật & Path Containment (3-Zone Storage Guard)
- Mọi file I/O của Team Workspace bắt buộc phải sử dụng `get_workspace_path(crew_id, zone, filename)` từ `src/agents/harness.py`.
- **Tuyệt đối cấm** việc thoát khỏi thư mục chỉ định (`Directory Traversal` với `../`).
- Kiểm tra tính hợp lệ của đường dẫn:
  ```python
  resolved_path = (base_dir / filename).resolve()
  if not str(resolved_path).startswith(str(base_dir.resolve())):
      raise SecurityException(f"Path traversal detected: {filename}")
  ```

### 7.2. Kiểm Soát Vòng Lặp & Circuit Breakers (Anti-Infinite Loop)
- Trong quá trình QA Reviewer phát hiện lỗi và yêu cầu Dev sửa lại, thiết lập biến đếm `review_loop_count`.
- **Ngưỡng cắt mạch (Circuit Breaker):** `max_review_loops = 3`.
- Nếu quá 3 lần sửa mà QA vẫn không duyệt:
  - Tự động chuyển stage sang `ESCALATED`.
  - Phát tin nhắn cảnh báo cho con người trong chat: *"⚠️ Nhóm đã thử sửa 3 lần nhưng chưa vượt qua test bảo mật. Cần kỹ sư con người vào can thiệp."*

### 7.3. Error Recovery & Bounded Execution Timeouts
- Mỗi turn thực thi của LLM được giới hạn timeout tối đa 120 giây (`asyncio.wait_for(..., timeout=120)`).
- Nếu timeout xảy ra, hệ thống tự động ghi log lỗi, cập nhật trạng thái lỗi vào `team_messages` để UI không bị treo vô tận như trường hợp chatbot book-writer trước đây.

---

## 8. Ma Trận Tệp Cần Chỉnh Sửa & Kế Hoạch Triển Khai (File Modifications Map)

| STT | File Cần Tác Động | Loại Thao Tác | Giai Đoạn | Mô Tả Trách Nhiệm |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `src/agents/collaboration/orchestrator_service.py` | **TẠO MỚI** | Phase 1 | Dịch vụ điều phối chính, lắng nghe Bus, quản lý vòng lặp CoS và Specialist Bots. |
| 2 | `src/api/crews_router.py` | CHỈNH SỬA | Phase 1, 2, 4 | Gắn background execution cho `/messages`, thêm `/artifacts/{type}`, `/git-status`, `/stream`. |
| 3 | `src/agents/collaboration/chief_of_staff.py` | CHỈNH SỬA | Phase 1 | Bổ sung phương thức gọi LLM thực tế (`ainvoke`) với profile Hermes/Alex. |
| 4 | `web/src/components/crews/WarRoomCanvas.tsx` | CHỈNH SỬA | Phase 2 | Thêm fetching hook đọc live specs, live diff, live audit metrics từ API. |
| 5 | `web/src/components/crews/TeamRoom.tsx` | CHỈNH SỬA | Phase 2, 3, 4 | Truyền trigger refresh cho Canvas, kết nối SSE stream, xử lý card phê duyệt. |
| 6 | `tests/e2e/test_team_workspace_flow.py` | **TẠO MỚI** | Phase 4 | Bộ kiểm thử E2E bao phủ toàn bộ 4 giai đoạn. |

---

## 9. Phê Duyệt & Bước Tiếp Theo (Approval & Next Action)

Tài liệu thiết kế này tuân thủ nguyên tắc kỹ thuật cấp cao:
- **Zero Breaking Changes:** Không làm ảnh hưởng tới các chức năng chat đơn lẻ, kanban cũ hay cron tasks.
- **Surgical & Incremental:** Kế thừa 100% cấu trúc UI, database migrations và class contracts đã viết sẵn; chỉ tập trung gắn kết động cơ thực thi đang bị thiếu.
- **Human-in-the-Loop:** Đặt sự an toàn của kho mã nguồn lên hàng đầu với Action Approvals.

**Hành động tiếp theo:** Sau khi người dùng xem xét và phê duyệt tài liệu thiết kế này, tiến hành bắt đầu triển khai **Giai đoạn 1 (Phase 1: Core Execution Loop & Orchestrator Service)**.
