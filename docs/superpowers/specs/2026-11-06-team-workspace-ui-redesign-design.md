# Thiết Kế Chi Tiết: Tái Cấu Trúc Toàn Diện UI Team Workspace (Agent-OS)

- **Ngày ban hành:** 06/11/2026
- **Trạng thái:** Đã phê duyệt (Approved)
- **Tác giả:** Antigravity Engineering
- **Mã định danh:** `SPEC-2026-TEAM-WORKSPACE-UI-REDESIGN`

---

## 1. Mục Tiêu & Bối Cảnh

Hệ thống Team Workspace hiện tại tổ chức danh sách Teams (Crews) ở Panel bên trái, khiến không gian bị chiếm dụng và việc quản lý, lọc theo từng thành viên (Bot) bên trong Team trở nên khó khăn.

Bản thiết kế này tái cấu trúc toàn diện không gian hoạt động của Team Workspace:
1. **Chuyển bộ chọn Teams lên Top-Header toàn cục:** Giải phóng toàn bộ panel trái, tích hợp nút `+` tạo mới Team, tự động ghi nhớ team đang chọn qua các phiên làm việc.
2. **Panel Trái chuyên biệt cho Members (Bots):** Hiển thị rõ ràng Chief of Staff và các Specialist Bots trong biên chế của Team; hỗ trợ chọn bot để lọc hoặc trao đổi trực tiếp.
3. **Panel Giữa đa chế độ hội thoại:**
   - Khi không chọn bot: Hiển thị toàn cảnh giao tiếp, điều phối và kết quả của toàn đội.
   - Khi chọn 1 bot: Đóng vai trò Chatbot 1-on-1 trực tiếp với bot đó (prompt gửi thẳng cho bot, lọc riêng kết quả của bot).
4. **Quản trị Mục tiêu nâng cao:**
   - Bổ sung nút `+` tạo nhanh mục tiêu ngay bên phải nút "Mục tiêu".
   - Tích hợp lệnh `/goal` tại khung chat: tự động bắt lệnh và mở hộp thoại tạo mục tiêu.
5. **Panel Phải (Adaptive War Room Canvas):** Giữ nguyên cơ chế thu hẹp mặc định (50px), mở rộng linh hoạt khi xem Báo cáo hoặc Artifacts.

---

## 2. Kiến Trúc & Cấu Trúc Thành Phần

```
+--------------------------------------------------------------------------------------------------------------------+
| TOP-HEADER (page.tsx): [<- Back] Team Workspace          | [ Hộp chọn Team: Full-Stack Core ▾ ] [ + Tạo Team ]      |
+--------------------------------------------------------------------------------------------------------------------+
| PANEL TRÁI (260px)       | PANEL GIỮA (RỘNG NHẤT - CHAT WORKSPACE)                         | PANEL PHẢI (THU HẸP)  |
| - Header: Thành viên (4) | - Header Chat:                                                  | [|<] Mở rộng          |
|   [+ Quản lý Bot]        |   • Toàn bộ bots HOẶC [Bot Avatar] Trực tiếp với Senior Dev [X] |                       |
|                          |   • [Mục tiêu ☰] [ + ]                                          | [🌅] Báo cáo          |
| • Tất cả thành viên (✓)  | - Sticky Goal Bar: Mục tiêu hiện tại, mô tả, [Sửa]              |                       |
| • Alex (Orchestrator)    | - Danh sách hội thoại (Tin nhắn, Thẻ suy luận, Diff/Files)      | [📁] Files            |
| • Senior Developer       | - Prompt Input Bar:                                             |                       |
| • QA & Security Reviewer |   [ Chips gợi ý ]                                               |                       |
| • Figma UI Specialist    |   [ Input: Trò chuyện trực tiếp / gõ /goal... ] [ Gửi ]         |                       |
+--------------------------------------------------------------------------------------------------------------------+
```

### 2.1. Top-Header & Team Selector (`web/src/app/page.tsx` & `TeamRoom.tsx`)
- Khi `activeTab === 'warroom'`, phần bên phải của `top-header` trong `page.tsx` hiển thị:
  1. **TeamSelectorDropdown:**
     - Nút hiển thị: Icon domain của team (`Sliders`, `Users`, `Rocket`, `Cpu`, `Terminal`), tên team rút gọn, badge trạng thái / số lượng bot, icon `ChevronDown`.
     - Popover danh sách: Liệt kê các team hiện có trong DB kèm domain, status badge, số bot, số mục tiêu.
     - Ô tìm kiếm nhanh team khi danh sách > 4 teams.
  2. **Button `+` Tạo Team Mới:**
     - Nút màu tím đậm (`#4f46e5`), icon `Plus`, click sẽ kích hoạt mở `CreateCrewModal`.
