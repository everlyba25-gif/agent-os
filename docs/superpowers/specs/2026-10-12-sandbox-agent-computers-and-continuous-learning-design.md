# Sandbox Agent Computers & Local Continuous Learning: Phase 4 Technical Specification

> **Date:** 2026-10-12  
> **Status:** Draft / Ready for Review  
> **Target Subsystems:** `src/sandbox/`, `src/learning/`, `src/api/sandbox_router.py`, `src/api/learning_router.py`, `src/memory/db.py`, `src/skills/manager.py`, `web/src/components/`, `web/src/hooks/`  
> **Inspiration:** OpenDots Isolated Dot Computers, Human Takeover Protocol, and Local Continuous Learning Engine ([OpenDots Reference](https://github.com/CopilotKit/OpenDots))

---

## 1. Executive Summary & Problem Statement

### 1.1 Hiện trạng & Thách thức trong Agent-OS (The Challenges)
1. **Nguy cơ xung đột môi trường khi các Agent dùng chung Host Workspace**:
   - Hiện tại, các Specialist Agent (`emp_developer`, `emp_researcher`, `emp_lead_pm`,...) và các tác vụ tính toán (Compute Bridge) khi đọc/ghi file hoặc thực thi lệnh shell đều cùng trỏ vào thư mục root của dự án hoặc một đường dẫn chung.
   - Nếu nhiều tác vụ chạy song song hoặc một Agent tạo file tạm bừa bãi, rất dễ gây ô nhiễm mã nguồn (workspace pollution), ghi đè file của Agent khác hoặc vô tình tác động vào file nhạy cảm (`.env`, config hệ thống).
2. **Thiếu cơ chế Con người can thiệp tức thời (Lack of Human Takeover Protocol)**:
   - Trong quá trình Agent tự hành (Autonomous Execution), khi Agent gặp vòng lặp lỗi hoặc gặp tình huống cần con người can thiệp (ví dụ: cần đăng nhập thủ công, nhập OTP, hoặc chỉnh sửa nhanh một dòng cấu hình phức tạp), người dùng chỉ có cách hủy (cancel) toàn bộ tiến trình.
   - Chưa có khả năng: **Tạm dừng Agent -> Con người nhảy vào terminal/môi trường thao tác -> Trả lại quyền cho Agent tiếp tục công việc** một cách liền mạch.
3. **Thất thoát tri thức từ các phiên làm việc thành công (No Automated Knowledge Evolution)**:
   - Người dùng và các Agent hàng ngày giải quyết rất nhiều bài toán khó, tạo ra các chuỗi lệnh shell chuẩn, các đoạn script hữu ích và các quy trình mẫu (workflows).
   - Tuy nhiên, toàn bộ dữ liệu này hiện chỉ nằm thụ động trong bảng `chat_sessions` và `agent_runs` của `memory.db`. Hệ thống chưa có cơ chế tự suy ngẫm (Self-Reflection), tự chiết xuất các mẫu giải pháp lặp lại để đóng gói thành Kỹ năng mới (Skills Evolution).
4. **Yêu cầu Bảo mật Dữ liệu & Độc lập Local (Data Sovereignty)**:
   - Giải pháp OpenDots gốc dùng CopilotKit Cloud để đồng bộ Learning Containers và dùng Docker OpenBot rất nặng nề (ngốn 8GB–16GB RAM nếu chạy nhiều agent).
   - Agent-OS cần một giải pháp **Lightweight Local Sandbox** và **100% Offline Continuous Learning** trên SQLite, giữ kín mọi bí mật doanh nghiệp trên máy chủ nội bộ.

---

### 1.2 Mục tiêu & Giải pháp Kế thừa có Chọn lọc từ OpenDots

```
┌──────────────────────────────────────────────────────────────────────────────────┐
│              AGENT-OS PHASE 4: SANDBOX COMPUTERS & LOCAL LEARNING                │
└────────────────────────────────────────┬─────────────────────────────────────────┘
                                         │
        ┌────────────────────────────────┴────────────────────────────────┐
        ▼                                                                 ▼
┌──────────────────────────────────────┐        ┌──────────────────────────────────────┐
│       SANDBOX AGENT COMPUTERS        │        │      LOCAL CONTINUOUS LEARNING       │
│ • Isolated Workspace per Agent       │        │ • Background Self-Reflection Engine  │
│ • Strict Path Traversal Guards       │        │ • Pattern & Workflow Extraction      │
│ • Human Takeover & Resume Protocol   │        │ • Skill Draft Generation (YAML front)│
│ • Audit Log & Resource Quotas        │        │ • Human-in-the-Loop Approval UI      │
└──────────────────────────────────────┘        └──────────────────────────────────────┘
```

1. **Lightweight Local Sandbox per Agent (`data/sandboxes/{agent_id}/`)**:
   - Mỗi Specialist Agent / Persona sở hữu một phân vùng thư mục riêng biệt, được cô lập đường dẫn tương đối.
   - Giới hạn quyền truy cập file bằng cơ chế `Path Traversal Guard`: chặn đứng mọi hành vi `../` ra khỏi sandbox (trừ khi đọc các thư mục dữ liệu dùng chung được cấp quyền rõ ràng như `Living Spaces`).
   - Cung cấp môi trường biến ảo riêng (Isolated Env), hạn chế quyền can thiệp vào host.
2. **Giao thức Con người Can thiệp & Trao quyền (Human Takeover Protocol)**:
   - Khi Agent đang làm việc, người dùng có thể kích hoạt `take_control` qua giao diện Web Terminal/Console.
   - Hệ thống chuyển trạng thái của Sandbox sang `HUMAN_CONTROL`, khóa mọi hành động tự động của Agent.
   - Người dùng trực tiếp thao tác trên WebSocket PTY Terminal của chính Sandbox đó.
   - Sau khi hoàn tất can thiệp, người dùng bấm `release_control` kèm lời nhắn chỉ dẫn (*Takeover Handover Note*). Agent đọc lời nhắn và tiếp tục chu trình với ngữ cảnh mới nhất.
3. **Động cơ Tự Suy ngẫm & Học hỏi Cục bộ (Local Continuous Learning Engine)**:
   - Tích hợp một background worker / cron task định kỳ (`ReflectionWorker`) phân tích các phiên hội thoại và chuỗi tác vụ thành công (`status == 'completed'`).
   - Tự động nhận diện các quy trình mẫu (patterns): đoạn code tái sử dụng, chuỗi lệnh shell thành công, prompt chuyên môn hóa.
   - Tự động sinh bản thảo Kỹ năng (Draft Skill) theo chuẩn của Agent-OS (`skills_drafts/{skill_name}.md`) có đầy đủ YAML frontmatter (`name`, `description`, `instructions`, `examples`).
4. **Giao diện Phê duyệt Kỹ năng Tương tác (Human-in-the-Loop Skills Evolution UI)**:
   - Người dùng xem danh sách kỹ năng mới do AI tự đề xuất, xem diff chi tiết nội dung.
   - Bấm **"Approve & Deploy"** để tự động đưa vào thư mục kỹ năng chính thức `skills/` và nạp vào `SkillManager` ngay lập tức mà không cần khởi động lại server.

---

### 1.3 Cam kết Bảo toàn 100% Hệ thống Hiện có (Non-Breaking Guarantees)
- **Zero Impact on Existing Features**: Living Spaces (Phase 1), Slack Gateway (Phase 2), Voice Realtime & Offline Whisper Engine (Phase 3), Chat REST/WS, Telegram Bot, Kanban tiếp tục hoạt động nguyên vẹn.
- **Backward Compatible Tooling**: Các công cụ terminal cũ (`safe_terminal_execute`, `io_tools`) vẫn giữ nguyên hành vi mặc định khi không truyền `sandbox_id`.
- **Database Non-destructive Migration**: Thêm các bảng mới (`agent_sandboxes`, `sandbox_audit_logs`, `learned_skills_proposals`) vào `memory.db` bằng phương thức `ensure_schema()` an toàn.

---

## 2. Kiến trúc Kỹ thuật Chi tiết (Detailed Technical Architecture)

### 2.1 Sơ đồ Luồng Dữ liệu Sandbox & Takeover

```mermaid
sequenceDiagram
    autonumber
    actor User as Người dùng (Web UI)
    participant UI as Takeover Console (Frontend)
    participant API as Sandbox Router (/api/sandbox)
    participant SM as Sandbox Manager (Backend)
    participant PTY as PTY Terminal WebSocket
    participant Agent as Autonomous Agent

    Note over Agent, SM: Agent đang tự động chạy tác vụ trong data/sandboxes/{agent_id}
    Agent->>SM: Thực thi lệnh / ghi file
    SM->>SM: Audit Log & Path Guard Validation

    User->>UI: Bấm "Take Control"
    UI->>API: POST /api/sandbox/{agent_id}/takeover
    API->>SM: lock_agent_execution() -> State: HUMAN_CONTROL
    SM-->>Agent: Tạm dừng vòng lặp (Wait for Handover)
    API-->>UI: Takeover Granted (Attach PTY Session)

    Note over User, PTY: Người dùng trực tiếp gõ lệnh & sửa file trong Sandbox
    User->>PTY: Gửi keystrokes (vi, npm, cat...)
    PTY-->>User: Stream STDOUT / STDERR

    User->>UI: Nhập Handover Note & Bấm "Release Control"
    UI->>API: POST /api/sandbox/{agent_id}/release {handover_note}
    API->>SM: unlock_agent_execution() -> State: RUNNING
    SM->>Agent: Resume with Note ("Đã sửa xong config")
    Agent->>Agent: Đọc kết quả mới và hoàn tất tác vụ
```

---

### 2.2 Sơ đồ Luồng Tự học Cục bộ (Local Continuous Learning Flow)

```mermaid
flowchart TD
    subgraph Storage["Persistent Storage (Local SQLite)"]
        ChatHist[("chat_sessions (completed)")]
        KanbanTasks[("kanban_tasks (done)")]
        AgentRuns[("agent_runs (success)")]
        VoiceReceipts[("voice_call_receipts")]
    end

    subgraph LearningEngine["Local Continuous Learning Subsystem"]
        Trigger["Cron Scheduler / Manual Trigger"]
        Extractor["Session & Pattern Extractor"]
        Reflection["LLM Reflection & Skill Synthesizer"]
        DraftGenerator["Skill Draft Builder (YAML Frontmatter)"]
        LearnedDB[("learned_skills_proposals")]
    end

    subgraph FileSystem["Local File System"]
        DraftsDir["skills_drafts/{skill_name}.md"]
        ActiveSkills["skills/{skill_name}/SKILL.md"]
    end

    subgraph WebUI["Next.js Web Interface"]
        ReviewModal["Continuous Learning & Skills Modal"]
        ApproveBtn["Approve & Deploy"]
        RejectBtn["Decline"]
    end

    Trigger --> Extractor
    ChatHist --> Extractor
    KanbanTasks --> Extractor
    AgentRuns --> Extractor
    VoiceReceipts --> Extractor

    Extractor --> Reflection
    Reflection --> DraftGenerator
    DraftGenerator --> DraftsDir
    DraftGenerator --> LearnedDB

    LearnedDB --> ReviewModal
    ReviewModal -->|User Approves| ApproveBtn
    ReviewModal -->|User Declines| RejectBtn
    ApproveBtn -->|Move & Hot-reload| ActiveSkills
```

---

## 3. Thiết kế Cấu trúc Dữ liệu & Database Schema (`src/memory/db.py`)

Bổ sung 3 bảng mới vào `memory.db` bằng phương thức `ensure_schema()`:

### 3.1 Bảng `agent_sandboxes`
Quản lý trạng thái và cấu hình sandbox của từng Agent:
```sql
CREATE TABLE IF NOT EXISTS agent_sandboxes (
    agent_id TEXT PRIMARY KEY,
    sandbox_path TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'IDLE',   -- 'IDLE', 'RUNNING', 'HUMAN_CONTROL', 'SUSPENDED'
    takeover_by TEXT,                     -- Tên người dùng đang can thiệp
    takeover_started_at TEXT,
    last_handover_note TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
```

### 3.2 Bảng `sandbox_audit_logs`
Ghi nhận toàn bộ thao tác trong sandbox để kiểm toán an toàn:
```sql
CREATE TABLE IF NOT EXISTS sandbox_audit_logs (
    id TEXT PRIMARY KEY,
    agent_id TEXT NOT NULL,
    actor_type TEXT NOT NULL,             -- 'AGENT' hoặc 'HUMAN'
    action_type TEXT NOT NULL,            -- 'COMMAND', 'FILE_WRITE', 'FILE_DELETE', 'TAKEOVER', 'RELEASE'
    detail TEXT NOT NULL,                 -- Nội dung lệnh hoặc đường dẫn file
    result TEXT,                          -- Exit code hoặc tóm tắt kết quả
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sandbox_logs_agent ON sandbox_audit_logs(agent_id, created_at);
```

### 3.3 Bảng `learned_skills_proposals`
Quản lý các đề xuất kỹ năng do AI tự học được:
```sql
CREATE TABLE IF NOT EXISTS learned_skills_proposals (
    id TEXT PRIMARY KEY,
    skill_name TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'workflow',
    description TEXT NOT NULL,
    draft_file_path TEXT NOT NULL,
    source_session_ids TEXT,              -- JSON array các session gốc
    confidence_score REAL DEFAULT 0.8,
    status TEXT NOT NULL DEFAULT 'PROPOSED', -- 'PROPOSED', 'APPROVED', 'REJECTED'
    review_note TEXT,
    created_at TEXT NOT NULL,
    reviewed_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_learned_skills_status ON learned_skills_proposals(status);
```

---

## 4. Đặc tả Chi tiết các Subsystems Backend

### 4.1 Sandbox Manager (`src/sandbox/manager.py`)
- Quản lý vòng đời Sandbox tại `data/sandboxes/{agent_id}/`.
- **Hàm `ensure_sandbox(agent_id: str) -> str`**: Tạo thư mục nếu chưa có, khởi tạo file README và workspace metadata.
- **Hàm `validate_sandbox_path(agent_id: str, target_path: str) -> str`**: Đảm bảo đường dẫn tuyệt đối sau khi resolve nằm hoàn toàn bên trong thư mục sandbox của agent. Bắn ra ngoại lệ `PermissionError` nếu phát hiện path traversal (`../`).
- **Hàm `execute_sandbox_command(agent_id: str, command: str, timeout: int = 30) -> str`**:
  - Kiểm tra trạng thái sandbox: Nếu đang ở `HUMAN_CONTROL`, từ chối chạy và trả về thông báo Agent đang tạm dừng chờ con người.
  - Sử dụng `safe_terminal_execute` với `cwd = sandbox_path`.
  - Ghi nhật ký vào `sandbox_audit_logs`.
- **Hàm `request_takeover(agent_id: str, user_id: str) -> bool`**: Đổi trạng thái sang `HUMAN_CONTROL`, ghi nhận log.
- **Hàm `release_takeover(agent_id: str, handover_note: str) -> bool`**: Đổi trạng thái về `RUNNING`, lưu `last_handover_note`.

### 4.2 Local Continuous Learning Engine (`src/learning/engine.py`)
- **Hàm `scan_and_reflect(min_messages: int = 4) -> List[Dict[str, Any]]`**:
  - Truy vấn SQLite tìm các session đã hoàn thành gần nhất chưa được phân tích.
  - Sử dụng Local LLM (Ollama / Agent-OS LLM service) với Prompt phân tích chuyên sâu:
    - *"Hãy phân tích chuỗi hội thoại này, tìm kiếm các mẫu quy trình (patterns), lệnh kỹ thuật hoặc mẹo giải quyết vấn đề lặp lại có giá trị để tạo thành 1 Kỹ năng tái sử dụng."*
    - Định dạng đầu ra JSON: `{ "has_valuable_skill": true, "skill_name": "...", "title": "...", "description": "...", "instructions": "...", "examples": "..." }`.
- **Hàm `generate_draft_skill(data: Dict[str, Any]) -> str`**:
  - Định dạng nội dung Markdown với YAML frontmatter.
  - Ghi vào `skills_drafts/{skill_name}.md`.
  - Tạo bản ghi trong bảng `learned_skills_proposals`.
- **Hàm `approve_proposal(proposal_id: str) -> bool`**:
  - Đọc draft từ `skills_drafts/`.
  - Sao chép và triển khai vào `skills/{skill_name}/SKILL.md` hoặc nạp qua `SkillManager.deploy_draft()`.
  - Cập nhật trạng thái trong `learned_skills_proposals` thành `'APPROVED'`.
  - Kích hoạt reload cache trong `SkillManager`.
- **Hàm `reject_proposal(proposal_id: str, reason: str = "") -> bool`**:
  - Đánh dấu trạng thái `'REJECTED'`, xóa file draft tạm.

### 4.3 API Router Spec

#### `src/api/sandbox_router.py`
- `GET /api/sandbox/list`: Liệt kê tất cả sandbox hiện hành và trạng thái.
- `GET /api/sandbox/{agent_id}/status`: Chi tiết trạng thái của 1 agent sandbox.
- `POST /api/sandbox/{agent_id}/takeover`: Con người yêu cầu chiếm quyền điều khiển.
- `POST /api/sandbox/{agent_id}/release`: Con người trả quyền kèm handover note.
- `GET /api/sandbox/{agent_id}/logs`: Xem lịch sử audit logs.
- `GET /api/sandbox/{agent_id}/files`: Liệt kê danh sách file trong sandbox của agent.

#### `src/api/learning_router.py`
- `POST /api/learning/reflect`: Kích hoạt quét và phân tích học hỏi thủ công hoặc theo lịch trình.
- `GET /api/learning/proposals`: Lấy danh sách kỹ năng được đề xuất (bộ lọc status).
- `GET /api/learning/proposals/{proposal_id}`: Chi tiết một bản thảo kỹ năng.
- `POST /api/learning/proposals/{proposal_id}/approve`: Duyệt và kích hoạt kỹ năng vào hệ thống.
- `POST /api/learning/proposals/{proposal_id}/reject`: Từ chối bản thảo kỹ năng.

---

## 5. Thiết kế Giao diện Người dùng (Frontend UX / UI)

### 5.1 Takeover Control Console (`web/src/components/TakeoverModal.tsx`)
- Khi mở xem Terminal hoặc chi tiết Agent, người dùng thấy nút: **"🎮 Take Control (Chiếm quyền)"**.
- Khi bấm:
  - Header chuyển sang màu vàng cảnh báo: `⚠️ Human Takeover Active — Agent Paused`.
  - Mở kết nối PTY terminal trực tiếp tới thư mục sandbox `data/sandboxes/{agent_id}/`.
  - Người dùng có thể chạy lệnh, sửa file trực tiếp.
  - Ở thanh dưới có ô nhập: `Ghi chú bàn giao (Handover Note)` và nút xanh **"Release to Agent (Trả quyền cho AI)"**.

### 5.2 Continuous Learning & Skills Modal (`web/src/components/LearningSkillsModal.tsx`)
- Nút truy cập nhanh tại thanh điều hướng / thanh công cụ: `🧠 AI Continuous Learning`.
- Hiển thị badge số lượng kỹ năng mới được phát hiện: `💡 2 Kỹ năng mới được phát hiện`.
- Giao diện danh sách card:
  - Tiêu đề kỹ năng & mô tả vắn tắt.
  - Độ tin cậy (Confidence Score: ví dụ 92%).
  - Nguồn trích xuất (Session ID hoặc Task Kanban).
  - Trình xem trước nội dung Markdown / YAML của Kỹ năng.
  - Nút **"Phê duyệt & Triển khai (Approve)"** và **"Bỏ qua (Decline)"**.

---

## 6. Kế hoạch Kiểm thử & Tiêu chuẩn Nghiệm thu (Test Matrix)

| Test Case | Phạm vi Kiểm thử | Tiêu chí Đạt (Pass Criteria) |
| :--- | :--- | :--- |
| `test_sandbox_path_isolation` | `src/sandbox/manager.py` | Chặn đứng 100% các đường dẫn chứa `../` hoặc tuyệt đối trỏ ra ngoài sandbox folder. |
| `test_sandbox_command_execution` | `src/sandbox/manager.py` | Lệnh thực thi đúng trong thư mục sandbox của agent, ghi audit log đầy đủ. |
| `test_sandbox_human_takeover_cycle` | `src/sandbox/manager.py` | Khi takeover: Agent bị khóa. Khi release: Agent nhận handover note và tiếp tục chạy. |
| `test_learning_reflection_and_draft` | `src/learning/engine.py` | Phân tích session mẫu, sinh file `skills_drafts/{name}.md` có YAML frontmatter hợp lệ. |
| `test_learning_proposal_approval` | `src/learning/engine.py` | Duyệt proposal chuyển draft thành active skill, cập nhật DB thành `'APPROVED'`. |
| `test_sandbox_and_learning_api` | FastAPI Endpoints | Toàn bộ 10 endpoint REST API của sandbox và learning trả về mã HTTP 200/201 chuẩn. |
| `test_regression_suite` | Toàn hệ thống Agent-OS | 100% các bài test cũ (Voice, Spaces, Slack, Memory, Chat) tiếp tục PASSED không suy giảm. |
