# Đặc Tả Thiết Kế: Hợp Nhất Kanban Vào Team Workspace
## (The Autonomous Execution Board for Crew Agents)

- **Mã định danh:** `SPEC-2026-UNIFIED-TEAM-WORKSPACE-KANBAN`
- **Ngày ban hành:** 11/11/2026
- **Trạng thái:** Chờ phê duyệt (Draft for Review)
- **Tác giả:** Kiến trúc sư Hệ thống (Senior Software Architect)
- **Phạm vi tác động:** `agent-os` Core Architecture (Backend Models, Crew Orchestration, Database Schemas, Web Frontend UI/UX)

---

## 1. Bối Cảnh & Mục Tiêu Kiến Trúc

### 1.1. Hiện Trạng & Vấn Đề Cốt Lõi (The Split-Brain Problem)
Hiện tại, Agent-OS đang tồn tại hai phân hệ quản lý công việc tách rời nhau hoàn toàn:
1. **Kanban Board độc lập (`activeTab === 'kanban'`):**
   - Quản trị theo mô hình phân cấp 4 tầng cồng kềnh: `Project -> Phase -> Feature -> Task`.
   - Vận hành như một công cụ Jira truyền thống: người dùng phải bấm nhiều modal, tự gán bot, tự kéo thả thẻ, mang nặng tính thủ công.
   - Hoàn toàn ngắt kết nối với phòng họp đa tác tử (Team Room).
2. **Team Workspace / War Room (`activeTab === 'warroom'`):**
   - Nơi diễn ra sự phối hợp đa tác tử (Chief of Staff + Specialist Bots) theo phong cách Grok Bot / Guaca.
   - Quản lý theo `CrewGoal`, trao đổi qua A2A messages, sinh artifacts (`specs.md`, `diff.patch`, `qa_audit.md`).
   - Mặc dù Canvas bên phải có widget `PipelineKanbanWidget`, nhưng widget này chỉ đọc/ghi một file JSON tĩnh (`pipeline.json`), không liên kết với hệ thống máy trạng thái, checklist, hoặc database `kanban_tasks`.

**Hậu quả:** 
- Người dùng bị phân mảnh trải nghiệm (khi nào dùng Kanban, khi nào dùng War Room?).
- Tiến độ của các Crew Agents trong Team Workspace trôi dạt theo dòng chat, thiếu một bảng theo dõi trạng thái vĩ mô (Spatial State Board).
- Backend phải duy trì 2 tập API và 2 tập schema dữ liệu trùng lặp.

### 1.2. Tầm Nhìn Kiến Trúc Đích (Target Architecture Vision)
Hợp nhất toàn diện Kanban vào Team Workspace:
- **Biến Kanban thành "Cánh tay thực thi" (Autonomous Execution Arm)**: Kanban không còn là công cụ nhập liệu thụ động của con người, mà là tấm bảng điều phối tự hành thời gian thực của chính các AI Agents.
- **Một Nguồn Sự Thật Duy Nhất (Single Source of Truth)**: Mỗi Mục tiêu (`CrewGoal`) sẽ trực tiếp sở hữu một tập hợp các `Kanban Tasks`.
- **Trải Nghiệm Hai Chế Độ (Dual-View Workspace)**: Người dùng có thể linh hoạt chuyển đổi giữa **Room View (Hội thoại & Chỉ đạo)** và **Board View (Bảng thực thi toàn cảnh)** trong cùng một ngữ cảnh Đội ngũ (Crew).
- **Vòng Đời Thẻ Tự Hành (Event-Driven Transitions)**: Trạng thái thẻ (`Todo -> In Progress -> Review -> Done/Blocked`) tự động nhảy theo nhịp chạy thực tế của các Agent Sandbox.

---

## 2. Kiến Trúc Dữ Liệu & Hợp Nhất Thực Thể (Unified Data Model)

