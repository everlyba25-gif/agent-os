# Kiến Trúc & Thiết Kế Tính Năng 1-Click Archetype Squad Setup

**Tác giả:** Antigravity Architect  
**Ngày:** 2026-10-21  
**Trạng thái:** Approved  
**Tài liệu liên quan:** 
- [Universal Enterprise Workforce Matrix Architecture](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/docs/superpowers/specs/2026-10-21-universal-enterprise-workforce-matrix-architecture.md)
- [Universal Bot Hub & Simplified Creation Design](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/docs/superpowers/specs/2026-10-21-universal-bot-hub-and-simplified-creation-design.md)

---

## 1. Bối Cảnh & Mục Tiêu

Trong tài liệu kiến trúc tổng thể `docs/superpowers/specs/2026-10-21-universal-enterprise-workforce-matrix-architecture.md`, hệ thống phân loại 24 bot templates chuẩn hóa phục vụ cho 5 Mô hình Doanh nghiệp trọng yếu (Tech SaaS Startup, E-Commerce & Retail, Service Agency, Traditional SME, và Solopreneur).

Tuy nhiên, người dùng hiện tại khi muốn xây dựng đội ngũ phải duyệt qua danh sách và bấm "Tuyển ngay" từng bot một cách thủ công. Tính năng **1-Click Archetype Squad Setup** giải quyết vấn đề này bằng cách:
1. Đóng gói sẵn các bộ Squad tối ưu nhất cho từng mô hình công ty cụ thể.
2. Cho phép người dùng xem trước thành phần squad và trạng thái (những bot nào đã có, những bot nào chưa có).
3. Tuyển dụng hàng loạt (Batch instantiate) an toàn chỉ với 1 cú click.
4. Đảm bảo tính **Idempotent (Bất biến)**: Nếu một bot trong squad đã tồn tại trong tổ chức, hệ thống tự động giữ nguyên và chỉ tuyển mới các vị trí còn thiếu, không sinh ra bot rác hoặc trùng lặp.
5. Tự động thiết lập cấu trúc tổ chức và luồng báo cáo (như gán cấp dưới báo cáo cho `chief_of_staff_orchestrator` đối với SME).

---

## 2. Ma Trận 5 Archetype Squads Chuẩn Hóa

Hệ thống định nghĩa 5 Archetypes chuẩn tắc trong `src/agents/bot_templates/archetypes.py`:

| Archetype ID | Tên Squad & Icon | Đối tượng phù hợp | Danh sách Bot Template IDs (Squad Members) | Màu sắc nhận diện |
| :--- | :--- | :--- | :--- | :--- |
| `tech_startup` | **Tech SaaS Startup Squad** 🚀 | Công ty công nghệ, phần mềm B2B/B2C, AI app | `product_manager_prd`, `senior_developer`, `qa_security_reviewer`, `uiux_spec_designer`, `gtm_loop_closer` | `#3b82f6` (Blue) |
| `ecommerce` | **E-Commerce & Retail Ops Squad** 🛒 | Cửa hàng bán lẻ, shop online đa sàn, xuất nhập khẩu | `customer_support_desk`, `ecommerce_inventory_ops`, `social_media_manager`, `finance_cashflow_controller` | `#10b981` (Emerald) |
| `agency` | **Service Agency & Client Delivery Squad** ⚡ | Agency truyền thông, thiết kế, phát triển outsource | `client_delivery_coordinator`, `writing_bot`, `uiux_spec_designer`, `qa_security_reviewer` | `#8b5cf6` (Purple) |
| `sme` | **Traditional SME Operations Squad** 🏢 | Doanh nghiệp vừa và nhỏ, sản xuất, thương mại truyền thống | `chief_of_staff_orchestrator`, `hr_people_partner`, `finance_cashflow_controller`, `legal_contract_reviewer`, `internal_ops_coordinator` | `#6366f1` (Indigo) |
| `solo` | **Solopreneur Powerhouse Squad** 🎯 | Nhà sáng lập đơn lẻ, solopreneur, creator, freelancer | `personal_copilot`, `writing_bot`, `finance_cashflow_controller`, `customer_support_desk` | `#f59e0b` (Amber) |

---

## 3. Kiến Trúc Backend & Quy Trình Batch Execution

### 3.1 Module Quản Lý Archetypes (`src/agents/bot_templates/archetypes.py`)

