---
name: team-agents
description: "IMPLEMENT the Team Agents Collaborative Platform in Agent-OS via the loop-engineering maker→checker workflow (/goal). Builds: (1) Crew & Workforce domain model with SQLite storage; (2) 3-Zone Storage Model (data/, temp/, workspaces/{id}/); (3) A2A Communication Bus with @mentions and structured envelopes; (4) Dynamic StateGraph collaboration loop with peer review; (5) Chief of Staff orchestrator matching tasks to 14 Bot Templates; (6) Kanban AI feature decomposition & pre-commit staging; (7) Coding harness bridge for Git repository binding; (8) Conversational steering engine; (9) Frontend Team War Room & Dual-Pane Live Canvas."
license: Proprietary.
---

# Team Agents (Grok Bot & Guaca Paradigm) — Feature Implementation Skill

> **Goal Command:** `/goal` (hoặc `/goal team-agents`)  
> **Kiến trúc gốc:** [`docs/TEAM_AGENTS_GROK_BOT_ARCHITECTURE.md`](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/docs/TEAM_AGENTS_GROK_BOT_ARCHITECTURE.md)  
> **Kế hoạch triển khai:** [`docs/superpowers/plans/2026-10-19-team-agents-grok-bot-orchestration.md`](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/docs/superpowers/plans/2026-10-19-team-agents-grok-bot-orchestration.md)  
> **Living Tracker:** [`STATE.md`](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/STATE.md)  

Kỹ năng này điều phối quy trình **Loop Engineering (Maker → Checker Loop)** để chuyển hóa Agent-OS từ mô hình đổi vai (persona-swapping) và luồng đồ thị tĩnh (DAG) sang một nền tảng **Đội ngũ Tác tử Cộng tác Tự chủ (Autonomous Multi-Agent Team Workspace)** theo chuẩn xAI Grok Bot và Guaca (`madebywelch/guaca`).

---

## 1. Bản Đồ 6 Trụ Cột Kiến Trúc (Architectural Pillars)

```mermaid
graph TD
    User["👤 Người Dùng (Tự nhiên / Chỉ đạo)"] <--> CoS["🤖 Chief of Staff (Projects Manager)"]
    
    subgraph WarRoomUI ["Presentation: War Room & Dual-Pane Canvas"]
        ChatStream["Left: Collaborative Team Stream<br/>(Avatars, @mentions, In-Stream Approval Cards)"]
        LiveCanvas["Right: Dual-Pane Live Canvas<br/>(specs.md, diff.patch, Sandboxed Terminal)"]
    end
    
    subgraph CollabPlane ["Orchestration & Communication Plane"]
        A2ABus["📡 A2A Message Bus & Envelopes<br/>(@mention Dispatch, Peer Consultation, Handoff)"]
        StateGraph["🔄 TeamCollaborationGraph<br/>(PLANNING ➔ WORKING ➔ PEER_REVIEW ➔ AWAITING_APPROVAL)"]
        SteeringEng["🗣️ Conversational Steering Engine<br/>(Live Task Reassignment / Removal / Injection)"]
    end
    
    subgraph StorageRuntime ["3-Zone Storage & Containment Runtime"]
        Zone1["Vault: data/ (DB, RAG, Locales)"]
        Zone2["Ephemeral: temp/ (Chats, Crons)"]
        Zone3["Workspace: workspaces/{crew_id}/<br/>├── repo/ (Linked Git Working Tree)<br/>├── shared/ (specs.md, diff.patch)<br/>└── artifacts/ (Audit Reports, Docs)"]
    end

    CoS <--> A2ABus
    A2ABus <--> StateGraph
    StateGraph <--> StorageRuntime
    WarRoomUI <--> CollabPlane
```

### Trụ Cột 1: Crew & Workforce Domain Model (Bảng SQLite & Repository)
- Tạo bảng `crews`, `crew_members`, `team_messages`, `action_approvals` trong `src/database/migrations/schema.py`.
- Tạo lớp `CrewRepository` (`src/repositories/crew_repo.py`) cung cấp đầy đủ API CRUD cho Crew, quản lý thành viên, lưu trữ lịch sử tin nhắn team và giải quyết các phê duyệt hành động có rủi ro (action approvals).