### 2.1. Tối Giản Phân Cấp: Từ 4 Tầng Xuống 2 Tầng Tinh Gọn
Thay vì mô hình 4 tầng cũ (`Project -> Phase -> Feature -> Task`), hệ thống chuẩn hóa sang mô hình 2 tầng trực diện:

```
[ CREW: Đội ngũ chuyên trách (vd: Full-Stack Core) ]
       │
       ▼
  [ CREW GOAL: Mục tiêu cấp cao (vd: "Tích hợp Google OAuth") ]
       │
       ▼  (AI Decompose tự động phân rã)
  [ KANBAN TASKS: Các đầu việc cụ thể ]
       ├── Task 1: "Đặc tả kỹ thuật OAuth" (senior_developer) ➔ specs.md
       ├── Task 2: "Viết logic auth & unit test" (senior_developer) ➔ diff.patch [Blocked by Task 1]
       ├── Task 3: "Kiểm thử bảo mật & audit" (qa_security_reviewer) ➔ qa_audit.md [Blocked by Task 2]
       └── Task 4: "Soạn tài liệu hướng dẫn API" (technical_writer) ➔ README.md [Blocked by Task 2]
```

### 2.2. Schema Database Cải Tiến (`src/database/migrations/schema.py`)

Cầu nối liên kết bảng `kanban_tasks` với `crew_goals` và `crews`:

```sql
-- Bổ sung 2 cột liên kết và chỉ mục vào bảng kanban_tasks:
ALTER TABLE kanban_tasks ADD COLUMN crew_id TEXT DEFAULT NULL;
ALTER TABLE kanban_tasks ADD COLUMN goal_id TEXT DEFAULT NULL;

CREATE INDEX IF NOT EXISTS idx_kanban_tasks_crew_goal ON kanban_tasks(crew_id, goal_id);
CREATE INDEX IF NOT EXISTS idx_kanban_tasks_assigned_agent ON kanban_tasks(assigned_agent);
```

#### Quy ước Ràng buộc & Tương thích Ngược:
- Khi task thuộc ngữ cảnh Crew Goal: `crew_id` và `goal_id` mang giá trị UUID của Crew và Goal. `project_id`, `phase_id`, `feature_id` có thể nhận `NULL`.
- Các task độc lập cũ (nếu có) vẫn giữ nguyên `project_id` mà không bị ảnh hưởng logic.

---

## 3. Máy Trạng Thái Tự Hành (Autonomous Event-Driven State Machine)

Bản chất của Kanban trong Agent-OS không phải là con người kéo thả thẻ bằng chuột, mà là **hệ thống Agent Runtime phát ra các sự kiện (Events) để dịch chuyển trạng thái thẻ**.

```mermaid
stateDiagram-v2
    [*] --> Todo: CoS AI Decompose Goal
    
    Todo --> In_Progress: Bot được gán bắt đầu thực thi Sandbox
    note right of In_Progress
        - Bot avatar hiển thị pulsing dot
        - Khóa task tránh xung đột
        - Ghi nhận execution_id
    end note

    In_Progress --> Review: Bot hoàn tất, xuất Deliverable/Artifact
    note right of Review
        - Đính kèm Artifact (diff.patch, report.md)
        - Phát tin nhắn bàn giao A2A
        - Kích hoạt QA Bot hoặc Human Approval Card
    end note

    Review --> Done: QA Audit PASS hoặc Human Bấm "Approve"
    note right of Done
        - Mở khóa các task phụ thuộc (Blocked By)
        - Cập nhật progress_percentage của Crew Goal
    end note

    In_Progress --> Blocked: Gặp lỗi cú pháp, thiếu Token, Runtime Crash
    Review --> In_Progress: QA Audit REJECT hoặc Human Bấm "Reject & Revise"
    Blocked --> In_Progress: CoS Retry hoặc User can thiệp cập nhật chỉ thị
```

