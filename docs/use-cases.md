Dưới đây là bản mô tả chi tiết **các kịch bản sử dụng thực tế (Workplace Use Cases)** của **Agent-OS** trong công việc hàng ngày, giúp bạn và đội ngũ khai thác tối đa sức mạnh của hệ thống từ góc độ một người dùng thực tế:

---

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                          AGENT-OS: HỆ SINH THÁI TÁC NGHIỆP SỐ                          │
├───────────────────┬───────────────────┬────────────────────────┬───────────────────────┤
│  1. SÁNG TẠO NỘI  │  2. NGHIÊN CỨU &  │ 3. QUẢN LÝ DỰ ÁN &     │ 4. TỰ ĐỘNG HÓA        │
│     DUNG & SÁCH   │     TRI THỨC RAG  │    PHÁT TRIỂN PHẦN MỀM │    VẬN HÀNH KHÔNG     │
│                   │                   │                        │    CẦN GIÁM SÁT       │
├───────────────────┼───────────────────┼────────────────────────┼───────────────────────┤
│ • Không gian Space│ • DocumentHub RAG │ • Bảng Kanban thông    │ • Lập lịch Cron ngầm  │
│ • Canvas song song│ • GraphRAG thực thể   minh đa tầng         │ • Visual DAG Workflow │
│ • Review Cards    │ • Tổng hợp dữ liệu│ • Tự phân rã Epic/Task │ • Gửi tin Slack /     │
│ • Gộp chương tự   │   đa nguồn web/PDF│ • Chạy mã trong Sandbox│   Telegram tự động    │
│   động            │                   │                        │                       │
└───────────────────┴───────────────────┴────────────────────────┴───────────────────────┘
```

---

## USE CASE 1: BIÊN TẬP, VIẾT SÁCH & SÁNG TẠO NỘI DUNG DÀI KỲ (LONG-FORM WRITING STUDIO)

> **Đối tượng phù hợp:** Tác giả sách, Nhà báo, Biên kịch, Content Strategist, Giảng viên biên soạn giáo trình.

### Bài toán thực tế:
Khi viết một cuốn sách hay báo cáo 50–100 trang bằng ChatGPT hoặc Claude thông thường, người dùng thường bị:
1. Trôi mạch câu chuyện do chat quá dài khiến AI quên nhân vật/tình tiết.
2. AI xả một bức tường chữ khổng lồ làm rối khung chat.
3. Không có nơi lưu trữ từng chương có cấu trúc để tra cứu và chỉnh sửa song song.

### Cách người dùng vận hành trên Agent-OS:
1. **Thiết lập Không gian Sáng tác:**
   - Vào [Living Spaces](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/web/src/components/spaces/SpaceWorkspace.tsx), tạo Space mới: `Tieu-Thuyet-SciFi` hoặc `Giao-Trinh-Kinh-Te`.
   - Tạo các trang tài liệu sống (Pages): `00-Ho-So-Nhan-Vat.md`, `01-De-Cuong-Chi-Tiet.md`.
2. **Kích hoạt Chuyên gia Viết lách:**
   - Chọn Agent Profile **`Book-Writer`** trên thanh điều hướng. Agent này đã được nạp linh hồn (Soul), văn phong tiếng Việt mượt mà và bộ công cụ chuyên biệt (đọc/ghi file, truy vấn Space).
3. **Sáng tác với Dual-Pane Workspace (Chat + Canvas song song):**
   - Người dùng gõ ở khung Chat bên trái: *"Dựa vào hồ sơ nhân vật Linh và Hoàng ở trang `00-Ho-So-Nhan-Vat.md`, hãy viết tiếp Chương 14 tập trung vào sự xuất hiện của người phụ nữ bí ẩn bên cửa sổ"*.
   - Agent đọc dữ liệu từ Space, suy luận và gọi công cụ `review_space_page`.
   - **Đột phá UX:** Thay vì in chữ tràn lan trong khung chat, Agent đẩy bản nháp trực tiếp vào **Living Canvas bên phải**.
   - Người dùng vừa đọc bản nháp Chương 14 bên phải, vừa chat phản hồi ở bên trái: *"Đoạn đối thoại ở giữa hơi gượng, hãy làm cho giọng điệu của Linh run rẩy và lo sợ hơn"*.
   - Agent cập nhật ngay tức thì (Revision 2).
4. **Phê duyệt & Lưu trữ an toàn (Human-in-the-loop):**
   - Khi hài lòng, người dùng bấm nút **[✅ Phê duyệt & Lưu]** trên thẻ Review Card. Chương 14 chính thức được lưu vào Space với phiên bản khóa chống ghi đè.
5. **Gộp tác phẩm hoàn chỉnh:**
   - Khi hoàn thành 20 chương, người dùng yêu cầu Agent kích hoạt công cụ `merge_book_chapters` để tự động tổng hợp toàn bộ các file rời thành một bản thảo duy nhất, sạch sẽ và có mục lục rõ ràng.

---

## USE CASE 2: NGHIÊN CỨU THỊ TRƯỜNG & PHÂN TÍCH TÀI LIỆU NỘI BỘ (MARKET INTELLIGENCE & RAG)

> **Đối tượng phù hợp:** Product Manager, Chuyên viên Đầu tư, Phân tích dữ liệu, Trợ lý Giám đốc.

### Bài toán thực tế:
Bạn nhận được 10 file PDF báo cáo tài chính dày hàng trăm trang từ nhiều công ty đối thủ và cần một bản báo cáo so sánh đa chiều kết hợp với tin tức thị trường mới nhất vừa diễn ra trong tuần.

### Cách người dùng vận hành trên Agent-OS:
1. **Nạp Kho Dữ liệu Nguồn (Knowledge Ingestion):**
   - Mở [DocumentHub](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/web/src/components/DocumentHub.tsx), kéo thả 10 file PDF báo cáo vào hệ thống.
   - Hệ thống tự động phân đoạn văn bản (*Chunking*), tính toán Vector Embeddings và xây dựng đồ thị liên kết thực thể (**GraphRAG**).
2. **Nghiên cứu & Đối chiếu Đa nguồn:**
   - Chọn Agent `Researcher` hoặc `Business-Analyst`.
   - Đặt câu hỏi trong [Chat](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/web/src/components/Chat.tsx): *"So sánh biên lợi nhuận gộp của Công ty A và Công ty B trong quý 3 dựa trên các file PDF đã nạp, đồng thời dùng web search tra cứu xem trong 7 ngày qua có sự kiện sáp nhập nào liên quan đến họ không"*.
3. **Hệ thống thực thi phối hợp:**
   - Agent tự động gọi `query_agent_documents` để trích xuất số liệu chính xác từ PDF (có kèm trích dẫn nguồn).
   - Agent tiếp tục gọi `web_search` để lấy thông tin báo chí mới nhất.
   - Kết quả phân tích được tổng hợp thành bảng so sánh SWOT và biểu đồ trực quan, hiển thị trên Canvas bên phải để người dùng kiểm tra trước khi lưu thành báo cáo chính thức.

---

## USE CASE 3: QUẢN TRỊ DỰ ÁN KỸ THUẬT & PHÂN RÃ TỰ ĐỘNG (KANBAN & SOFTWARE SQUAD)

> **Đối tượng phù hợp:** Tech Lead, Project Manager, Developer, Scrum Master.

### Bài toán thực tế:
Khi bắt đầu một dự án mới (ví dụ: *"Xây dựng cổng thanh toán trực tuyến"*), người quản lý thường mất hàng giờ để ngồi phân chia một mục tiêu lớn thành các Sprint, Epic, Feature và từng Task nhỏ cho lập trình viên.

### Cách người dùng vận hành trên Agent-OS:
1. **Khởi tạo Dự án Cấp cao:**
   - Mở [Kanban Board](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/web/src/components/KanbanBoard.tsx), tạo Dự án mới: `Hệ Thống Cổng Thanh Toán Stripe & VietQR`.
2. **Kích hoạt AI Task Decomposer (Phân rã tự động):**
   - Người dùng nhập yêu cầu tổng quát: *"Tích hợp cổng thanh toán có xác thực chữ ký Webhook, cơ chế tự động thử lại khi mạng lỗi, và bảng đối soát doanh thu hàng ngày"*.
   - Bấm nút **[✨ Phân rã tự động bằng AI]**.
   - Agent Architect sẽ tự động phân tích và tạo ra cấu trúc 3 tầng chuẩn mực trên bảng Kanban:
     - **Giai đoạn 1 (Foundation):** Tạo cấu trúc dữ liệu giao dịch, bảo mật API keys.
     - **Giai đoạn 2 (Core Features):** Viết logic Webhook handler, kiểm tra Idempotency key.
     - **Giai đoạn 3 (Testing & Audit):** Viết unit tests, giả lập tấn công replay attack.
3. **Chuyển giao cho AI Developer thực thi:**
   - Người dùng kéo một Task từ cột **To Do** sang **In Progress** và giao cho `Code-Assistant`.
   - Agent truy cập mã nguồn dự án qua tool đọc/ghi file, thực hiện thay đổi, chạy thử nghiệm trong [PTY Terminal / Sandbox](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/src/safety/sandbox.py).
   - Người dùng kiểm tra diff code trực tiếp trên Canvas trước khi nhấn nút xác nhận commit nhánh Git.

---

## USE CASE 4: TỰ ĐỘNG HÓA VẬN HÀNH NGẦM (UNATTENDED AUTONOMOUS PIPELINES)

> **Đối tượng phù hợp:** Trưởng phòng Vận hành (Operations), Marketing Lead, DevOps, Quản trị hệ thống.

### Bài toán thực tế:
Bạn muốn mỗi buổi sáng trước giờ làm việc, hệ thống tự động cào tin tức thị trường, tóm tắt và gửi vào nhóm chat Telegram của ban giám đốc mà **không cần con người phải ngồi trực máy bấm nút**.

### Cách người dùng vận hành trên Agent-OS:
1. **Thiết kế Quy trình Kéo thả trực quan (Visual DAG):**
   - Mở màn hình [Workflows](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/web/src/components/Workflows.tsx).
   - Thiết lập đồ thị xử lý gồm 5 bước:
     ```
     [Node 1: Cron Trigger] (Chạy 07:00 sáng mỗi ngày: "0 7 * * *")
            │
            ▼
     [Node 2: Web Search] (Tìm kiếm: "AI and FinTech breakthrough Vietnam")
            │
            ▼
     [Node 3: LLM Synthesizer] (Tóm lược 5 điểm tin nổi bật dưới 300 từ)
            │
            ▼
     [Node 4: Living Space Writer] (Ghi trang mới vào Space "Daily-Briefings")
            │
            ▼
     [Node 5: Channel Dispatcher] (Bắn nội dung vào Telegram Bot / Slack công ty)
     ```
2. **Kích hoạt Lập lịch Tự động (Cron Scheduling):**
   - Bật nút công tắc **"Kích hoạt lịch biểu"** trên giao diện Workflow.
   - Backend sử dụng APScheduler chạy ngầm như một daemon service.
3. **Hoàn toàn tách biệt không gian tương tác:**
   - Quy trình này chạy ngầm độc lập, **không làm tràn tin rác hay làm gián đoạn lịch sử chat** cá nhân của người dùng trên Web. Khi thức dậy lúc 7:30 sáng, bạn đã nhận được bản tin tóm tắt trên điện thoại.

---

## USE CASE 5: TRỢ LÝ ĐIỀU HÀNH DI ĐỘNG & DUYỆT TÁC VỤ TỪ XA (CROSS-CHANNEL MOBILE COMPANION)

> **Đối tượng phù hợp:** CEO, Lãnh đạo doanh nghiệp thường xuyên đi công tác, không ngồi cố định trước máy tính.

### Bài toán thực tế:
Bạn đang trên đường di chuyển, cần kiểm tra nhanh tiến độ công việc hoặc phê duyệt một tài liệu gấp mà không tiện mở laptop để đăng nhập hệ thống.

### Cách người dùng vận hành trên Agent-OS:
1. **Tương tác qua Telegram / Slack:**
   - Người dùng mở Telegram, nhắn tin cho bot của Agent-OS: *"Báo cáo tóm tắt tình trạng các task đang chạy trên bảng Kanban hôm nay"*.
   - Agent truy vấn cơ sở dữ liệu nội bộ và gửi lại danh sách ngắn gọn các task đang In Progress, các task đang chờ duyệt.
2. **Cơ chế Phê duyệt Tức thì (Remote Human Approval):**
   - Khi Agent viết xong một bản thảo tài liệu quan trọng trong Living Space, một thông báo được gửi về Telegram/Slack kèm bản tóm tắt và 2 nút bấm:
     - `[✅ Phê duyệt & Lưu]`
     - `[❌ Từ chối / Yêu cầu sửa]`
   - Người dùng bấm nút trên điện thoại, backend của Agent-OS tự động cập nhật trạng thái của Space Page tương ứng trên máy chủ.
3. **Đàm thoại Rảnh tay bằng Giọng nói (Voice WebRTC):**
   - Khi đang lái xe, bật chế độ Voice: Bạn nói chuyện bằng giọng nói tự nhiên tiếng Việt, Agent lắng nghe và xử lý. Với các tác vụ tính toán phức tạp, Agent kích hoạt cơ chế `ask_compute` chạy ngầm và tóm tắt lại kết quả bằng âm thanh cho bạn nghe qua tai nghe.

---

## USE CASE 6: XỬ LÝ DỮ LIỆU BẢO MẬT TUYỆT ĐỐI (LOCAL-FIRST CONFIDENTIAL AUDIT)

> **Đối tượng phù hợp:** Pháp chế, Kế toán, Chuyên gia Bảo mật, Doanh nghiệp có quy định cấm gửi dữ liệu nội bộ lên Cloud.

### Bài toán thực tế:
Cần phân tích các hợp đồng thương mại tối mật, bảng lương nhân sự, hoặc mã nguồn phần mềm nhạy cảm nhưng công ty nghiêm cấm đưa dữ liệu lên các nền tảng đám mây công cộng (ChatGPT, Claude web).

### Cách người dùng vận hành trên Agent-OS:
1. **Chuyển đổi Mô hình AI Cục bộ (Local LLM):**
   - Vào [Unified Settings Modal](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/web/src/components/settings/UnifiedSettingsModal.tsx) -> Tab **Models**.
   - Chọn nhà cung cấp **Ollama** hoặc Local vLLM (chạy các model mã nguồn mở như Llama 3, DeepSeek-Coder, Qwen).
2. **Toàn quyền Sở hữu Dữ liệu (100% Data Sovereignty):**
   - Toàn bộ dữ liệu: File PDF, Vector Database, biểu đồ GraphRAG, lịch sử chat đều được lưu trữ trực tiếp trên file [src/memory.db](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/src/memory.db) và thư mục ổ cứng cục bộ của bạn.
   - Cơ chế [File Safety & Sandbox](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/src/safety/file_safety.py) kiểm soát nghiêm ngặt vùng thư mục mà Agent được phép đọc/ghi, ngăn chặn hoàn toàn việc rò rỉ dữ liệu hoặc mã độc chạy ngoài tầm kiểm soát.

---

## TỔNG KẾT: GIÁ TRỊ VƯỢT TRỘI CHO NGƯỜI DÙNG

| Khía Cạnh | Các Ứng Dụng AI Truyền Thống (ChatGPT, Claude...) | Hệ Điều Hành Tác Nhân Agent-OS |
| :--- | :--- | :--- |
| **Không gian làm việc** | Chỉ có 1 khung chat duy nhất, chữ trôi mất dấu. | **Dual-Pane:** Chat bên trái, Canvas tài liệu sống bên phải có phiên bản (Revision). |
| **Vai trò Agent** | Mỗi lần chat phải paste lại Prompt hướng dẫn. | **Workforce Studio:** Quản lý đội ngũ Agent có chuyên môn, bộ nhớ, và công cụ riêng. |
| **Xử lý tài liệu** | Chỉ đọc file thụ động để trả lời câu hỏi ngắn. | **Living Spaces:** Tự động tạo, cấu trúc và hoàn thiện cả bộ tài liệu, sách nhiều chương. |
| **Tự động hóa** | Con người phải ngồi gõ lệnh thủ công từng turn. | **DAG Workflows & Cron:** Lập lịch tự động chạy ngầm lúc nửa đêm hay sáng sớm. |
| **Bảo mật dữ liệu** | Phụ thuộc hoàn toàn vào máy chủ đám mây của nhà cung cấp. | **Local-First:** Toàn quyền kiểm soát mã nguồn, dữ liệu SQLite nằm gọn trên máy cá nhân. |