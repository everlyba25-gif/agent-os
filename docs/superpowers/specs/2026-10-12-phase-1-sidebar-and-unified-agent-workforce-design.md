# Phase 1 Specification: Clean Sidebar Navigation & Unified Agent Workforce Studio

> **Date:** 2026-10-12  
> **Status:** Draft Spec / Ready for User Review  
> **Target Subsystems:** `web/src/app/page.tsx`, `web/src/components/workforce/`, `web/src/components/AICompanyHub.tsx`, `web/src/components/AgentsManager.tsx`, `web/src/components/agents/EmployeesStudio.tsx`, `src/api/employees_router.py`, `src/api/main.py`  
> **Deliverable:** Phase 1 of Agent-OS Architectural Refactoring & UX Unification

---

## 1. Mục tiêu & Phạm vi Giai đoạn 1 (Phase 1 Goals & Scope)

### 1.1 Vấn đề cần giải quyết
1. **Thanh Sidebar bị quá tải (22 mục):** [page.tsx](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/web/src/app/page.tsx) hiện có 22 tab trạng thái ngang hàng. Các mục cấu hình kỹ thuật (`models`, `env`, `mcp`, `channels`, `system`, `profile`) nằm rải rác cạnh các không gian làm việc chính.
2. **Quản trị Agent bị phân đôi:**
   - [AgentsManager.tsx](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/web/src/components/AgentsManager.tsx) quản lý `agent_profiles` (Book-Writer, Code-Assistant...) dùng trong Chat.
   - [EmployeesStudio.tsx](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/web/src/components/agents/EmployeesStudio.tsx) quản lý `employees` (C-Level, PM, Dev trong AI Company) dùng trong Org Chart & Kanban.
   - [AICompanyHub.tsx](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/web/src/components/AICompanyHub.tsx) lại nhồi cả hai màn hình này làm tab con, trong khi `page.tsx` vẫn duy trì tab riêng cho từng màn hình. Người dùng bối rối không biết Agent trong Chat và Nhân viên trong AI Company khác nhau ở điểm nào.

### 1.2 Kết quả bàn giao của Giai đoạn 1
1. **Sidebar Tinh gọn (4 Trung tâm Cốt lõi):**
   - 💬 **Trò chuyện (Chat):** Màn hình Chat hội thoại chính.
   - 📚 **Tri thức & Tài liệu (Knowledge & Spaces):** Tích hợp Living Spaces & DocumentHub.
   - 🎯 **Nhiệm vụ & Quy trình (Operations & Kanban):** Tích hợp Kanban Board, Workflows, Cron.
   - 👥 **Đội ngũ Tác nhân (Workforce Studio):** Màn hình quản lý toàn bộ Agent của hệ thống.
   - ⚙️ **Cài đặt & Quản trị (Control Center):** Nằm gọn gàng ở footer sidebar (qua `UnifiedSettingsModal`).
2. **Studio Quản trị Agent Hợp nhất (`WorkforceStudio.tsx`):**
   - Thay thế hoàn toàn sự phân mảnh giữa `AgentsManager` và `EmployeesStudio`.
   - Một thực thể duy nhất: **`AgentEntity`**.
   - Hỗ trợ cả 2 chế độ hiển thị: Dạng Lưới Thẻ (Grid Cards) và Dạng Sơ đồ Tổ chức (Org Chart).
   - Cho phép chọn Agent nào đang **"Kích hoạt trong Chat" (Active in Chat)** với 1 click.
   - Form chỉnh sửa đa tầng: Hồ sơ & Vai trò -> Bộ não & Model -> Công cụ & Phân quyền -> Bộ nhớ & Ghi chú.
3. **Bảo toàn dữ liệu 100% (Backward Compatibility):**
   - Adapter đồng bộ tự động giữa bảng `agent_profiles` và bảng `employees` trong SQLite. Không làm mất bất kỳ profile hay nhân viên nào đã tạo từ trước.

---

## 2. Kiến trúc Khái niệm & Luồng Dữ liệu Mới (Architecture & Data Flow)

### 2.1 Cấu trúc Navigation 4 Trụ Cột

```
App Container (page.tsx)
 ├── Top Header (Logo AgentOS, Profile badge, Quick Actions)
 ├── Main Layout (Sidebar + Main Workspace)
 │    │
 │    ├── Sidebar (Rút gọn)
 │    │    ├── Primary Navigation:
 │    │    │    ├── [chat]        💬 Trò chuyện (Chat Console)
 │    │    │    ├── [knowledge]   📚 Tri thức & Tài liệu (Living Spaces / Docs)
 │    │    │    ├── [operations]  🎯 Nhiệm vụ & Quy trình (Kanban / Workflows)
 │    │    │    └── [workforce]   👥 Đội ngũ Tác nhân (Workforce Studio)
 │    │    ├── Recents: Danh sách phiên trò chuyện gần đây (Pin, Rename, Delete)
 │    │    └── Footer: User Profile + Theme Switcher + Settings Trigger
 │    │
 │    └── Main Workspace Content:
 │         ├── Tab 'chat'       -> <Chat />
 │         ├── Tab 'knowledge'  -> <KnowledgeWorkspace /> (Sub-tabs: Living Spaces / DocumentHub / Graph)
 │         ├── Tab 'operations' -> <OperationsWorkspace /> (Sub-tabs: Kanban / Workflows / Cron)
 │         └── Tab 'workforce'  -> <WorkforceStudio /> (Grid / Org Chart / Templates / Edit Drawer)
 └── UnifiedSettingsModal (General, Models, Skills, MCP, Channels, Env, System Monitor, Terminal)
```

