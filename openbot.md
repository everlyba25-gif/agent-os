# Phân Tích Toàn Bộ Chức Năng Dự Án OpenBot

> **Nguồn phân tích:** Mã nguồn và tài liệu chính thức tại `/Users/dmhoang/OpenBot` (phiên bản commit `32234bbf7`, từ **CopilotKit**).  
> **Vai trò:** Tài liệu đặc tả chức năng ở góc nhìn Kiến trúc sư phần mềm cao cấp (tập trung vào nghiệp vụ, kiến trúc và năng lực hệ thống, lược bỏ chi tiết mã nguồn cấp thấp).

---

## 1. Tổng Quan Sản Phẩm & Tầm Nhìn Kiến Trúc

**OpenBot** là một **không gian làm việc (workspace) mở, tự lưu trữ (self-hostable)** dành cho các **AI coworkers (Bot)** sẵn sàng cho môi trường doanh nghiệp. Khẩu hiệu cốt lõi: *"Choose your models. Bring your agents. Own your infrastructure."*

### 1.1. Hai nhóm người dùng mục tiêu
- **Nhân viên (End User):** Sử dụng hàng ngày như một trợ lý công việc (đọc hóa đơn, tổng hợp biên bản họp, nghiên cứu thị trường, thao tác email/lịch/bảng tính) với trải nghiệm đơn giản như ChatGPT/Claude/Grok.
- **Quản trị viên CNTT (IT Owner / Admin):** Triển khai trên hạ tầng riêng, quản lý danh tính, cấp quyền công cụ/ứng dụng, cấu hình chính sách phê duyệt & ranh giới an toàn, kiểm soát chi phí và giám sát toàn bộ nhật ký kiểm toán (audit trail).

### 1.2. Triết lý sản phẩm
1. **Bot là đồng nghiệp số, không phải widget chat:** Mỗi Bot có tên, vai trò cố định, máy tính riêng (trình duyệt thật có đăng nhập riêng, shell, tệp lưu trữ bền vững), bộ nhớ, kỹ năng và hồ sơ hoạt động đầy đủ.
2. **Độc lập nhà cung cấp (Stack-agnostic):**
   - **Any Model:** OpenAI, Anthropic (Claude), Google (Gemini), xAI, Cloudflare hoặc bất kỳ model mã nguồn mở nào qua endpoint tương thích OpenAI.
   - **Any Agent:** Bot tích hợp sẵn, 15+ framework agent đi kèm, hoặc bất kỳ agent bên ngoài nào giao tiếp qua giao thức mở **AG-UI**.
   - **Any Tool:** Tích hợp qua **MCP (Model Context Protocol)**, broker ứng dụng (**Composio**, **Arcade**) và các máy chủ MCP tùy chỉnh.
3. **Quản trị xuyên suốt giao thức (Governance at the Gateway):** Quyền truy cập, chính sách bảo mật (Cedar), cơ chế phê duyệt và nhật ký kiểm toán được cưỡng chế tập trung tại API Gateway của OpenBot, không phụ thuộc vào framework của từng agent.
4. **Cấp phép mở rộng (Open-core Licensing):**
   - Mã nguồn ứng dụng OpenBot theo giấy phép **MIT** (tự do tùy biến, fork, white-label qua `brand.yaml` và hệ thống skin).
   - **CopilotKit Intelligence** (cung cấp durable threads, memory, Automatic Learning, realtime gateway) được cấp phép riêng và có thể chạy cục bộ (miễn phí cá nhân), bản dùng thử hoặc bản doanh nghiệp trên Kubernetes.

### 1.3. Hai phiên bản vận hành (Editions)
| Đặc điểm | Personal Edition (`OPENBOT_EDITION=personal`) | Team / Enterprise Edition (mặc định) |
| --- | --- | --- |
| Mục đích | 1 người dùng trên máy cá nhân (OpenBot Desktop hoặc local) | Nhiều người dùng / doanh nghiệp |
| Đăng nhập & Phân quyền | Không yêu cầu đăng nhập (single-user) | SSO (Google, Microsoft, Okta, Apple, SAML, OIDC), SCIM 2.0, phân quyền Admin / Owner / Bot Admin / User |
| Máy tính ảo | 1 máy tính dùng chung cho các Bot của chủ máy | Mỗi người 1 container riêng; có thể bật **Isolated** để cấp container riêng cho từng Bot |
| Bot khởi tạo | 1 **Personal Assistant** duy nhất | 2 Bot mẫu (**General Assistant**, **Knowledge**) + catalog mẫu ngành fintech |
| Bộ nhớ (Memory) | Chưa bật (giấy phép Intelligence local không bao gồm) | Bật đầy đủ qua CopilotKit Intelligence hoặc bảng nội bộ dự phòng |
| Cộng tác | Không có hội thoại chia sẻ / Slack / Teams | Có **Shared Conversations**, Team Bots, chia sẻ Bot, tích hợp Slack/Teams/Email/SMS |
| Cài đặt quản trị | Cố định mặc định, tối giản | Đầy đủ **Admin** (People, Permissions, Identity Providers, Policies, Allowlists, Spend limits, Audit export) |

---

## 2. Mô Hình 8 Nguyên Lý Cốt Lõi (8 Core Primitives)

Mọi chức năng của OpenBot xoay quanh đúng **8 nguyên lý** chia thành **4 cặp**, giữ nguyên một thứ tự thống nhất trên toàn bộ giao diện và tài liệu:

| Nhóm | Nguyên lý | Câu hỏi giải quyết | Vai trò tóm tắt |
| --- | --- | --- | --- |
| **Works (Làm việc)** | 1. **Conversations** | Tôi giao việc cho Bot như thế nào? | Giao tiếp trực tiếp, nhóm, chia sẻ, thoại, gửi tệp và nhận kết quả tương tác. |
| | 2. **Routines** | Khi nào Bot tự làm việc mà không cần nhắc? | Danh sách hợp nhất các công việc tự chạy theo lịch, sự kiện, hoặc mục tiêu cần đạt. |
| **Learns (Học hỏi)** | 3. **Memory** | Bot biết gì về tôi và công việc của tôi? | Sự kiện/thói quen do người dùng thêm hoặc Bot học được (phải được duyệt trước khi dùng). |
| | 4. **Skills** | Bot biết cách thực hiện công việc ra sao? | Hướng dẫn tác vụ tái sử dụng (tự viết, dạy bằng thao tác, hoặc tự học từ hội thoại). |
| **Uses (Sử dụng)** | 5. **Apps** | Bot được phép truy cập dịch vụ nào của tôi? | Kết nối tài khoản bên ngoài (Gmail, Drive, Notion, Slack...) và công cụ MCP. |
| | 6. **Computer** | Bot duyệt web, chạy lệnh và lưu tệp ở đâu? | Môi trường container cô lập gồm Chromium, bash terminal, hệ thống tệp và thư mục cục bộ. |
| **Answers to you (Trách nhiệm)** | 7. **Approvals** | Khi nào Bot phải dừng lại hỏi ý kiến tôi? | Chính sách phê duyệt, chế độ Manual/Auto, quyền từng hành động và luật Cedar. |
| | 8. **Activity** | Bot đã thực sự làm những gì? | Nhật ký toàn diện các hành động được phép, bị từ chối và thất bại (Audit trail). |