### Trụ Cột 2: Giao Thức Giao Tiếp Đa Tác Tử (A2A Message Bus & Envelope)
- Định nghĩa chuẩn Pydantic `AgentMessageEnvelope` (`src/agents/collaboration/envelope.py`) hỗ trợ các intent: `chat`, `task_delegate`, `peer_review_request`, `artifact_handoff`, `blocker_escalation`, `action_approval_request`, `task_completed`.
- Triển khai `A2AMessageBus` (`src/agents/collaboration/bus.py`) bất đồng bộ (async), trích xuất cú pháp `@tên_bot` hoặc `@agent_id` để chuyển tiếp tin nhắn trực tiếp hoặc broadcast trong nhóm.

### Trụ Cột 3: Mô Hình Lưu Trữ 3 Vùng & Workspace Containment (Học từ Guaca)
- Chuẩn hóa phân vùng lưu trữ theo Quy tắc 3 Vùng:
  * **Vùng 1 (`data/`)**: Kho dữ liệu hệ thống (SQLite databases, RAG indices, Locales).
  * **Vùng 2 (`temp/`)**: Vùng nhớ tạm ngắn hạn (legacy chat đơn lẻ, cron logs).
  * **Vùng 3 (`workspaces/{project_id_or_crew_id}/`)**: Vùng làm việc chung của Crew gồm `repo/`, `shared/` và `artifacts/`.
- Cập nhật hàm `_enforce_temp_path` và bổ sung `get_workspace_path` trong `src/agents/harness.py` bảo đảm an toàn, chống thoát thư mục (`path containment`), đồng thời giữ tương thích ngược 100% với các tính năng cũ.

### Trụ Cột 4: Vòng Lặp Phản Biện Chéo & State Machine Động
- Xây dựng `TeamCollaborationGraph` (`src/agents/collaboration/team_graph.py`) điều phối chu trình:
  `PLANNING` ➔ `WORKING` ➔ `PEER_REVIEW` ➔ `AWAITING_APPROVAL` ➔ `COMPLETED`.
- Cơ chế tự động lặp (Review Loop): Nếu QA Reviewer đánh giá FAIL (`REVIEW_FAILED`), trạng thái tự động lùi về `WORKING` để Developer sửa lỗi.
- Circuit Breaker: Tối đa `max_review_loops` (mặc định 3 lần), nếu vượt quá sẽ tự động chuyển sang `ESCALATED` để con người hỗ trợ.
- Checkpoint Gating: Khi QA Reviewer báo PASS, trạng thái chuyển sang `AWAITING_APPROVAL`, tạm dừng thực thi để đợi người dùng bấm nút Approve.

### Trụ Cột 5: Chief of Staff & Cơ Chế AI Phân Rã Chức Năng Kanban
- Xây dựng `ChiefOfStaffOrchestrator` (`src/agents/collaboration/chief_of_staff.py`) có khả năng nhận mục tiêu tổng quát, phân tích từ khóa và đối chiếu với ma trận năng lực của **14 Enterprise Bot Templates**.
- Áp dụng nguyên tắc phủ quyết ranh giới cấm tuyệt đối (**Strict Non-Goals Enforcement**): Không bao giờ giao việc viết mã nguồn cho bot kiểm thử hoặc quản lý.
- Bổ sung 2 endpoint mới vào `src/api/kanban/ai_ops.py`:
  * `POST /kanban/features/{feature_id}/ai-decompose`: AI sinh danh sách task dự kiến có gán bot template tương ứng.
  * `POST /kanban/features/{feature_id}/commit-tasks`: Ghi nhận chính thức danh sách task sau khi người dùng đã duyệt/chỉnh sửa vào bảng `kanban_tasks`.