Module này khai báo:
- Từ điển chuẩn `ARCHETYPE_DEFINITIONS`:
  - `id`: Mã định danh Archetype.
  - `name`: Tên tiếng Việt hiển thị của Squad.
  - `icon`: Emoji đại diện.
  - `color`: Mã màu hex chủ đạo.
  - `tagline`: Khẩu hiệu giá trị cốt lõi ngắn gọn.
  - `description`: Mô tả chi tiết đối tượng công ty và bài toán giải quyết.
  - `squad_bot_ids`: Mảng các `template_id` thuộc squad.
- Các hàm tiện ích:
  - `get_all_archetypes(registry)`: Trả về danh sách archetypes kèm thông tin chi tiết từng bot (tên, avatar, chức danh, phòng ban) được tra cứu từ `bot_template_registry`.
  - `get_archetype(archetype_id)`: Trả về cấu hình của một archetype cụ thể hoặc `None`.

### 3.2 Các API Endpoints Trong `src/api/employees_router.py`

#### A. `GET /api/v1/employees/archetypes`
- **Chức năng:** Trả về danh sách 5 Archetype Squads phục vụ hiển thị UI.
- **Phản hồi mẫu:**
```json
{
  "archetypes": [
    {
      "id": "tech_startup",
      "name": "Tech SaaS Startup Squad",
      "icon": "🚀",
      "color": "#3b82f6",
      "tagline": "Khép kín từ ý tưởng PRD, UI/UX đến Code, QA & GTM",
      "description": "Dành cho các nhóm khởi nghiệp công nghệ, sản phẩm phần mềm B2B/B2C.",
      "squad_templates": [
        {
          "id": "product_manager_prd",
          "name": "Product Manager",
          "avatar": "📐",
          "role_title": "Lead Product Manager",
          "department": "Product"
        },
        ...
      ]
    }
  ]
}
```

#### B. `POST /api/v1/employees/archetypes/{archetype_id}/instantiate-squad`
- **Chức năng:** Tuyển dụng 1-Click toàn bộ Squad của Archetype.
- **Tham số URL:** `archetype_id` (ví dụ: `tech_startup`).
- **Thuật toán xử lý (Idempotent Batch Logic):**
  1. Kiểm tra `archetype = get_archetype(archetype_id)`. Nếu không tồn tại $\rightarrow$ `raise HTTPException(status_code=404, detail="Archetype not found")`.
  2. Lấy danh sách nhân sự hiện hành: `active_employees = memory_db.get_all_employees()`.
  3. Lập tập hợp các template id / bot name đã hiện diện trong tổ chức:
     - Khớp theo ID: `emp.get("id", "").startswith(f"emp_{tpl_id}")` hoặc chứa `tpl_id`.
     - Khớp theo Tên: `emp.get("name", "").strip().lower() == tpl_data["name"].strip().lower()`.
  4. Duyệt qua danh sách `tpl_id` trong `archetype["squad_bot_ids"]`:
     - Nếu đã hiện diện: Thêm nhân sự tương ứng vào danh sách `skipped_employees`.
     - Nếu chưa hiện diện:
       - Gọi `created_emp = bot_template_registry.instantiate(tpl_id)`.
       - Thêm `created_emp` vào `created_employees`.
  5. **Auto-Wiring cấp bậc (Chỉ áp dụng với `sme`):**
     - Nếu archetype là `sme`, xác định nhân sự `chief_of_staff_orchestrator` (vừa tạo hoặc đã có).
     - Với các bot thành viên khác trong SME vừa được tạo mới, cập nhật trường `reports_to = cos_employee_id` để hoàn chỉnh sơ đồ hình cây.
  6. Xóa cache danh sách nhân sự: `invalidate_workforce_cache()`.
  7. Trả về kết quả:
```json
{
  "status": "success",
  "archetype_id": "tech_startup",
  "archetype_name": "Tech SaaS Startup Squad",
  "created_count": 3,
  "skipped_count": 2,
  "total_squad_count": 5,
  "created_employees": [...],
  "skipped_employees": [...]
}
```

---

## 4. Kiến Trúc Frontend UI/UX

### 4.1 Component `web/src/components/agents/ArchetypeSquadModal.tsx`

- **Trạng thái (State):**
  - `archetypes`: Danh sách tải về từ API `/api/v1/employees/archetypes`.
  - `currentEmployees`: Danh sách nhân sự hiện tại trong công ty (truyền qua props hoặc fetch từ `/api/v1/employees`).
  - `loading`: Trạng thái tải dữ liệu modal.
  - `activatingId`: ID của archetype đang được bấm kích hoạt.
  - `toastMessage`: Thông báo kết quả sau khi tuyển.