### 2.2 Mô hình Thực thể Hợp nhất: `AgentEntity`

Thực thể `AgentEntity` là sự kết hợp chuẩn hóa các thuộc tính của `Profile` và `Employee`:

```typescript
export interface AgentEntity {
  // 1. Identity & Organization
  id: string;                      // e.g. 'book-writer' hoặc uuid
  name: string;                    // Tên hiển thị (e.g. 'Book Writer')
  avatar: string;                  // Emoji hoặc URL hình ảnh
  color: string;                   // Mã màu nhận diện (e.g. '#388bfd')
  role_title: string;              // Chức danh (e.g. 'Lead Author', 'Senior Engineer')
  department: string;              // Phòng ban: 'Leadership' | 'Engineering' | 'Content' | 'Research' | 'Operations'
  reports_to: string | null;       // ID cấp trên (dùng cho Org Chart)
  is_human: boolean;               // Đánh dấu người thật hay tác nhân AI

  // 2. Brain & Model Configuration
  llm_provider: string;            // 'OpenAI' | 'Anthropic' | 'Google' | 'OpenRouter' | 'Default'
  model: string;                   // Tên model (e.g. 'claude-3-7-sonnet', 'gemini-2.5-flash')
  fallback_model?: string;         // Model dự phòng khi gặp lỗi
  temperature: number;             // 0.0 -> 1.0 (mặc định 0.7)
  soul_markdown: string;           // System Instructions / Soul Prompt chi tiết
  max_iterations: number;          // Giới hạn số lượt suy luận (default: 15)
  llm_timeout: number;             // Timeout tính bằng giây (default: 15)

  // 3. Toolset & Permissions Policy
  allowed_tools: string[];         // Danh sách tool được phép gọi (e.g. ['read_file', 'write_file', 'web_search'])
  allowed_skills: string[];        // Danh sách kỹ năng mở rộng (e.g. ['arxiv', 'markdown-exporter'])
  require_human_approval: boolean; // Bắt buộc người dùng duyệt các hành động nhạy cảm

  // 4. Memory & Context
  memories?: Record<string, string>; // Ghi chú ưu tiên hoặc ngữ cảnh cố định
  is_active: boolean;              // Đang là Agent chính trong phòng Chat hay không
}
```

---

## 3. Thiết kế Giao diện Chi tiết (UI/UX Component Design)

### 3.1 Tinh chỉnh `web/src/app/page.tsx`

1. **Rút gọn State `activeTab`:**
   ```typescript
   // TRƯỚC ĐÂY (22 mục):
   // activeTab: 'console' | 'pty' | 'kanban' | 'workflows' | 'knowledge' | 'agents' | 'employees' | ...

   // MỚI (4 trung tâm + fallback an toàn):
   export type MainWorkspaceTab = 'chat' | 'knowledge' | 'operations' | 'workforce';
   const [activeTab, setActiveTab] = useState<MainWorkspaceTab>('chat');
   ```

2. **Cấu trúc Primary Items:**
   ```typescript
   const primaryWorkspaceItems = [
     { id: 'chat', label: 'Trò chuyện', icon: <MessageSquare size={18} /> },
     { id: 'knowledge', label: 'Tri thức & Tài liệu', icon: <BookOpen size={18} /> },
     { id: 'operations', label: 'Nhiệm vụ & Quy trình', icon: <Columns size={18} /> },
     { id: 'workforce', label: 'Đội ngũ Tác nhân', icon: <Users size={18} /> },
   ];
   ```

3. **Chuyển các công cụ kỹ thuật vào Settings:**
   Khi bấm vào Terminal hoặc System Monitor, mở trực tiếp `UnifiedSettingsModal` tại tab tương ứng (`system`, `pty`), thay vì chiếm cả không gian chính của ứng dụng.

---

### 3.2 Component Mới: `WorkforceStudio.tsx` (`web/src/components/workforce/WorkforceStudio.tsx`)

#### A. Header & View Controls
- **Bên trái:** Tiêu đề "Đội ngũ Tác nhân" + Số lượng Agent hiện có + Huy hiệu của Agent đang Active trong Chat.
- **Bên phải:**
  - Bộ chuyển chế độ hiển thị: **[📱 Dạng Thẻ (Grid)]** | **[🌳 Sơ đồ Cây (Org Chart)]**.
  - Nút **[+ Thêm Tác nhân Mới]**.
  - Nút **[✨ Thư viện Mẫu (Templates)]** mở marketplace template phong cách Grok.

