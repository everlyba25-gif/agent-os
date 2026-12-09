# KIẾN TRÚC ĐIỀU PHỐI TEAM AGENTS TRONG AGENT-OS
## (The Multi-Agent Collaborative Workspace Blueprint — Phân Tích & Tái Thiết Kế Theo Chuẩn Grok Bot & Guaca)

> **Tài liệu Kiến trúc Phần mềm & Đề xuất Nâng cấp Hệ thống**  
> **Người thực hiện:** Chuyên gia Cao cấp Kiến trúc Phần mềm (Senior Software Architect)  
> **Dự án:** Agent-OS Core Architecture  
> **Tham chiếu chuẩn mực:** xAI Grok Bot (Chief of Staff Pattern, Autonomous Bots Swarm) & Open-source Guaca (`madebywelch/guaca`)  
> **Ngày lập:** 17/10/2026  

---

## MỤC LỤC
1. [Đánh Giá Nhận Định Của Người Dùng (Executive Assessment & Verdict)](#1-đánh-giá-nhận-định-của-người-dùng-executive-assessment--verdict)
2. [Phân Tích Giải Phẫu Hai Hệ Thống Chuẩn Mực: Grok Bot & Guaca](#2-phân-tích-giải-phẫu-hai-hệ-thống-chuẩn-mực-grok-bot--guaca)
   - [2.1. Bản chất mô hình Team Agents của Grok Bot (xAI)](#21-bản-chất-mô-hình-team-agents-của-grok-bot-xai)
   - [2.2. Kiến trúc mã nguồn mở Guaca (madebywelch/guaca)](#22-kiến-trúc-mã-nguồn-mở-guaca-madebywelchguaca)
   - [2.3. Ma trận đối sánh năng lực kiến trúc (Feature & Architecture Matrix)](#23-ma-trận-đối-sánh-năng-lực-kiến-trúc-feature--architecture-matrix)
3. [Phân Tích Hiện Trạng Agent-OS & Khoảng Trống Kiến Trúc (Gap Analysis)](#3-phân-tích-hiện-trạng-agent-os--khoảng-trống-kiến-trúc-gap-analysis)
   - [3.1. Những nền tảng Agent-OS đã xây dựng được](#31-những-nền-tảng-agent-os-đã-xây-dựng-được)
   - [3.2. Sáu khoảng trống kiến trúc cốt lõi khiến Agent-OS chưa thể hiện được "Team Agents"](#32-sáu-khoảng-trống-kiến-trúc-cốt-lõi-khiến-agent-os-chưa-thể-hiện-được-team-agents)
4. [Kiến Trúc Đích: Agent-OS Collaborative Team Platform 2.0](#4-kiến-trúc-đích-agent-os-collaborative-team-platform-20)
   - [4.1. Sơ đồ kiến trúc tổng thể (High-Level Architecture Diagram)](#41-sơ-đồ-kiến-trúc-tổng-thể-high-level-architecture-diagram)
   - [4.2. Trụ cột 1: Crew & Workforce Domain Model (Tổ chức Đội ngũ)](#42-trụ-cột-1-crew--workforce-domain-model-tổ-chức-đội-ngũ)
   - [4.3. Trụ cột 2: Giao thức Giao tiếp Đa Tác tử (A2A Communication Protocol & Bus)](#43-trụ-cột-2-giao-thức-giao-tiếp-đa-tác-tử-a2a-communication-protocol--bus)
   - [4.4. Trụ cột 3: Shared Workspace Runtime & Execution Containment (Học từ Guaca)](#44-trụ-cột-3-shared-workspace-runtime--execution-containment-học-từ-guaca)
   - [4.5. Trụ cột 4: Dynamic Collaborative Loop & Interactive Human-in-the-Loop](#45-trụ-cột-4-dynamic-collaborative-loop--interactive-human-in-the-loop)
   - [4.6. Trụ cột 5: Trải nghiệm Giao diện War Room & Dual-Pane Canvas (UI/UX)](#46-trụ-cột-5-trải-nghiệm-giao-diện-war-room--dual-pane-canvas-uiux)
   - [4.7. Trụ cột 6: Cơ Chế AI Phân Rã Chức Năng & Tự Động Giao Việc Cho Template Bots (AI Feature Decomposition & Bot Auto-Assignment)](#47-trụ-cột-6-cơ-chế-ai-phân-rã-chức-năng--tự-động-giao-việc-cho-template-bots-ai-feature-decomposition--bot-auto-assignment)
5. [Đặc Tả Kỹ Thuật Chi Tiết (Technical Specs & Data Contracts)](#5-đặc-tả-kỹ-thuật-chi-tiết-technical-specs--data-contracts)
   - [5.1. Database Schemas (SQLite/PostgreSQL)](#51-database-schemas-sqlitepostgresql)
   - [5.2. A2A Message Envelope Specification](#52-a2a-message-envelope-specification)
   - [5.3. API Contracts](#53-api-contracts)
6. [Kịch Bản Tương Tác Mẫu (Walkthrough Scenario)](#6-kịch-bản-tương-tác-mẫu-walkthrough-scenario)
7. [Lộ Trình Triển Khai Thực Tế (Phased Implementation Roadmap)](#7-lộ-trình-triển-khai-thực-tế-phased-implementation-roadmap)

---

## 1. ĐÁNH GIÁ NHẬN ĐỊNH CỦA NGƯỜI DÙNG (EXECUTIVE ASSESSMENT & VERDICT)

> **Nhận định của Người dùng:**  
> *"Agent-OS vẫn còn chưa thể hiện được việc phối hợp các agents như một team agents theo kiểu của Grok Bot."*

### Đánh giá của Kiến trúc sư Trưởng:
**NHẬN ĐỊNH NÀY HOÀN TOÀN CHÍNH XÁC VÀ ĐI THẲNG VÀO NÚT THẮT KIẾN TRÚC LỚN NHẤT CỦA AGENT-OS HIỆN TẠI.**

Dưới góc nhìn kiến trúc hệ thống phân tán và thiết kế tác nhân AI:
1. **Agent-OS hiện tại chỉ đang ở mức "Persona Swapping" (Hoán đổi vai trò) và "Static Batch Pipeline" (Quy trình tuần tự tĩnh):**
   - Trong giao diện trò chuyện chính (Console), hệ thống chỉ tương tác **1-kèm-1 (Single-turn hoặc Multi-turn với DUY NHẤT một Agent tại một thời điểm)**. Khi người dùng muốn đổi chuyên gia, hệ thống chỉ hoán đổi `system_prompt` và cấu hình LLM (Profiles/Soul), chứ **không có một "phòng họp" nơi nhiều Agent cùng lắng nghe, phản biện và hợp tác**.
   - Trong hệ thống `Workflows` (DAG engine), các bước được định nghĩa cứng thành các Node và Edge (`Step A -> Step B -> Step C`). Dữ liệu được chuyển qua lại dưới dạng chuỗi văn bản hoặc file artifact. Đây là **mô hình xử lý đường ống dữ liệu (ETL / Workflow Automation) kiểu Airflow/LangGraph cơ bản**, **hoàn toàn không phải là một "Team of Agents"** có khả năng giao tiếp chéo, tự thương lượng, tự phân công hoặc phản hồi lặp lại (Peer-to-Peer Agent Discussion).
2. **Thiếu vắng thực thể "Chief of Staff" (Tổng quản / Trưởng nhóm điều phối tự nhiên):**
   - Trong Grok Bot, người dùng không phải vi quản lý (micromanage) từng Agent hay phải tự tay vẽ workflow DAG. Người dùng chỉ cần trao đổi với **Chief of Staff (CoS)**. CoS sẽ tự động phân rã bài toán, gọi tên các Specialist Bots trong team, giám sát tiến độ thực thi và báo cáo lại kết quả.
   - Ở Agent-OS, người dùng vẫn phải đóng vai trò là "người điều phối thủ công": tự chọn Profile để chat, hoặc tự vào Kanban tạo task rồi gán cho từng Employee, hoặc tự vào Workflow Studio kéo thả sơ đồ.
3. **Thiếu một "Shared Workspace & Execution Sandbox" cho toàn bộ Team:**
   - Trong Grok Bot và Guaca, các agents trong cùng một nhóm chia sẻ chung một không gian làm việc sống (Dedicated Cloud Computer / Container Workspace), có quyền truy cập vào cùng một Git repository, file system, browser session và terminal. 
   - Ở Agent-OS, runtime vẫn phân mảnh: mỗi lần chạy task Kanban là một sandbox con (`emp_<id>`), thiếu tính liên tục và không gian chia sẻ chung thời gian thực cho cả team.

---

## 2. PHÂN TÍCH GIẢI PHẪU HAI HỆ THỐNG CHUẨN MỰC: GROK BOT & GUACA

Để định hình giải pháp đúng đắn cho Agent-OS, chúng ta cần phân tích sâu cấu trúc của hai hình mẫu xuất sắc nhất hiện nay: **Grok Bot (xAI)** và dự án mã nguồn mở **Guaca (`madebywelch/guaca`)**.

```mermaid
graph LR
    subgraph GrokBotArchitecture ["Mô hình Grok Bot (xAI)"]
        User1["User (Tự nhiên / Thoải mái)"] <--> CoS["Chief of Staff (Lead Agent)"]
        CoS <--> DevBot["Engineer Bot"]
        CoS <--> QABot["QA/Security Bot"]
        CoS <--> ResBot["Research Bot"]
        DevBot <--> QABot
        
        subgraph CloudSandbox ["Persistent Cloud Computer (Always-On)"]
            FS1["Shared Filesystem & Git"]
            Browser1["Shared Browser Session"]
            Term1["Terminal & Dev Tools"]
        end
        DevBot --- CloudSandbox
        QABot --- CloudSandbox
    end
```

### 2.1. Bản chất mô hình Team Agents của Grok Bot (xAI)
Grok Bot không phải là một chatbot đơn lẻ có nhiều prompt; nó là một nền tảng **Autonomous AI Teammates Platform** với các đặc trưng cốt lõi:
1. **The Chief of Staff Pattern (Front Door duy nhất):**
   - Là điểm tiếp xúc đầu tiên và duy nhất của người dùng.
   - Nhận mục tiêu cấp cao (High-level Objective), tự phân tích xem cần những chuyên gia nào trong công ty để hoàn thành.
   - Tự động ủy quyền (Delegate), đặt câu hỏi ngược lại cho các Specialist Bots, và đóng vai trò kiểm soát chất lượng (Quality Gate) trước khi trả lời người dùng.
2. **Giao tiếp Đa tác tử Tự chủ (Peer-to-Peer & Multi-Agent Messaging):**
   - Các Specialist Bots có thể gửi tin nhắn trực tiếp cho nhau (`Agent-to-Agent Direct Messaging`).
   - Ví dụ: `Engineer Bot` tạo xong code diff, nó chủ động ping `QA Reviewer Bot` trên kênh nội bộ để nhờ audit. Nếu QA phát hiện lỗ hổng, QA gửi phản hồi yêu cầu Engineer sửa lại, toàn bộ quá trình diễn ra tự động mà người dùng không cần phải copy-paste trung gian.
3. **Persistent Cloud Computer (Môi trường luôn bật):**
   - Cung cấp một môi trường máy tính ảo (Cloud Container) có đầy đủ Terminal, Filesystem, Browser, Python/Node runtime.
   - Khi người dùng tắt máy tính, Team Agents vẫn tiếp tục làm việc trên Cloud Computer, ghi nhận tiến độ vào Kanban/Git.
4. **Human-in-the-Loop Guardrails (Phê duyệt hành động rủi ro):**
   - Khi một agent trong team chuẩn bị thực hiện hành động rủi ro cao (ví dụ: `git push -f`, gửi email ra bên ngoài, thanh toán tiền), hệ thống sẽ tạo một **Interactive Action Card** yêu cầu con người bấm "Approve" hoặc "Reject" ngay trong luồng chat.

---

### 2.2. Kiến trúc mã nguồn mở Guaca (madebywelch/guaca)
Guaca là một desktop workspace mã nguồn mở (Rust, Node, React) lấy cảm hứng trực tiếp từ Grok Bot và Muse, chuyên về **"AI agents that work together"**.

```mermaid
graph TD
    subgraph GuacaCore ["Kiến Trúc Guaca Workspace"]
        DesktopApp["Desktop App (Tauri / macOS / Web UI)"]
        
        subgraph GroupWorkspace ["Nhóm / Crew: 'Frontend Squad'"]
            AgentA["Agent: Senior Frontend"]
            AgentB["Agent: UI/UX Reviewer"]
            AgentC["Agent: Test Engineer"]
            SharedNotes["Shared Memory & Working Notes"]
            MCPPlugins["Shared MCP Plugins (Figma, GitHub, Browser)"]
            RepoBinding["Linked Git Repository (/workspace/app)"]
            
            AgentA <--> AgentB
            AgentB <--> AgentC
            AgentA <--> AgentC
        end
        
        subgraph BackendRuntime ["Containerized Backend (Local Docker or VPS)"]
            CodingHarness["Coding Harness: Claude Code / pi / Codex"]
            SandboxCompute["E2B Sandbox or Kernel Browser"]
        end
        
        DesktopApp <--> GroupWorkspace
        GroupWorkspace <--> BackendRuntime
    end
```

#### Các điểm sáng giá của Guaca mà Agent-OS cần tiếp thu:
1. **Khái niệm Nhóm Tác nhân (Crews / Groups):**
   - Guaca không quản lý agent rời rạc. Nó gom các agents vào các **Groups (Crews)**.
   - Mỗi Group là một không gian độc lập có:
     - Danh sách các Agent tham gia.
     - Bộ công cụ & MCP Plugins được chia sẻ riêng cho Group đó.
     - Một hoặc nhiều **Git Repositories** được liên kết trực tiếp.
2. **Kéo thả Agent vào Repository (Drag-and-Drop Repo Assignment):**
   - Người dùng liên kết một kho mã nguồn (Git Repo) vào Group, sau đó chỉ cần kéo thả Agent vào Repo đó để cấp quyền làm việc trực tiếp.
3. **Tích hợp sâu các Coding Harnesses thực chiến:**
   - Thay vì tự viết một vòng lặp coding non nớt bằng prompt thông thường, Guaca hỗ trợ tích hợp các harness mạnh mẽ: **Claude Code, pi, Codex**. Hệ thống đóng vai trò điều phối tổng thể, theo dõi tiến độ và đưa kết quả vào luồng trò chuyện nhóm.
4. **Shared Timeline & Multi-Agent Collaboration:**
   - Giao diện chat chung: Các agent và người dùng cùng xuất hiện trong một timeline hội thoại. Agent có thể trả lời người dùng hoặc thảo luận với nhau.
5. **Backend phân tách (Local Docker hoặc Remote VPS):**
   - Backend chạy trong Container (Docker trên máy cá nhân hoặc VPS từ xa), đảm bảo tính an toàn (Sandbox) và khả năng hoạt động bền bỉ (Always-on).

---

### 2.3. Ma trận đối sánh năng lực kiến trúc (Feature & Architecture Matrix)

| Tiêu Chí Đánh Giá | xAI Grok Bot | Guaca (`madebywelch/guaca`) | Agent-OS Hiện Tại | Agent-OS Mục Tiêu (2.0 Team Agents) |
| :--- | :--- | :--- | :--- | :--- |
| **Mô hình Tương tác Chat** | Multi-Agent War Room + Chief of Staff | Shared Group Timeline (User + Multiple Agents) | Single-Agent (1-kèm-1, đổi persona bằng cách swap prompt) | **Multi-Agent Team Room + Chief of Staff Hub** |
| **Giao tiếp giữa các Agent** | Peer-to-Peer Agent-to-Agent Messaging trực tiếp | Handoff & discussion trong Shared Group | Chỉ truyền dữ liệu 1 chiều qua Node-Edge của Workflow DAG | **Giao thức A2A Bus: Trao đổi, Handoff & Phản biện động** |
| **Vai trò Trưởng nhóm (Leader)** | Chief of Staff quản lý toàn bộ luồng công việc | Group Host / Primary Orchestrator | Không có (Người dùng tự chọn Profile hoặc tự kích hoạt DAG) | **Chief of Staff tự phân rã mục tiêu, gán task & review** |
| **Không gian làm việc chung** | Cloud Computer dùng chung (FS, Browser, Shell) | Group Workspace + Linked Repositories + Shared Notes | File cục bộ phân mảnh theo thư mục nhân sự (`emp_<id>`) | **Crew Shared Workspace (Git Repo + Shared State Files)** |
| **Harness Thực thi Mã nguồn** | Custom Cloud Sandbox | Claude Code / Codex / pi / Local Shell | Shell nội bộ + Python exec cơ bản | **Pluggable Coding Harness (Claude Code, Sandboxed Tools)** |
| **Kiểm soát rủi ro (Human-in-Loop)**| Action Approvals (Thẻ duyệt trong chat) | Approval modal trước push/PR/run | Gated policies thô sơ ở backend, thiếu UI phê duyệt mượt | **Interactive In-Stream Approval Cards** |
| **Tính bền bỉ (Always-on)** | Hoạt động 24/7 trên Cloud | Local Docker hoặc VPS Remote | Chạy cục bộ nền qua SQLite task queue & cron | **Daemonized Team Runtime (Local Docker hoặc Remote VPS)** |

---

## 3. PHÂN TÍCH HIỆN TRẠNG AGENT-OS & KHOẢNG TRỐNG KIẾN TRÚC (GAP ANALYSIS)

### 3.1. Những nền tảng Agent-OS đã xây dựng được
Cần khẳng định rằng Agent-OS **không phải bắt đầu từ con số không**. Hệ thống đã có những viên gạch nền tảng rất tốt:
1. **14 Enterprise Bot Templates (Grok Bot Blueprint):** Đã có catalog định nghĩa đầy đủ 4 cột trụ (Responsibilities, Non-Goals, Working State Files, Scoped Tools).
2. **Cơ chế Handoff bằng File Artifacts (`State-in-Files Contract`):** Đã có cơ chế đọc/ghi artifact giữa các task để tránh suy thoái ngữ cảnh (context degradation).
3. **Kanban Engine & Task Queue:** Cơ chế gán task cho nhân sự, kiểm soát concurrency và khôi phục task bị gián đoạn.
4. **Hệ sinh thái công cụ phong phú:** Đã có RAG, GraphRAG, Living Spaces, Memory Layers và MCP Manager.

### 3.2. Sáu khoảng trống kiến trúc cốt lõi khiến Agent-OS chưa thể hiện được "Team Agents"

```
┌─────────────────────────────────────────────────────────────────────────────┐
│               6 KHOẢNG TRỐNG KHIẾN AGENT-OS CHƯA THÀNH TEAM AGENTS          │
├─────────────────────────────────────────────────────────────────────────────┤
│ 1. CHAT UI ĐƠN THÂN: Chưa có giao diện "War Room" nơi cả team cùng hiện diện│
│ 2. THIẾU CHIEF OF STAFF: Người dùng vẫn phải vi quản lý và tự chọn bot      │
│ 3. ĐIỀU PHỐI TĨNH (DAG): Thiếu cơ chế đàm phán động và tự lặp giữa các bot   │
│ 4. THIẾU A2A COMMUNICATION BUS: Các bot không thể tự gửi tin nhắn cho nhau │
│ 5. THIẾU SHARED TEAM WORKSPACE: Chưa có khái niệm "Crew gắn với Git Repo"   │
│ 6. THIẾU IN-STREAM APPROVAL CARDS: Không thể dừng và hỏi duyệt ngay trong chat│
└─────────────────────────────────────────────────────────────────────────────┘
```

1. **Khoảng trống 1: Giao diện Chat vẫn mang tư duy Single-Agent Chatbot**  
   Giao diện `Console.tsx` hiện tại là một phòng chat 1-1. Bạn nói chuyện với "Hermes" hoặc chuyển sang "Senior Developer". Tại một thời điểm, chỉ có 1 agent phản hồi. Người dùng không thấy được hình ảnh trực quan của cả một team gồm 3-4 chuyên gia đang cùng ngồi trong một War Room.

2. **Khoảng trống 2: Thiếu thực thể Chief of Staff đóng vai trò Front Door**  
   Người dùng muốn: "Tôi muốn làm tính năng xác thực OAuth cho dự án, cả team hãy phối hợp làm giúp tôi".  
   Hiện tại ở Agent-OS: Hệ thống không có một Lead Agent tự nhận câu này, rồi nói: *"Chào bạn, tôi là Chief of Staff. Tôi đã phân tích yêu cầu: @SeniorDeveloper sẽ viết code, @QA_Reviewer sẽ viết test suite và bảo mật, @DocWriter sẽ cập nhật tài liệu. Tôi đã tạo các task tương ứng, bạn có đồng ý bắt đầu không?"*.

3. **Khoảng trống 3: Điều phối tĩnh (Static DAG) thay vì Đàm phán động (Dynamic Peer Collaboration)**  
   Workflow hiện tại là một đồ thị cố định: `A -> B -> C`. Nếu B phát hiện lỗi của A, không có cơ chế tự nhiên để B "chat" lại với A bảo sửa, mà luồng xử lý bị fail hoặc phải viết code routing điều kiện rườm rà.

4. **Khoảng trống 4: Không có Bus giao tiếp Agent-to-Agent (A2A)**  
   Database hiện tại chỉ có `chat_sessions` và `chat_messages` giữa `role: 'user'` và `role: 'assistant'`. Hoàn toàn không có thực thể `from_agent_id`, `to_agent_id`, `reply_to_agent_id`, `visibility: ['team', 'user']`.

5. **Khoảng trống 5: Chưa có khái niệm Nhóm gắn với Dự án / Git Repo (Crew Workspace)**  
   Nhân sự AI được tạo ra trong `EmployeesStudio` nằm độc lập, không gắn với một "Dự án cụ thể" hay một "Git Repository cụ thể" như cách Guaca cho phép kéo thả nhân sự vào Repository.

6. **Khoảng trống 6: Thiếu cơ chế Phê duyệt Tương tác (In-Stream Action Cards)**  
   Khi Agent muốn chạy lệnh nguy hiểm trên terminal hoặc push code lên GitHub, nó hoặc là bị cấm hoàn toàn bởi guardrail, hoặc là tự chạy ngầm. Thiếu thẻ bấm **[Phê duyệt] / [Từ chối]** xuất hiện tức thì trong dòng chat.

---

## 4. KIẾN TRÚC ĐÍCH: AGENT-OS COLLABORATIVE TEAM PLATFORM 2.0

### 4.1. Sơ đồ kiến trúc tổng thể (High-Level Architecture Diagram)

```
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                       AGENT-OS 2.0 TEAM PLATFORM                                │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                    PRESENTATION LAYER (WAR ROOM UI)                             │
│  ┌───────────────────────────────────────────────────┬────────────────────────────────────────┐ │
│  │ LEFT: Collaborative Team Chat Stream              │ RIGHT: Dual-Pane Live Canvas           │ │
│  │ • Chief of Staff + Specialist Avatars             │ • Active Workspace Git Repo Tree       │ │
│  │ • In-Stream Agent-to-Agent Threads                │ • Live Artifacts (Diffs, Specs, Notes) │ │
│  │ • Interactive Approval Cards [Approve] [Reject]   │ • Real-time Sandboxed Terminal Stream  │ │
│  └───────────────────────────────────────────────────┴────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                  ORCHESTRATION & COLLABORATION BUS                              │
│  ┌─────────────────────────┐  ┌───────────────────────────┐  ┌────────────────────────────────┐ │
│  │   Chief of Staff (CoS)  │  │  A2A Event & Message Bus  │  │  Dynamic Delegation Router     │ │
│  │  - Intent Decomposition │  │  - Pub/Sub Agent Messaging│  │  - Peer-to-Peer Handoff Loops  │ │
│  │  - Quality Audit & Gate │  │  - @mention Dispatcher    │  │  - Blocker & Conflict Resolver │ │
│  │  - User Proxy & Synthesizer│ - Structured Envelopes    │  │  - State Machine Evaluator     │ │
│  └─────────────────────────┘  └───────────────────────────┘  └────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                   SHARED TEAM WORKSPACE RUNTIME                                 │
│  ┌────────────────────────────────────────────────────────────────────────────────────────────┐ │
│  │ Crew Execution Container (Local Docker or Remote VPS Workspace)                            │ │
│  │ ┌──────────────────────┐  ┌───────────────────────────┐  ┌───────────────────────────────┐ │ │
│  │ │ Linked Git Repo      │  │ Shared Working State      │  │ Scoped Tools & MCP Plugins    │ │ │
│  │ │ (/workspace/repo)    │  │ (specs.md, diff.patch)    │  │ (Terminal, FS, GitHub, Browser)│ │ │
│  │ └──────────────────────┘  └───────────────────────────┘  └───────────────────────────────┘ │ │
│  │ ┌────────────────────────────────────────────────────────────────────────────────────────┐ │ │
│  │ │ Pluggable Coding Harness Bridge (Claude Code / pi / Internal Sandboxed Runner)         │ │ │
│  │ └────────────────────────────────────────────────────────────────────────────────────────┘ │ │
│  └────────────────────────────────────────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                     STORAGE & PERSISTENCE LAYER                                 │
│  ┌───────────────────────┬─────────────────────────┬────────────────────┬─────────────────────┐ │
│  │ Crews & Memberships   │ Team Message Streams    │ Kanban Missions    │ Knowledge & Memory  │ │
│  └───────────────────────┴─────────────────────────┴────────────────────┴─────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

### 4.2. Trụ cột 1: Crew & Workforce Domain Model (Tổ chức Đội ngũ)

Chúng ta bổ sung thực thể cấp cao: **`Crew` (hoặc `AgentTeam`)**. Một Crew đại diện cho một đội ngũ làm việc chuyên biệt cho một dự án hoặc mục tiêu.

#### Cấu trúc của một `Crew`:
1. **`id` & `name`**: Ví dụ: *"Engineering Squad"*, *"Content & SEO Studio"*, *"Executive Strategy Crew"*.
2. **`chief_of_staff_id`**: Định danh của Agent đóng vai trò Trưởng nhóm / Điều phối viên (CoS).
3. **`members`**: Danh sách các Specialist Agents tham gia vào đội ngũ (kèm vai trò: Leader, Specialist, Auditor/Reviewer).
4. **`linked_repository_path`**: Đường dẫn cục bộ hoặc remote Git repo mà team này sở hữu.
5. **`shared_workspace_dir`**: Thư mục lưu trữ Working State chung (`specs.md`, `checkpoints.json`, `artifacts/`).
6. **`mcp_plugins`**: Danh sách server MCP được phép dùng trong Crew này.

---

### 4.3. Trụ cột 2: Giao thức Giao tiếp Đa Tác tử (A2A Communication Protocol & Bus)

Để các Agent có thể trò chuyện với nhau như con người trong Slack/Discord, hệ thống xây dựng **A2A Message Bus**:

```mermaid
sequenceDiagram
    autonumber
    actor User as Người dùng
    participant CoS as Chief of Staff
    participant Dev as Senior Developer
    participant QA as QA Reviewer
    
    User->>CoS: "Triển khai tính năng Rate Limiting cho API Auth"
    Note over CoS: Phân tích mục tiêu & tạo kế hoạch
    CoS->>Dev: @SeniorDeveloper: Viết module rate limiter (specs.md)
    Note over Dev: Dev thực thi code trong Sandbox
    Dev->>QA: @QAReviewer: Code diff đã xong tại diff.patch, nhờ review bảo mật!
    Note over QA: QA kiểm tra diff.patch & chạy test suite
    alt Phát hiện lỗ hổng
        QA->>Dev: @SeniorDeveloper: Phát hiện bypass IP spoofing tại L42, sửa lại đi!
        Dev->>QA: Đã vá lỗi và commit lại diff mới.
    end
    QA->>CoS: Đã verify PASS 100% test suite. Sẵn sàng merge.
    CoS->>User: "Team đã hoàn thành tính năng Rate Limiting. Nhấn Approve để đẩy vào nhánh main."
    User->>CoS: [Bấm Approve]
    CoS->>Dev: Tiến hành Push code vào repo.
```

#### Các loại tin nhắn A2A (Message Types):
- `BROADCAST`: Tin nhắn công khai cho cả team và người dùng cùng thấy.
- `DIRECT_DELEGATION`: Tin nhắn giao nhiệm vụ từ CoS cho một Specialist cụ thể (kèm input expectation & output deadline).
- `PEER_CONSULTATION`: Agent A hỏi ý kiến hoặc nhờ Agent B kiểm tra chéo (Code review, Proofread content).
- `HANDOFF`: Agent A bàn giao artifact cho Agent B tiếp tục công đoạn tiếp theo.
- `ESCALATION`: Agent gặp bế tắc (Blocker) hoặc cần quyền hạn cao hơn, phát cảnh báo lên CoS hoặc Người dùng.

---

### 4.4. Trụ cột 3: Shared Workspace Runtime & Execution Containment (Học từ Guaca)

Học tập trực tiếp từ kiến trúc của `Guaca`:
1. **Repository-First Workspace Binding:**
   - Mỗi Crew được gắn liền với một không gian làm việc Git cụ thể (`Linked Repo`).
   - Mọi agent trong team khi gọi các công cụ chỉnh sửa file (`read_file`, `write_file`) hoặc dòng lệnh (`terminal`) đều được tự động chốt thư mục làm việc gốc (Working Directory) tại thư mục repo này.
2. **Containerized Crew Sandbox (Always-on Runtime):**
   - Hỗ trợ chạy container Docker cục bộ hoặc kết nối máy chủ VPS từ xa (thông qua SSH / Container API).
   - Khi người dùng đóng tab trình duyệt, container vẫn duy trì tiến trình chạy của team agents. Trạng thái công việc được ghi nhận liên tục vào SQLite và Git commit nháp.
3. **Pluggable Coding Harness Bridge:**
   - Khi cần tác vụ lập trình phức tạp, Agent-OS có thể gọi trực tiếp **Claude Code CLI** hoặc **Sandboxed Agent Harness** để hoàn thành code diff với độ chính xác cao nhất, sau đó trả kết quả về luồng chat của team.

#### 4.4.4. Quy Chuẩn Cấu Trúc Thư Mục & Quản Lý Tệp (The 3-Zone Storage Architecture)

Để giải quyết bài toán lưu trữ tệp khi chuyển sang mô hình Team Agents mà **vẫn bảo toàn 100% những gì đang chạy ổn định**, hệ thống chuẩn hóa không gian lưu trữ thành **Mô hình 3 Vùng Không Gian (3-Zone Model)**:

```
agent-os/
├── data/                       # [VÙNG 1: SYSTEM & KNOWLEDGE VAULT] (BẢO TOÀN NGUYÊN BẢN)
│   ├── memory.db, agent_os.db  # SQLite databases, Vector indices
│   ├── uploads/                # File tài liệu người dùng nạp vào RAG
│   └── locales/                # Đa ngôn ngữ
│
├── temp/                       # [VÙNG 2: EPHEMERAL SCRATCHPAD] (BẢO TOÀN NGUYÊN BẢN)
│   ├── chats/{profile_name}/   # Phiên chat vãng lai đơn lẻ
│   ├── crons/cron_{id}/        # Tác vụ định kỳ độc lập
│   └── runs/{run_id}/          # Bộ đệm nháp có vòng đời ngắn (tự dọn dẹp)
│
└── workspaces/                 # [VÙNG 3: CREW & PROJECT WORKSPACE] (CHUẨN HÓA MỚI THEO GUACA)
    └── {project_id}/           # Hoặc {crew_id}
        ├── repo/               # Linked Git Repository (Working tree mã nguồn thực tế)
        │   └── src/...         # Nơi Developer & QA sửa code, chạy test trực tiếp
        ├── shared/             # Shared Working State (Nguồn sự thật chung của Team)
        │   ├── specs.md        # Yêu cầu kỹ thuật do Chief of Staff biên soạn
        │   ├── diff.patch      # Code diff do Developer tạo cho QA review
        │   └── checkpoints.json# Trạng thái tiến độ thực thi của cả nhóm
        └── artifacts/          # Deliverables Nghiệm Thu (Sản phẩm hoàn thiện chính thức)
            ├── reports/        # Báo cáo audit, QA report, SEO report
            └── docs/           # Tài liệu hướng dẫn sử dụng, Release notes
```

#### Nguyên Tắc Vận Hành & Bảo Vệ An Toàn (Path Containment & Security Rules):
1. **Bảo tồn cơ chế Sandbox an toàn của `src/agents/harness.py`:**
   - Cơ chế chặn bot thoát ra ngoài hệ thống (`Path Containment`) vẫn được giữ nguyên.
   - Khi bot chạy trong ngữ cảnh đơn lẻ (Chat, Cron), hệ thống tiếp tục chốt đường dẫn vào `temp/chats` hoặc `temp/crons` như cũ, không làm đứt gãy bất kỳ chức năng cũ nào.
2. **Nâng cấp cho Team Agents & Kanban Features:**
   - Khi bot chạy trong ngữ cảnh một **Crew / Project / Feature**: Thư mục gốc an toàn được chuyển sang `workspaces/{project_id}/`.
   - Các Specialist Bot trong cùng một team được quyền đọc/ghi chung trong thư mục `shared/` và `repo/` của project đó.
3. **Phân định rạch ròi giữa "File Nháp Tạm" và "Sản Phẩm Nghiệm Thu":**
   - File nháp, log trung gian nằm trong `temp/` hoặc `workspaces/{id}/shared/`.
   - File kết quả nghiệm thu chính thức nằm trong `workspaces/{id}/artifacts/`, người dùng có thể tải về hoặc xem trực tiếp trên Canvas bên phải.

---

### 4.5. Trụ cột 4: Dynamic Collaborative Loop & Interactive Human-in-the-Loop

1. **Vòng lặp Hợp tác Tự động (Autonomous Co-Working Loop):**
   - Không cần thiết lập cứng nhắc bằng các đường nối DAG.
   - Các agent hoạt động theo cơ chế **State Machine hướng Sự kiện (Event-Driven State Machine)**. Khi Agent A phát sinh sự kiện `ARTIFACT_PRODUCED`, Agent B đăng ký lắng nghe sự kiện đó sẽ tự động được đánh thức để xử lý.
2. **Interactive Action Approvals (Thẻ duyệt tương tác):**
   - Nếu Agent đề xuất một thao tác có tính phá hủy hoặc rủi ro (ghi đè file hệ thống, thực hiện lệnh `git push`, gọi API thanh toán):
     - Vòng lặp của Agent tạm dừng chuyển sang trạng thái `AWAITING_APPROVAL`.
     - Hệ thống bắn một `ActionCard` lên màn hình chat của người dùng.
     - Người dùng bấm **[Chấp thuận]** hoặc **[Từ chối kèm chỉ dẫn]**, Agent sẽ tiếp tục xử lý tức thì.

---

### 4.6. Trụ cột 5: Trải nghiệm Giao diện War Room & Dual-Pane Canvas (UI/UX)

Thay thế giao diện Chat đơn lẻ hiện tại bằng giao diện **"Team War Room"**:

```
┌────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ [Crews: Engineering Squad ▼]  ● 3 Agents Online   [Settings] [Repo: agent-os/backend]  [+ Add Member] │
├─────────────────────────────────────────────────┬──────────────────────────────────────────────────────┤
│ 👥 TEAM CHAT TIMELINE                            │ 📑 DUAL-PANE LIVE CANVAS                             │
│                                                 │                                                      │
│ 🤖 Chief of Staff  10:30                        │ ┌──────────────────────────────────────────────────┐ │
│ Tôi đã phân rã yêu cầu OAuth:                   │ │ 📄 specs.md (Active Shared State)                │ │
│ - @Senior Dev: Triển khai Google Provider       │ │                                                  │ │
│ - @QA Reviewer: Audit luồng token callback      │ │ # OAuth Specification                            │ │
│                                                 │ │ Status: In Progress                              │ │
│ 👨‍💻 Senior Developer  10:31                     │ │ Current Step: Dev implementation                 │ │
│ Đã bắt đầu. Đang kiểm tra Google Auth SDK...    │ │ Target files:                                    │ │
│                                                 │ │ - src/api/auth.py                                │ │
│ 👨‍💻 Senior Developer  10:34                     │ │ - tests/test_auth.py                             │ │
│ @QA Reviewer Tôi đã hoàn thiện code diff ban    │ └──────────────────────────────────────────────────┘ │
│ đầu. Nhờ bạn chạy security audit tại diff.patch │                                                      │
│                                                 │ ┌──────────────────────────────────────────────────┐ │
│ 🛡️ QA Reviewer  10:35                           │ │ 💻 Live Sandboxed Terminal                       │ │
│ Đang chạy `pytest tests/test_auth.py`...        │ │                                                  │ │
│ PASSED: 4/4 tests. Security check: SAFE.        │ │ $ pytest tests/test_auth.py                      │ │
│                                                 │ │ 4 passed in 0.42s                                │ │
│ ⚠️ Action Approval Required                      │ │                                                  │ │
│ Senior Developer muốn Push commit lên GitHub:   │ └──────────────────────────────────────────────────┘ │
│ Commit: "feat: add Google OAuth provider"       │                                                      │
│ [ ✔️ Approve & Push ]   [ ❌ Reject & Revise ]    │ [Tabs: Specs | Code Diff | Terminal | Kanban]        │
│                                                 │                                                      │
├─────────────────────────────────────────────────┴──────────────────────────────────────────────────────┤
│ 💬 Nhắn tin cho cả team hoặc @tên_agent để chỉ đạo...                                   [ Send 🚀 ]    │
└────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

### 4.7. Trụ Cột 6: Cơ Chế AI Phân Rã Chức Năng & Tự Động Giao Việc Cho Template Bots (AI Feature Decomposition & Bot Auto-Assignment)

Một mắt xích tối quan trọng để hoàn thiện trải nghiệm "Team of Agents" trong thực tế quản trị dự án là: **Khi người dùng tạo một Chức năng (Feature) mới, làm sao để hệ thống dùng AI tự phân tích mô tả yêu cầu và tự động giao đúng việc cho đúng Bot trong kho Bot Templates?**

#### 4.7.1. Đánh giá hiện trạng của Agent-OS đối với bài toán này
Hiện tại, Agent-OS đang có sự đứt gãy giữa 3 thành phần:
1. **Modal Tạo Chức năng (`CreateFeatureModal.tsx`):** Chỉ cho phép hoặc là tạo Feature rỗng (không có tasks), hoặc là chọn một Collaboration Pattern tĩnh (`pattern_id`).
2. **Cơ chế Pattern Tĩnh (`instantiate_pattern_tasks`):** Chỉ nhân bản các Node cứng có sẵn trong đồ thị (hard-coded graph). Các node này đang gắn cứng với các ID cũ như `emp_developer`, `emp_qa`, `emp_researcher` chứ **không tự động phân tích ngữ cảnh mô tả của chức năng để chọn Bot thông minh** từ kho 14 Bot Templates chuẩn Grok Bot.
3. **API Decompose hiện tại (`/tasks/{task_id}/decompose`):** AI có phân rã thành 3-5 subtasks nhưng **hoàn toàn bỏ trống `assigned_agent` (`NULL`)**, buộc con người phải tự bấm vào từng task để phân công thủ công!

#### 4.7.2. Kiến Trúc "AI Feature Decomposition & Bot Auto-Assignment Engine"
Để hiện thực hóa tính năng này theo chuẩn Grok Bot / Projects Manager, hệ thống triển khai pipeline xử lý 4 bước:

```mermaid
graph TD
    UserDesc["📝 Người dùng nhập: Tên & Mô tả Chức năng chi tiết"] --> DecompEngine["🧠 AI Feature Decomposition Engine (Alex - Projects Manager)"]
    
    subgraph ContextInputs ["Dữ Liệu Đầu Vào Cho AI"]
        BotCatalog["📚 14 Enterprise Bot Templates Catalog<br/>(Responsibilities, Non-Goals, Allowed Tools)"]
        ProjectContext["📁 Project Tech Stack & Git Context"]
    end
    ContextInputs --> DecompEngine
    
    DecompEngine --> TaskGraph["📊 Sinh Đồ Thị Tasks Chuẩn Hóa:"]
    TaskGraph --> T1["Task 1: Thiết kế Tokens UI/UX ➔ 🎨 figma_bro"]
    TaskGraph --> T2["Task 2: Lập trình Backend Logic ➔ 👨‍💻 senior_developer"]
    TaskGraph --> T3["Task 3: Security & Regression Audit ➔ 🛡️ qa_security_reviewer"]
    TaskGraph --> T4["Task 4: Soạn thảo API Docs & Guide ➔ 📝 writing_bot"]
    
    T1 -.->|Blocked By| T2
    T2 -.->|Blocked By| T3
    
    TaskGraph --> KanbanDB["📋 Lưu Tự Động Vào Bảng kanban_tasks (Đầy đủ Assignee & Artifacts)"]
```

#### 4.7.3. Logic Matching Thông Minh Dựa Trên 4 Cột Trụ (Role Matching & Non-Goal Filtering)
Không đơn thuần là đoán tên bừa bãi, LLM đóng vai trò `Projects Manager` sẽ đối soát từng subtask được sinh ra với bảng ma trận 14 Bot Templates:

1. **Khớp nối Năng lực (Responsibilities Matching):**
   - Nhiệm vụ liên quan đến HTML/CSS/Design tokens ➔ Ưu tiên `figma_bro`.
   - Nhiệm vụ liên quan đến viết mã nguồn, inner loop, TDD ➔ Ưu tiên `senior_developer`.
   - Nhiệm vụ viết test suite, kiểm thử lỗ hổng bảo mật ➔ Ưu tiên `qa_security_reviewer`.
   - Nhiệm vụ nghiên cứu thị trường, tin tức kỹ thuật ➔ Ưu tiên `cooper_intel`.
   - Nhiệm vụ viết tài liệu, chuốt văn bản, user guide ➔ Ưu tiên `writing_bot`.
2. **Thực thi Ranh giới Cấm Tuyệt đối (Strict Non-Goal Enforcement):**
   - Nếu AI có xu hướng gán task viết code cho `qa_security_reviewer` hoặc `projects_manager`, quy tắc Non-Goal trong template sẽ phủ quyết (Veto) và ép buộc gán về `senior_developer`.
   - Các task có tính chất kiểm duyệt bắt buộc gán `node_type: "AUDITOR"`.

#### 4.7.4. Hợp Đồng Dữ Liệu Đầu Ra (Structured JSON Output Contract)
Khi gọi endpoint phân rã `POST /kanban/features/{feature_id}/ai-decompose-and-assign`:

```json
{
  "tasks": [
    {
      "title": "Thiết kế UI Component & Schema Form",
      "description": "Xác định các trường thông tin cần thiết, styleguide theo hệ thống tokens hiện tại.",
      "assigned_template_id": "figma_bro",
      "node_type": "WORKER",
      "input_artifacts": ["specs/feature_brief.md"],
      "output_artifact_path": "design/ui_schema.json",
      "order_index": 1,
      "depends_on_steps": []
    },
    {
      "title": "Viết mã nguồn xử lý logic chức năng & Unit Tests",
      "description": "Hiện thực hóa endpoint API và xử lý dữ liệu theo ui_schema.json.",
      "assigned_template_id": "senior_developer",
      "node_type": "WORKER",
      "input_artifacts": ["design/ui_schema.json"],
      "output_artifact_path": "diff.patch",
      "order_index": 2,
      "depends_on_steps": [1]
    },
    {
      "title": "Đánh giá an toàn thông tin & Kiểm thử tự động (QA)",
      "description": "Chạy unit test suite, rà soát lỗ hổng injection và xác thực kết quả.",
      "assigned_template_id": "qa_security_reviewer",
      "node_type": "AUDITOR",
      "input_artifacts": ["diff.patch"],
      "output_artifact_path": "reports/qa_audit.md",
      "order_index": 3,
      "depends_on_steps": [2]
    }
  ]
}
```

#### 4.7.5. Nâng cấp Giao diện Modal Tạo Chức năng (`CreateFeatureModal.tsx`)
Trên giao diện người dùng, bổ sung thêm chế độ linh hoạt:
- **Tùy chọn 1:** `🤖 Để AI (Projects Manager) tự phân rã tasks & gán Bots thông minh` *(Mặc định được khuyến nghị)*.
- **Tùy chọn 2:** `📐 Dùng Collaboration Pattern mẫu có sẵn`.
- **Tùy chọn 3:** `✍️ Tạo chức năng rỗng (tự thêm tasks thủ công sau)`.
- Khi người dùng bấm *"Tạo & Phân Rã Bằng AI"*, hệ thống hiển thị **bảng xem trước (Task Preview Modal)** cho phép người dùng xem tên các task, bot được gán, và có thể điều chỉnh lại bằng 1 click trước khi lưu chính thức vào Kanban Board.

---

### 5.1. Database Schemas (SQLite/PostgreSQL)

Bổ sung 4 bảng mới vào cấu trúc cơ sở dữ liệu của Agent-OS:

```sql
-- 1. Bảng Nhóm tác nhân (Crews)
CREATE TABLE IF NOT EXISTS crews (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    chief_of_staff_id TEXT NOT NULL,
    linked_repo_path TEXT,
    workspace_dir TEXT NOT NULL,
    allowed_plugins TEXT DEFAULT '[]', -- JSON array of MCP server names
    status TEXT DEFAULT 'active',      -- active, archived
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Bảng Thành viên trong nhóm (Crew Members)
CREATE TABLE IF NOT EXISTS crew_members (
    id TEXT PRIMARY KEY,
    crew_id TEXT NOT NULL,
    employee_id TEXT NOT NULL,         -- FK sang employees table
    role_in_crew TEXT NOT NULL,        -- 'lead', 'specialist', 'auditor'
    priority_order INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (crew_id) REFERENCES crews(id) ON DELETE CASCADE,
    UNIQUE(crew_id, employee_id)
);

-- 3. Bảng Luồng hội thoại của Nhóm (Team Messages)
CREATE TABLE IF NOT EXISTS team_messages (
    id TEXT PRIMARY KEY,
    crew_id TEXT NOT NULL,
    sender_type TEXT NOT NULL,         -- 'user', 'agent', 'system'
    sender_id TEXT,                    -- user_id hoặc employee_id
    sender_name TEXT NOT NULL,
    recipient_type TEXT DEFAULT 'all', -- 'all', 'agent', 'user'
    recipient_id TEXT,                 -- NULL if to all, employee_id if direct
    message_type TEXT DEFAULT 'text',  -- 'text', 'delegation', 'handoff', 'approval_request', 'tool_call'
    content TEXT NOT NULL,
    metadata TEXT DEFAULT '{}',        -- JSON: { artifacts: [...], tool_call_id: ..., status: ... }
    reply_to_id TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (crew_id) REFERENCES crews(id) ON DELETE CASCADE
);

-- 4. Bảng Phê duyệt Hành động Tương tác (Action Approvals)
CREATE TABLE IF NOT EXISTS action_approvals (
    id TEXT PRIMARY KEY,
    crew_id TEXT NOT NULL,
    requesting_agent_id TEXT NOT NULL,
    action_type TEXT NOT NULL,         -- 'git_push', 'terminal_exec', 'file_overwrite', 'external_api'
    action_payload TEXT NOT NULL,      -- JSON payload of the action
    risk_level TEXT DEFAULT 'medium',  -- 'low', 'medium', 'high', 'critical'
    status TEXT DEFAULT 'pending',     -- 'pending', 'approved', 'rejected'
    resolved_by TEXT,                  -- 'user'
    resolution_comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP,
    FOREIGN KEY (crew_id) REFERENCES crews(id) ON DELETE CASCADE
);
```

---

### 5.2. A2A Message Envelope Specification

Mọi thông điệp luân chuyển trong mạng lưới Team Agents tuân theo định dạng chuẩn (Pydantic Model):

```python
from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel, Field
from datetime import datetime

class AgentMessageEnvelope(BaseModel):
    message_id: str
    crew_id: str
    timestamp: datetime
    sender_type: Literal["user", "agent", "system"]
    sender_id: str                          # e.g., "emp_senior_developer_01"
    sender_name: str                        # e.g., "Senior Developer"
    recipient_type: Literal["broadcast", "direct", "chief_of_staff"]
    recipient_ids: List[str] = Field(default_factory=list) # e.g., ["emp_qa_reviewer_01"]
    
    intent: Literal[
        "chat",
        "task_delegate",
        "peer_review_request",
        "artifact_handoff",
        "blocker_escalation",
        "action_approval_request",
        "task_completed"
    ]
    
    content: str                            # Markdown explanation or conversational dialogue
    
    # State-in-Files & Artifact References
    input_artifacts: List[str] = Field(default_factory=list)   # ["specs.md"]
    output_artifacts: List[str] = Field(default_factory=list)  # ["diff.patch"]
    
    # Tool and Execution Context
    tool_activity: Optional[Dict[str, Any]] = None
    requires_human_approval: bool = False
    approval_id: Optional[str] = None
```

---

### 5.3. API Contracts

Các API endpoints mới phục vụ Team Collaboration:

1. **Quản lý Crew:**
   - `POST /api/v1/crews`: Tạo mới một Team/Crew (chọn CoS, gán repo, thêm thành viên).
   - `GET /api/v1/crews`: Danh sách toàn bộ Crew đang hoạt động.
   - `GET /api/v1/crews/{crew_id}`: Chi tiết Crew, các thành viên và trạng thái workspace.
   - `POST /api/v1/crews/{crew_id}/members`: Thêm nhân sự từ Employee Catalog vào Crew.
   - `DELETE /api/v1/crews/{crew_id}/members/{emp_id}`: Bỏ nhân sự khỏi Crew.

2. **Giao tiếp Đa tác tử & Realtime Streaming:**
   - `POST /api/v1/crews/{crew_id}/messages`: Gửi tin nhắn mới vào phòng chat của team.
   - `GET /api/v1/crews/{crew_id}/messages`: Lịch sử trao đổi trong team (hỗ trợ phân trang).
   - `GET /api/v1/crews/{crew_id}/stream`: WebSocket hoặc SSE stream realtime mọi hoạt động của team (suy nghĩ, tool calls, chat chéo).

3. **Phê duyệt Hành động (Human-in-the-Loop):**
   - `POST /api/v1/crews/{crew_id}/approvals/{approval_id}/resolve`:
     ```json
     {
       "decision": "approved", // hoặc "rejected"
       "feedback": "Code trông rất tốt, hãy push lên nhánh staging trước."
     }
     ```

---

## 6. KỊCH BẢN TƯƠNG TÁC MẪU (WALKTHROUGH SCENARIO)

**Tình huống:** Người dùng muốn thêm tính năng "Đăng nhập bằng Google OAuth" vào dự án phần mềm hiện có.

1. **Bước 1 — Người dùng giao việc (Human Intent):**
   - Người dùng vào Crew *"Core Engineering Squad"* và gõ:  
     `"Hãy bổ sung đăng nhập Google OAuth cho backend API, tuân thủ tiêu chuẩn bảo mật JWT."`
2. **Bước 2 — Chief of Staff tiếp nhận & lập kế hoạch (Decomposition):**
   - CoS kích hoạt phân tích ngữ cảnh từ Git repo đã liên kết.
   - CoS viết tài liệu `specs/oauth_spec.md` vào Shared State.
   - CoS phát tin nhắn vào luồng chat:
     > *"@SeniorDeveloper: Hãy đọc `specs/oauth_spec.md` và viết code implementation cho Google OAuth tại `src/api/auth.py`. Khi xong, xuất ra `diff.patch` và nhờ QA review."*
3. **Bước 3 — Senior Developer thực thi (Autonomous Inner Loop):**
   - Dev nhận được event. Dev gọi tool `read_file("specs/oauth_spec.md")`.
   - Dev chỉnh sửa code, tạo test case sơ bộ.
   - Dev ping QA trong chat:
     > *"@QAReviewer: Mình đã hoàn thiện code tại `diff.patch`. Đã có 4 unit tests. Nhờ bạn review bảo mật và edge cases."*
4. **Bước 4 — QA Reviewer phản biện & kiểm thử (Peer Review):**
   - QA kiểm tra code diff. QA phát hiện thiếu kiểm tra `state` parameter chống tấn công CSRF.
   - QA gửi phản hồi trong chat:
     > *"@SeniorDeveloper: Code chưa kiểm tra CSRF token trong hàm `google_callback()`. Hãy sửa lại trước khi mình nghiệm thu."*
   - Dev sửa lỗi và cập nhật lại diff.
   - QA chạy lại test: `PASS 100%`.
5. **Bước 5 — Bàn giao & Xin phê duyệt (Human Sign-off):**
   - QA báo cáo cho CoS: *"Tất cả bài kiểm tra đã đạt chuẩn."*
   - CoS tổng hợp kết quả, hiển thị thẻ **[Action Approval: Push code to Git]** trên màn hình người dùng.
   - Người dùng bấm **[Approve]**. Code được tự động commit và push lên Git. Toàn bộ tiến độ được cập nhật trên Kanban.

---

## 7. LỘ TRÌNH TRIỂN KHAI THỰC TẾ (PHASED IMPLEMENTATION ROADMAP)

Để đưa Agent-OS từ hiện trạng lên chuẩn mực Grok Bot & Guaca một cách an toàn và không gây đứt gãy hệ thống hiện có, chúng tôi đề xuất lộ trình 4 giai đoạn:

```mermaid
gantt
    title Lộ Trình Triển Khai Team Agents (4 Giai Đoạn)
    dateFormat  YYYY-MM-DD
    section Phase 1: Foundation
    Domain Model & Database Schema          :2026-10-18, 5d
    A2A Message Bus & Envelope Engine       :2026-10-23, 7d
    section Phase 2: Orchestration
    Chief of Staff Router & Planner         :2026-10-30, 8d
    Dynamic Delegation & Peer Handoffs      :2026-11-07, 7d
    section Phase 3: Runtime & Tools
    Crew Shared Workspace (Git + Files)     :2026-11-14, 7d
    Interactive Action Approval System       :2026-11-21, 6d
    section Phase 4: UI/UX War Room
    Collaborative Multi-Agent Chat UI       :2026-11-27, 8d
    Dual-Pane Canvas & Realtime Streaming   :2026-12-05, 8d
```

### Giai đoạn 1: Nền tảng Dữ liệu & Giao thức Giao tiếp A2A (Tuần 1 - 2)
- [ ] Bổ sung các bảng `crews`, `crew_members`, `team_messages`, `action_approvals` vào cơ sở dữ liệu (`src/memory/db.py` hoặc domain repository).
- [ ] Xây dựng `A2AMessageBus` tại `src/agents/collaboration/bus.py` hỗ trợ định tuyến tin nhắn giữa các Agents dựa trên `@mention` và `recipient_id`.
- [ ] Xây dựng bộ schema chuẩn `AgentMessageEnvelope`.

### Giai đoạn 2: Lõi Điều phối Chief of Staff & Peer Collaboration (Tuần 3 - 4)
- [ ] Hiện thực hóa `ChiefOfStaffOrchestrator` tại `src/agents/collaboration/chief_of_staff.py`:
  - Khả năng phân rã prompt người dùng thành sub-tasks.
  - Phân công tự động cho nhân sự phù hợp dựa trên `responsibilities` và `allowed_skills`.
- [ ] Triển khai cơ chế đàm phán ngang hàng (Peer-to-Peer Review Loop): Dev <-> QA mà không cần sự can thiệp của con người.

### Giai đoạn 3: Shared Workspace & Kiểm soát Phê duyệt Tương tác (Tuần 5 - 6)
- [ ] Thiết lập không gian làm việc chung của Crew (`Crew Workspace`):
  - Chốt thư mục làm việc vào Git Repository được liên kết (theo kiến trúc Guaca).
  - Tự động đồng bộ `specs.md` và `diff.patch` giữa các agents trong cùng crew.
- [ ] Xây dựng hệ thống ngắt luồng an toàn (`Action Guard`) và API tạo/giải quyết `Action Approvals`.

### Giai đoạn 4: Giao diện War Room & Dual-Pane Canvas (Tuần 7 - 8)
- [ ] Thiết kế lại giao diện tương tác: Chuyển đổi từ Chat Console 1-1 thành **Multi-Agent War Room** (`TeamRoom.tsx`):
  - Hiển thị danh sách các thành viên trong crew kèm avatar, vai trò và trạng thái hoạt động (Idle, Coding, Auditing).
  - Khung chat nhóm với các tin nhắn phân biệt rõ avatar của từng Agent.
  - Thẻ phê duyệt trực quan `[Approve]` / `[Reject]` đính kèm trong tin nhắn.
- [ ] Hoàn thiện màn hình phụ bên phải (Dual-Pane Canvas) hiển thị tài liệu `specs.md`, code diff, hoặc terminal thời gian thực.

---

## 8. KẾT LUẬN & KIẾN NGHỊ

Nhận định của bạn về việc **Agent-OS chưa thể hiện được sự phối hợp kiểu Team Agents của Grok Bot** là một sự thức tỉnh kiến trúc kịp thời và có giá trị cao nhất cho dự án vào thời điểm này.

Agent-OS đã có sẵn những "cá nhân xuất sắc" (14 Bot Templates chuẩn 4 cột trụ, kỹ năng MCP, bộ nhớ GraphRAG). Điều Agent-OS đang thiếu chính là **"Văn hóa & Hạ tầng làm việc nhóm"**:
1. Một **Chief of Staff** đóng vai trò nhạc trưởng.
2. Một **A2A Message Bus** để các nhân sự nói chuyện và phản biện nhau trực tiếp.
3. Một **Shared Workspace** (liên kết Git Repo như Guaca) để cả nhóm cùng nhìn vào một nguồn sự thật duy nhất.
4. Một **Giao diện War Room** biến người dùng từ một người điều khiển vi mô thành một **Tổng Giám Đốc (CEO)** thực thụ — chỉ giao mục tiêu cấp cao và bấm phê duyệt các bước đi then chốt.

Tài liệu thiết kế kiến trúc này là kim chỉ nam hoàn chỉnh để đưa Agent-OS vươn lên đẳng cấp của các nền tảng agent tiên tiến nhất thế giới hiện nay.
