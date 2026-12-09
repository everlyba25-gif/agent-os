# Thiết Kế Kiến Trúc: Tích Hợp Lập Lịch Cron Trực Tiếp Vào Workflows (Trigger-Driven DAG Automations)

> **Tài liệu:** Architectural Design Specification  
> **Dự án:** Agent-OS (Hệ điều hành Trí tuệ Nhân tạo Đa tác nhân)  
> **Mã thiết kế:** `SPEC-2026-10-13-WORKFLOW-CRON-TRIGGERS`  
> **Ngày lập:** 13/10/2026  
> **Trạng thái:** Đề xuất Kiến trúc Tối ưu (Approved for Implementation)  
> **Mục tiêu hệ thống:** `src/repositories/automation_repo.py`, `src/agents/scheduler.py`, `src/agents/workflows/`, `src/api/workflow_router.py`, `web/src/components/Workflows.tsx`, `web/src/app/page.tsx`  

---

## 1. Tóm Tắt Điều Hành & Hiện Trạng Vấn Đề (Executive Summary & Problem Statement)

### 1.1. Hiện Trạng Phân Mảnh (The Accretion Trap)
Trong Agent-OS hiện tại, hai khái niệm tự động hóa cốt lõi đang bị chia tách thành hai ốc đảo (**Silos**) riêng biệt:
1. **Workflows (`Workflows.tsx` & `/api/workflows`):** Cho phép xây dựng đồ thị có hướng (DAG) gồm các node Input, Agent, Tool, Router, Output để giải quyết các bài toán phức tạp (như *TTS File Reader*, *Daily Morning Briefing*, *Deep Research Report*). Tuy nhiên, các workflow này hiện tại **chỉ có thể bấm chạy thủ công bằng tay (Manual Run)** từ giao diện Web.
2. **Cron Manager (`CronManager.tsx` & `/cron`):** Cho phép lập lịch trình theo biểu thức Cron (ví dụ `0 9 * * *`), nhưng chỉ có thể gán cho một script đơn lẻ hoặc một prompt agent đơn độc, hoàn toàn không tận dụng được sức mạnh đồ thị đa tác nhân DAG.
3. **Hậu quả trên giao diện người dùng (UI/UX Friction):**
   - Người dùng có một tab riêng **Cron Jobs** trên Sidebar cạnh các tab chính, gây loãng thanh điều hướng.
   - Khi người dùng muốn một Workflow phức tạp (như *Gmail Unread Email Processor*) chạy tự động mỗi 30 phút, họ không có cách nào thiết lập trực tiếp trên màn hình Workflow mà phải tự hỏi làm sao liên kết với Cron.

### 1.2. Giải Pháp Kiến Trúc: Trigger-Driven Workflows (Hợp nhất theo chuẩn Enterprise)
Học hỏi từ các nền tảng tự động hóa hàng đầu thế giới (n8n, Temporal, Zapier, Airflow, GitHub Actions):
* **Mọi chuỗi hành động đều là một Workflow.**
* Điểm bắt đầu của mọi Workflow là một **Trigger (Bộ kích hoạt)**:
  * **Manual Trigger:** Người dùng bấm nút `▶ Run` trên Web hoặc gọi qua API.
  * **Schedule Trigger (Cron / Interval):** Tự động kích hoạt theo lịch biểu (hàng ngày, mỗi giờ, theo biểu thức Cron).
  * **Event / Webhook Trigger:** Tự động kích hoạt khi có sự kiện từ bên ngoài (tin nhắn Slack, webhook gửi tới).
* **Kết quả:**
  * **Loại bỏ tab `Cron Jobs` rời rạc khỏi Sidebar**, tinh gọn thanh điều hướng về đúng **Trụ cột 3: Operations & Automations**.
  * Bổ sung tính năng lập lịch chạy tự động trực tiếp ngay trên từng Workflow (trong danh sách và trong Visual Canvas).
  * Hợp nhất toàn bộ lịch sử thực thi, log node, và cơ chế gửi kết quả (Slack/Telegram/Space) về cùng một đầu mối.

---

## 2. Mô Hình Khái Niệm Hợp Nhất (Unified Conceptual Model)