#### B. Dạng Lưới Thẻ (Grid View)
Mỗi thẻ Agent hiển thị:
- Avatar + Tên + Badge Phòng ban (Department color-coded).
- Model đang cấu hình (e.g. `Claude 3.7 Sonnet`).
- Tóm tắt vai trò / chức năng.
- Nút radio/switch **[💬 Kích hoạt Chat]**: Nhấn vào sẽ đặt Agent này làm Active Profile cho Chat Console và chuyển ngay sang Chat nếu muốn.
- Nút **[Sửa]** và **[Xóa]**.

#### C. Dạng Sơ đồ Tổ chức (Org Chart View)
- Tái sử dụng canvas [OrgChartCanvas.tsx](file:///Users/dmhoang/.gemini/antigravity/scratch/agent-os/web/src/components/agents/OrgChartCanvas.tsx) đã có từ `EmployeesStudio` để hiển thị mối quan hệ phân cấp báo cáo (`reports_to`) giữa các Agent (ví dụ: Giám đốc Kỹ thuật -> Lập trình viên Backend / Frontend).

#### D. Drawer / Modal Chỉnh sửa Tác nhân (Unified Agent Drawer)
Gồm 4 tab rõ ràng:
1. **Hồ sơ (Profile):** Tên, Avatar, Màu sắc, Chức danh, Phòng ban, Cấp trên trực tiếp.
2. **Bộ não (Brain):** Chọn Provider, Model, Nhiệt độ (Temperature), System Instructions (Soul Prompt).
3. **Kỹ năng & Tool (Capabilities):** Bật/tắt các công cụ được phép sử dụng (Web Search, File I/O, Terminal, Spaces).
4. **Bộ nhớ (Memory):** Quản lý các ghi chú cố định của Agent và lịch sử học tập.

---

## 4. Kế hoạch Tích hợp Backend & Đồng bộ Dữ liệu (Backend Integration)

### 4.1 Cầu nối API Đồng bộ (Data Synchronization Bridge)
Hiện tại SQLite có hai bảng:
- `agent_profiles`: Lưu các profile chat (`name`, `provider`, `model`, `soul_content`, `is_active`...).
- `employees`: Lưu nhân sự AI Company (`id`, `name`, `role_title`, `department`, `reports_to`, `allowed_tools`...).

**Chiến lược Giai đoạn 1:**
Tạo router thống nhất `src/api/workforce_router.py` (hoặc mở rộng `employees_router.py`):
1. **Endpoint `GET /api/v1/workforce/agents`:**
   - Đọc danh sách từ cả `employees` và `agent_profiles`.
   - Kết hợp các trường tương ứng: Nếu một profile chưa có bản ghi trong `employees`, tự động tạo bản ghi ánh xạ tương ứng.
   - Trả về danh sách `AgentEntity[]` chuẩn hóa cho Frontend.
2. **Endpoint `POST /api/v1/workforce/agents/{id}/activate`:**
   - Gọi `memory_db.set_active_profile(agent_name)`.
   - Cập nhật cờ `is_active = 1` trong SQLite để luồng Chat sử dụng ngay lập tức mà không cần khởi động lại server.
3. **Endpoint `POST /api/v1/workforce/agents` và `PUT /api/v1/workforce/agents/{id}`:**
   - Lưu đồng thời vào cả cấu trúc Employee và Profile để duy trì tương thích 100% với các tính năng cũ.

---

## 5. Kế hoạch Kiểm thử & Tiêu chí Nghiệm thu (Testing & Acceptance Criteria)

1. **Kiểm thử Điều hướng UI:**
   - Sidebar chỉ hiển thị đúng 4 mục chính: `Trò chuyện`, `Tri thức & Tài liệu`, `Nhiệm vụ & Quy trình`, `Đội ngũ Tác nhân`.
   - Không còn hiện tượng xuất hiện 22 tab con trên sidebar.
   - Chuyển tab mượt mà, không giật lag, không lỗi console React.
2. **Kiểm thử Quản lý Agent:**
   - Mở màn hình `Đội ngũ Tác nhân` hiển thị đầy đủ các Agent hiện có trong hệ thống.
   - Thử tạo mới một Agent (e.g. "Chuyên gia Viết bài"), chọn Model và Department.
   - Bấm nút "Kích hoạt Chat" trên Agent đó -> Chuyển sang màn hình Chat -> Agent mới lập tức xuất hiện ở header Chat với Soul prompt chính xác.
   - Đổi qua lại giữa chế độ Grid Thẻ và Sơ đồ Cây (Org Chart) hoạt động ổn định.
3. **Kiểm thử Tính toàn vẹn:**
   - Luồng Chat hiện tại vẫn gửi/nhận tin nhắn bình thường.
   - Bảng Kanban và Living Spaces không bị ảnh hưởng.