### 3.1. Các Quy Tắc Chuyển Đổi Trạng Thái Tự Động:
1. **Khởi tạo (`Todo`):**
   - Khi Người dùng hoặc Chief of Staff tạo Goal mới: Endpoint `/api/v1/crews/{crew_id}/goals/{goal_id}/decompose` tự động sinh 3–5 subtasks chuẩn, gắn đúng `assigned_agent` từ kho Bot Templates của team, thiết lập `blocked_by_task_ids` và `output_artifact_path`.
2. **Kích hoạt (`In Progress`):**
   - Khi task đến lượt chạy (không còn bị block bởi task nào khác), Chief of Staff phát lệnh `DIRECT_DELEGATION` qua A2A Bus.
   - Runtime chuyển `status = 'in_progress'`, gán thời điểm `locked_at = CURRENT_TIMESTAMP`.
3. **Thẩm định (`Review`):**
   - Khi bot chạy xong script trong Sandbox và tạo ra Artifact hợp lệ:
     - Task chuyển `status = 'review'`.
     - Nếu `node_type === 'WORKER'` và trong team có bot kiểm thử (`qa_security_reviewer`, `emp_accountant_reviewer`, `emp_book_critic`): Hệ thống tự động đẩy task sang cho bot kiểm thử tương ứng.
     - Nếu là hành động rủi ro cao (ảnh hưởng repo chính hoặc gửi dữ liệu ra ngoài): Hệ thống phát sinh một **Action Approval Card** trong luồng chat để Người dùng bấm Duyệt.
4. **Hoàn thành (`Done`):**
   - Khi nhận tín hiệu PASS: `status = 'done'`.
   - Hệ thống quét các task đang chờ (`blocked_by_task_ids` chứa ID vừa xong), tự động gỡ bỏ khóa và chuyển task kế tiếp vào hàng đợi thực thi.
5. **Nghẽn / Thất bại (`Blocked`):**
   - Nếu execution gặp ngoại lệ (Exception) hoặc vòng lặp sửa lỗi vượt quá `max_retry_loops`: Task tự động chuyển thành `blocked`, hiển thị tóm tắt lỗi (Error snippet) và gửi thông điệp `ESCALATION` lên Chief of Staff.

---

## 4. Thiết Kế Trải Nghiệm Giao Diện Người Dùng (UI/UX Design)

### 4.1. Bố Cục Thống Nhất: Chế Độ Xem Kép (Dual-View Workspace)

Trong `TeamRoom.tsx` (hoặc Header của Team Workspace), bổ sung thanh điều khiển góc nhìn **View Mode Selector**:

```
+--------------------------------------------------------------------------------------------------------------------+
| TOP-HEADER: [<- Back] Team Workspace | [ Full-Stack Core ▾ ] [ + Team ] | [ 💬 Phòng Họp (Chat) ] [ 📋 Bảng Thực Thi (Kanban) ] |
+--------------------------------------------------------------------------------------------------------------------+
```

#### 1. Chế độ `Room View` (Phòng Họp & Canvas Thích Ứng - Hiện tại):
- Tối ưu cho hội thoại, chỉ thị nhanh, theo dõi trao đổi giữa các Bot.
- **Canvas bên phải (Right Pane):** Tab Kanban trên Canvas sẽ hiển thị **Mini-Kanban Widget trực tiếp từ database**, thay thế cho widget JSON tĩnh cũ. Người dùng vừa chat bên trái, vừa thấy các thẻ task bên phải nhảy trạng thái theo thời gian thực.

#### 2. Chế độ `Board View` (Bảng Thực Thi Toàn Cảnh - Mới):
- Mở rộng toàn màn hình (Full-width Kanban Canvas), thay thế giao diện chat khi người dùng muốn tập trung quản trị dự án vĩ mô.
- Bao gồm:
  - **Goal Sticky Header:** Hiển thị mục tiêu đang chọn, thanh tiến độ tổng quan (`4/6 tasks done - 67%`), nút `+ Thêm Task nhanh`, và bộ lọc Bot (Filter by Agent).
  - **4 Cột Chuẩn Hóa:**
    1. 📥 **CẦN LÀM (BACKLOG / TODO)**
    2. ⚡ **ĐANG THỰC THI (IN PROGRESS)**
    3. 🔍 **CHỜ DUYỆT & KIỂM THỬ (REVIEW / QA)**
    4. ✅ **HOÀN THÀNH (DONE)**
    *(Cột phụ hoặc Cảnh báo phía dưới: ⚠️ **BỊ NGHẼN (BLOCKED)**).*

