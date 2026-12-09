# Full System Prompt-Based Test Suite (Agent OS)

This document contains E2E prompt-based manual test cases to verify **all** core modules, features, tabs, and skills inside the Agent OS system.

---

## 1. Console & Primary Chat (`console`)
Verify conversational capabilities, multi-turn reasoning, and active profile routing.

### Test Case 1.1: General Reasoning & Tool Selection
* **Prompt**:
  ```text
  "Hãy liệt kê danh sách 5 tập tin có kích thước lớn nhất trong thư mục hiện tại của tôi."
  ```
* **Expected Behavior**: Agent triggers the terminal tool to find files (using `find` or `du` command) and formats the output as a table.

### Test Case 1.2: Switch Context / Profile Awareness
* **Prompt**:
  ```text
  "Hãy đổi tính cách của bạn sang dạng 'Software Engineer' và viết một đoạn mã Python thực hiện thuật toán QuickSort."
  ```
* **Expected Behavior**: Agent switches its persona/profile context and returns clean code.

---

## 2. PTY & Terminal (`pty`)
Verify execution of terminal commands, background processes, and shell hooks.

### Test Case 2.1: Run a Foreground Command
* **Prompt**:
  ```text
  "Chạy lệnh 'uname -a' và 'sw_vers' để tôi xem thông tin chi tiết về hệ điều hành hiện tại."
  ```
* **Expected Behavior**: Runs the commands inside the workspace shell environment and returns output.

### Test Case 2.2: Launch a Background Daemon / Task
* **Prompt**:
  ```text
  "Hãy chạy một lệnh python chạy ngầm in ra màn hình dòng chữ 'Heartbeat' mỗi 10 giây. Hãy theo dõi tác vụ ngầm này."
  ```
* **Expected Behavior**: Spawns a background task and monitors its status using the background task scheduler.

---

## 3. Kanban & Task Management (`kanban`)
Verify creation, updates, and tracking of boards, cards, and checklists.

### Test Case 3.1: Create a Project Board
* **Prompt**:
  ```text
  "Tạo một bảng Kanban tên là 'Hệ thống Quản lý Email'. Thêm 3 cột: 'Cần làm', 'Đang làm', và 'Đã xong'."
  ```
* **Expected Behavior**: Modifies the kanban database/json and lists the new columns.

### Test Case 3.2: Add and Move Cards
* **Prompt**:
  ```text
  "Thêm thẻ 'Cấu hình SMTP' vào cột 'Cần làm'. Sau đó chuyển nó sang cột 'Đang làm' và thêm ghi chú 'Đang chờ API Key'."
  ```
* **Expected Behavior**: Updates task cards, columns, and logs the changes.

---

## 4. Workflows & Agentic Loops (`workflows`)
Verify workflow orchestration, sequential loops, and status tracking.

### Test Case 4.1: Execute a Code-Review Workflow
* **Prompt**:
  ```text
  "Hãy thiết lập và chạy một Workflow tự động duyệt qua tất cả các file Python trong thư mục `src/`, chạy pylint cho từng file và gom báo cáo lỗi thành file `lint_report.md`."
  ```
* **Expected Behavior**: Executes workflow tasks sequentially, handling failures and producing the summary file.

---

## 5. Memory & Knowledge Graph (`knowledge`)
Verify memory layers, read/write locks, and category auto-tagging.

### Test Case 5.1: Write to Memory
* **Prompt**:
  ```text
  "Hãy ghi nhớ rằng tôi thường làm việc từ 8 giờ sáng đến 5 giờ chiều (Timezone: GMT+7) vào mục USER.md."
  ```
* **Expected Behavior**: Calls the `memory` tool with `action="add"`, `target="user"`.

### Test Case 5.2: Update and Search
* **Prompt**:
  ```text
  "Tìm xem trong bộ nhớ của bạn giờ giấc làm việc của tôi đã được lưu lại chưa và đổi thành 9 giờ sáng."
  ```
* **Expected Behavior**: Performs search/read, then replaces the old entry with the new timing.

---

## 6. Agents Manager (`agents`)
Verify configuration, listing, and validation of active agent personas.

### Test Case 6.1: List and Validate Personas
* **Prompt**:
  ```text
  "Hiện tại hệ thống có những Agent Profile nào? Hãy kiểm tra cấu hình của profile 'default' xem đã thiết lập mô hình LLM chuẩn chưa."
  ```
* **Expected Behavior**: Inspects profile YAML files, listing their models, temperatures, and guardrail settings.

---