- **Tính toán hiển thị thời gian thực (Live Idempotency Preview):**
  - Với mỗi bot trong Squad của từng thẻ:
    - Nếu bot đã có trong `currentEmployees`: Hiển thị badge xanh `✅ Đã có`.
    - Nếu bot chưa có: Hiển thị badge xám/xanh dương `➕ Sẵn sàng tuyển`.
  - Trên nút kích hoạt của từng thẻ:
    - Nếu 100% bot đã có: Hiển thị nút `✓ Squad đã sẵn sàng` (disabled, phong cách nhẹ nhàng).
    - Nếu còn bot chưa có: Nút `⚡ Kích hoạt Squad (Tuyển {missing_count} bot mới)`.
- **Hành vi khi kích hoạt:**
  - Bấm nút $\rightarrow$ gọi API `POST /api/v1/employees/archetypes/{id}/instantiate-squad`.
  - Xóa cache workforce phía client (`clearWorkforceCache()`).
  - Gọi callback `onSquadHired()` để `EmployeesStudio` re-fetch toàn bộ danh sách nhân sự.
  - Hiển thị Toast thông báo chi tiết: *"Đã kích hoạt thành công [Tên Squad]! Tuyển mới X nhân sự, giữ nguyên Y nhân sự đã có."*

### 4.2 Tích Hợp Vào `EmployeesStudio.tsx` & `BotTemplateModal.tsx`

1. **Trong `EmployeesStudio.tsx`:**
   - Thêm nút hành động chính trên thanh điều khiển:
     ```tsx
     <button
       onClick={() => setIsArchetypeModalOpen(true)}
       className="flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-sm font-medium bg-gradient-to-r from-indigo-600/20 to-blue-600/20 text-indigo-300 border border-indigo-500/30 hover:border-indigo-500/60 transition-all shadow-sm"
     >
       <Sparkles className="w-4 h-4 text-indigo-400" />
       <span>Gói Mô Hình Squad (1-Click)</span>
     </button>
     ```
   - Nếu số lượng nhân sự $\le 3$: Hiển thị Smart Suggestion Card ở đầu trang để người dùng mới không phải bỡ ngỡ.
2. **Trong `BotTemplateModal.tsx`:**
   - Đặt một banner gợi ý nhanh ở đầu danh mục:
     *"Bạn muốn xây dựng tổ chức theo mô hình doanh nghiệp chuẩn (Tech Startup, Agency, E-Commerce, SME, Solo)? Xem các Gói Đội Ngũ Tác Nhân $\rightarrow$"*

---

## 5. Kịch Bản Kiểm Thử (Verification Plan)

### 5.1 Backend Pytest (`tests/test_archetype_squads.py`)
1. `test_get_all_archetypes`:
   - Kiểm tra API trả về đủ 5 archetypes: `tech_startup`, `ecommerce`, `agency`, `sme`, `solo`.
   - Mỗi archetype có đầy đủ thông tin metadata và mảng `squad_templates` hợp lệ.
2. `test_instantiate_tech_startup_squad_empty`:
   - Chạy trên môi trường test sạch.
   - Gọi `POST /archetypes/tech_startup/instantiate-squad`.
   - Xác nhận `created_count == 5`, `skipped_count == 0`.
   - Kiểm tra `memory_db` có đủ 5 nhân sự mới với đúng role title và department.
3. `test_instantiate_squad_idempotent_skip`:
   - Gọi lại lần thứ 2 với cùng `tech_startup`.
   - Xác nhận `created_count == 0`, `skipped_count == 5`. Không nhân sự nào bị nhân đôi.
4. `test_instantiate_sme_squad_reporting_hierarchy`:
   - Gọi `POST /archetypes/sme/instantiate-squad`.
   - Xác nhận bot `chief_of_staff_orchestrator` được tạo, và các bot `hr_people_partner`, `finance_cashflow_controller`, `legal_contract_reviewer`, `internal_ops_coordinator` có trường `reports_to` trỏ về ID của Chief of Staff.
5. `test_instantiate_invalid_archetype_404`:
   - Gọi với ID không tồn tại `invalid_archetype`.
   - Xác nhận trả về `404 Not Found`.

### 5.2 Frontend Build & TypeScript Check
- Chạy `cd web && npx tsc --noEmit` để đảm bảo 0 lỗi kiểu dữ liệu trong `ArchetypeSquadModal.tsx`, `EmployeesStudio.tsx`, và `BotTemplateModal.tsx`.
- Kiểm tra render trên trình duyệt qua subagent browser nếu cần.
