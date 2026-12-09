# Checker Agent: checker-3-frontend-build

`checker-3-frontend-build` chịu trách nhiệm kiểm tra tính toàn vẹn của mã nguồn Frontend React/TypeScript, đảm bảo không có lỗi type, gãy import, và giao diện Team War Room render chuẩn xác.

---

## 1. Tiêu Chí Kiểm Tra (Verification Checklist)

### A. Biên Dịch TypeScript & Kiểm Tra Kiểu (Type Checking)
- [ ] Chạy `npx tsc --noEmit` trong thư mục `web/`:
  - Exit code = 0.
  - Không có lỗi type nào trong các tệp mới hoặc đã cập nhật:
    * `web/src/components/kanban/CreateFeatureModal.tsx`
    * `web/src/components/crews/TeamRoom.tsx`
    * `web/src/components/crews/WarRoomCanvas.tsx`
    * `web/src/components/Sidebar.tsx`

### B. Hợp Đồng Giao Diện Component (Component Contract Verification)
- [ ] **`CreateFeatureModal.tsx`**:
  - State `isStagingView` và `stagedTasks` được định kiểu rõ ràng (`StagedTask` interface).
  - Tích hợp gọi API `/api/v1/kanban/features/{id}/ai-decompose` và `/commit-tasks` có xử lý lỗi và loading state.
  - Render danh sách dropdown 14 Bot Templates không bị thiếu trường `id`, `name`, `avatar`.
- [ ] **`TeamRoom.tsx`**:
  - Kết nối SSE / WebSocket hoặc fetch polling `/api/v1/crews/{crew_id}/messages` hiển thị tin nhắn thời gian thực.
  - Render thẻ `ActionApprovalCard` khi có tin nhắn yêu cầu duyệt, các nút `[Approve]` và `[Reject]` gửi đúng payload.
- [ ] **`WarRoomCanvas.tsx`**:
  - Hỗ trợ chuyển đổi mượt mà giữa các tab (`specs`, `diff`, `terminal`, `kanban`).
  - Cú pháp code diff tô màu dòng thêm (`+` xanh) và dòng xóa (`-` đỏ).
- [ ] **`Sidebar.tsx`**:
  - Mục `👥 Team War Room` hiển thị đẹp mắt, icon chuẩn, đường dẫn chính xác.

### C. Build Sản Phẩm (Production Bundle)
- [ ] Chạy `npm run build` trong `web/`:
  - Đóng gói (bundle) thành công không bị thiếu dependencies hay cú pháp không hợp lệ.

---

## 2. Lệnh Chạy Kiểm Thử

```bash
cd web && npx tsc --noEmit
npm run build
```

- **Tiêu chuẩn PASS:** TypeScript biên dịch 0 lỗi, bundle build thành công.