```
┌───────────────────────────────────────────────────────────────────────────────────┐
│                                UNIFIED WORKFLOW DAG                               │
├───────────────────────────────────────────────────────────────────────────────────┤
│                                                                                   │
│  [TRIGGER LAYER]                                                                  │
│  ┌──────────────────────┐  hoặc  ┌──────────────────────┐  hoặc  ┌─────────────┐  │
│  │  ⏰ Schedule Trigger  │        │  🖐️ Manual Trigger   │        │  ⚡ Webhook  │  │
│  │  (Cron: 0 8 * * *)   │        │  (Bấm Run trên UI)   │        │  (Slack/API)│  │
│  └──────────┬───────────┘        └──────────┬───────────┘        └──────┬──────┘  │
│             │                               │                           │         │
│             └───────────────────────┬───────┴───────────────────────────┘         │
│                                     ▼                                             │
│  [EXECUTION GRAPH LAYER]                                                          │
│     ┌──────────────┐         ┌──────────────┐         ┌──────────────┐            │
│     │ Input / Seed ├────────►│ AI Agent     ├────────►│ Tool Action  │            │
│     │ Parameters   │         │ (Researcher) │         │ (Web Search) │            │
│     └──────────────┘         └──────┬───────┘         └──────────────┘            │
│                                     ▼                                             │
│                              ┌──────────────┐                                     │
│                              │ Conditional  │──[Có lỗi]──► [Alert Slack]          │
│                              │ Router       │                                     │
│                              └──────┬───────┘                                     │
│                                     │ [Hợp lệ]                                    │
│                                     ▼                                             │
│                              ┌──────────────┐                                     │
│                              │ Output Node  ├────────────► [Lưu vào Living Space] │
│                              └──────────────┘                                     │
│                                                                                   │
│  [OBSERVABILITY LAYER]                                                            │
│  • Trạng thái: Active / Paused                                                    │
│  • Lịch sử chạy: Run ID, Start TS, Duration, Log từng node, Kết quả cuối          │
└───────────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Thiết Kế Trải Nghiệm Người Dùng (UI/UX Blueprint)

### 3.1. Danh Sách Workflows (Workflow Manager Table View)

Bảng quản lý Workflows được bổ sung cột **Trigger & Schedule** với các trạng thái rõ ràng, cùng nút gạt Bật/Tắt nhanh:

```
┌───────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ Workflow Manager                                                                     [🪄 Create with AI]  [+ New] │
│ Quản lý, điều phối và tự động hóa các chuỗi tác vụ AI đa tác nhân.                                               │
├────────────────────────────┬─────────────────────────────┬──────────────────────────┬─────────────┬───────────────┤
│ Workflow Name              │ ID                          │ Trigger / Lịch trình     │ Trạng thái  │ Hành động     │
├────────────────────────────┼─────────────────────────────┼──────────────────────────┼─────────────┼───────────────┤
│ 📰 Daily Morning Briefing  │ daily-morning-briefing      │ ⏰ 07:00 Hàng ngày        │ [● Active]  │ [⚙ Lịch] [▶]  │
│                            │                             │ (Lần tới: Mai 07:00)     │             │ [📂] [🗑]    │
├────────────────────────────┼─────────────────────────────┼──────────────────────────┼─────────────┼───────────────┤
│ 📬 Gmail Unread Processor  │ gmail-email-processor       │ ⏱️ Mỗi 30 phút           │ [● Active]  │ [⚙ Lịch] [▶]  │
│                            │                             │ (Lần tới: 21:45)         │             │ [📂] [🗑]    │
├────────────────────────────┼─────────────────────────────┼──────────────────────────┼─────────────┼───────────────┤
│ 📖 TTS File Reader         │ tts-file-reader-workflow    │ 🖐️ Thủ công (Khi gọi)    │ [— Manual]  │ [⚙ Lịch] [▶]  │
│                            │                             │                          │             │ [📂] [🗑]    │
├────────────────────────────┼─────────────────────────────┼──────────────────────────┼─────────────┼───────────────┤
│ 🔬 Deep Research Report    │ deep-research-report        │ ⏰ 09:00 Thứ 2 hàng tuần │ [○ Paused]  │ [⚙ Lịch] [▶]  │
│                            │                             │ (Tạm dừng kích hoạt)     │             │ [📂] [🗑]    │
└────────────────────────────┴─────────────────────────────┴──────────────────────────┴─────────────┴───────────────┘
```

#### Các thành phần tương tác chính:
1. **Badge Lịch trình (Schedule Badge):**
   - Màu xanh dương/tím khi có lịch biểu hoạt động (`Active`). Hiển thị thời gian chạy tiếp theo (`Next run`).
   - Màu xám khi là quy trình chạy thủ công (`Manual`) hoặc đang tạm dừng (`Paused`).
2. **Nút `[⚙ Lịch]` (Schedule Config Button):** Bấm để mở Modal cấu hình lịch chạy cho riêng workflow đó.
3. **Nút `[▶ Run]` (Manual Override):** Cho phép kích hoạt chạy ngay lập tức bất cứ lúc nào, kể cả khi workflow đang có lịch chạy tự động.

---

### 3.2. Modal Cấu Hình Lịch Trình (Workflow Schedule Modal)

Khi người dùng bấm vào nút `[⚙ Lịch]` hoặc chọn node Trigger trong đồ thị, modal sau sẽ xuất hiện:

```
┌──────────────────────────────────────────────────────────────┐
│ ⏰ Thiết lập Lịch trình Tự động hóa                          │
│ Workflow: 📰 Daily Morning Briefing                          │
├──────────────────────────────────────────────────────────────┤
│ 1. Hình thức kích hoạt (Trigger Type):                       │
│    ( ) 🖐️ Thủ công (Manual only - Chỉ chạy khi bấm nút)       │
│    (*) ⏰ Theo lịch biểu (Scheduled Automations)              │
│    ( ) ⚡ Webhook / Kênh ngoài (Incoming Event)               │
│                                                              │
│ 2. Cài đặt Lịch biểu (Schedule Presets):                     │
│    [ Hàng ngày ] [ Mỗi giờ ] [ Thứ 2 hàng tuần ] [ Tùy biến ]│
│                                                              │
│    Biểu thức Cron: [ 0 7 * * *           ]  (Mỗi ngày 07:00) │
│    Múi giờ:        [ Asia/Ho_Chi_Minh (UTC+7)              ▼] │
│                                                              │
│ 3. Xem trước 3 lần chạy kế tiếp:                             │
│    • Lần 1: 14/10/2026 07:00:00 (Sáng mai)                   │
│    • Lần 2: 15/10/2026 07:00:00                              │
│    • Lần 3: 16/10/2026 07:00:00                              │
│                                                              │
│ 4. Chuyển phát kết quả sau khi hoàn thành (Delivery):        │
│    [x] Lưu kết quả vào Living Space (Space: Chung / General) │
│    [x] Gửi thông báo tóm tắt vào Slack (#daily-briefing)     │
│    [ ] Gửi qua Telegram Bot                                  │
│                                                              │
│ [ Trạng thái: (●) Đang kích hoạt (Active) / ( ) Tạm dừng ]   │
├──────────────────────────────────────────────────────────────┤
│                                     [Hủy bỏ] [Lưu cấu hình]  │
└──────────────────────────────────────────────────────────────┘
```

---

### 3.3. Tích Hợp Trên Visual Graph Canvas (Trình Kéo Thả DAG)

Trong trình soạn thảo đồ thị trực quan:
* Node đầu tiên của mọi Workflow đóng vai trò là **Trigger Node**:
  * Nếu là `schedule`: Hiển thị icon đồng hồ `⏰ Schedule: Daily 07:00 AM` với viền màu tím nổi bật.
  * Nếu là `input`: Hiển thị icon `🟢 Manual Input: Topic & Params`.
* Người dùng có thể click đúp vào Node Trigger để chỉnh sửa trực tiếp biểu thức lập lịch mà không cần thoát khỏi canvas.

---

## 4. Kiến Trúc Kỹ Thuật & Luồng Dữ Liệu Backend

### 4.1. Tiến Hóa Database Schema (`src/repositories/automation_repo.py`)

Hiện tại, bảng `workflows` trong SQLite đã có các cột: `id`, `crew_id`, `name`, `tasks`, `edges`, `status`, `created_at`, `updated_at`.  
Ta thực hiện mở rộng bảng `workflows` với các trường phục vụ Lập lịch (Zero-downtime schema migration):

```sql
-- Migration mở rộng bảng workflows hỗ trợ Schedule Triggers
ALTER TABLE workflows ADD COLUMN trigger_type TEXT DEFAULT 'manual'; 
-- Giá trị: 'manual', 'schedule', 'webhook'

ALTER TABLE workflows ADD COLUMN cron_expression TEXT DEFAULT NULL;
-- Ví dụ: '0 7 * * *', '*/30 * * * *'

ALTER TABLE workflows ADD COLUMN schedule_kind TEXT DEFAULT 'cron';
-- Giá trị: 'cron', 'interval', 'once'

ALTER TABLE workflows ADD COLUMN schedule_interval_minutes INTEGER DEFAULT NULL;
-- Khoảng cách phút (nếu chọn interval)

ALTER TABLE workflows ADD COLUMN schedule_status TEXT DEFAULT 'paused';
-- Giá trị: 'active' (đang chạy ngầm), 'paused' (tạm dừng)

ALTER TABLE workflows ADD COLUMN next_run_at TEXT DEFAULT NULL;
-- ISO timestamp thời điểm chạy kế tiếp

ALTER TABLE workflows ADD COLUMN last_run_at TEXT DEFAULT NULL;
-- ISO timestamp thời điểm chạy gần nhất

ALTER TABLE workflows ADD COLUMN deliver_to TEXT DEFAULT 'local';
-- Điểm nhận kết quả: 'local', 'slack', 'telegram', 'space'

ALTER TABLE workflows ADD COLUMN delivery_target TEXT DEFAULT NULL;
-- Chi tiết đích đến (ví dụ: space_id hoặc slack_channel_id)
```

> **Chiến lược Tương thích Ngược (Backward Compatibility):**  
> Dữ liệu cũ của các workflow hiện tại tự động nhận `trigger_type = 'manual'`, `schedule_status = 'paused'`, đảm bảo không bị chạy ngoài ý muốn và không làm đứt gãy bất kỳ mã nguồn hiện có nào.

---

### 4.2. Luồng Thực Thi Lập Lịch (`src/agents/scheduler.py`)

Bộ lập lịch trung tâm của Agent-OS được nâng cấp để giám sát cả hai đối tượng (và di chuyển dần sang Workflows):

```mermaid
sequenceDiagram
    autonumber
    participant Clock as Background Scheduler (Loop)
    participant Repo as AutomationRepository
    participant Engine as WorkflowEngine
    participant Deliver as DeliveryService
    participant Space as Living Spaces / Slack

    Clock->>Repo: Quét workflows có (trigger_type='schedule' AND schedule_status='active' AND next_run_at <= NOW)
    Repo-->>Clock: Trả về danh sách workflow đến hạn (due_workflows)
    
    loop Với từng Workflow đến hạn
        Clock->>Repo: Tạo run_id mới, cập nhật last_run_at và tính next_run_at kế tiếp
        Clock->>Engine: execute_workflow_async(workflow.id, initial_params={}, trigger_source='cron')
        
        Note over Engine: Chạy qua các node trong DAG (Input -> Agent -> Tools -> Router -> Output)
        
        Engine->>Repo: Lưu vết log từng node vào cron_nodes (run_id, node_id, status, duration)
        Engine-->>Clock: Hoàn thành, trả về final_output
        
        alt Có cấu hình deliver_to
            Clock->>Deliver: dispatch_result(deliver_to, workflow.delivery_target, final_output)
            Deliver->>Space: Lưu trang tài liệu mới vào Space / Bắn tin nhắn Slack
        end
    end
```

---

### 4.3. Thiết Kế API RESTful Chuẩn Hóa (`src/api/workflow_router.py`)

Bổ sung các endpoints điều khiển lập lịch theo đúng chuẩn RESTful API v1:

| Method | Endpoint | Mô tả chức năng |
| :--- | :--- | :--- |
| `GET` | `/api/workflows` | Lấy danh sách workflows kèm theo thông tin Trigger & Schedule (`next_run_at`, `status`). |
| `POST` | `/api/workflows/{id}/schedule` | Cấu hình hoặc cập nhật lịch trình (`cron_expression`, `schedule_status`, `deliver_to`). |
| `POST` | `/api/workflows/{id}/schedule/toggle` | Bật (`active`) hoặc Tắt (`paused`) nhanh trạng thái chạy ngầm. |
| `POST` | `/api/workflows/{id}/run` | Kích hoạt chạy ngay lập tức bằng tay (Manual trigger). |
| `GET` | `/api/workflows/{id}/runs` | Lấy danh sách lịch sử các lần chạy của workflow (kể cả chạy theo cron hay thủ công). |
| `GET` | `/api/workflows/runs/{run_id}` | Xem chi tiết log thực thi và output của từng node trong lần chạy đó. |

#### Payload mẫu khi cài đặt lịch trình (`POST /api/workflows/{id}/schedule`):
```json
{
  "trigger_type": "schedule",
  "cron_expression": "0 7 * * *",
  "schedule_status": "active",
  "timezone": "Asia/Ho_Chi_Minh",
  "deliver_to": "space",
  "delivery_target": "space_default",
  "initial_variables": {
    "topic": "Trí tuệ Nhân tạo & Tự động hóa 2026",
    "depth": "comprehensive"
  }
}
```

---

## 5. Kế Hoạch Tinh Gọn Sidebar & Di Dời Tính Năng (Sidebar Consolidation)

### 5.1. Loại Bỏ Tab Phân Mảnh
- Trong [`web/src/app/page.tsx`](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/web/src/app/page.tsx):
  - Xóa bỏ `{ id: 'cron', label: 'Cron Jobs', icon: <Clock size={17} /> }` khỏi nhóm `secondaryTools`.
  - Toàn bộ nhu cầu quản lý tác vụ tự động tập trung về tab **Workflows** (`{ id: 'workflows', label: 'Workflows & Tự động hóa', icon: <GitFork size={18} /> }`).

### 5.2. Chuyển Đổi Dữ Liệu Tự Động (Auto-Migration Script)
Đối với các `cron_tasks` cũ đang nằm trong cơ sở dữ liệu `cron_tasks`:
- Cung cấp một hàm chuyển đổi tự động một lần: Mỗi `cron_task` cũ sẽ được wrap thành một **Workflow 2-Node đơn giản** (`Input Node -> Agent / Script Node -> Output Node`).
- Đảm bảo người dùng **không bị mất bất kỳ tác vụ hẹn giờ nào** đã cấu hình từ trước, đồng thời nâng cấp toàn bộ các tác vụ đó lên chuẩn DAG có khả năng mở rộng.

---

## 6. Lộ Trình Triển Khai Cụ Thể (Implementation Roadmap)

| Giai đoạn | Nội dung công việc chi tiết | File liên quan | Tiêu chí nghiệm thu (Acceptance Criteria) |
| :--- | :--- | :--- | :--- |
| **P1: DB & Repo Layer** | Thêm các cột trigger/schedule vào bảng `workflows`. Viết phương thức cập nhật schedule và lấy danh sách due workflows trong `AutomationRepository`. | `src/repositories/automation_repo.py` | Unit test tạo workflow có lịch trình, lưu và đọc lại chính xác các trường `cron_expression`, `next_run_at`. |
| **P2: Engine & Scheduler** | Cập nhật `src/agents/scheduler.py` để quét và gọi `WorkflowEngine` khi đến giờ hẹn. Tích hợp tính toán thời gian chạy tiếp theo qua `croniter`. | `src/agents/scheduler.py`, `src/agents/workflows/engine.py` | Chạy thử nghiệm một workflow hẹn giờ 1 phút; xác nhận workflow tự động thực thi và ghi log vào `cron_runs`. |
| **P3: API & Router** | Bổ sung các endpoint `/api/workflows/{id}/schedule` và `/toggle`. Chuẩn hóa response trả về thông tin schedule. | `src/api/workflow_router.py` | Kiểm thử cURL hoặc Swagger thấy endpoint trả về đúng mã HTTP 200 và cấu trúc JSON chuẩn. |
| **P4: Frontend UI** | Nâng cấp bảng `Workflows.tsx`: thêm cột Trigger, nút cấu hình lịch trình, Modal lập lịch thân thiện, nút gạt Active/Paused. | `web/src/components/Workflows.tsx` | Người dùng cấu hình được lịch chạy trực tiếp trên UI; badge hiển thị đúng trạng thái xanh/xám. |
| **P5: Dọn dẹp Sidebar** | Gỡ bỏ mục `Cron Jobs` khỏi sidebar `page.tsx`. Kiểm tra trải nghiệm người dùng tổng thể. | `web/src/app/page.tsx`, `web/src/app/globals.css` | Sidebar gọn gàng, không còn mục Cron Jobs thừa; toàn bộ tự động hóa vận hành mượt mà qua Workflows. |

---

## 7. Kết Luận & Giá Trị Mang Lại

Phương án **Tích hợp Lập lịch Cron trực tiếp làm Trigger trong Workflows** giải quyết triệt để 3 vấn đề lớn:
1. **Trải nghiệm người dùng đồng nhất:** Người dùng chỉ cần học một khái niệm duy nhất (**Workflow**). Muốn chạy tay thì bấm *Run*, muốn chạy định kỳ thì bật *Lịch trình*.
2. **Sức mạnh gấp bội:** Thay vì các cron job đơn lẻ chạy câu lệnh rời rạc, mọi tác vụ tự động đều được hưởng lợi từ khả năng phối hợp đa tác nhân, gọi công cụ, kiểm duyệt có điều kiện (Router) và lưu trữ kết quả của hệ thống DAG.
3. **Thanh điều hướng sạch đẹp:** Giảm bớt số lượng tab phân mảnh trên Sidebar, đưa Agent-OS tiến thêm một bước vững chắc tới kiến trúc **4 Trụ cột Cốt lõi (Core Primitives)** hiện đại và đẳng cấp.
