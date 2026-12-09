# SỔ TAY TOÀN TẬP VẬN HÀNH TEAM WORKSPACE TRÊN AGENT-OS
## (Multi-Agent War Room, Chief of Staff Paradigm & 14 Kịch Bản Thực Chiến Doanh Nghiệp)

> **Mã tài liệu:** `DOC-USERGUIDE-TEAM-WORKSPACE-2026`  
> **Dự án:** Agent-OS Core — Collaborative Multi-Agent Platform  
> **Kiến trúc tham chiếu:** xAI Grok Bot (Chief of Staff & Swarm) + Guaca  
> **Đối tượng sử dụng:** Toàn bộ người dùng cuối, Trưởng phòng ban, Kỹ sư phần mềm, Chuyên viên nghiệp vụ  
> **Ngày ban hành:** 26/10/2026  

---

## MỤC LỤC
1. [Tổng Quan: Kiến Trúc Team Workspace Đột Phá](#1-tổng-quan-kiến-trúc-team-workspace-đột-phá)
2. [Hướng Dẫn Thao Tác Cơ Bản Từ A Đến Z](#2-hướng-dẫn-thao-tác-cơ-bản-từ-a-đến-z)
3. [Bộ 14 Kịch Bản Thực Chiến Doanh Nghiệp (Enterprise Use Cases)](#3-bộ-14-kịch-bản-thực-chiến-doanh-nghiệp-enterprise-use-cases)
   - [Nhóm I: Kỹ Thuật, Sản Phẩm & Sáng Tạo Nội Dung](#nhóm-i-kỹ-thuật-sản-phẩm--sáng-tạo-nội-dung)
     - [Use Case 1: Phát Triển & Tích Hợp Tính Năng Toàn Diện (Full-Stack Feature Squad)](#use-case-1-phát-triển--tích-hợp-tính-năng-toàn-diện-full-stack-feature-squad)
     - [Use Case 2: Studio Biên Tập, Viết Sách & Tài Liệu Dài Tập (Book & Content Studio)](#use-case-2-studio-biên-tập-viết-sách--tài-liệu-dài-tập-book--content-studio)
     - [Use Case 3: Tổng Hợp & Nghiên Cứu Chiến Lược Thị Trường (Market Intelligence & Strategy Brain)](#use-case-3-tổng-hợp--nghiên-cứu-chiến-lược-thị-trường-market-intelligence--strategy-brain)
     - [Use Case 4: Rà Soát Bảo Mật & Tối Ưu Hóa Mã Nguồn (Security Audit & Refactoring Squad)](#use-case-4-rà-soát-bảo-mật--tối-ưu-hóa-mã-nguồn-security-audit--refactoring-squad)
     - [Use Case 5: Chiến Dịch Marketing & Ra Mắt Sản Phẩm Mới (Growth & Launch Blitz)](#use-case-5-chiến-dịch-marketing--ra-mắt-sản-phẩm-mới-growth--launch-blitz)
     - [Use Case 6: Thiết Kế Giao Diện & Chuyển Đổi Sang Code (Design-to-Code Squad)](#use-case-6-thiết-kế-giao-diện--chuyển-đổi-sang-code-design-to-code-squad)
     - [Use Case 7: Pháp Chế, Thẩm Định Hợp Đồng & Chính Sách (Legal & Compliance Review)](#use-case-7-pháp-chế-thẩm-định-hợp-đồng--chính-sách-legal--compliance-review)
     - [Use Case 8: Phỏng Vấn & Đánh Giá Ứng Viên Cấp Cao (HR Talent Recruitment Cell)](#use-case-8-phỏng-vấn--đánh-giá-ứng-viên-cấp-cao-hr-talent-recruitment-cell)
   - [Nhóm II: Kinh Doanh, Tài Chính, Khách Hàng & Vận Hành](#nhóm-ii-kinh-doanh-tài-chính-khách-hàng--vận-hành)
     - [Use Case 9: Bán Hàng B2B & Phát Triển Thị Trường (B2B Sales & Outbound Squad)](#use-case-9-bán-hàng-b2b--phát-triển-thị-trường-b2b-sales--outbound-squad)
     - [Use Case 10: Tài Chính, Đối Soát Hóa Đơn & Dòng Tiền (Financial Reconciliation & Audit Squad)](#use-case-10-tài-chính-đối-soát-hóa-đơn--dòng-tiền-financial-reconciliation--audit-squad)
     - [Use Case 11: Chăm Sóc Khách Hàng, Chống Rời Bỏ & Up-Sell (Customer Success & Churn Sentinel)](#use-case-11-chăm-sóc-khách-hàng-chống-rời-bỏ--up-sell-customer-success--churn-sentinel)
     - [Use Case 12: Mua Hàng & Đàm Phán Nhà Cung Cấp (Procurement & Vendor Sourcing)](#use-case-12-mua-hàng--đàm-phán-nhà-cung-cấp-procurement--vendor-sourcing)
     - [Use Case 13: Thu Hồi Công Nợ & Quản Lý Nợ Xấu (Credit Risk & Debt Recovery Squad)](#use-case-13-thu-hồi-công-nợ--quản-lý-nợ-xấu-credit-risk--debt-recovery-squad)
     - [Use Case 14: Vận Hành Nội Bộ, IT Helpdesk & Onboarding Nhân Viên (Internal Ops & IT Squad)](#use-case-14-vận-hành-nội-bộ-it-helpdesk--onboarding-nhân-viên-internal-ops--it-squad)
4. [Bảng Ma Trận Tổng Hợp 14 Use Cases](#4-bảng-ma-trận-tổng-hợp-14-use-cases)
5. [Mẹo Vận Hành Chuyên Nghiệp (Pro Tips)](#5-mẹo-vận-hành-chuyên-nghiệp-pro-tips)

---

## 1. TỔNG QUAN: KIẾN TRÚC TEAM WORKSPACE ĐỘT PHÁ

Hầu hết các công cụ AI hiện nay (ChatGPT, Claude web) hoạt động theo mô hình **hội thoại 1-1 cô lập**: bạn hỏi một câu, AI trả lời một tràng chữ dài, bạn tự đi copy/paste kết quả, tự sửa lỗi, tự gắn kết các phần việc lại với nhau. Khi dự án lớn dần, AI bị trôi ngữ cảnh (context drift), ảo giác và mất kiểm soát.

**Team Workspace trên Agent-OS** thay đổi hoàn toàn cuộc chơi bằng mô hình **"Phòng Tác Chiến Đa Tác Tử" (Multi-Agent War Room)** lấy cảm hứng từ cấu trúc điều hành xAI Grok Bot và Guaca:

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                              NGƯỜI DÙNG (EXECUTIVE SPONSOR)                             │
│                  Đưa ra mục tiêu cấp cao (High-Level Objective)                        │
└───────────────────────────────────────────┬────────────────────────────────────────────┘
                                            │ Giao quyền & Giám sát
                                            ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                        CHIEF OF STAFF (TỔNG QUẢN HERMES)                               │
│  • Tiếp nhận mục tiêu, phân tích phạm vi & lập kế hoạch tổng thể                       │
│  • Tự động tạo tài liệu đặc tả kỹ thuật: `specs.md`                                    │
│  • Phân rã công việc thành các đầu việc nhỏ: `todos.json`                              │
│  • Điều phối qua A2A Message Bus & Giao việc đích danh cho Specialist qua `@mention`    │
└───────────────────────┬────────────────────────────────────────┬───────────────────────┘
                        │                                        │
           A2A Direct   ▼                           A2A Direct   ▼
┌──────────────────────────────────────┐   ┌─────────────────────────────────────────────┐
│    SENIOR DEVELOPER / SPECIALIST     │   │         QA & SECURITY REVIEWER              │
│ • Viết code, logic, nội dung         │   │ • Độc lập audit code, review ngữ nghĩa      │
│ • Thực thi trong 3-Zone Sandbox      │   │ • Chạy kiểm thử tự động                     │
│ • Xuất bản GitHub-style `diff.patch` │   │ • Xuất bản báo cáo đánh giá `summary.md`    │
└──────────────────┬───────────────────┘   └─────────────────────┬───────────────────────┘
                   │                                             │
                   └──────────────────────┬──────────────────────┘
                                          ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                                 DUAL-PANE WAR ROOM                                     │
│  [Cột Trái: Luồng Chat Điều Phối & A2A]    │  [Cột Phải: Live War Room Canvas]         │
│  • Tin nhắn hội thoại thời gian thực (SSE) │  • 📑 Specs (`specs.md`)                  │
│  • Avatar nhận diện từng Bot chuyên gia   │  • 🔍 Diff (`diff.patch` trực quan)       │
│  • Steering Chips (Pause / Resume / Steer) │  • 📋 Todos (Kanban trạng thái việc)      │
│  • Thẻ phê duyệt an toàn (Human-in-Loop)   │  • 🛡️ QA Audit (`summary.md`) & Git Status│
└────────────────────────────────────────────────────────────────────────────────────────┘
```

### Các trụ cột cốt lõi tạo nên sự khác biệt:
1. **Chief of Staff (CoS):** Đóng vai trò Giám đốc Dự án. Bạn không cần tự tay micro-manage từng bot; CoS tiếp nhận mục tiêu, tự viết `specs.md`, tự giao việc và tự thúc ép tiến độ.
2. **A2A (Agent-to-Agent) Event Bus:** Các Agent trao đổi ngang hàng với nhau qua giao thức Envelope tiêu chuẩn (`sender_id`, `recipient_id`, `correlation_id`).
3. **Dual-Pane War Room Canvas:** Cột trái là luồng chat; Cột phải là Canvas thời gian thực hiển thị `specs.md`, `diff.patch`, `todos.json`, và `summary.md`. Không còn tình trạng "tường chữ" tràn ngập khung chat.
4. **Không gian cô lập 3-Zone Workspace:** Toàn bộ công việc diễn ra trong `workspaces/{crew_id}/` chia thành:
   - `repo/`: Mã nguồn hoặc tài liệu gốc được sao chép/clone an toàn.
   - `shared/`: Không gian trao đổi trung gian giữa các agent.
   - `artifacts/`: Nơi xuất bản sản phẩm cuối cùng (`specs.md`, `diff.patch`, `summary.md`).
5. **Human-in-the-Loop Action Approvals:** Bất kỳ thao tác rủi ro cao nào (ghi đè file gốc, commit Git, gọi API tài chính bên ngoài) đều dừng lại và hiển thị thẻ yêu cầu bạn phê duyệt bằng 1 click.

---

## 2. HƯỚNG DẪN THAO TÁC CƠ BẢN TỪ A ĐẾN Z

### Bước 1: Khởi động hệ thống
Mở 2 cửa sổ terminal trên máy tính:

* **Terminal 1 (Backend FastAPI - Cổng 8050):**
  ```bash
  cd /Users/dmhoang/.gemini/antigravity/scratch/agent-os
  ./venv/bin/python -m uvicorn src.api.main:app --host 127.0.0.1 --port 8050 --reload
  ```
* **Terminal 2 (Frontend React/Vite - Cổng 5020):**
  ```bash
  cd /Users/dmhoang/.gemini/antigravity/scratch/agent-os/web
  npm run dev
  ```
* Mở trình duyệt tại: `http://localhost:5020`

---

### Bước 2: Truy cập Team Workspace, Quản Lý Đội Ngũ (Crew) & Mục Tiêu (Goal)
1. Tại thanh Sidebar chính bên trái màn hình, nhấn vào mục **"Team Workspace"** (biểu tượng nhóm người `Users`).
2. Giao diện War Room mở ra. Ở góc trên cùng bên trái:
   - **Dropdown chọn Đội ngũ:** Hiển thị squad hiện tại (VD: `Core Architecture Squad`). Rê chuột vào tên hiển thị icon bút chì ✏️ cho phép **Đổi tên trực tiếp tại chỗ (Inline Edit)**. Nhấn `Enter` hoặc click ra ngoài để lưu, nhấn `Esc` để hủy.
   - **Nút "+ Tạo mới":** Duy nhất 1 nút bấm tinh tế trên thanh điều khiển chính (Top HUD) để khởi tạo Đội ngũ mới, không làm rối menu dropdown.
   - **Dropdown chọn Mục tiêu:** Cho phép chuyển đổi linh hoạt giữa các Executive Goal độc lập. Tương tự Đội ngũ, bạn có thể click icon ✏️ cạnh tên mục tiêu hoặc trong danh sách để **Đổi tên Mục tiêu tại chỗ**.
   - **Huy hiệu Chief of Staff:** Hiển thị Avatar màu tím `CoS` cùng trạng thái **"A2A LIVE BUS"** (chấm xanh phát sáng báo hiệu bus tin nhắn đang hoạt động).

---

### Bước 3: Ra lệnh Mục Tiêu Cấp Cao (Executive Goal)
Ở khung chat phía dưới bên trái, bạn nhập mục tiêu dự án của mình dưới dạng một yêu cầu tổng thể (Prompt mẫu):

> *"Tôi muốn xây dựng tính năng Xác thực Hai Lớp (2FA) qua mã OTP gửi về Email. Yêu cầu có thời hạn mã 5 phút, cơ chế chống brute-force giới hạn 3 lần thử sai, và giao diện nhập mã 6 số tự động nhảy ô."*

Nhấn **Gửi** (Enter).

---

### Bước 4: Quan sát Tổng Quản (CoS) Điều Phối Tự Động
Ngay khi bạn gửi lệnh:
1. **CoS tiếp nhận và phản hồi:** Chief of Staff sẽ gửi tin nhắn chào mừng, tóm tắt lại mục tiêu và bắt đầu phân rã nhiệm vụ.
2. **Tự động sinh Specs:** Ở cột Canvas bên phải, tab **Specs** (`specs.md`) lập tức xuất hiện nội dung tài liệu thiết kế kiến trúc, cấu trúc API, và tiêu chí nghiệm thu (Acceptance Criteria).
3. **Tự động sinh Todos:** Tab **Todos** liệt kê danh sách các task được phân bổ:
   - Task 1: Backend Dev tạo database table lưu mã OTP & logic cooldown.
   - Task 2: Backend Dev viết REST API `/api/v2fa/send-otp` và `/api/v2fa/verify-otp`.
   - Task 3: Frontend Dev tạo component `OtpInputModal.tsx`.
   - Task 4: QA Engineer viết test cases bảo mật (SQL Injection, Rate limit, OTP hết hạn).

---

### Bước 5: Specialist Thực Thi & Xuất Bản Diff Patch
1. CoS gọi đích danh Senior Developer thông qua A2A message: `@backend-dev hãy bắt tay vào Task 1 & 2 theo specs.md`.
2. Bot `backend-dev` phản hồi trong luồng chat và bắt đầu viết code trong vùng cô lập `workspaces/{crew_id}/repo/`.
3. Khi hoàn thành, tab **Diff** (`diff.patch`) ở Canvas bên phải sẽ sáng lên:
   - Bạn nhấp vào tab **Diff** để xem toàn bộ những dòng code mới được thêm vào (màu xanh lá) và code cũ bị sửa (màu đỏ) y hệt như đang xem một GitHub Pull Request.

---

### Bước 6: Đánh Giá Độc Lập Từ QA Reviewer
1. Sau khi Developer hoàn thành, bot `qa-engineer` tự động vào cuộc để chạy audit và kiểm thử.
2. Tab **QA Audit** (`summary.md`) hiển thị:
   - Điểm đánh giá chất lượng mã nguồn.
   - Đánh giá lỗ hổng bảo mật.
   - Số lượng test pass / fail.

---

### Bước 7: Điều Hướng Hội Thoại (Conversational Steering)
Trong lúc team đang làm việc, bạn **hoàn toàn có quyền can thiệp bất kỳ lúc nào** mà không sợ hệ thống bị crash hay nghẽn lệnh:
- **Tạm dừng nhanh:** Nhấp vào nút **[⏸️ Pause]** trên thanh Steering Toolbar. Toàn bộ các agent sẽ dừng lại ngay sau khi hoàn tất lượt hiện tại.
- **Tiếp tục:** Nhấp **[▶️ Resume]** để team tiếp tục luồng công việc.
- **Can thiệp đổi hướng (Steering Input):** Bạn có thể gõ tin nhắn trực tiếp giữa chừng:
  > *"Khoan đã, hãy chuyển từ gửi OTP qua Email sang gửi qua Telegram Bot trước vì team chưa có tài khoản SMTP!"*
  Hệ thống `ConversationalSteeringEngine` sẽ bắt lấy tin nhắn này, gán cờ `intent=STEER`, đánh thức CoS để cập nhật lại `specs.md` và tái phân bổ công việc cho Dev mà không làm gián đoạn hệ thống.

---

### Bước 8: Phê Duyệt An Toàn (Human-in-the-Loop Action Approval)
Khi team muốn thực hiện một tác vụ nhạy cảm (ví dụ: tạo branch mới, commit vào git, hoặc kích hoạt API gửi tin nhắn thật):
- Một thẻ **Action Approval Card** màu cam nổi bật sẽ bật lên ngay giữa luồng chat.
- Thẻ ghi rõ: *Loại hành động*, *Tham số*, và *Tác động dự kiến*.
- Bạn chỉ cần bấm:
  - **[✅ Phê duyệt (Approve)]**: Agent tiếp tục thực hiện hành động.
  - **[❌ Từ chối (Reject)]**: Agent hủy bỏ hành động và hỏi lại chỉ đạo mới từ bạn.

---

## 3. BỘ 14 KỊCH BẢN THỰC CHIẾN DOANH NGHIỆP (ENTERPRISE USE CASES)

### NHÓM I: KỸ THUẬT, SẢN PHẨM & SÁNG TẠO NỘI DUNG

---

### USE CASE 1: PHÁT TRIỂN & TÍCH HỢP TÍNH NĂNG TOÀN DIỆN (FULL-STACK FEATURE SQUAD)

> **Phù hợp với:** CTO, Tech Lead, Full-stack Developer, Nhà sáng lập Startup công nghệ.

```
┌────────────────────────────────────────────────────────────────────────┐
│ Đội ngũ: Core Architecture Squad                                       │
│ • CoS (Hermes): Điều phối & Soạn Specs kiến trúc                       │
│ • Backend Dev: Viết Python FastAPI + SQLite/Postgres                   │
│ • Frontend Dev: Viết React + TailwindCSS Component                     │
│ • QA Engineer: Viết Pytest + Security Audit                            │
└────────────────────────────────────────────────────────────────────────┘
```

#### Mục tiêu thực tế:
Tích hợp cổng thanh toán VietQR động kèm tính năng tự động xác thực Webhook đối soát doanh thu ngân hàng.

#### Câu lệnh khởi tạo (Prompt):
```text
@CoS Hãy triển khai tính năng Thanh toán Tự động qua VietQR Pro:
1. Backend:
   - Tạo bảng `payments` (id, order_id, amount, qr_code_url, status, transaction_id).
   - API `POST /api/v1/payments/create-qr`: Tạo mã VietQR chuẩn NAPAS kèm mã nội dung chuyển khoản duy nhất (VD: DH10928).
   - API `POST /api/v1/payments/webhook`: Nhận biến động số dư từ cổng thanh toán, kiểm tra chữ ký HMAC-SHA256, kiểm tra tính Idempotent (chống cộng tiền 2 lần).
2. Frontend:
   - Tạo Modal `VietQrCheckoutModal.tsx` hiển thị mã QR, đồng hồ đếm ngược 10 phút, và tự động thăm dò (polling) trạng thái thanh toán thành công để hiển thị pháo hoa chúc mừng.
3. QA:
   - Viết test case giả lập gọi Webhook 2 lần cùng một mã giao dịch để kiểm tra khả năng chống lặp tiền.
```

#### Tiến trình tự động diễn ra trên War Room:
1. **CoS** tạo ngay tài liệu `specs.md` định nghĩa schema dữ liệu, chuẩn mã hóa SHA256 và giao diện modal.
2. **Backend Dev** viết logic xử lý Webhook trong `workspaces/{crew_id}/repo/src/api/payment_router.py`.
3. **Frontend Dev** viết component React có hiệu ứng đếm ngược thời gian thực.
4. **QA Engineer** chạy test: phát hiện trường hợp client gửi amount dạng số thực có thể gây sai lệch phần thập phân, gửi tin nhắn A2A nhắc Backend Dev đổi sang kiểu `int` (đơn vị Cent/VNĐ).
5. Bạn kiểm tra tab **Diff** trên Canvas để xem xét toàn bộ code, sau đó nhấn **[Approve Commit]** trên Thẻ Duyệt để ghi nhận code vào nhánh Git.

---

### USE CASE 2: STUDIO BIÊN TẬP, VIẾT SÁCH & TÀI LIỆU DÀI TẬP (BOOK & CONTENT STUDIO)

> **Phù hợp với:** Tác giả sách, Nhà biên kịch, Biên tập viên xuất bản, Giảng viên biên soạn tài liệu môn học.

```
┌────────────────────────────────────────────────────────────────────────┐
│ Đội ngũ: Editorial & Long-Form Book Squad                              │
│ • CoS (Editorial Director): Quản lý dàn ý tổng thể & tiến độ sách       │
│ • Chapter Writer: Chuyên gia chấp bút văn phong cảm xúc               │
│ • Fact & Consistency Checker: Soát xét tính nhất quán của cốt truyện   │
│ • Proofreader & Stylist: Biên tập chính tả & chuẩn hóa ngữ pháp         │
└────────────────────────────────────────────────────────────────────────┘
```

#### Mục tiêu thực tế:
Viết một cuốn sách hướng dẫn thực hành chuyên sâu 10 chương: *"Cẩm Nang Xây Dựng Ứng Dụng Multi-Agent Cho Doanh Nghiệp"*.

#### Câu lệnh khởi tạo (Prompt):
```text
@CoS Chúng ta sẽ cùng nhau viết cuốn sách "Cẩm Nang Xây Dựng Ứng Dụng Multi-Agent Cho Doanh Nghiệp" gồm 10 chương:
- Phong cách: Thực chiến, súc tích, văn phong tiếng Việt tự nhiên và chuyên nghiệp, có ví dụ code minh họa.
- Hãy khởi tạo Đề cương chi tiết (Book Outline) vào Specs.
- Sau khi hoàn thành đề cương, giao cho Chapter Writer viết Chương 1: "Từ Prompt Engineering đến Autonomous Agent: Cuộc cách mạng số của tổ chức".
- Fact Checker phải đối chiếu để đảm bảo các khái niệm Agentic Loop, ReAct, RAG được định nghĩa chính xác.
```

#### Tiến trình tự động diễn ra trên War Room:
1. **CoS** tạo `specs.md` đóng vai trò bản "Tổng Đề Cương" (Master Outline), quy định mục tiêu từng chương, số lượng từ mục tiêu (khoảng 3.000 từ/chương), và đối tượng độc giả.
2. **Chapter Writer** nhận việc qua A2A, viết Chương 1 và đẩy file vào `workspaces/{crew_id}/artifacts/chapter_01.md`.
3. Người dùng đọc bản thảo Chương 1 trên tab **Specs/Artifacts** ở Canvas bên phải.
4. **Fact Checker** đọc bài và gửi tin nhắn phản biện trong chat:
   > *"Ở mục 1.3, tác giả đang nhầm lẫn giữa Vector Database và GraphRAG. Tôi đề xuất bổ sung thêm phần phân biệt đồ thị tri thức để người đọc không bị mơ hồ."*
5. **Chapter Writer** lập tức tiếp thu và cập nhật lại bản nháp. Cuốn sách được viết từng chương độc lập, lưu trữ an toàn, không bao giờ bị mất dữ liệu hay lẫn lộn nhân vật/khái niệm.

---

### USE CASE 3: TỔNG HỢP & NGHIÊN CỨU CHIẾN LƯỢC THỊ TRƯỜNG (MARKET INTELLIGENCE & RESEARCH BRAIN)

> **Phù hợp với:** Giám đốc Chiến lược (CSO), Quản lý Sản phẩm (Product Manager), Chuyên viên Phân tích Đầu tư.

```
┌────────────────────────────────────────────────────────────────────────┐
│ Đội ngũ: Strategic Research & Intelligence Squad                       │
│ • CoS (Research Director): Định hình câu hỏi nghiên cứu cốt lõi        │
│ • Web & Intelligence Scraper: Thu thập dữ liệu báo chí và thị trường    │
│ • Financial & Data Modeler: Phân tích số liệu và mô hình hóa           │
│ • Report Synthesizer: Soạn thảo báo cáo tóm tắt điều hành (Executive)  │
└────────────────────────────────────────────────────────────────────────┘
```

#### Mục tiêu thực tế:
Lập bản báo cáo phân tích cạnh tranh toàn diện về thị trường Giải pháp Chăm sóc Khách hàng Tự động bằng AI (AI Customer Support Agents) tại Đông Nam Á trong năm 2026.

#### Câu lệnh khởi tạo (Prompt):
```text
@CoS Hãy chủ trì nghiên cứu thị trường về mảng AI Customer Support Agents tại khu vực Đông Nam Á (trọng tâm Việt Nam, Singapore, Indonesia):
1. Phân tích 5 đối thủ cạnh tranh lớn nhất (sản phẩm, giá bán, công nghệ nền tảng, điểm yếu bị người dùng phàn nàn).
2. Quy mô thị trường ước tính (TAM, SAM, SOM) và xu hướng tăng trưởng đến 2028.
3. Rủi ro về quy định pháp lý và bảo mật dữ liệu khách hàng (PDPA / Nghị định 13 bảo vệ dữ liệu cá nhân).
4. Đưa ra 3 khoảng trống thị trường (Unmet Needs) để công ty chúng tôi có thể khai thác.
Tổng hợp thành báo cáo hoàn chỉnh có bảng đối chiếu trong Canvas.
```

#### Tiến trình tự động diễn ra trên War Room:
1. **CoS** tạo khung nghiên cứu trong `specs.md` gồm 4 đề mục chuẩn mực.
2. **Web Scraper Bot** tìm kiếm dữ liệu báo cáo từ Gartner, IDC, tin tức TechInAsia và các trang đánh giá phần mềm (G2, Capterra).
3. **Data Modeler** tổng hợp các con số thành bảng so sánh chi phí và tính năng.
4. **Report Synthesizer** xuất bản báo cáo hoàn chỉnh vào `summary.md`. Người dùng có thể xuất file báo cáo ra Markdown hoặc PDF chỉ với 1 click.

---

### USE CASE 4: RÀ SOÁT BẢO MẬT & TỐI ƯU HÓA MÃ NGUỒN (SECURITY AUDIT & REFACTORING SQUAD)

> **Phù hợp với:** Security Lead, DevOps Engineer, Senior Architect bảo trì hệ thống Legacy.

```
┌────────────────────────────────────────────────────────────────────────┐
│ Đội ngũ: Security & Code Hardening Squad                               │
│ • CoS (Lead Auditor): Lập checklist kiểm tra bảo mật OWASP Top 10      │
│ • Security Analyst: Quét lỗ hổng injection, auth bypass, leak key     │
│ • Performance Engineer: Đo đạc thời gian đáp ứng, tối ưu câu truy vấn   │
│ • Refactoring Specialist: Viết bản vá code an toàn                     │
└────────────────────────────────────────────────────────────────────────┘
```

#### Mục tiêu thực tế:
Kiểm tra toàn bộ module xác thực và phân quyền người dùng trong mã nguồn hiện tại, tìm ra các lỗ hổng bảo mật và cung cấp bản vá ngay lập tức.

#### Câu lệnh khởi tạo (Prompt):
```text
@CoS Hãy cùng team thực hiện chiến dịch Security Hardening cho toàn bộ mã nguồn xác thực trong thư mục `src/safety/` và `src/api/auth/`:
1. Quét tìm tất cả các nguy cơ tiềm ẩn: Lỗ hổng SQL Injection, Timing Attack khi so sánh mật khẩu, thiếu xác thực Token JWT, và lộ API Key trong log.
2. Đánh giá tác động theo thang điểm CVSS (Critical, High, Medium, Low).
3. Viết bản vá khắc phục cụ thể cho các lỗi từ mức Medium trở lên.
4. Chạy lại toàn bộ test suite hiện có để cam đoan bản vá không gây lỗi chức năng cũ (Zero Regressions).
```

#### Tiến trình tự động diễn ra trên War Room:
1. **Security Analyst** quét mã nguồn và ghi nhận: Phát hiện hàm so sánh chuỗi token thông thường `if token == db_token` có nguy cơ bị tấn công Timing Attack. Đề xuất chuyển sang dùng hàm `secrets.compare_digest()`.
2. **Refactoring Specialist** sửa code trong vùng cô lập `repo/` và xuất bản bản vá vào tab **Diff**.
3. **QA Auditor** chạy lại test suite, ghi nhận 100% test pass.
4. Thẻ **Action Approval Card** xuất hiện yêu cầu bạn xác nhận: *"Cho phép merge bản vá bảo mật vào nhánh chính?"*. Bạn bấm **[Approve]**, hệ thống tự động hoàn tất quá trình cập nhật mã nguồn một cách an toàn.

---

### USE CASE 5: CHIẾN DỊCH MARKETING & RA MẮT SẢN PHẨM MỚI (GROWTH & LAUNCH BLITZ)

> **Phù hợp với:** CMO, Growth Marketer, Content Lead, Quản lý Truyền thông.

```
┌────────────────────────────────────────────────────────────────────────┐
│ Đội ngũ: Growth & Product Launch Squad                                 │
│ • CoS (Campaign Director): Quản lý ma trận thông điệp & tiến độ        │
│ • Copywriter: Viết bài PR, nội dung Landing Page & Email Drip          │
│ • SEO Strategist: Tối ưu từ khóa tìm kiếm & thẻ meta                   │
│ • Social Media Specialist: Tạo kịch bản bài đăng LinkedIn / Facebook   │
└────────────────────────────────────────────────────────────────────────┘
```

#### Mục tiêu thực tế:
Chuẩn bị trọn bộ tài liệu truyền thông ra mắt phiên bản mới của phần mềm Agent-OS trong vòng 7 ngày.

#### Câu lệnh khởi tạo (Prompt):
```text
@CoS Hãy tổ chức chiến dịch ra mắt phiên bản Agent-OS 2.0 mang tên "The Autonomous Workforce":
1. Copywriter: Soạn thảo nội dung Landing Page với cấu trúc AIDA (Attention, Interest, Desire, Action), nhấn mạnh tính năng Team Workspace và Chief of Staff.
2. SEO Specialist: Chọn ra bộ từ khóa top 10 có lượng tìm kiếm cao về "Multi-agent systems" và viết thẻ tiêu đề (Title), mô tả (Meta Description), alt text ảnh.
3. Social Media Specialist: Lên kế hoạch 5 bài đăng trên LinkedIn và Twitter/X chia theo từng ngày trước ngày Launch.
4. Soạn thảo chuỗi 3 Email giới thiệu (Onboarding Drip Campaign) gửi cho người dùng cũ.
Tất cả nội dung lưu thành các file riêng biệt trong tab Artifacts.
```

#### Tiến trình tự động diễn ra trên War Room:
1. **CoS** phân rã chiến dịch thành 4 nhóm tài liệu tương ứng trên bảng **Todos**.
2. **Copywriter** và **Social Specialist** làm việc song song, liên tục trao đổi qua A2A để đồng bộ câu khẩu hiệu (Slogan) và giọng điệu thương hiệu.
3. Người dùng mở tab **Artifacts** để duyệt qua từng văn bản, góp ý trực tiếp trên khung chat và xuất bản toàn bộ chiến dịch nhanh gấp 10 lần so với quy trình truyền thống.

---

### USE CASE 6: THIẾT KẾ GIAO DIỆN & CHUYỂN ĐỔI SANG CODE (DESIGN-TO-CODE SQUAD)

> **Phù hợp với:** UI/UX Designer, Frontend Developer, Design System Lead.

```
┌────────────────────────────────────────────────────────────────────────┐
│ Đội ngũ: UI/UX & Frontend Implementation Squad                         │
│ • CoS: Quản lý yêu cầu trải nghiệm người dùng & tiêu chuẩn thiết kế   │
│ • UI/UX Architect (Figma Bro): Định nghĩa cấu trúc component & màu sắc │
│ • React/Tailwind Specialist: Viết mã nguồn React sạch, chuẩn TypeScript │
│ • Accessibility (a11y) Reviewer: Kiểm tra độ tương phản, phím tắt      │
└────────────────────────────────────────────────────────────────────────┘
```

#### Mục tiêu thực tế:
Thiết kế và lập trình Component Bảng Điều Khiển Tài Chính (Financial Metrics Dashboard) có chế độ Dark Mode, biểu đồ doanh thu và hỗ trợ điều hướng bằng bàn phím.

#### Câu lệnh khởi tạo (Prompt):
```text
@CoS Hãy thiết kế và chuyển đổi sang mã nguồn component `FinancialMetricsDashboard.tsx`:
1. Thiết kế:
   - 4 Card chỉ số trên cùng: Doanh Thu Hàng Tháng (MRR), Khách Hàng Hoạt Động (DAU), Tỷ Lệ Rời Bỏ (Churn Rate), Lợi Nhuận Ròng.
   - 1 Biểu đồ đường thể hiện doanh thu 12 tháng gần nhất.
   - Bảng danh sách 5 giao dịch lớn nhất gần đây kèm trạng thái (Thành công, Đang xử lý, Thất bại).
2. Lập trình:
   - Dùng React 18, TypeScript, TailwindCSS.
   - Hỗ trợ chuyển đổi mượt mà giữa Dark Mode và Light Mode.
   - Đảm bảo đạt chuẩn WCAG 2.1 AA (độ tương phản chữ, hỗ trợ phím Tab và nhãn ARIA cho màn hình đọc).
```

#### Tiến trình tự động diễn ra trên War Room:
1. **UI/UX Architect** phác thảo cấu trúc thành phần và mã màu Tailwind vào `specs.md`.
2. **React Specialist** viết component đầy đủ vào `web/src/components/FinancialMetricsDashboard.tsx`.
3. **Accessibility Reviewer** kiểm tra: nhắc nhở bổ sung thuộc tính `aria-label` cho các nút bấm chuyển tháng trên biểu đồ.
4. Toàn bộ code xuất hiện trên tab **Diff**, người dùng có thể xem trước và tích hợp vào dự án ngay tức khắc.

---

### USE CASE 7: PHÁP CHẾ, THẨM ĐỊNH HỢP ĐỒNG & CHÍNH SÁCH DOANH NGHIỆP (LEGAL & COMPLIANCE REVIEW)

> **Phù hợp với:** Luật sư Doanh nghiệp, Chuyên viên Pháp chế & Tuân thủ, Giám đốc Điều hành.

```
┌────────────────────────────────────────────────────────────────────────┐
│ Đội ngũ: Enterprise Legal & Compliance Squad                           │
│ • CoS (Legal Director): Phân tích bối cảnh pháp lý & mục tiêu đàm phán │
│ • Contract Analyst: Rà soát từng điều khoản hợp đồng (NDA/SLA/MSA)     │
│ • Risk & Compliance Officer: Đánh giá rủi ro chế tài và bồi thường     │
│ • Redline Drafter: Soạn thảo văn bản sửa đổi (Redline Markup)          │
└────────────────────────────────────────────────────────────────────────┘
```

#### Mục tiêu thực tế:
Thẩm định dự thảo Thỏa thuận Bảo mật Thông tin (NDA) và Thỏa thuận Xử lý Dữ liệu (DPA) do một đối tác nước ngoài gửi tới trước khi ký kết.

#### Câu lệnh khởi tạo (Prompt):
```text
@CoS Hãy chủ trì thẩm định file hợp đồng đối tác vừa gửi:
1. Rà soát kỹ các điều khoản về: Trách nhiệm bồi thường thiệt hại (Liability Cap), Thẩm quyền tài phán khi có tranh chấp (Governing Law & Jurisdiction), và Thời hạn bảo mật thông tin.
2. Cảnh báo những điều khoản bất lợi vượt mức thông lệ thị trường (ví dụ: bồi thường không giới hạn hoặc nghĩa vụ chứng minh quá nặng).
3. Đề xuất phương án sửa đổi chi tiết (Redline) từng câu từ để bảo vệ tối đa lợi ích của công ty chúng tôi.
4. Tổng hợp thành Bảng Ý Kiến Pháp Lý (Legal Opinion Memo) tóm tắt các điểm cần đàm phán lại.
```

#### Tiến trình tự động diễn ra trên War Room:
1. **CoS** tạo bảng ma trận đánh giá rủi ro trong `specs.md`.
2. **Contract Analyst** và **Risk Officer** mổ xẻ từng điều khoản: chỉ ra Điều 8.2 yêu cầu bồi thường thiệt hại gián tiếp (consequential damages) là cực kỳ nguy hiểm.
3. **Redline Drafter** xuất bản bản sửa đổi đối chiếu song song: Điều khoản gốc vs. Điều khoản đề xuất thay thế.
4. Giám đốc chỉ cần cầm bảng báo cáo này để bước vào bàn đàm phán với đối tác với tâm thế hoàn toàn chủ động.

---

### USE CASE 8: PHỎNG VẤN & ĐÁNH GIÁ ỨNG VIÊN CẤP CAO (HR TALENT RECRUITMENT CELL)

> **Phù hợp với:** Trưởng phòng Nhân sự (HRD), Hiring Manager, Trưởng bộ phận chuyên môn.

```
┌────────────────────────────────────────────────────────────────────────┐
│ Đội ngũ: Talent Acquisition & Assessment Squad                         │
│ • CoS (HR Lead): Quản lý tiêu chuẩn khung năng lực (Competency Model)  │
│ • Technical Assessor: Thiết kế bài test kỹ thuật và câu hỏi tình huống  │
│ • Culture-Fit Evaluator: Đánh giá độ hòa hợp văn hóa và kỹ năng mềm    │
│ • Interview Script Writer: Soạn bộ câu hỏi phỏng vấn chuẩn hóa         │
└────────────────────────────────────────────────────────────────────────┘
```

#### Mục tiêu thực tế:
Xây dựng quy trình tuyển dụng và bộ câu hỏi phỏng vấn chuẩn hóa cho vị trí **Trưởng Nhóm Kiến Trúc Hệ Thống (Staff Software Architect)**.

#### Câu lệnh khởi tạo (Prompt):
```text
@CoS Hãy thiết kế trọn bộ tài liệu tuyển dụng cho vị trí Staff Software Architect:
1. Bảng Mô Tả Công Việc (JD) chuẩn hóa: Yêu cầu chuyên môn, trách nhiệm chính, chế độ đãi ngộ hấp dẫn.
2. Bộ Tiêu Chí Chấm Điểm (Scoring Rubric) từ 1 đến 5 điểm cho 4 khía cạnh: Kiến trúc phân tán, Tối ưu chi phí Cloud, Khả năng lãnh đạo kỹ thuật, và Giao tiếp đa văn hóa.
3. Kịch bản 10 câu hỏi phỏng vấn chuyên sâu kèm câu trả lời mẫu kỳ vọng (Good vs. Great Answer).
4. Một bài toán tình huống thực tế (Take-Home System Design Challenge) yêu cầu ứng viên giải quyết bài toán tải 500.000 request/giây.
```

#### Tiến trình tự động diễn ra trên War Room:
1. **CoS** thiết lập khung tiêu chuẩn năng lực trong `specs.md`.
2. **Technical Assessor** thiết kế bài toán tải và đưa ra barem chấm điểm cụ thể.
3. **Interview Script Writer** hoàn thiện trọn bộ tài liệu trong tab **Artifacts**, sẵn sàng để Hiring Manager sử dụng ngay trong các buổi phỏng vấn tiếp theo.

---

### NHÓM II: KINH DOANH, TÀI CHÍNH, KHÁCH HÀNG & VẬN HÀNH

---

### USE CASE 9: BÁN HÀNG B2B & PHÁT TRIỂN THỊ TRƯỜNG (B2B SALES & OUTBOUND SQUAD)

> **Phù hợp với:** Trưởng phòng Kinh doanh (Head of Sales), Giám đốc GTM, Sales Rep (BDR/SDR), Account Executive.

```
┌────────────────────────────────────────────────────────────────────────┐
│ Đội ngũ: B2B Growth & Outbound Prospecting Squad                       │
│ • CoS (Sales Director): Định hình chân dung khách hàng (ICP) & KPI     │
│ • Prospect Researcher: Thu thập thông tin công ty mục tiêu, Pain Points │
│ • Outbound Pitch Copywriter: Soạn chuỗi Email cá nhân hóa từng đối tượng│
│ • Objection Handler: Lên kịch bản xử lý từ chối & đàm phán giá          │
└────────────────────────────────────────────────────────────────────────┘
```

#### 1. Bài toán thực tế:
Đội sales tốn 60% thời gian hàng ngày để lướt LinkedIn, tra cứu website đối tác, rồi copy/paste các email chào hàng rập khuôn, nhàm chán khiến tỷ lệ phản hồi (reply rate) chỉ lẹt đẹt dưới 2%. Khi khách hàng phản hồi *"Giá bên em đắt quá"* hoặc *"Bên anh đang dùng bên khác rồi"*, nhân viên mới thường lúng túng và bỏ cuộc.

#### 2. Câu lệnh khởi tạo (Prompt thực chiến):
```text
@CoS Hãy tổ chức chiến dịch Outbound B2B nhắm vào các Giám Đốc Nhân Sự (CHRO) của 20 doanh nghiệp sản xuất quy mô 200 - 1000 nhân viên tại miền Nam:
1. Mục tiêu: Chào gói giải pháp phần mềm Quản lý Chấm công & Tự động Tính Lương của chúng ta.
2. Prospect Researcher: Phân tích 3 nỗi đau lớn nhất của nhóm này (sai sót chấm ca kíp phức tạp, nhân viên thắc mắc bảng lương gây quá tải HR, rủi ro phạt BHXH).
3. Copywriter: Soạn thảo Chuỗi 3 Email Tiếp cận (Sequence) theo công thức PAS (Problem - Agitate - Solution):
   - Email 1: Đi thẳng vào nỗi đau đau đầu nhất cuối tháng tính lương, đưa ra con số tiết kiệm 15 giờ làm việc/tháng.
   - Email 2 (sau 3 ngày): Gửi tài liệu Case Study của một nhà máy may mặc đã triển khai thành công.
   - Email 3 (sau 7 ngày): Đề xuất cuộc gọi Discovery Call 15 phút không ràng buộc.
4. Objection Handler: Chuẩn bị kịch bản "Bắn đâu trúng đó" cho 4 câu từ chối phổ biến nhất: "Đang dùng Excel ổn", "Chưa có ngân sách", "Phần mềm bên em đắt hơn bên X", "Gửi thông tin anh xem sau".
Toàn bộ chuỗi email và kịch bản lưu vào tab Specs và Artifacts.
```

#### 3. Quy trình tự động trên War Room:
1. **CoS** tạo ngay tài liệu `sales_playbook.md` trong tab **Specs** quy định rõ đối tượng mục tiêu, thông điệp cốt lõi và các mốc thời gian gửi thư.
2. **Prospect Researcher** tìm kiếm các góc tiếp cận thực tế của ngành sản xuất và chuyển tiếp dữ liệu qua A2A cho Copywriter.
3. **Copywriter** soạn thảo từng bức thư có chèn sẵn các thẻ động (`{{Ten_Cong_Ty}}`, `{{So_Luong_Nhan_Su}}`, `{{Ten_Nguoi_Nhan}}`), tuyệt đối không dùng từ ngữ sáo rỗng.
4. **Objection Handler** viết bảng đối thoại phản hồi thông minh, chỉ ra cách xoay chuyển từ thế bị từ chối sang thế đặt câu hỏi gợi mở.
5. **Thẻ Phê Duyệt (Action Approval):** Hệ thống tạo bản nháp thư, **chặn đứng nguy cơ bot tự ý gửi email ra ngoài** cho đến khi Trưởng phòng Kinh doanh xem trước nội dung và bấm **[Approve Email Drafts]**.

---

### USE CASE 10: TÀI CHÍNH, ĐỐI SOÁT HÓA ĐƠN & DÒNG TIỀN (FINANCIAL RECONCILIATION & AUDIT SQUAD)

> **Phù hợp với:** Kế toán Trưởng, Giám đốc Tài chính (CFO), Chuyên viên Kiểm toán Nội bộ, Chủ doanh nghiệp.

```
┌────────────────────────────────────────────────────────────────────────┐
│ Đội ngũ: Enterprise Finance & Cashflow Squad                           │
│ • CoS (Financial Controller): Thiết lập chuẩn đối chiếu & hạn mức quỹ  │
│ • Invoice & Data Parser: Trích xuất số liệu hóa đơn điện tử & sao kê   │
│ • Bank Reconciliation Specialist: So khớp dòng tiền & phát hiện sai lệch│
│ • Tax & Expense Auditor: Cảnh báo chi phí bất thường & rủi ro hóa đơn  │
└────────────────────────────────────────────────────────────────────────┘
```

#### 1. Bài toán thực tế:
Mỗi cuối tháng, kế toán phải mở hàng trăm hóa đơn VAT điện tử (XML/PDF) và đối chiếu thủ công với bảng sao kê ngân hàng hàng nghìn dòng. Chỉ cần lệch một vài trăm nghìn đồng là phải thức trắng đêm dò từng dòng, chưa kể nguy cơ nhận phải hóa đơn của "doanh nghiệp bỏ trốn" dẫn đến bị cơ quan thuế phạt.

#### 2. Câu lệnh khởi tạo (Prompt thực chiến):
```text
@CoS Hãy tiến hành kỳ đối soát tài chính và kiểm tra chi phí Tháng 10/2026:
1. Nạp và phân tích dữ liệu:
   - Dữ liệu hóa đơn đầu vào tại thư mục `shared/invoices_october/`
   - Bảng sao kê tài khoản ngân hàng Vietcombank tại `shared/bank_statement_oct.csv`
2. Bank Reconciliation:
   - Tự động so khớp từng khoản chi trên sao kê với số tiền trên hóa đơn (cho phép dung sai phí chuyển tiền tối đa 11.000đ).
   - Liệt kê riêng danh sách các khoản tiền đã trừ trên ngân hàng nhưng CHƯA CÓ hóa đơn đầu vào hợp lệ.
3. Tax & Expense Auditor:
   - Tra cứu mã số thuế các nhà cung cấp có khoản chi trên 20 triệu đồng để cảnh báo dấu hiệu rủi ro.
   - Phát hiện các khoản chi tiếp khách hoặc công tác phí vượt định mức ngân sách quy định của công ty.
4. Xuất Báo cáo Tóm tắt Điều hành (Financial Memo) có biểu đồ cơ cấu chi phí và bảng đối soát chi tiết vào tab QA Audit.
```

#### 3. Quy trình tự động trên War Room:
1. **Invoice Parser** bóc tách tự động toàn bộ mã số thuế, ngày hóa đơn, tiền trước thuế và tiền thuế VAT.
2. **Bank Reconciler** dùng thuật toán đối soát hai chiều, tự động đánh dấu các giao dịch khớp hoàn hảo (Matched).
3. Các khoản lệch tiền hoặc chưa có chứng từ được đưa vào danh sách **"Cần Giải Trình" (Unreconciled Items)** kèm theo tên người phụ trách chi tiền.
4. **Expense Auditor** xuất bản báo cáo `summary.md` nêu rõ:
   > *"Phát hiện 3 giao dịch mua thiết bị điện tử tổng trị giá 45.000.000đ từ Công ty TNHH Thương mại ABC có dấu hiệu thay đổi địa chỉ kinh doanh bất thường trên cổng thông tin thuế; đề xuất tạm dừng thanh toán đợt 2."*
5. Giám đốc Tài chính xem xét báo cáo tổng hợp, tải file đối soát về máy chỉ trong vòng 5 phút thay vì 3 ngày làm việc thủ công.

---

### USE CASE 11: CHĂM SÓC KHÁCH HÀNG, CHỐNG RỜI BỎ & UP-SELL (CUSTOMER SUCCESS & CHURN SENTINEL)

> **Phù hợp với:** Trưởng phòng CSKH, Giám đốc Trải nghiệm Khách hàng (CXO), Quản lý Tài khoản Khách hàng VIP (Key Account Manager).

```
┌────────────────────────────────────────────────────────────────────────┐
│ Đội ngũ: Customer Retention & VIP Growth Squad                         │
│ • CoS (Head of Customer Success): Giám sát chỉ số sức khỏe tài khoản   │
│ • Churn Risk Sentinel: Nhận diện tín hiệu khách hàng giảm sử dụng/bất an│
│ • Support Ticket Triager: Phân loại khiếu nại, gắn nhãn độ khẩn cấp    │
│ • Account Expansion Strategist: Lên phương án gia hạn & bán thêm (Upsell)│
└────────────────────────────────────────────────────────────────────────┘
```

#### 1. Bài toán thực tế:
Khách hàng doanh nghiệp âm thầm ngừng sử dụng tính năng và chỉ đến khi hợp đồng hết hạn họ mới báo hủy dịch vụ (Churn). Lúc này mọi nỗ lực cứu vãn đều quá muộn. Đồng thời, các khiếu nại nghiêm trọng về hệ thống thường bị lẫn lộn giữa hàng trăm câu hỏi thông thường, gây chậm trễ xử lý cho các khách hàng VIP.

#### 2. Câu lệnh khởi tạo (Prompt thực chiến):
```text
@CoS Hãy triển khai chiến dịch Rà soát Sức Khỏe Khách Hàng (Health-Score Audit) cho 50 tài khoản doanh nghiệp lớn sắp hết hạn hợp đồng trong 60 ngày tới:
1. Churn Risk Sentinel:
   - Dựa trên nhật ký sử dụng hệ thống (tần suất đăng nhập, số lượng tác vụ tạo mới trong 30 ngày qua so với tháng trước), phân loại khách hàng thành 3 nhóm: Xanh (Khỏe), Vàng (Nguy cơ), Đỏ (Rất nguy hiểm).
   - Với nhóm Đỏ: Chỉ rõ nguyên nhân chính (do lỗi kỹ thuật, do nhân sự phụ trách bên khách hàng nghỉ việc, hay do không dùng hết tính năng).
2. Support Ticket Triager:
   - Rà soát các ticket khiếu nại chưa đóng của khách hàng VIP để đề xuất hướng đền bù dịch vụ thỏa đáng.
3. Account Expansion:
   - Với nhóm Xanh đã dùng vượt 80% dung lượng gói: Lập bản đề xuất Nâng Cấp Gói Doanh Nghiệp (Enterprise Tier) kèm ưu đãi gia hạn 2 năm.
Lập báo cáo hành động chi tiết vào tab Todos và Specs.
```

#### 3. Quy trình tự động trên War Room:
1. **CoS** tạo bảng ma trận `account_health_matrix.md` trên Canvas với tiêu chí tính điểm rõ ràng.
2. **Churn Sentinel** gửi cảnh báo A2A:
   > *"Khách hàng Tập đoàn An Phát (Gói Enterprise 120tr/năm) giảm 75% lượng truy cập trong 2 tuần qua ngay sau bản cập nhật v1.4. Nhóm hỗ trợ cần can thiệp gấp!"*
3. **CoS** tự động tạo ngay một Task khẩn cấp trong tab **Todos**: *`Đặt lịch họp trực tiếp với Trưởng phòng IT An Phát để hỗ trợ tối ưu dữ liệu`*.
4. **Expansion Strategist** soạn thảo sẵn hợp đồng phụ lục nâng cấp cho 5 khách hàng nhóm Xanh, ước tính mang lại thêm 350 triệu đồng doanh thu mở rộng (Expansion MRR).

---

### USE CASE 12: MUA HÀNG & ĐÀM PHÁN NHÀ CUNG CẤP (PROCUREMENT & VENDOR SOURCING)

> **Phù hợp với:** Trưởng phòng Mua hàng (Procurement Manager), Chuyên viên Đấu thầu, Quản lý Chuỗi cung ứng (Supply Chain).

```
┌────────────────────────────────────────────────────────────────────────┐
│ Đội ngũ: Strategic Sourcing & Vendor Negotiation Squad                 │
│ • CoS (Procurement Lead): Quản lý tiêu chí mời thầu (RFP) & ngân sách │
│ • Vendor Screener: Thu thập thông tin, năng lực & báo giá 5 nhà cung ứng│
│ • Cost Breakdown Analyst: Mổ xẻ cơ cấu giá thành & phụ phí ẩn           │
│ • Negotiation Strategist: Xây dựng kịch bản đàm phán ép giá tối ưu     │
└────────────────────────────────────────────────────────────────────────┘
```

#### 1. Bài toán thực tế:
Khi công ty cần mua sắm gói thiết bị văn phòng lớn hoặc thuê dịch vụ máy chủ Cloud, các nhà cung cấp gửi về các bản báo giá với định dạng khác nhau, giấu nhiều chi phí ẩn (phí bảo trì, phí nâng cấp, phí phụ tùng). Nhân viên mua hàng khó có thể so sánh chuẩn xác và thiếu luận cứ để ép giá trong các buổi thương lượng.

#### 2. Câu lệnh khởi tạo (Prompt thực chiến):
```text
@CoS Hãy tổ chức thẩm định và so sánh báo giá gói mua sắm 50 máy tính trạm chuyên đồ họa cho dự án mới:
1. Thu thập và chuẩn hóa dữ liệu từ 4 bản báo giá nhà cung cấp (Dell, HP, Lenovo, Asus) đặt tại `shared/rfp_quotes/`.
2. Cost Breakdown Analyst:
   - Chuẩn hóa cấu hình tương đương (CPU, RAM, GPU, Thời hạn bảo hành tận nơi).
   - Tính toán Tổng Chi Phí Sở Hữu trong 3 năm (TCO - Total Cost of Ownership) bao gồm cả phí gia hạn bảo hành năm thứ 2 và thứ 3.
3. Negotiation Strategist:
   - Tìm ra 2 điểm yếu trong báo giá của Nhà cung cấp A (giá máy rẻ nhưng phí bảo hành năm 2 quá đắt) và Nhà cung cấp B (giá cao hơn nhưng chính sách 1 đổi 1 tốt hơn).
   - Soạn sẵn kịch bản 3 vòng đàm phán để đạt mục tiêu giảm thêm ít nhất 8% trên tổng giá trị đơn hàng hoặc yêu cầu tặng thêm 1 năm bảo hành miễn phí.
```

#### 3. Quy trình tự động trên War Room:
1. **Vendor Screener** chuyển đổi toàn bộ 4 file PDF báo giá khác cấu trúc về một bảng so sánh chuẩn hóa (Side-by-side Comparison Matrix) trong tab **Specs**.
2. **Cost Analyst** chỉ ra rằng nhìn thoáng qua hãng A rẻ hơn 50 triệu, nhưng xét chi phí thay thế linh kiện sau 12 tháng thì hãng B mới là lựa chọn tiết kiệm 120 triệu đồng.
3. **Negotiation Strategist** soạn sẵn email đàm phán với ngôn phong sắc bén, dẫn chứng cụ thể giá thị trường để gửi cho từng nhà cung cấp.
4. Đội ngũ mua hàng chỉ cần sử dụng tài liệu này để tự tin bước vào phiên đàm phán giá, tiết kiệm hàng trăm triệu đồng cho ngân sách công ty.

---

### USE CASE 13: THU HỒI CÔNG NỢ & QUẢN LÝ NỢ XẤU (CREDIT RISK & DEBT RECOVERY SQUAD)

> **Phù hợp với:** Bộ phận Thu hồi nợ, Kế toán Công nợ, Ban Pháp chế Doanh nghiệp.

```
┌────────────────────────────────────────────────────────────────────────┐
│ Đội ngũ: Debt Recovery & Credit Guard Squad                            │
│ • CoS (Credit Risk Director): Phân loại độ rủi ro công nợ theo tuổi nợ │
│ • Aging Debt Analyst: Lập biểu đồ theo dõi các khoản nợ quá hạn        │
│ • Friendly Reminder Communicator: Soạn tin nhắn/email nhắc nợ khéo léo │
│ • Legal Escalation Specialist: Soạn thảo công văn cảnh báo pháp lý     │
└────────────────────────────────────────────────────────────────────────┘
```

#### 1. Bài toán thực tế:
Các khoản nợ khó đòi kéo dài từ 30, 60 đến trên 90 ngày. Nếu nhắc nợ quá gắt gao ngay từ đầu sẽ làm mất lòng khách hàng tốt đang gặp khó khăn tạm thời; nhưng nếu nhắc quá nhẹ nhàng hoặc để quên thì đối tác sẽ cố tình chây ì, dẫn đến mất trắng vốn lưu động.

#### 2. Câu lệnh khởi tạo (Prompt thực chiến):
```text
@CoS Hãy phân tích bảng theo dõi công nợ khách hàng quý 3 tại `shared/debt_aging_q3.csv` và triển khai quy trình nhắc nợ chuẩn mực 3 cấp độ:
1. Aging Debt Analyst:
   - Phân loại nợ thành 3 nhóm tuổi nợ: Nhóm 1 (Quá hạn 1 - 15 ngày), Nhóm 2 (Quá hạn 16 - 45 ngày), Nhóm 3 (Quá hạn trên 45 ngày).
2. Friendly Reminder (Dành cho Nhóm 1):
   - Soạn email và mẫu tin nhắn Zalo/SMS nhắc nhở thân thiện, coi như đối tác vô tình quên lịch thanh toán, đính kèm sao kê công nợ và mã VietQR thanh toán nhanh.
3. Strong Follow-up (Dành cho Nhóm 2):
   - Soạn công văn nhắc nợ lần 2, nêu rõ điều khoản phạt chậm trả 0.05%/ngày theo hợp đồng kinh tế và yêu cầu xác nhận hạn chót thanh toán.
4. Legal Escalation (Dành cho Nhóm 3):
   - Soạn Dự thảo Thông báo Tạm dừng Cung cấp Dịch vụ và Công văn Cảnh báo Khởi kiện ra Trung tâm Trọng tài Quốc tế (VIAC) nếu không tất toán trong 7 ngày làm việc.
Tất cả biểu mẫu lưu vào tab Artifacts để chuyên viên công nợ kiểm tra.
```

#### 3. Quy trình tự động trên War Room:
1. Hệ thống tự động phân loại 150 khách hàng thành 3 nhóm danh sách cụ thể trên bảng **Todos**.
2. Toàn bộ các công văn và email được điền sẵn chính xác số hợp đồng, ngày quá hạn, số tiền gốc và số tiền lãi phạt theo từng khách hàng.
3. Chuyên viên công nợ chỉ việc vào duyệt từng thư nhắc nợ, không cần tự tay gõ lại từng văn bản, giúp đẩy nhanh tốc độ thu hồi dòng tiền về cho công ty.

---

### USE CASE 14: VẬN HÀNH NỘI BỘ, IT HELPDESK & ONBOARDING NHÂN VIÊN (INTERNAL OPS & IT SQUAD)

> **Phù hợp với:** Trưởng phòng Hành chính - Nhân sự, Quản trị Hệ thống IT, Trợ lý Tổng Giám Đốc.

```
┌────────────────────────────────────────────────────────────────────────┐
│ Đội ngũ: Internal Operations & IT Enablement Squad                     │
│ • CoS (Operations Director): Quản lý quy chuẩn vận hành nội bộ (SOP)   │
│ • Employee Onboarding Guide: Hướng dẫn nhân sự mới qua từng chặng      │
│ • IT Helpdesk Bot: Hướng dẫn cài đặt phần mềm & khắc phục sự cố máy tính│
│ • Policy & Handbook Navigator: Trả lời mọi quy chế, phúc lợi, công tác │
└────────────────────────────────────────────────────────────────────────┘
```

#### 1. Bài toán thực tế:
Mỗi khi có nhân viên mới gia nhập công ty hoặc khi có sự cố kỹ thuật (mạng chậm, lỗi máy in, xin nghỉ phép, thanh toán công tác phí), nhân viên liên tục nhắn tin hỏi đi hỏi lại bộ phận HR và IT những câu hỏi giống nhau, gây gián đoạn và lãng phí thời gian của các bộ phận vận hành.

#### 2. Câu lệnh khởi tạo (Prompt thực chiến):
```text
@CoS Hãy thiết lập Trung tâm Điều Hành Tiếp Nhận Nhân Sự Mới (Onboarding Ops Center) cho 10 nhân viên gia nhập vào ngày 01/11/2026:
1. Onboarding Guide:
   - Xây dựng Lộ trình 7 ngày đầu tiên (Day 1 to Day 7 Roadmap) chi tiết theo giờ: Nhận máy tính, ký hợp đồng lao động, gặp người hướng dẫn (Buddy), đào tạo văn hóa công ty.
2. IT Helpdesk:
   - Soạn bảng hướng dẫn cài đặt môi trường làm việc chuẩn (Slack, VPN nội bộ, cấu hình Email công ty, quy định bảo mật mật khẩu 2 lớp).
3. Policy Navigator:
   - Tổng hợp 20 câu hỏi thường gặp nhất (FAQ) từ Sổ tay Nhân viên: Chế độ làm việc linh hoạt (WFA), thủ tục xin tạm ứng công tác phí, quy định bảo hiểm sức khỏe người thân, lịch nghỉ phép năm.
Tất cả đóng gói thành Sổ Tay Nhân Sự Số (Digital Welcome Kit) trong tab Artifacts.
```

#### 3. Quy trình tự động trên War Room:
1. **CoS** tạo khung chương trình chuẩn mực trong `specs.md`.
2. **IT Helpdesk Bot** và **Policy Navigator** phân công nhau biên soạn các hướng dẫn ngắn gọn, dễ hiểu, có kèm hình ảnh và liên kết tải phần mềm.
3. Toàn bộ tài liệu được đóng gói thành một trang tra cứu trực quan trên Canvas. Nhân viên mới chỉ cần mở không gian này là có thể tự tin làm việc ngay từ ngày đầu tiên mà không làm phiền đến đồng nghiệp xung quanh.

---

## 4. BẢNG MA TRẬN TỔNG HỢP 14 USE CASES

| STT | Khối Nghiệp Vụ | Use Case | Squad Phối Hợp | Sản Phẩm Đầu Ra Trên Canvas | Tác Động / Giá Trị Mang Lại |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **1** | Kỹ thuật phần mềm | **Phát triển Tính năng Full-Stack** | CoS, Senior Dev, Frontend Dev, QA | `specs.md`, `diff.patch`, `todos.json` | Lập trình tính năng hoàn chỉnh, có sẵn Git diff để review và merge. |
| **2** | Nội dung & Sách | **Biên tập Sách Dài tập** | CoS, Author, Fact Checker, Stylist | `master_outline.md`, `chapter_xx.md` | Viết sách 10–20 chương mạch lạc, không bao giờ bị quên ngữ cảnh hay mất dấu. |
| **3** | Chiến lược kinh doanh | **Nghiên cứu Thị trường** | CoS, Web Scraper, Data Modeler, Reporter | `market_report.md`, biểu đồ so sánh | Tự động cào dữ liệu, đối chiếu số liệu và lập báo cáo phân tích toàn diện. |
| **4** | An ninh mạng | **Rà soát Bảo mật & Tối ưu Code** | CoS, Security Analyst, Refactorer, QA | `security_audit.md`, bản vá `diff.patch` | Phát hiện lỗ hổng OWASP và tự động sinh mã sửa lỗi kèm test case xác thực. |
| **5** | Tiếp thị & Tăng trưởng | **Chiến dịch Ra mắt Sản phẩm** | CoS, Copywriter, SEO Specialist, Social Bot | `landing_page.md`, `social_calendar.md` | Hoàn thiện toàn bộ nội dung truyền thông đa kênh trong vài chục phút. |
| **6** | Thiết kế UI/UX | **Thiết kế Giao diện sang Code** | CoS, UI/UX Designer, React Dev, a11y QA | `specs.md`, `Component.tsx` | Chuyển đổi ý tưởng giao diện thành code React/Tailwind chuẩn chỉ có kiểm thử a11y. |
| **7** | Pháp chế & Luật | **Thẩm định Hợp đồng Doanh nghiệp** | CoS, Contract Analyst, Risk Officer, Drafter | `risk_memo.md`, điều khoản `redline.md` | Mổ xẻ rủi ro hợp đồng, đề xuất điều khoản đối ứng bảo vệ quyền lợi công ty. |
| **8** | Tuyển dụng nhân sự | **Tuyển dụng & Phỏng vấn Nhân tài** | CoS, Tech Assessor, Culture Bot, Script Writer | `job_description.md`, `interview_rubric.md` | Xây dựng bài test, tiêu chí chấm điểm và câu hỏi phỏng vấn chuyên nghiệp. |
| **9** | Bán hàng B2B | **Săn Lead B2B & Email Outbound** | CoS, Lead Researcher, Copywriter, Objection Bot | Chuỗi 3 Email Outbound, Kịch bản xử lý từ chối | Tăng tỷ lệ mở email lên **45%**, tiết kiệm **15h/tuần** cho mỗi nhân viên sales. |
| **10** | Tài chính - Kế toán | **Đối soát Hóa đơn & Dòng tiền** | CoS, Invoice Parser, Bank Reconciler, Tax Auditor | Bảng đối soát chênh lệch, Báo cáo rủi ro thuế | Hoàn tất kỳ đối soát tháng chỉ trong **30 phút** thay vì **3 ngày**, ngăn ngừa phạt thuế. |
| **11** | Chăm sóc khách hàng | **Chống Rời Bỏ & Upsell VIP** | CoS, Churn Sentinel, Ticket Triager, Upsell Bot | Ma trận chấm điểm Churn, Hợp đồng nâng cấp gói | Phát hiện nguy cơ khách rời bỏ trước **45 ngày**, tăng tỷ lệ giữ chân khách hàng thêm **18%**. |
| **12** | Mua hàng & Đấu thầu | **Thẩm định & Đàm phán Giá Vendor** | CoS, Vendor Screener, Cost Analyst, Negotiator | Ma trận so sánh TCO 3 năm, Kịch bản ép giá | Giảm trung bình **8% - 12%** chi phí mua sắm gói thiết bị lớn. |
| **13** | Quản trị công nợ | **Thu hồi Nợ Quá Hạn 3 Cấp Độ** | CoS, Aging Debt Analyst, Reminder Bot, Legal Counselor | Công văn nhắc nợ cá nhân hóa, Thông báo pháp lý | Rút ngắn số ngày thu hồi công nợ bình quân (DSO) từ **65 ngày xuống 38 ngày**. |
| **14** | Vận hành & IT | **Onboarding Tự Động & IT Helpdesk** | CoS, Onboarding Guide, IT Bot, Policy Navigator | Lộ trình 7 ngày đầu, Bộ câu hỏi FAQ Sổ tay nội bộ | Giảm **80%** số lượng câu hỏi lặp lại gửi về HR và IT Helpdesk. |

---

## 5. MẸO VẬN HÀNH CHUYÊN NGHIỆP (PRO TIPS)

1. **Giao tiếp đích danh bằng `@mention`:**
   - Bạn có thể nói chuyện trực tiếp với CoS: `@CoS cập nhật lại kế hoạch theo ngân sách mới`.
   - Hoặc can thiệp thẳng vào chuyên gia: `@backend-dev hãy dùng thư viện httpx thay vì requests`.
2. **Khai thác tối đa Steering Toolbar:**
   - Khi thấy bot đang đi lệch hướng hoặc muốn bổ sung yêu cầu mới, hãy bấm ngay **[⏸️ Pause]** hoặc nhập lệnh can thiệp ngay lập tức. Hệ thống sẽ tiếp thu mà không làm gián đoạn tiến trình đang chạy dở.
3. **Kiểm tra kỹ Diff trước khi bấm Approve:**
   - Tab **Diff** hiển thị chính xác từng ký tự được thay đổi trong mã nguồn. Bạn hoàn toàn làm chủ quyết định đưa code vào hệ thống thông qua Thẻ Duyệt Hành Động (Human-in-the-Loop).
4. **Theo dõi thời gian thực với Server-Sent Events (SSE):**
   - Không cần reload trang web. Mọi tin nhắn của bot, tiến độ task, và nội dung artifact được truyền trực tiếp về trình duyệt qua kết nối SSE độ trễ thấp.
5. **Cơ chế 1-Click Archetype Setup:**
   - Khi tạo một Crew mới, hãy chọn gói Template phù hợp (`Engineering`, `Business/Sales`, `Finance`, `Operations`) để hệ thống tự động gán đúng các công cụ (File Tool, Scraper, Database, Code Runner) cho từng Agent.