Bên cạnh 8 nguyên lý là **Vault (Kho bí mật)** — nơi lưu trữ thông tin đăng nhập website và khóa API của người dùng/hệ thống mà không bao giờ lộ nội dung vào hội thoại hay bộ nhớ của Bot.

### Ba phạm vi cấu hình (Scopes)
Mỗi nguyên lý chỉ được thiết lập ở tối đa 3 cấp độ:
- **This Bot:** Cấu hình riêng cho một Bot cụ thể (tại trang của Bot đó).
- **Every Bot:** Mặc định cá nhân cho tất cả Bot của bạn (trên menu chính hoặc Settings).
- **Everyone (chỉ Team/Enterprise):** Chính sách do quản trị viên thiết lập cho toàn tổ chức (trong mục Admin).

---

## 3. Kiến Trúc Tổng Thể Hệ Thống

```mermaid
flowchart LR
    subgraph Clients["Giao diện người dùng (Frontends)"]
        Web["Web App (React/Vite)"]
        Desktop["Desktop App (Tauri Mac/Win)"]
        Mobile["Mobile App (Expo iOS/Android)"]
        Chat["Slack / Teams / Email / SMS"]
    end

    subgraph Core["OpenBot Backend (Hono API / Server)"]
        API["REST API v2 (OpenAPI 3.1)<br/>& WebSockets (AsyncAPI 3.1)"]
        Runtime["CopilotKit Runtime<br/>& Model Gateway"]
        Gateway["Action Policy Gateway<br/>(Cedar Engine + Audit)"]
        Scheduler["Integrated Scheduler<br/>(Routines / Culler / Sweeps)"]
    end

    subgraph Intel["CopilotKit Intelligence"]
        Threads["Durable Threads<br/>& Realtime WS Gateway"]
        Mem["Memory Service"]
        Learn["Automatic Learning"]
    end

    subgraph Exec["Tầng thực thi (Pluggable)"]
        Agents["Built-in & Remote Agents<br/>(AG-UI / 15+ Frameworks)"]
        Supervisor["Computer Supervisor<br/>(Docker Socket)"]
        Computer["Bot Computer Container<br/>(Chromium + Shell + Files)"]
        Tools["MCP Servers / Composio / Arcade"]
    end

    subgraph Storage["Lưu trữ"]
        PG["PostgreSQL<br/>(Config, Audit, Queue, Policies)"]
        S3["S3 Object Storage<br/>(Artifacts Versioning)"]
    end

    Clients --> API
    API --> Runtime
    Runtime --> Agents
    Agents -->|Tool calls| Gateway
    Gateway --> Computer
    Gateway --> Tools
    Gateway --> PG
    API --> Threads
    API --> Mem
    API --> Learn
    API --> S3
    Scheduler --> PG
    Supervisor --> Computer
```

### Các thành phần dịch vụ chính
| Thành phần | Cổng mặc định | Trách nhiệm |
| --- | --- | --- |
| `app` | `3010` | Giao diện web React 19 / Vite / Tailwind 4 / shadcn (Base UI). |
| `server` | `3001` | API server (Hono), CopilotKit runtime, xác thực, phân quyền, gateway chính sách, audit, Vault, quản lý Bot/Channel/Skill/Routine, Model Gateway và trình lập lịch tích hợp (không cần tiến trình worker rời). |
| `agent-computer` | `4100` | Container chạy Chromium (headed), terminal bash, `/workspace`, hồ sơ trình duyệt, chụp màn hình/snapshot, lọc kết nối mạng đầu ra (egress proxy). |
| `agent-langgraph-ts` | `4215` | Engine LangGraph (TypeScript) mặc định cho các Bot mới tạo không chỉ định endpoint riêng. |
| `agent-langgraph-agui` | `4201` (host) / `4206` | Bot được quản lý mẫu (dùng cho Risk Analyst ở bản team). |
| `agent-harness` | `4202`–`4217` | Container agent framework tùy chọn được chọn khi cài đặt trên Desktop. |
| `supervisor` | `4500` (host) / `4300` | Quản lý vòng đời (tạo, dừng, reset, liệt kê) các container máy tính cho từng người dùng và từng Bot cô lập. |
| PostgreSQL | `5432` | Lưu cấu hình sản phẩm, audit trail, credentials mã hóa, policies, grants, channels, và hàng đợi công việc (`work_items`). |
| `object-storage` | Nội bộ | Lưu trữ tương thích S3 có bật versioning cho **Artifacts**. |
| CopilotKit Intelligence | Ngoài / Local k3d | Durable conversations, realtime WebSocket streaming, Memory và Automatic Learning. |

### Mở rộng đa bản sao (Multi-replica)
Nhiều bản sao `server` có thể dùng chung một PostgreSQL. Thay đổi được đồng bộ tức thì qua `LISTEN`/`NOTIFY` (`channel_activity`, `action_policy_changed`, `enterprise_settings_changed`, `openbot_work_offered`, `openbot_data_changed`, `openbot_artifact_*`). Các tác vụ nền (rút lịch routine, tạm dừng máy tính nhàn rỗi, dọn tệp đính kèm quá hạn, giao việc giữa các Bot) sử dụng chung một bảng hàng đợi `work_items` với khóa `SELECT ... FOR UPDATE SKIP LOCKED` và PostgreSQL advisory lock để tránh chạy trùng lặp.

---

## 4. Chi Tiết Toàn Bộ Chức Năng Theo Nhóm Nghiệp Vụ

