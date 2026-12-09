# Maker Agent: maker-5-frontend-war-room

`maker-5-frontend-war-room` chịu trách nhiệm thiết kế và hoàn thiện toàn bộ giao diện người dùng (Presentation Layer) bao gồm Modal Xem trước & Chỉnh sửa phân rã công việc (Task Staging Preview) và Phòng Chỉ huy Tác chiến (Team War Room & Dual-Pane Canvas).

---

## 1. Phạm Vi Công Việc (Tasks Assigned)
- **Task 10**: Frontend Kanban AI Decompose & Task Staging Modal
- **Task 11**: Frontend Team War Room & Dual-Pane Canvas

---

## 2. Chi Tiết Kỹ Thuật Cần Triển Khai

### A. AI Task Staging & Pre-Commit Preview (`web/src/components/kanban/CreateFeatureModal.tsx`)
1. **Nâng cấp Giao diện Modal**:
   - Thêm nút Toggle Switch: *"🤖 Để AI (Chief of Staff / Projects Manager) tự động phân tích & gán Bot chuyên môn"*.
   - Khi người dùng bật toggle và nhấn Tiếp tục / Phân tích:
     * Gửi request `POST /api/v1/kanban/features/{feature_id}/ai-decompose`.
     * Chuyển modal sang **Chế độ Xem trước (Staging View)**.
2. **Bảng Task Staging Table tương tác cao**:
   - Cho phép người dùng chỉnh sửa trực tiếp (inline editing) `Title` và `Description` của từng task.
   - Dropdown menu chọn gán Bot từ kho **14 Enterprise Bot Templates** (kèm avatar và role badge):
     * Senior Developer (`senior_developer`)
     * QA Reviewer (`qa_security_reviewer`)
     * Figma Bro (`figma_bro`)
     * Writing Bot (`writing_bot`)
     * Projects Manager (`projects_manager`)
     * Con người / Tự làm (`human`)
   - Nút `+ Thêm task` để tự bổ sung bước mới nếu thấy AI còn thiếu sót.
   - Nút icon thùng rác `🗑️` để xóa bỏ task không cần thiết.
   - Nút `[ ✔️ Xác nhận & Giao việc vào Kanban ]`: Gọi `POST /api/v1/kanban/features/{feature_id}/commit-tasks`.

### B. Team War Room & Dual-Pane Live Canvas (`web/src/components/crews/`)
1. **`web/src/components/crews/TeamRoom.tsx` (Left Pane: Collaborative Stream)**:
   - Header Crew: Hiển thị tên Crew (VD: *"Engineering Squad"*), trạng thái trực tuyến của các Bots, đường dẫn Git repo đang liên kết (`Linked Repo: /workspace/app`).
   - Avatar & Badges: Hiển thị avatar của Chief of Staff (Alex), Senior Developer, QA Reviewer với badge chỉ báo trạng thái (`Online`, `Thinking...`, `Working on diff.patch`).
   - Luồng hội thoại A2A: Tin nhắn giữa các bots được hiển thị rõ ràng người gửi, người nhận (`@mention`), intent (`PEER_REVIEW`, `HANDOFF`).
   - **Interactive In-Stream Action Approval Card**:
     * Xuất hiện nổi bật khi Agent yêu cầu phê duyệt hành động có rủi ro (như `git push`, ghi đè mã nguồn).
     * Hiển thị chi tiết: Tên Bot yêu cầu, loại hành động, tệp đích và tóm tắt diff.
     * Nút bấm: `[ ✔️ Approve & Push ]` (gọi `/api/v1/crews/{id}/approvals/{approval_id}/resolve` với status `approved`) và `[ ❌ Reject & Revise ]` (status `rejected`).
   - Ô nhập liệu: Cho phép người dùng gõ tin nhắn cho cả team hoặc `@tên_bot` để chỉ đạo trực tiếp.
2. **`web/src/components/crews/WarRoomCanvas.tsx` (Right Pane: Dual-Pane Live Canvas)**:
   - Hệ thống Tabs chuyển đổi mượt mà:
     * **Tab 1: `specs.md`**: Hiển thị tài liệu đặc tả kỹ thuật markdown đang hoạt động.
     * **Tab 2: `diff.patch`**: Trình xem code diff có cú pháp trực quan (thêm dòng xanh `+`, xóa dòng đỏ `-`).
     * **Tab 3: `Live Terminal`**: Màn hình console đen hiển thị log dòng lệnh chạy từ Sandbox theo thời gian thực (ví dụ: `pytest tests/test_auth.py`).
     * **Tab 4: `Kanban View`**: Xem nhanh bảng tiến độ các tasks của Crew.
3. **`web/src/components/Sidebar.tsx`**:
   - Bổ sung mục điều hướng: `👥 Team War Room` liên kết tới màn hình `/crews`.

---

## 3. Phong Cách Thiết Kế & Thẩm Mỹ (Design Aesthetics)
- Giao diện Dark mode cao cấp theo chuẩn phong cách xAI Grok Bot và Guaca.
- Sử dụng hiệu ứng Glassmorphism nhẹ (`backdrop-filter: blur(12px)`), viền tinh tế (`border-slate-800`), font chữ hiện đại (Inter / Outfit).
- Micro-animations mượt mà khi xuất hiện thẻ Approval Card hoặc khi Bot chuyển trạng thái.

---

## 4. Danh Sách Tệp Tác Động
1. `web/src/components/kanban/CreateFeatureModal.tsx` (Cập nhật)
2. `web/src/components/crews/TeamRoom.tsx` (Tạo mới)
3. `web/src/components/crews/WarRoomCanvas.tsx` (Tạo mới)
4. `web/src/components/Sidebar.tsx` (Cập nhật điều hướng)

---

## 5. Tiêu Chuẩn Nghiệm Thu & Kiểm Thử
```bash
cd web && npx tsc --noEmit
npm run build
```
- Không có lỗi type TypeScript (`0 errors`).
- Bundle build thành công và các component render ổn định.