## 7. Analytics & Cost Control (`analytics`)
Verify token counters, pricing checks, and budget safety.

### Test Case 7.1: Inspect Token Usage
* **Prompt**:
  ```text
  "Thống kê tổng lượng token đầu vào (input), đầu ra (output) và chi phí ước tính đã tiêu thụ trong phiên làm việc hiện tại của tôi."
  ```
* **Expected Behavior**: Resolves metrics from local session database records or API endpoints and returns a summary.

---

## 8. Session History (`sessions`)
Verify branching, merging, and resuming of historical chat paths.

### Test Case 8.1: Branch a Session
* **Prompt**:
  ```text
  "Hãy tạo một nhánh phụ (branch) từ cuộc hội thoại này để thử nghiệm viết code, không làm ảnh hưởng đến lịch sử cuộc trò chuyện chính."
  ```
* **Expected Behavior**: Commands session manager to fork the session, returning the new session ID.

---

## 9. Cron & Scheduler Manager (`cron`)
Verify recurring background timers and payload execution.

### Test Case 9.1: Register a Cron Job
* **Prompt**:
  ```text
  "Lên lịch chạy ngầm một tác vụ cứ mỗi 8 giờ sáng hàng ngày: tự động quét thư mục `temp/` để xóa các tệp tin có đuôi `.tmp`."
  ```
* **Expected Behavior**: Adds a crontab entry or internal cron queue record.

---

## 10. Skills Manager & Skills Integration (`skills`)
Verify all installed system skills and specialized tool integrations.

### Test Case 10.1: Email Skill (imap-smtp-email / himalaya)
* **Prompt**:
  ```text
  "Hãy dùng kỹ năng Email để gửi một thư đến 'test@example.com' với tiêu đề 'Báo cáo Hệ thống' và nội dung là thông tin ổ đĩa hiện tại."
  ```
* **Expected Behavior**: Loads credentials, drafts SMTP mail payload, and calls the SMTP client tool to send.

### Test Case 10.2: Google Workspace (Google Docs / Calendar)
* **Prompt**:
  ```text
  "Hãy kiểm tra lịch làm việc (Google Calendar) của tôi ngày mai xem có cuộc họp nào không và tạo một file Google Doc tóm tắt lịch trình đó."
  ```
* **Expected Behavior**: Authenticates via OAuth, lists calendar events, writes docs content.

### Test Case 10.3: Obsidian Note-Taking
* **Prompt**:
  ```text
  "Hãy đồng bộ ghi chú trong ngày của tôi vào vault Obsidian hiện tại và tạo một liên kết đến dự án 'Agent-OS'."
  ```
* **Expected Behavior**: Navigates vault directories, reads/appends markdown files.

---

## 11. Models Manager (`models`)
Verify API key verification, LLM base URL routing, and model validation.

### Test Case 11.1: Verify LLM Key Status
* **Prompt**:
  ```text
  "Hãy kiểm tra xem cấu hình kết nối API của mô hình 'nvidia/nemotron-3-ultra' có hoạt động ổn định và phản hồi bình thường không."
  ```
* **Expected Behavior**: Sends a test ping/completion request to verify authorization and connection.

---

## 12. MCP (Model Context Protocol) Manager (`mcp`)
Verify dynamic discovery, registry, and execution of MCP tools.

### Test Case 12.1: Discover MCP Tools
* **Prompt**:
  ```text
  "Hãy liệt kê tất cả các server MCP hiện tại đang hoạt động và danh sách các công cụ (tools) mà chúng cung cấp cho bạn."
  ```
* **Expected Behavior**: Reads MCP server config, lists running servers, and prints schemas.

---

## 13. Gateway Channels (`channels`)
Verify chat gateway platform integrations (Telegram, Discord, Slack, Feishu).

### Test Case 13.1: Check Channels Status
* **Prompt**:
  ```text
  "Kiểm tra xem webhook hoặc kết nối long-polling của bot Telegram và Discord có đang chạy bình thường không."
  ```
* **Expected Behavior**: Inspects the gateway runtime status, displaying connection logs.

---

## 14. System Monitor (`system`)
Verify resource inspection, CPU, memory, and subprocess monitoring.

### Test Case 14.1: Diagnose System Resource Status
* **Prompt**:
  ```text
  "Hãy kiểm tra hiệu năng hệ thống hiện tại bao gồm: tải lượng CPU, bộ nhớ RAM khả dụng và dung lượng ổ cứng còn trống."
  ```
* **Expected Behavior**: Queries system stats (e.g. psutil or commands like `top`/`df`) and reports health.