### 4.1. Quản lý Bot (Coworkers), Hồ sơ, Thư mục & Chia sẻ
- **Hồ sơ bền vững:** Mỗi Bot gồm thông tin runtime (loại: `built-in`, `remote-ag-ui`, `remote-mastra`), hồ sơ hiển thị (tên, chức danh, mô tả vai trò, avatar, chế độ cô lập, trạng thái xóa mềm) và tùy chọn cá nhân (ghim, ẩn, tạm dừng, mức thông báo).
- **Khởi tạo từ mẫu (Templates):** Tab Templates cung cấp sẵn danh sách mẫu công việc; khi dùng sẽ tự tạo Bot riêng kèm hướng dẫn và kỹ năng tương ứng. Có thể tạo ngay từ hội thoại bằng ngôn ngữ tự nhiên. Catalog mẫu ngành fintech gồm: *Expense Review, Feedback Digest, Interview Notes, Meeting Follow-ups, Onboarding Buddy, On-call Handover, Release Notes, Research Desk, Ticket Triage, Vendor Review*.
- **Hệ thống hướng dẫn 3 tầng (Instructions Hierarchy):**
  1. **Organization Instructions** (Admin đặt, tối đa 3.000 ký tự, áp dụng cho mọi Bot).
  2. **Bot's Role / `INSTRUCTIONS.md`** (chức năng, giọng điệu, điều luôn làm/cấm làm của riêng Bot).
  3. **Person's Standing Instructions** (tùy chọn riêng của người dùng).
- **Kiểm soát hiển thị & Team Bot:**
  - `private` (chỉ chủ sở hữu & admin) hoặc `public` (mọi người trong tổ chức).
  - Xuất bản làm **Team Bot** cho toàn đội hoặc nhóm người dùng cụ thể; khi đồng nghiệp dùng Team Bot, các ứng dụng cá nhân **luôn sử dụng tài khoản riêng của chính người đang hỏi** (không bao giờ dùng ké tài khoản chủ Bot).
- **Phân quyền chi tiết (Bot Admin):** Hỗ trợ 4 vai trò trên mỗi Bot: `User` (chỉ trò chuyện), `Bot admin` (sửa hướng dẫn, apps, routines, model, chia sẻ), `Owner` (toàn quyền gồm xóa và chuyển quyền sở hữu) và `Organization Admin`. Có công cụ **Check someone's access** để kiểm tra quyền thực tế và nguồn gốc quyền. Khi chủ Bot rời tổ chức, các Bot có người khác dùng sẽ tự chuyển giao cho quản trị viên.
- **Tổ chức theo thư mục (Folders):** Chia 3 khu vực `Org library` (quản trị viên quản lý), `My bots` (riêng tư) và `Shared with me`. Lồng thư mục tối đa 8 cấp. Lưu ý: thư mục chỉ dùng để sắp xếp, **không tự động cấp quyền chia sẻ**.
- **Giới hạn chi phí tháng (Monthly Spend Limit):** Admin đặt ngân sách USD/tháng cho từng Bot; cảnh báo vàng ở 85%, và khi đạt 100% sẽ từ chối khởi tạo lượt chạy mới (`BOT_SPEND_LIMIT_REACHED`) cho đến tháng sau (các lượt đang chờ duyệt/câu trả lời vẫn được chạy nốt).
- **Xóa mềm & Thu hồi quyền:** Xóa Bot giữ nguyên lịch sử hội thoại dạng tombstone. Khi người dùng bị mất quyền truy cập một Bot, UI hiển thị rõ lý do và người cần liên hệ để xin cấp lại.

### 4.2. Hội thoại (Conversations), Nhóm & Hội thoại chia sẻ
- **Các loại hội thoại:**
  - **1-1 với một Bot:** Giao tiếp trực tiếp bằng văn bản, giọng nói hoặc đính kèm tệp.
  - **Nhóm nhiều Bot (Group Conversation):** Nhiều Bot cùng tham gia; mỗi Bot có một thread Intelligence riêng, hiển thị chung trên một dòng thời gian thống nhất.
  - **Hội thoại chia sẻ (Shared Conversations):** Nhiều nhân viên cùng làm việc với một hoặc nhiều Bot trong cùng một phòng. Bot chỉ phản hồi khi được gắn thẻ `@TênBot` (tương tự Slack/Teams). Có chỉ báo trực tuyến (**Presence**), trạng thái đang nhập (**Typing**), và luồng trả lời trực tiếp (**Live Streaming**).
- **Cô lập quyền riêng tư trong hội thoại chia sẻ:** Mặc định Bot không truy cập tài khoản/bộ nhớ/đăng nhập cá nhân của bất kỳ ai. Với tổ chức bật Bot Admin, khi một người yêu cầu kiểm tra ứng dụng cá nhân (vd: inbox), kết quả chỉ hiển thị riêng cho người đó kèm khóa *"only you can see this"* và nút **Share with the chat** / **Keep to me**. Chỉ chính người gửi yêu cầu mới có quyền dừng, trả lời câu hỏi hoặc phê duyệt cho lượt chạy đó.
- **Chia sẻ lịch sử & học tập theo Bot:** Bot có thể cấu hình chia sẻ các hội thoại chia sẻ ở mức `Read` hoặc `Read & reply`, cũng như chọn tập **Teachers** (nguồn học) và **Beneficiaries** (người hưởng lợi) từ việc học của Bot.
- **Trải nghiệm nhắn tin nâng cao:**
  - **Xếp hàng tin nhắn (Queueing):** Nhắn thêm khi Bot đang làm việc; tin văn bản thuần được chuyển vào giữa chừng để Bot điều hướng lại ngay lập tức; hỗ trợ **Send now** (dừng lượt hiện tại để gửi ngay).
  - **Di chuyển hội thoại (Move to…):** Chuyển toàn bộ lịch sử trò chuyện và các Routine gắn kèm sang một Bot khác (giống *Move to project*).
  - **Theo dõi tiến độ & Checklist:** Các bước thực thi gộp gọn trong dòng *"Worked through N steps"*; tác vụ dài tự duy trì danh sách kiểm tra (checklist) trực quan.
  - **Tự tìm kiếm & Điều hướng nhanh:** Tìm cả Bot và nội dung hội thoại, hỗ trợ phím tắt `⌘K`/`Ctrl+K`, gõ tự do không cần click vào ô chat, và deep-link `/?bot=<id>&ask=<text>`.
- **Các cơ chế tự vệ khi vận hành (Runtime Guardrails):**
  - **Chống lặp vòng (Loop Detection):** Phát hiện Bot gọi lặp công cụ mà không có tiến triển mới -> cảnh báo 1 lần -> nếu vẫn lặp thì tự dừng và tổng hợp câu trả lời từ dữ liệu đã có (kèm nút **Continue**).
  - **Kiểm chứng trích dẫn trước khi gửi (Pre-send Grounding Check):** Trước khi gửi email/lưu tài liệu/đặt lịch, hệ thống tự đối chiếu các đường dẫn, ID, email, trích dẫn người nói, mốc thời gian cuộc gọi và số tiền với dữ liệu Bot đã thực sự đọc. Nếu phát hiện thông tin bịa/không tìm thấy, bước đó bị tạm giữ để Bot tự sửa.
  - **Xử lý từ chối an toàn & Model ngừng hỗ trợ:** Nếu nhà cung cấp model từ chối trả lời do bộ lọc an toàn hoặc ngừng hỗ trợ model cũ, OpenBot tự làm sạch phần dang dở và tự chuyển sang model thay thế được khuyến nghị.
  - **Chịu lỗi từng phần (Graceful Degradation):** Nếu một thành phần (Apps, Skills, Memory, Computer) lỗi hoặc chậm khi tải, Bot vẫn trả lời bình thường và gắn thông báo minh bạch về phần thiếu đó.
  - **Tạm dừng thông minh khi không có người theo dõi:** Không đặt giới hạn số bước cứng (no hard step limit). Với tác vụ chạy ngầm chạm ngưỡng chi phí, hệ thống tạm dừng và gửi thẻ **Keep going / Stop here** kèm đánh giá tình trạng (đang tiến triển / đã có kết quả / đang lặp vòng).