- **Cơ chế lưu trữ:**
  - `activeCrewId` được lưu trong `sessionStorage` và `localStorage` với key `team_workspace_active_crew`.
  - Khi tải trang: Khôi phục team đã chọn; nếu ID không tồn tại hoặc rỗng, mặc định chọn team đầu tiên `crews[0].id`.

### 2.2. Panel Trái: Danh Sách Members / Bots (`TeamRoom.tsx`)
- **Kích thước:** Chiều rộng mặc định `260px`, có nút thu hẹp dạng icon-bar (`58px`) nếu người dùng muốn tối ưu diện tích chat.
- **Header:** Tiêu đề `"THÀNH VIÊN ĐỘI NGŨ"` kèm số lượng `(${crewMembers.length + 1})` và nút `Edit2` để mở `EditCrewModal` quản lý bot.
- **Phần tử trong danh sách:**
  1. **Tất cả thành viên (All Bots):**
     - Icon `Bot`, nhãn "Toàn bộ đội ngũ", hiển thị trạng thái đang active khi `selectedMemberId === null`.
  2. **Chief of Staff (Alex / Orchestrator):**
     - Avatar tím với chữ `CoS`, nhãn "Alex (Orchestrator)", mô tả "Trưởng ban điều phối".
  3. **Specialist Bots:**
     - Lấy từ `crewMembers` của team kết hợp `ENTERPRISE_BOT_TEMPLATES`.
     - Avatar màu đặc trưng (DEV: xanh da trời, QA: xanh lá, ARCH: chàm, UI: hồng, FIN: xanh ngọc...).
     - Tên bot, tag vai trò và mô tả chuyên môn ngắn gọn.
- **Tương tác:**
  - Nhấp vào một thành viên: Kích hoạt `selectedMemberId = memberId`.
  - Nhấp vào "Tất cả thành viên" hoặc nhấp lại vào thành viên đang active: Reset về `selectedMemberId = null`.

### 2.3. Panel Giữa: Hội Thoại & Chatbot Trực Tiếp (`TeamRoom.tsx`)
- **Header trên cùng của Panel Giữa:**
  - **Bên trái:**
    - Nếu `selectedMemberId === null`: Hiển thị icon `Users` + tiêu đề "Toàn bộ trao đổi đội ngũ".
    - Nếu `selectedMemberId !== null`: Hiển thị Avatar của Bot, nhãn "Trực tiếp với [Tên Bot]", và nút `✕ Bỏ lọc` để nhanh chóng quay về xem toàn bộ.
  - **Bên phải:**
    - Nút `"Mục tiêu ☰"` (`GoalSelector`): Xem danh sách mục tiêu, đổi mục tiêu, đổi tên inline.
    - Nút **`+` Thêm Mục tiêu:** Đặt ngay sát bên phải nút "Mục tiêu", click mở ngay modal tạo mục tiêu mới.
    - Nút mở rộng Panel Phải (`ChevronLeft`) khi panel phải đang thu hẹp.
- **Sticky Goal Bar:**
  - Ghim cố định ngay dưới header của panel giữa.
  - Hiển thị: Icon `Pin`, badge trạng thái, tên mục tiêu, mô tả/chỉ thị chi tiết (có nút Xem thêm/Thu gọn nếu dài), và nút `Sửa` (mở modal chỉnh sửa tên & mô tả mục tiêu).
- **Vùng Cuộn Chat (Chat Area):**
  - **Chế độ Tất Cả (`selectedMemberId === null`):** Hiển thị toàn bộ tin nhắn từ User, Orchestrator và các Specialist Bots trong phạm vi `activeGoalId`.
  - **Chế độ Chatbot 1-on-1 (`selectedMemberId !== null`):**
    - Lọc hiển thị: Chỉ các tin nhắn do bot đó gửi, hoặc các tin nhắn do User gửi trực tiếp đến bot đó (thông qua `receiver_id` hoặc `@mention`).