```
+--------------------------------------------------------------------------------------------------------------------+
| MỤC TIÊU: Tích hợp Google OAuth Provider [ Đang chạy: 67% ] [ + Thêm Task ] | Lọc: [Tất cả] [Dev 👨‍💻] [QA 🛡️] [UI 🎨]   |
+--------------------------------------------------------------------------------------------------------------------+
| 📥 CẦN LÀM (1)          | ⚡ ĐANG THỰC THI (1)       | 🔍 CHỜ DUYỆT (1)         | ✅ HOÀN THÀNH (2)          |
|-------------------------|--------------------------|--------------------------|----------------------------|
| 📝 Viết tài liệu API    | 💻 Code diff backend     | 🛡️ Audit bảo mật         | 📋 Specs kỹ thuật          |
| 👤 technical_writer     | 👤 senior_developer      | 👤 qa_security_reviewer  | 👤 senior_developer        |
| ⏱ Chờ Task 2 hoàn tất  | ⚡ Đang chạy pytest...   | 📄 diff.patch (24KB)     | 📄 specs.md                |
|                         |                          | [ Duyệt ] [ Từ chối ]    |                            |
+--------------------------------------------------------------------------------------------------------------------+
```

### 4.2. Thiết Kế Thẻ Công Việc Hướng Sản Phẩm (Artifact-Centric Task Card)

Thẻ Kanban không chỉ hiển thị chữ thuần túy, mà nhấn mạnh vào **Sản phẩm đầu ra (Deliverable)**:

- **Thân thẻ:**
  - Header: Badge vai trò bot (`DEV`, `QA`, `ARCH`, `DOC`) + Avatar bot đang xử lý.
  - Tiêu đề task ngắn gọn, súc tích.
  - Phụ thuộc: Tag `🔒 Chờ #2` nếu đang bị block.
  - Deliverables: Chip hiển thị file sản phẩm kèm icon nhận diện:
    - `💻 diff.patch` (Code diff)
    - `📄 specs.md` (Markdown đặc tả)
    - `📊 reconciliation.csv` (Dữ liệu bảng tính)
- **Thao tác nhanh ngay trên thẻ:**
  - Nhấp vào file Deliverable: Mở ngay Drawer / Modal xem trực tiếp nội dung file, diff redline, hoặc kết quả test.
  - Nếu thẻ ở cột `Review`: Hiển thị 2 nút bấm thao tác nhanh: `[ ✓ Duyệt ]` và `[ ✕ Yêu cầu sửa ]`.

---

## 5. Đặc Tả Giao Diện Lập Trình (API Contracts)

### 5.1. Lấy Danh Sách Tasks Thuộc Mục Tiêu Của Crew
- **Endpoint:** `GET /api/v1/crews/{crew_id}/goals/{goal_id}/tasks`
- **Response Model:**
```json
{
  "goal_id": "goal_oauth_01",
  "crew_id": "crew_fullstack",
  "total_tasks": 4,
  "completed_tasks": 2,
  "progress_percentage": 50,
  "tasks": [
    {
      "id": 101,
      "title": "Technical Specification & Interface Schema",
      "status": "done",
      "assigned_agent": "senior_developer",
      "node_type": "WORKER",
      "blocked_by": [],
      "output_artifact_path": "workspaces/crew_fullstack/shared/specs.md",
      "completed_at": "2026-11-11T09:15:00Z"
    },
    {
      "id": 102,
      "title": "OAuth Controller & Callback Implementation",
      "status": "in_progress",
      "assigned_agent": "senior_developer",
      "node_type": "WORKER",
      "blocked_by": [101],
      "output_artifact_path": "workspaces/crew_fullstack/shared/diff.patch",
      "locked_at": "2026-11-11T09:16:30Z"
    }
  ]
}
```