### 4.3. Tự động hóa: Routines, Goals & Triggers
- **Danh sách hợp nhất:** Hợp nhất các tác vụ định kỳ (**Routines**) và mục tiêu có đích đến (**Goals**) thành một danh sách duy nhất theo từng Bot, mô tả mỗi mục bằng 4 thuộc tính dễ hiểu:
  1. **What:** Nội dung công việc.
  2. **Starts:** Theo lịch (cron/time zone), khi có sự kiện xảy ra, hoặc chạy ngay 1 lần.
  3. **Does:** Hành động (theo quy tắc phê duyệt) hoặc chỉ báo tin.
  4. **Until:** Chạy mãi đến khi dừng, hoặc tự kết thúc khi đạt mục tiêu (`endsWhenMet`).
- **3 cách tạo Routine:**
  1. **Hộp ngôn ngữ tự nhiên (Routine Box):** Nhập câu bình thường (vd: *"mỗi sáng thứ 2 lúc 9h gửi số liệu bán hàng"*), server phân tích thành cấu trúc form (không ghi nếu thiếu thông tin, trả về nút **Finish** hoặc **Undo**).
  2. **Form New Routine** trên giao diện.
  3. **Yêu cầu trực tiếp Bot trong hội thoại** (luôn bật cho mọi Bot).
- **Quản lý ngữ cảnh & Chi phí:** Mỗi lần chạy Routine đều bắt đầu một phiên sạch (không nạp lại kết quả các lần chạy cũ), giúp chi phí lần thứ 100 tương đương lần đầu.
- **Các rào chắn an toàn:**
  - **Giới hạn tần suất & số lượng:** Tối thiểu **15 phút/lần** và tối đa **20 routines đang bật/người**.
  - **Quy tắc mệt mỏi (Fatigue Rule):** Thông báo lỗi lần đầu sau một chuỗi thành công; **10 lần lỗi liên tiếp** sẽ tự động tắt Routine để tránh đốt tiền API vô ích.
  - **Bỏ qua cửa sổ bị lỡ:** Trên server/cloud, các lượt bị lỡ trong thời gian bảo trì sẽ được bỏ qua thay vì chạy dồn ồ ạt. Riêng trên **OpenBot Desktop**, khi máy thức dậy sau giấc ngủ sẽ chạy bù duy nhất 1 lần gần nhất (nếu trễ không quá 7 ngày).
- **Năng lực Bot Admin cho Routines & Triggers:**
  - Giao diện **Routines & triggers** tập trung toàn bộ lịch trình/webhook của mọi người trên một Bot.
  - Chế độ **Draft, Test & Simulate writes:** Soạn thảo nháp -> chạy thử nghiệm riêng (output chỉ hiện cho người test) với tùy chọn **Simulate writes** (giả lập hành động ghi mà không gửi thật) -> kiểm tra đạt rồi mới bật chính thức.
  - **Event-driven Triggers:** Kích hoạt từ sự kiện thật của ứng dụng (Gmail, Slack, GitHub, v.v.), hỗ trợ 3 chế độ đăng bài (chung 1 chat / chat mới mỗi lần / 1 chat theo event key vd `{deal.id}`). Giới hạn 30 sự kiện/giờ và 720/ngày mỗi người.
  - **Điều kiện lọc "Only if":** Cho phép lọc trước bằng **quy tắc trường dữ liệu (Rule)** miễn phí hoặc **Let the Bot decide** (AI đánh giá nhanh trong 5 giây trước khi khởi chạy đầy đủ).

### 4.4. Tính Chủ Động (Proactivity) & Chief of Staff
- **Proactive Bot:** Bot chỉ đọc dữ liệu từ các ứng dụng được phép theo lịch hoặc khi có sự kiện đánh thức, tuyệt đối không tự thực thi thay đổi nếu chưa hỏi.
- **Tập trung vào Chief of Staff:** Một Bot đặc biệt (mặc định của hệ thống hoặc do người dùng chỉ định bất kỳ Bot nào của mình) đóng vai trò tổng hợp:
  - Thu thập báo cáo từ tối đa 8 Bot/lượt, tự đọc các app đã kết nối và theo dõi trạng thái nội bộ (tác vụ đang mở, phê duyệt chờ, handoff bị kẹt, app mất kết nối).
  - Gửi **Morning Brief** (mặc định 8:00 sáng các ngày trong tuần theo múi giờ người dùng, sau đó kiểm tra mỗi 4 giờ) và hỗ trợ nút **Look now**.
- **Phân loại & Hành động tập trung:**
  - Ngăn **Needs you** hiển thị số lượng việc cần xử lý duy nhất trên thanh bên.
  - Trang **All tasks** gồm 3 phần: *Needs you* (ưu tiên nhãn **Now** gửi thông báo trong 1 phút vs **Today** chờ bản tin sáng), *Being handled* và *Done*.
  - Trang **Made** tổng hợp tất cả **Artifacts** do các Bot tạo ra.
  - Người dùng đánh giá **Useful / Not useful** để Bot tự học những gì thực sự đáng báo (có thể sửa tay danh sách *What it has learned* hoặc yêu cầu *"Raise anyway"* với tin bị Chief of Staff giữ lại).
- **Lọc sự kiện & Chống quá tải:**
  - Hỗ trợ điều kiện **"Only when"** bằng ngôn ngữ tự nhiên (dùng model nhỏ để sàng lọc, không tốn phí chạy Bot nếu không khớp).
  - Gộp chùm sự kiện (**Burst coalescing**): nhiều sự kiện đến gần nhau chỉ đánh thức Bot 1 lần.
  - Giới hạn lượt quét ngày (**Looks allowance**): mặc định 24 lượt lịch trình/ngày/Bot (+24 lượt bấm tay *Run now*).
  - **Tự tạm dừng khi vắng mặt:** Nếu người dùng không hoạt động trong 2 tuần, Chief of Staff tự tạm dừng và tự bật lại khi người dùng quay lại.

