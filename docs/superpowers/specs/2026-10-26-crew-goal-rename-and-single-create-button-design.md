# Đặc tả Thiết kế: Tinh giản Nút "Tạo mới" & Tính năng Đổi tên Đội ngũ & Mục tiêu

- **Ngày tạo**: 2026-10-26
- **Trạng thái**: Đang xem xét (Pending Approval)
- **Nhánh**: `feature/dots-always-on-workforce`
- **Mục tiêu**: Tinh giản giao diện lựa chọn Đội ngũ (Crew) bằng cách loại bỏ các nút "Tạo mới" trùng lặp, đồng thời bổ sung tính năng Đổi tên (Inline Rename) trực quan cho cả Đội ngũ và Mục tiêu (Goals).

---

## 1. Bối cảnh & Vấn đề

1. **Trùng lặp nút "Tạo mới"**:
   - Hiện tại, trong khu vực chọn Đội ngũ xuất hiện đến 3 nút "Tạo mới" (1 nút xanh ngoài navbar, 1 nút tím ở header dropdown, và 1 nút `+ + Tạo mới...` ở cuối danh sách dropdown).
   - Quyết định: Giữ duy nhất 1 nút `+ Tạo mới` màu xanh trên thanh điều khiển chính (bên ngoài), loại bỏ hoàn toàn các nút tạo mới bên trong menu dropdown.

2. **Chưa hỗ trợ Đổi tên Đội ngũ (Rename Crew)**:
   - Người dùng chưa thể sửa đổi tên của Crew sau khi tạo. Cần hỗ trợ đổi tên trực tiếp tại chỗ (Inline Edit).

3. **Chưa hỗ trợ Đổi tên Mục tiêu (Rename Goal)**:
   - Tên mục tiêu (executive goal) đang hiển thị tĩnh. Cần cho phép đổi tên tại chỗ nhanh chóng mà không làm gián đoạn luồng làm việc.

---

## 2. Thiết kế Trải nghiệm Người dùng (UX/UI Design)

### 2.1. Đơn giản hóa Nút "Tạo mới"
- **Thanh điều khiển chính (Top HUD)**:
  - Giữ lại nút `+ Tạo mới` gradient xanh/tím thanh lịch cạnh selector Đội ngũ.
- **Menu Dropdown Đội ngũ**:
  - Bỏ nút `+ Tạo mới` ở header cạnh `CÁC NHÓM TỰ TRỊ (n)`.
  - Bỏ mục `+ + Tạo mới...` ở cuối danh sách.
  - Menu dropdown trở nên thuần túy là danh sách chọn và quản lý các đội ngũ hiện có.

### 2.2. Tính năng Đổi tên Đội ngũ (Crew Rename)
- **Vị trí kích hoạt**:
  1. *Trên thanh điều khiển chính*: Rê chuột vào tên Đội ngũ hiện tại sẽ xuất hiện icon bút chì nhỏ (`Edit2` / `Pencil`). Click vào sẽ kích hoạt chế độ sửa tại chỗ.
  2. *Trong dropdown danh sách*: Mỗi hàng Đội ngũ khi rê chuột vào sẽ hiển thị icon bút chì ở bên phải (cạnh dấu Check active).
- **Trải nghiệm Inline Edit**:
  - Tên text chuyển đổi ngay thành ô `input` viền xanh nổi bật, tự động `autoFocus` và bôi đen text hiện tại.
  - Bấm `Enter` hoặc click ra ngoài (`onBlur`): Tự động lưu tên mới, gọi API cập nhật, hiển thị thông báo thành công.
  - Bấm `Esc`: Hủy bỏ thao tác, khôi phục tên cũ.
  - Ngăn chặn click lan truyền (`e.stopPropagation()`) để không vô tình chọn hay đóng dropdown sai cách.