### 5.2. AI Tự Động Phân Rã Goal Ra Kanban Tasks
- **Endpoint:** `POST /api/v1/crews/{crew_id}/goals/{goal_id}/decompose`
- **Payload:**
```json
{
  "auto_commit": true
}
```
- **Xử lý:** Chief of Staff đọc `raw_prompt` của Goal, đối soát với danh sách bot thành viên trong Crew, sinh ra đồ thị task có đầy đủ dependency và ghi trực tiếp vào `kanban_tasks`.

### 5.3. Chuyển Đổi Trạng Thái Task Theo Sự Kiện
- **Endpoint:** `POST /api/v1/crews/{crew_id}/tasks/{task_id}/transition`
- **Payload:**
```json
{
  "new_status": "review",
  "reason": "Execution completed in sandbox",
  "artifact_path": "diff.patch",
  "execution_metrics": {
    "duration_seconds": 14.5,
    "exit_code": 0
  }
}
```

### 5.4. Kênh Phát Sự Kiện Thời Gian Thực (SSE Events)
Tích hợp vào Event Stream hiện có (`/api/v1/crews/{crew_id}/events`):
- `event: task_created` (Thông báo task mới được sinh ra)
- `event: task_status_changed` (Thẻ nhảy cột trên Board View và Mini-Kanban Widget)
- `event: task_artifact_generated` (Có file sản phẩm mới được tạo)
- `event: task_blocked` (Phát chuông cảnh báo lỗi cho User và CoS)

---

## 6. Lộ Trình Di Chuyển & Kế Hoạch Triển Khai (Phased Roadmap)

Quá trình hợp nhất được triển khai thận trọng theo 3 giai đoạn:

```
[ Giai đoạn 1: Database & Backend Engine ]
  ├── Bổ sung cột crew_id, goal_id vào kanban_tasks.
  ├── Cập nhật ChiefOfStaffOrchestrator.decompose_goal để sinh task gắn goal_id.
  └── Xây dựng các router API cho Crew Kanban Tasks.

[ Giai đoạn 2: UI View Switcher & Live Widgets ]
  ├── Bổ sung View Switcher [💬 Phòng Họp] / [📋 Bảng Thực Thi] trong Team Workspace.
  ├── Thay thế PipelineKanbanWidget tĩnh bằng Live Kanban Widget kết nối API mới.
  └── Xây dựng Board View hoàn chỉnh với Artifact-Centric Cards.

[ Giai đoạn 3: Tối Ưu Hóa & Dọn Dẹp Sidebar ]
  ├── Kiểm thử luồng E2E: User ra lệnh -> CoS decompose -> Thẻ tự chạy -> QA review -> Done.
  └── Ẩn tab Kanban độc lập cũ trên Sidebar chính, chuyển hướng tất cả luồng quản lý task vào Team Workspace.
```

---

## 7. Tiêu Chí Nghiệm Thu Kiến Trúc (Acceptance Criteria)

1. **Khả năng đồng bộ tuyệt đối (Zero Split-Brain):**
   - Mọi task được tạo ra từ lệnh của Chief of Staff trong Team Workspace phải xuất hiện ngay trên Bảng Kanban tương ứng và ngược lại.
2. **Trạng thái tự hành:**
   - Không cần người dùng kéo thẻ bằng tay, thẻ phải tự động chuyển từ `Todo` sang `In Progress` khi bot bắt đầu chạy và sang `Review` khi bot nộp file artifact.
3. **Trải nghiệm mượt mà:**
   - Chuyển đổi qua lại giữa `Room View` và `Board View` giữ nguyên trạng thái phiên làm việc trong dưới 100ms.
4. **An toàn dữ liệu cũ:**
   - Không làm hỏng hoặc mất mát bất kỳ dữ liệu nào trong các bảng `kanban_projects` hoặc `kanban_tasks` hiện có của hệ thống.