### 4.5. Bộ Nhớ Cá Nhân (Personal Memory)
*(Hoạt động trên Team/Enterprise edition; đồng bộ với CopilotKit Intelligence khi được cấp phép hoặc lưu bảng nội bộ dự phòng)*
- **Cô lập tuyệt đối theo người dùng:** Mọi truy vấn chỉ thuộc phạm vi `user` của đúng người đó, không rò rỉ giữa các nhân viên.
- **Kiểm duyệt bắt buộc (Human-in-the-loop):** Mọi bộ nhớ do Bot tự đúc kết hoặc nhập từ ứng dụng ngoài đều ở trạng thái chờ duyệt và **chưa được dùng** cho đến khi người dùng bấm xác nhận. Chỉ câu *"remember this"* chứa sự kiện trực tiếp từ người dùng mới được ghi nhận ngay.
- **Nguồn nhập bộ nhớ (Memory Sources):** Đọc định kỳ **15 phút/lần** từ các loại bản ghi quen thuộc của ứng dụng (email, tin nhắn kênh, issue được giao, dòng database...) với quyền tạm dừng/tiếp tục riêng từng nguồn.
- **Minh bạch kiểm toán:** Mọi thao tác thêm, sửa, xác nhận, từ chối đều ghi log `memory.*` (không ghi nội dung nhạy cảm của bộ nhớ vào audit trail).

### 4.6. Kỹ Năng (Skills), Teach a Bot & Automatic Learning
- **Bản chất:** Skill là **hướng dẫn** tái sử dụng, **không tự cấp quyền** truy cập công cụ mới.
- **Ba nguồn tạo Skill:**
  1. Người dùng/Admin tự viết (`SKILL.md` kèm tài liệu mẫu/PDF đi kèm).
  2. **Teach a Bot:** Người dùng trực tiếp thao tác mẫu trên trình duyệt tích hợp trong OpenBot kèm tường thuật giọng nói (trên Desktop nhận dạng giọng nói hoàn toàn **on-device**: Apple Speech / Windows SAPI, âm thanh không rời khỏi máy).
  3. **Automatic Learning:** Phân tích hội thoại hoàn thành và bản ghi thao tác để tự đề xuất Skill mới.