### Trụ Cột 6: Giao Diện Team War Room & Dual-Pane Canvas
- **Pane Trái (Team Chat Stream)**: Hiển thị avatar của Chief of Staff và các specialist bots kèm trạng thái online/đang suy nghĩ; hiển thị thẻ phê duyệt tương tác (`In-Stream Action Approval Card`) với nút bấm `[ ✔️ Approve & Push ]` và `[ ❌ Reject & Revise ]`.
- **Pane Phải (Dual-Pane Live Canvas)**: Các tab động gồm `specs.md`, `diff.patch` và Terminal output chạy trong sandbox theo thời gian thực.
- Cập nhật `CreateFeatureModal.tsx` với bảng **Task Staging Table** cho phép người dùng xem trước, sửa title/description, đổi bot được giao việc trước khi commit vào Kanban.

---

## 2. Phân Công Trách Nhiệm Makers & Checkers

| Đại diện | Tên Tệp Agent | Phạm vi Công việc (Tasks) |
|---|---|---|
| **Maker 1** | `agents/maker-1-domain-storage.md` | **T1 & T2**: Schema SQLite (`crews`, `crew_members`, `team_messages`, `action_approvals`), `CrewRepository`, 3-Zone Storage Model & path containment trong `src/agents/harness.py`. |
| **Maker 2** | `agents/maker-2-a2a-orchestration.md` | **T3, T4 & T5**: `AgentMessageEnvelope`, `A2AMessageBus`, `TeamCollaborationGraph` (peer review loop), `ChiefOfStaffOrchestrator` (bot matching & non-goals). |
| **Maker 3** | `agents/maker-3-kanban-ai-ops.md` | **T6 & T7**: Endpoints `POST /kanban/features/{id}/ai-decompose`, `commit-tasks` trong `ai_ops.py`, `crews_router.py` và mount vào `src/api/main.py`. |
| **Maker 4** | `agents/maker-4-coding-bridge-steering.md` | **T8 & T9**: `CodingHarnessBridge` (Git repo binding, patch application), `ConversationalSteeringEngine` (natural language task modification). |
| **Maker 5** | `agents/maker-5-frontend-war-room.md` | **T10 & T11**: Task Staging modal trong `CreateFeatureModal.tsx`, components `TeamRoom.tsx`, `WarRoomCanvas.tsx`, bổ sung link vào `Sidebar.tsx`. |
| **Checker 1**| `agents/checker-1-backend-unit.md` | Chạy toàn bộ 9 bộ test Pytest unit & regression tests, yêu cầu 100% PASS không có lỗi. |
| **Checker 2**| `agents/checker-2-security-containment.md` | Xác minh an toàn path traversal, ngăn bot ghi đè ngoài `workspaces/{id}/`, kiểm tra non-goals và action approval gating. |
| **Checker 3**| `agents/checker-3-frontend-build.md` | Kiểm thử TypeScript compilation (`npx tsc --noEmit`), xác minh không có lỗi type hay import bị gãy trong `web/`. |
| **Checker 4**| `agents/checker-4-e2e-integration.md` | Chạy kịch bản tích hợp tự động qua `validate_team_agents.py`, xác minh luồng dữ liệu trọn vẹn từ CoS -> Dev -> QA -> Approval. |

---

## 3. Quy Trình Vòng Lặp Loop Engineering

1. **Khởi động**: Đọc `STATE.md`, xác nhận `Iteration` và các task đang chờ thực thi.
2. **Thực thi Makers**: Chạy các Maker agent tương ứng theo thứ tự phụ thuộc. Sau mỗi bước, cập nhật bảng `Maker Outputs` trong `STATE.md`.
3. **Thực thi Checkers**: Chạy 4 Checker agent. Ghi nhận chi tiết kết quả và các findings (`info`, `warn`, `blocker`) vào `STATE.md`.
4. **Đánh giá Cổng Quyết định (Gate Decision)**:
   - Nếu còn `blocker`: Tăng `Iteration`, quay lại Maker chịu trách nhiệm kèm thông tin lỗi cụ thể để sửa chữa.
   - Nếu tất cả Checkers đều **PASS**: Đánh dấu toàn bộ task hoàn thành, cập nhật `Status: PASS`, kết thúc vòng lặp và thông báo cho người dùng.