### 2.3. Tính năng Đổi tên Mục tiêu (Goal Rename)
- **Vị trí kích hoạt**:
  1. *Trên thanh điều khiển chính*: Icon bút chì nhỏ xuất hiện khi rê chuột vào tiêu đề mục tiêu đang kích hoạt.
  2. *Trong dropdown danh sách mục tiêu*: Mỗi mục tiêu trong danh sách hiển thị icon bút chì khi hover.
- **Trải nghiệm Inline Edit**:
  - Tương tự như Crew Rename: Input tại chỗ, `Enter` / click ngoài để lưu, `Esc` để hủy.

---

## 3. Thiết kế Kỹ thuật & API (Architecture & Backend)

### 3.1. Backend API
1. **API Cập nhật Đội ngũ**:
   - Endpoint: `PATCH /api/v1/crews/{crew_id}`
   - Request Body: `{"name": "Tên đội ngũ mới", "description": "..."}`
   - Backend logic:
     - Bổ sung hàm `update_crew(self, crew_id: str, name: Optional[str] = None, description: Optional[str] = None)` trong `src/repositories/crew_repo.py`.
     - Thêm route `@crews_router.patch("/{crew_id}")` trong `src/api/crews_router.py`.
     - Phản hồi: Object Crew đã cập nhật.

2. **API Cập nhật Mục tiêu**:
   - Endpoint: `PATCH /api/v1/crews/{crew_id}/goals/{goal_id}`
   - Request Body: `{"title": "Tiêu đề mục tiêu mới"}`
   - *Lưu ý*: Endpoint này đã có sẵn trong `src/api/crews_router.py` (hỗ trợ `repo.update_goal(goal_id, title=title)`), frontend chỉ cần kết nối và cập nhật state.

### 3.2. Frontend State & Components
1. **`TeamRoom.tsx`**:
   - Loại bỏ các nút `+ Tạo mới` trong dropdown Đội ngũ (header và footer).
   - Thêm state `editingCrewId: string | null` và `editingCrewName: string`.
   - Thêm hàm `handleRenameCrew(crewId: string, newName: string)`.
   - Thêm nút bút chì và ô input inline trên HUD bar và trong dropdown.
2. **`GoalSelector.tsx`**:
   - Thêm state `editingGoalId: string | null` và `editingGoalTitle: string`.
   - Thêm callback `onGoalUpdated?: (updatedGoal: CrewGoal) => void` (hoặc cập nhật trực tiếp list nội bộ).
   - Thêm hàm `handleRenameGoal(goalId: string, newTitle: string)`.
   - Thêm nút bút chì và ô input inline trên pill trigger và trong danh sách dropdown.

---

## 4. Kế hoạch Kiểm thử & Xác thực (Verification)

1. **Kiểm thử Giao diện (UI)**:
   - Kiểm tra khu vực Đội ngũ: Chỉ còn duy nhất 1 nút `+ Tạo mới` bên ngoài. Dropdown không còn nút tạo mới nào.
   - Thử nghiệm đổi tên Đội ngũ từ thanh điều khiển chính $\rightarrow$ Lưu thành công và cập nhật tức thì.
   - Thử nghiệm đổi tên Đội ngũ từ dropdown list $\rightarrow$ Lưu thành công và phản ánh đúng.
   - Thử nghiệm đổi tên Mục tiêu từ thanh điều khiển $\rightarrow$ Lưu thành công.
   - Thử nghiệm đổi tên Mục tiêu từ danh sách dropdown $\rightarrow$ Lưu thành công.
   - Thử phím `Esc` $\rightarrow$ Hủy đổi tên, không lưu.
   - Thử tên rỗng hoặc toàn khoảng trắng $\rightarrow$ Giữ nguyên tên cũ, không gửi request vô nghĩa.
2. **Kiểm thử Kỹ thuật**:
   - Chạy `npx tsc --noEmit` trong thư mục `web` để đảm bảo 0 lỗi TypeScript.
   - Chạy `curl -X PATCH http://127.0.0.1:8050/api/v1/crews/{crew_id}` để kiểm tra endpoint cập nhật.