- **Cơ chế Progressive Disclosure & Gọi trực tiếp:** Bot chỉ nhìn thấy tên và mô tả ngắn của Skill khi bắt đầu, chỉ tải toàn bộ nội dung khi cần dùng (hoặc khi người dùng gõ `/` trong ô chat).
- **Soạn thảo trong hội thoại:** Mọi Bot đều có công cụ tạo Skill (qua thẻ phê duyệt); Bot được gắn skill `skill-creator` sẽ phỏng vấn người dùng trước khi lưu.
- **Cấu trúc Bot Admin:** Tách biệt rõ thư mục `determined/` (hướng dẫn/skill do admin viết) và `learned/` (skill do Bot học được, chia `learned/global/` và `learned/per-user/`), hỗ trợ nút **Move to determined/**.
- **Automatic Learning & Không gian học cá nhân:**
  - Gắn container học tự động (`openbot` mặc định của dự án) và tự tạo không gian riêng cho từng người dùng (`user-<hash>`).
  - Cho phép admin cấu hình người duyệt đề xuất (**Admins** hoặc **Each person**) và chia sẻ skill đã học sang Bot của người khác.

### 4.7. Kết Nối Ứng Dụng (Apps), MCP & Nghiên Cứu Web Công Khai
- **Danh mục tích hợp sẵn (Curated Catalogue):** Google Drive, Notion, các công cụ tìm kiếm web (**Parallel**, **Exa**, **Firecrawl**), cùng công cụ nội bộ (Routines, OpenBot Settings).
- **Broker ứng dụng quy mô lớn:** Hỗ trợ **Composio** (hàng trăm ứng dụng SaaS như Gmail, Slack, HubSpot, Linear, Shopify... qua 1 project key) và **Arcade** (lựa chọn broker thay thế khi tổ chức muốn tự đăng ký OAuth app riêng). Hỗ trợ cả 2 chế độ: **Personal app** (mỗi người tự kết nối tài khoản mình) và **Shared app** (1 tài khoản chung của công ty do admin quản lý).
- **Custom MCP by URL:** Cho phép thêm máy chủ MCP tùy chỉnh, bắt buộc qua kiểm tra an toàn URL; các công cụ không rõ hoặc từ máy chủ tùy chỉnh mặc định được phân loại là **Write** (hành động thay đổi dữ liệu) để kiểm soát chặt chẽ.
- **Mô hình trạng thái ứng dụng 8 mức:** `ready`, `not_connected`, `reconnect`, `shared_not_connected`, `shared_not_approved`, `disabled`, `not_granted`, `owner_grantable`. Hỗ trợ người dùng gửi yêu cầu cấp quyền (**App Access Requests**) ngay từ thẻ trong hội thoại.
- **Tối ưu danh sách công cụ cho LLM (Tool Narrowing & Deferred Loading):**
  - Tự động lọc công cụ theo Skill phù hợp với câu hỏi.
  - Khi số công cụ vượt quá 50 (vd: Shopify có 239 tools), các công cụ ứng dụng được ẩn sau `search_tools` / `call_found_tool` và chỉ nạp khi model tìm thấy — tận dụng tối đa Prompt Cache của nhà cung cấp (tương thích Anthropic `defer_loading` và OpenAI `additional_tools`).
- **Nghiên cứu Web công khai (Public-web Research):**
  - Bật sẵn 3 dịch vụ miễn phí (**Parallel Search**, **Exa Search**, **Firecrawl**) ngay từ lần khởi chạy đầu tiên (không dùng trình duyệt).
  - Kỹ năng dùng role trừu tượng (`@research/search`, `@research/fetch`) thay vì khóa cứng vào 1 nhà cung cấp.
  - Có thêm công cụ đọc nhanh nội dung trang web theo URL (`openbot_web_fetch`) trả về văn bản trong vài giây (hỗ trợ đọc trang dài theo phần, tuân thủ chính sách mạng và kiểm duyệt URL).

### 4.8. Máy Tính Ảo (Computer), Trình Duyệt, Shell & Thư Mục Cục Bộ
- **Container riêng biệt:** Supervisor cấp cho mỗi người một container riêng (mỗi Bot có thư mục và profile Chromium riêng). Bật tùy chọn **Isolated** để cấp hẳn container riêng cho một Bot quan trọng. Hỗ trợ runtime **gVisor (`runsc`)** tăng cường cách ly kernel.
- **Môi trường làm việc đầy đủ:**
  - **Chromium thật (headed):** Giữ cookie/đăng nhập giữa các phiên.
  - **Live Bash Terminal:** Chạy lệnh, cài đặt công cụ, xử lý tệp; phiên shell duy trì trạng thái (`cd`, biến môi trường). Hỗ trợ chạy lệnh nền (`run_in_background` tới 2 giờ, tự động chuyển lệnh quá timeout vào `.background/`).
  - **Lưu trữ bền vững:** Thư mục `/workspace` gắn với volume riêng.
- **Quan sát trực tiếp & Tiếp quản điều khiển (Human Takeover):**
  - Panel cạnh hội thoại gồm 2 tab: **Screen** (stream màn hình trình duyệt qua WebSocket) và **Terminal** (stream shell trực tiếp).
  - Khi gặp màn hình đăng nhập, 2FA hoặc CAPTCHA/anti-bot check, Bot **không tự giải/vượt rào** mà gọi yêu cầu hỗ trợ (`computer.help_requested`). Người dùng bấm **Take control**, thao tác xong trả quyền (`computer.control_released`). Trong lúc người đang điều khiển, mọi lệnh từ Bot bị từ chối chứ không xếp hàng chờ.
- **Lọc kết nối đầu ra (Egress Network Policy):** Mọi truy cập trình duyệt và shell đi qua proxy lọc theo 4 chế độ (`allow_all`, `defaults_plus_allowlist`, `allowlist_only`, `deny_all`). Địa chỉ cloud metadata luôn bị chặn trong mọi chế độ.
- **Token riêng theo container:** Mỗi máy tính cá nhân nhận token riêng dẫn xuất qua `HMAC-SHA256`, không bao giờ cầm token gốc của toàn hệ thống.
- **Thư mục trên máy thật (Folders on this computer - chỉ OpenBot Desktop):** Người dùng chủ động chọn từng thư mục qua hộp thoại native (mặc định chỉ đọc); mọi lệnh sửa tệp hoặc chạy shell tại đó đều bật hộp thoại xác nhận riêng của Desktop và tự động thu hồi quyền khi đóng ứng dụng.

### 4.9. Phê Duyệt (Approvals) & Ranh Giới Chính Sách (Cedar Policy)
- **Thứ tự ưu tiên quyết định phê duyệt (từ cao xuống thấp):**
  1. **Loại hành động nhạy cảm** (6 nhóm: *Thanh toán/chuyển tiền*, *Đổi mật khẩu/2FA/bảo mật*, *Xóa/lưu trữ*, *Gửi cho người khác*, *Chia sẻ*, *Đăng tải/xuất bản*).
  2. **Các quy tắc (Rules):** Luật cá nhân, luật của Admin và quyền tạm thời cho hội thoại hiện tại (nghiêm ngặt nhất luôn thắng).
  3. **Auto-review** (khi bật).
  4. **Cài đặt Ask before:** *Risky changes* (mặc định) hoặc *Every change*.
- **Hai chế độ phê duyệt (Approval Mode):**
  - **Manual:** Luôn dừng hỏi người dùng bằng thẻ.
  - **Auto:** Lớp kiểm tra an toàn tự động (safety check) duyệt các hành động gửi/đăng/sửa thông thường và giữ lại thao tác rủi ro. Sau 3 lần giữ lại liên tiếp hoặc 20 lần/hội thoại sẽ tự chuyển về hỏi người dùng. (Mặc định tắt trên gói Enterprise cho tới khi Admin bật).
- **Quyền chi tiết từng hành động (Tool Permissions):** Mỗi hành động trên mỗi app có 4 mức: `Always allow`, `Needs approval`, `Always ask` (chỉ Allow once / Deny), `Blocked`.
- **Ngoại lệ hợp lý (Không làm phiền vô ích):**
  - Hành động **chỉ đọc (Read-only)** không bao giờ hỏi (kể cả lệnh `ls`, `cat`, `grep`, `git status`...).
  - Tài nguyên do chính Bot **mới tạo trong hội thoại hiện tại** (bản nháp, file mới...) được phép tự chỉnh sửa/xóa trong cùng hội thoại mà không hỏi lại.
- **Kiểm soát hành động qua thẻ trực quan:** Hiển thị rõ bằng ngôn ngữ tự nhiên (người nhận, tiêu đề, nội dung, câu lệnh, không hiển thị JSON thô). Tùy chọn trả lời: `Allow once`, `Allow for this conversation`, `Always allow for this Bot`, `Deny`.
- **Thẩm quyền đóng hành động của Admin:** Có thể chuyển bất kỳ nhóm nhạy cảm nào thành **Ask every time** hoặc **Members do it themselves** (người dùng tự làm trên màn hình).
- **Động cơ chính sách Cedar (Fail-Closed):**
  - Quản trị viên viết luật `forbid` / `permit` bằng ngôn ngữ **Cedar**, kiểm tra strict schema ngay khi lưu.
  - Luật kiểm tra được ngữ cảnh đầy đủ: `tool.name`, `intent`, `bot.id`, `actor.id`, `page.url`, `page.host`, `element.*`, `key`, `command`, `file.*`, `mcp.*`, `app.*`, `window.*`, `delivery`, `run.*`, và **`initiator.*`** (giúp chặn Routine chạy tự động làm những việc vốn chỉ cho phép khi có người trực tiếp yêu cầu).
  - `forbid` luôn đánh giá trước `permit`; thiếu policy hoặc lỗi đánh giá đều mặc định **từ chối (fail closed)**.
  - Tương thích ngược với các luật **CEL** cũ, hỗ trợ chế độ **Dry-run** và trang giả lập **What-if** (`/admin/what-if`).

### 4.10. Nhật Ký Hoạt Động (Activity) & Kiểm Toán (Audit Trail)
- **Ghi nhận bắt buộc trước khi thực thi:** Mọi lời gọi trình duyệt/tệp/MCP đều qua gateway theo thứ tự: phân giải mục tiêu -> đánh giá chính sách -> **ghi audit row** -> mới gọi thực thi (và ghi thêm row nếu thất bại).
- **Truy vết nguồn gốc khởi phát (`initiator_kind`):** Phân biệt rõ hành động do `person` (người đang ngồi chat), `routine`, `responsibility` (goal), `memory`, `handoff` (Bot khác giao), `deployment`, `directory` (`scim`) hay `unknown`. Có bộ lọc **"Nobody watching"** để kiểm tra tất cả việc Bot tự làm lúc vắng người.
- **Truy vết phương thức xác thực (`credential_kind`):** Ghi rõ thao tác đến từ `session` (trình duyệt), `api-key` hay `app-token` (Desktop/Mobile/CLI).
- **Tìm kiếm & Xuất báo cáo:** Lọc và tìm kiếm toàn văn phía server; xuất CSV chuẩn RFC 4180 (tối đa 5.000 dòng/lần, báo cờ cắt bớt `OpenBot-Export-Truncated`), tự thêm dấu `'` chống chèn công thức bảng tính (formula injection) và tự ghi audit sự kiện `audit.exported`.

### 4.11. Giao Tiếp Đa Bot (Multi-Bot Handoff) & Hỏi Người Dùng
- **Bàn giao có cấu trúc (`message_bot`):** Dựa trên grant `bot`, tham số có kiểu rõ ràng (nhiệm vụ, ràng buộc, tiêu chí hoàn thành) thay vì văn bản tự do.
- **An toàn & Bền vững:** Do server quyết định danh tính đích (theo roster người gọi được phép xem), nơi nhận câu trả lời và độ sâu chuỗi gọi (chống lặp vô hạn qua `BOT_HANDOFF_MAX_DEPTH` và `BOT_HANDOFF_MAX_PER_RUN`). Bàn giao chạy qua hàng đợi bền vững `work_items`, kết quả trả về hiển thị trực tiếp dưới tên/avatar của Bot được hỏi. Nếu lỗi quá số lần thử, Bot gốc chủ động báo lại người dùng.
- **Hỏi người dùng (`ask_person`):** Luôn được cung cấp cho mọi Bot (kể cả khi không được phép gọi Bot khác) để Bot dừng lại hỏi phán đoán của con người thay vì đoán mò.

### 4.12. Kho Bí Mật (Vault) & Tích Hợp 1Password
- **Mã hóa & Không lộ bí mật:** Lưu trữ mật khẩu web và khóa API bằng `KEY_ENCRYPTION_KEY` (AES base64 32-byte). API không bao giờ trả lại plaintext. Khi Bot cần đăng nhập web, OpenBot tự điền trực tiếp vào trang mà Bot không hề thấy giá trị (log chỉ ghi đã yêu cầu mật khẩu và độ dài ký tự).
- **Tích hợp 1Password (tùy chọn trên OpenBot Desktop macOS Apple silicon):** Bật qua `OPENBOT_DESKTOP_ONEPASSWORD=1`, sử dụng 1Password SDK cục bộ, chỉ lọc đúng trang web khớp tên miền, bắt buộc người dùng xác nhận từng lần điền và **không bao giờ lưu lại mật khẩu**.

### 4.13. Components (Generative UI) & Artifacts
- **Components thay vì chỉ trả lời bằng chữ:**
  - **Compiled React components** trong `app/src/components/gallery/`.
  - **Sandboxed components** tự soạn thảo và xuất bản ngay trong **`/admin/playground`** mà không cần deploy lại.
  - Mọi lời gọi component đều được kiểm tra quyền tồn tại, trạng thái xuất bản và quyền dữ liệu (`botActivity`, `recentRefusals`, v.v.).
- **Artifacts:** Lưu trữ sản phẩm đầu ra (tài liệu, báo cáo, trang HTML, deck...) trên kho S3 có bật **versioning**, hỗ trợ trang quản lý `/artifacts`, chia sẻ, bình luận và theo dõi người đang xem trực tiếp.

### 4.14. Hệ Sinh Thái Agent (BYOA / AG-UI) & Model Gateway
- **15 thư mục Agent Framework đi kèm sẵn:** `agent-adk` (Google ADK), `agent-ag2` (AG2), `agent-agno` (Agno), `agent-antigravity`, `agent-claude-sdk` (Anthropic Claude Agent SDK), `agent-crewai` (CrewAI), `agent-langgraph-agui`, `agent-langgraph-ts`, `agent-langroid`, `agent-llamaindex` (LlamaIndex), `agent-mastra` (Mastra), `agent-microsoft` (Microsoft Agent Framework), `agent-pydantic-ai` (Pydantic AI), `agent-strands` (AWS Strands), `agent-strands-harness`.
- **Kết nối agent ngoài (Bring Your Own Agent):** Bất kỳ endpoint nào hỗ trợ AG-UI (trên Amazon Bedrock AgentCore, Claude Managed Agents, Google Agent Platform, LangSmith, Microsoft Foundry...) đều có thể đăng ký làm Bot. Kiểm soát chặt SSRF (chỉ cho phép địa chỉ nội bộ nếu liệt kê tường minh trong `AGENT_ENDPOINT_ALLOWED_HOSTS`), header xác thực lưu dạng write-only.
- **Đàm phán năng lực (`GET <endpoint>/capabilities`):** Agent có thể khai báo hỗ trợ `openbot.runGuidance`, `openbot.contextWindow`, `openbot.deferredTools`, `openbot.toolsOff` và `openbot.modelGateway`.
- **Model Gateway & Tự động nén ngữ cảnh:** Cho phép agent kết nối bên ngoài chạy trực tiếp bằng model của tổ chức thông qua token tạm thời ngắn hạn (`~10 phút`, hỗ trợ refresh). Gateway tự động nén/tóm tắt lịch sử hội thoại (**compaction**) khi tiệm cận giới hạn context window của model, xử lý retry/reconnect và chuyển model dự phòng khi quá tải.

### 4.15. Đa Nền Tảng & Hệ Thống Thiết Kế
- **Web App (`app/`):** React 19, Vite, Tailwind 4, shadcn/Base UI, Hugeicons, Motion.
- **Desktop App (`desktop/`):** Tauri (macOS Apple silicon/Intel & Windows x64), tự đóng gói frontend + điều khiển backend Docker cục bộ, hỗ trợ cập nhật tự động, đăng nhập model OAuth (xAI/Cloudflare), nhận dạng giọng nói local và truy cập thư mục cục bộ.
- **Mobile App (`mobile/`):** Expo SDK 58 (React Native, Expo Router, iOS & Android), hỗ trợ Push Notification (APNs/FCM), EAS Update (gồm cập nhật khẩn cấp), tập trung vào 3 trụ cột: **Bot screens, Conversations, Routines** và **Shared Conversations**.
- **Kênh chat doanh nghiệp:** Tích hợp **Slack**, **Microsoft Teams**, Email và SMS để giao tiếp và duyệt thẻ trực tiếp.
- **Design System thống nhất (`@openbot/tokens`):** Một bộ token màu duy nhất (dựa trên tinh thần trung tính sắc nét kiểu Linear với điểm nhấn indigo `#5e6ad2` và light/dark mode đầy đủ), tự động sinh sang CSS, React Native, Tauri và Artifacts. Hỗ trợ tùy biến thương hiệu (`brand.yaml`) và đổi skin theo tài khoản (`openbot`, OpenDuet, OpenDots, OpenFuse).

---

## 5. Xác Thực, Bảo Mật, API & Quản Trị Doanh Nghiệp

- **Định danh & Đăng nhập (Auth):**
  - Hỗ trợ **Google, Microsoft Entra, Okta, Apple** (cấu hình từ môi trường) và **SAML / OIDC** theo tên miền email (đăng ký động ngay khi hệ thống đang chạy tại Admin → Identity providers).
  - Hỗ trợ chế độ ủy quyền đăng nhập qua một OpenBot khác (**Organization Auth Authority**).
  - **SCIM 2.0 Provisioning** (`SCIM_BEARER_TOKEN`): tự động đồng bộ người dùng/nhóm; khi vô hiệu hóa/xóa nhân sự trên directory sẽ lập tức thu hồi session, khóa email, thu hồi mọi connector token và dừng container máy tính của họ.
  - Khóa an toàn `INITIAL_ADMIN_EMAILS` luôn đảm bảo quyền quản trị tối thiểu và không thể bị hạ quyền từ giao diện.
- **Bảo mật khởi động (Fail-safe Startup):** Từ chối khởi động nếu thiếu identity provider mà chưa bật `OPENBOT_SINGLE_USER=true`, hoặc bật single-user trên địa chỉ public internet, hoặc bật `AGENT_COMPUTER_ALLOW_PRIVATE_HOSTS` trong môi trường `production`, hoặc dùng `KEY_ENCRYPTION_KEY` mặc định trong `production`.
- **Cô lập mạng 3 tầng (Docker Compose):**
  - `data` network: PostgreSQL, Object Storage, Server.
  - `control` network: Supervisor (cầm Docker socket), Server.
  - `default` network: Các dịch vụ còn lại và Bot Computers.
  - `server` là điểm giao duy nhất; Bot có shell nhưng **không thể chạm vào database hay Docker socket**.
- **Chuẩn API thống nhất (`/api/v2`):**
  - Mô tả hoàn chỉnh bằng **OpenAPI 3.1** (`api/openapi/`, hơn 55 file đặc tả theo domain) và **AsyncAPI 3.1** cho kênh WebSocket.
  - Lỗi chuẩn **RFC 9457 (`application/problem+json`)**, phân trang bằng `cursor`/`limit`, mọi thao tác ghi hỗ trợ header **`Idempotency-Key`** (chống ghi trùng trong 24 giờ).
  - Xác thực qua Session cookie (Web), **OAuth 2.1 + PKCE** (Desktop/Mobile/App ngoài) và **API Key** (tự động hóa).

---

## 6. Mô Hình Triển Khai, Nâng Cấp & Giám Sát

1. **Laptop cá nhân (Desktop App):** Bộ cài tự chứa cho macOS & Windows, tự quản lý PostgreSQL, container máy tính và CopilotKit Intelligence local (k3d).
2. **Chạy từ mã nguồn (Docker Compose):** `scripts/start.sh` kéo image đã ký số (Cosign) từ `ghcr.io/copilotkit/openbot`, hỗ trợ chạy song song nhiều git worktree trên các dải cổng khác nhau.
3. **Single-Container Image:** Một container duy nhất (`ghcr.io/copilotkit/openbot`) gói gọn App + API + `agent-langgraph-ts` + Chromium (+ tùy chọn `EMBEDDED_POSTGRES=on`). Yêu cầu tối thiểu **2 GB RAM / 1 vCPU / 4 GB disk** (khuyến nghị 4 GB RAM / 2 vCPU).
4. **Kubernetes (Helm Charts):**
   - `openbot-bundle`: Cài trọn bộ OpenBot + CopilotKit Intelligence trên cùng cụm và database.
   - `openbot`: Cài OpenBot kết nối tới Intelligence có sẵn (managed hoặc self-hosted).
   - Hỗ trợ chế độ máy tính **Sandbox** (`agent-sandbox` controller) cho môi trường đa người dùng thực tế.
5. **CopilotKit Management Agent & Managed Upgrades:** Được cài mặc định trên bản Kubernetes có team license (có thể tắt bằng `management.enabled=false`). Chỉ gửi heartbeat metadata mỗi phút qua mTLS (phiên bản, migration, số pod ready — **không gửi hội thoại, tệp, prompt, secrets hay logs**). Hỗ trợ khởi động lại workload, xuất support bundle và nâng cấp tự động trong cửa sổ bảo trì sau khi backup đã xác minh.
6. **Kiểm tra cập nhật & Telemetry:** Tự kiểm tra phiên bản mới từ GitHub hàng ngày (`OPENBOT_UPDATE_CHECK=off` để tắt). Báo cáo lỗi và usage telemetry đều minh bạch và có thể cấu hình tắt.

---

## 7. Bản Đồ Bề Mặt Chính (Routes) & Ghi Chú Deprecated

| Chức năng | Cho 1 Bot | Cho mọi Bot (Cá nhân) | Cho toàn tổ chức (Admin) |
| --- | --- | --- | --- |
| Conversations | `/channel/:id`, `/bot?agent=<id>` | `/`, `/channel/new` | — |
| Routines | `/bots/:id/routines` | `/routines` | `/admin/proactive` |
| Memory | `/bots/:id/memory` | `/memory` | — |
| Skills | `/bots/:id/skills` | `/skills` | `/admin/skills`, `/admin/learning` |
| Apps | `/bots/:id/apps` | `/connections` | `/admin/plugins`, `/admin/components`, `/admin/playground` |
| Computer | `/bots/:id/computer` | `/settings/computer` | `/admin/computers` |
| Approvals | `/bots/:id/approvals` | `/settings/approvals` | `/admin/approvals`, `/admin/boundaries`, `/admin/what-if` |
| Activity | `/bots/:id/activity` | `/settings/activity` | `/admin/audit` |

Các đường dẫn trọng yếu khác: `/bots`, `/bots/:id/setup`, `/bots/:id/reach`, `/bots/:id/sharing`, `/artifacts`, `/settings`, `/settings/notifications`, `/settings/vault`, `/settings/setup`, `/admin/credentials`, `/admin/people`, `/admin/permissions`, `/admin/identity-providers`, `/admin/providers`.

> **Ghi chú thành phần đã ngừng phát triển (Deprecated):**  
> Từ ngày **08/12/2026**, tiện ích mở rộng trình duyệt **OpenBot Recorder (`extension/`)** để Bot điều khiển trực tiếp trình duyệt cá nhân của người dùng đã chính thức **ngừng phát triển và bị vô hiệu hóa** (các API tương ứng có lịch sunset vào `2027-12-09`). OpenBot chuyển hoàn toàn sang sử dụng trình duyệt tích hợp riêng của Bot và tính năng **Teach a Bot** ngay bên trong cửa sổ OpenBot.