- **Input Chat Bar:**
  - Hàng Chips gợi ý prompt theo domain.
  - Placeholder động:
    - Nếu chọn bot: `"Nhắn tin trực tiếp cho @[tên_bot] (hoặc gõ /goal để tạo mục tiêu mới)..."`
    - Nếu không chọn bot: `"Chỉ thị điều phối hoặc @mention bot (gõ /goal để tạo mục tiêu mới)..."`
  - Xử lý gửi tin nhắn:
    - Khi đang chọn bot: Gửi request `POST /api/v1/crews/{crew_id}/messages` với `receiver_id: targetBotId`, `recipient_type: 'agent'`, và tự động bổ sung mention để backend lập tức kích hoạt luồng xử lý riêng cho bot đó.
  - **Lệnh `/goal`:**
    - Khi người dùng gõ `/goal` hoặc `/goal [Tên mục tiêu]` và nhấn Enter:
    - Trình xử lý form ngăn việc gửi tin nhắn chat, lập tức mở Modal Tạo Mục Tiêu Mới và điền sẵn tiêu đề (nếu người dùng đã gõ nội dung sau `/goal`).

### 2.4. GoalSelector & Modal Tạo Mục Tiêu (`GoalSelector.tsx`)
- Tách nút `+` thành button độc lập nằm ngay cạnh nút `"Mục tiêu ☰"`.
- Bổ sung prop hoặc ref callback để `TeamRoom` có thể kích hoạt mở Modal Tạo Mục Tiêu từ bên ngoài khi người dùng gõ lệnh `/goal`.

### 2.5. Panel Phải: Adaptive War Room Canvas (`AdaptiveWarRoomCanvas.tsx`)
- Mặc định giữ trạng thái thu hẹp (`isRightPanelOpen = false`, bề rộng `50px`).
- Hiển thị 3 nút thao tác nhanh:
  - `ChevronLeft`: Mở rộng Canvas.
  - `Sunrise`: Mở tab Báo cáo (`brief`).
  - `FolderGit2`: Mở tab Danh sách Files (`files`).
- Cho phép kéo thả thanh chia đôi (Resizable Split Divider) khi mở rộng.

---

## 3. Quản Lý Trạng Thái & Đồng Bộ Dữ Liệu

1. **State nâng lên Top-Header:**
   - `crews`: Danh sách teams được tải từ `/api/v1/crews`.
   - `activeCrewId`: ID team đang chọn, đồng bộ 2 chiều giữa Top-Header và TeamRoom.
   - `isCreateCrewOpen`: Điều khiển đóng mở modal tạo team.
2. **State lọc Member:**
   - `selectedMemberId`: `string | null`.
   - `null` = Toàn bộ bots; `string` = Bot cụ thể.
3. **State xử lý Lệnh Chat:**
   - Kiểm tra `inputText.trim().startsWith('/goal')`.
   - Nếu khớp: Trích xuất phần chuỗi sau `/goal `, set vào state tạo mục tiêu và mở modal `CreateGoalModal`.

---

## 4. Kế Hoạch Kiểm Thử & Tiêu Chí Nghiệm Thu

1. **Header & Team Selection:**
   - [ ] Đổi team từ dropdown trên Top-Header cập nhật ngay danh sách member và mục tiêu tương ứng.
   - [ ] F5 hoặc tải lại trang vẫn giữ nguyên team đã chọn lần trước.
   - [ ] Nút `+` trên Top-Header mở đúng `CreateCrewModal` và tạo xong chuyển ngay sang team mới.
2. **Panel Trái - Members List:**
   - [ ] Hiển thị đầy đủ Alex (CoS) và các bot chuyên gia trong team.
   - [ ] Chọn bot làm sáng highlight, đổi tiêu đề chat sang chế độ 1-on-1.
   - [ ] Chọn "Tất cả thành viên" khôi phục lại toàn bộ hội thoại của team.
3. **Panel Giữa - 1-on-1 Chatbot & Lệnh `/goal`:**
   - [ ] Khi chọn 1 bot, tin nhắn gửi đi tự động nhắm tới bot đó; tin nhắn nhận về chỉ gồm kết quả của bot đó.
   - [ ] Gõ `/goal Dự án mới` và nhấn Enter lập tức mở modal tạo mục tiêu với tên "Dự án mới".
   - [ ] Nút `+` cạnh nút "Mục tiêu" mở modal tạo mục tiêu thành công.
4. **Panel Phải:**
   - [ ] Mặc định thu hẹp `50px`, mở rộng mượt mà khi click icon hoặc artifact.

