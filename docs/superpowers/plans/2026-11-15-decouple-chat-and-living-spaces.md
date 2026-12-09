# Kế hoạch Tinh chỉnh & Phân tách Hoàn toàn Chatbot và Living Spaces

> **Mục tiêu:** Tách rời hoàn toàn giao diện Chatbot và Living Spaces nhằm giải phóng không gian, xóa bỏ xung đột mô hình tư duy (Mental Model), mang lại trải nghiệm tinh gọn, không rắc rối cho người dùng nhưng vẫn giữ nguyên sức mạnh liên kết dữ liệu ngầm (RAG & Lưu trữ).

---

## 1. Tổng quan Thiết kế Phân tách (Decoupling Architecture)

```mermaid
graph TD
    subgraph "1. Chatbot Console (Tinh gọn & Đàm thoại)"
        ChatUI["Khung Chat Chính"]
        MsgList["Danh sách Tin nhắn"]
        SaveBtn["Nút '📥 Lưu vào Space' (1-chạm)"]
        MsgList --> SaveBtn
    end

    subgraph "2. Cầu nối Ngầm (Data-level, Không rắc rối)"
        RAGTool["RAG Vector Search (Tự động tra cứu)"]
        SaveModal["Modal Lưu trang nhanh (Title + Chọn Space)"]
        SaveBtn --> SaveModal
    end

    subgraph "3. Living Spaces (Studio Soạn thảo & Xuất bản)"
        SpaceTree["Cây Thư mục & Quản lý Space"]
        MarkdownEditor["Trình soạn thảo Split/Full Screen"]
        InlineAI["Floating AI Toolbar (Notion AI style)"]
        ExportEngine["Công cụ Xuất bản (PDF/EPUB/DOCX)"]
        SaveModal -.->|"Tạo trang mới"| SpaceTree
        MarkdownEditor --> InlineAI
    end

    ChatUI -.->|"Tự động tra cứu tri thức"| RAGTool
    RAGTool -.->|"Truy vấn pgvector"| SpaceTree
```

---

## 2. Kế hoạch Triển khai theo từng Nhiệm vụ (Bite-Sized Tasks)

### Nhiệm vụ 1: Dọn dẹp Giao diện Chatbot & Canvas
**Mục tiêu:** Trả lại cho Chatbot không gian sạch sẽ, không có các dropdown và thanh công cụ Space gây rối mắt.

- [ ] **Gỡ bỏ Space Selector ở Chat Input Bar (`web/src/components/Chat.tsx`)**:
  - Xóa bỏ dropdown `<select value={selectedSpaceId} ...>` ở thanh công cụ phía trên input.
  - Xóa bỏ state `selectedSpaceId` và lời gọi API lấy danh sách space trong Chat.
  - Loại bỏ các logic ràng buộc `space_id` khi gửi tin nhắn từ Chat.
- [ ] **Dọn dẹp Canvas Toolbar (`web/src/components/workspace/CanvasToolbar.tsx`)**:
  - Gỡ bỏ nút "Trang Spaces" và menu chọn trang Living Spaces trong Canvas.
  - Trả Canvas về đúng chức năng gốc: hiển thị Artifacts tạm thời, code run, sơ đồ biểu đồ trực quan do Chat sinh ra.
- [ ] **Dọn dẹp Bridge ép giao diện (`web/src/components/workspace/DualPaneWorkspace.tsx`)**:
  - Gỡ bỏ listener sự kiện `open-space-page` đang ép Dual-Pane mở Living Spaces đè lên màn hình Chat.

---

### Nhiệm vụ 2: Thêm Tính năng 1-chạm "Lưu câu trả lời vào Living Spaces"
**Mục tiêu:** Cho phép người dùng chuyển kết quả nghiên cứu/sáng tác từ Chatbot vào Living Spaces một cách nhẹ nhàng, tự nhiên khi họ chủ động muốn lưu trữ.

- [ ] **Tạo Modal gọn nhẹ `SaveToSpaceModal.tsx` (`web/src/components/common/SaveToSpaceModal.tsx`)**:
  - Dropdown chọn Space mục tiêu (lấy danh sách từ `/api/spaces`).
  - Ô nhập tiêu đề trang (tự động trích xuất từ thẻ `# Tiêu đề` đầu tiên hoặc dòng đầu của tin nhắn, cho phép sửa).
  - Khung xem trước ngắn gọn (preview snippet).
  - Nút `Lưu vào Space`.
  - Khi lưu thành công: hiển thị thông báo nhẹ (Toast) kèm nút `Mở trong Living Spaces` để chuyển tab ngay nếu muốn.
- [ ] **Gắn nút `[📥 Lưu vào Space]` vào tin nhắn của Bot (`web/src/components/chat/ChatMessageItem.tsx`)**:
  - Nằm ở thanh công cụ dưới mỗi tin nhắn Assistant (cùng hàng với Copy, Dubbing).
  - Khi click: mở `SaveToSpaceModal` với nội dung markdown của tin nhắn đó.
- [ ] **Tinh chỉnh `PageReviewCard.tsx` (`web/src/components/chat/PageReviewCard.tsx`)**:
  - Không ép mở Canvas Dual-Pane nữa.
  - Nút "Xem trang" sẽ kích hoạt chuyển tab sang tab `spaces` với space_id và page_id được chọn sẵn.

---

### Nhiệm vụ 3: Tinh giản Living Spaces & Nâng cấp Inline AI Toolbar
**Mục tiêu:** Biến Living Spaces thành Studio tập trung cao độ; loại bỏ khung chat thứ hai (Copilot drawer) và nâng cấp thanh công cụ nổi thành trợ lý viết lách thông minh ngay trên văn bản (Notion AI style).

- [ ] **Gỡ bỏ Space Copilot Drawer thừa thãi (`web/src/components/spaces/editor/FloatingAiToolbar.tsx`)**:
  - Xóa bỏ nút tròn nổi góc dưới phải (`Space Copilot`).
  - Xóa bỏ thanh trượt Copilot Drawer 400px (vì đã có Chatbot ở ngoài, không cần lặp lại một phòng chat thứ 2 bên trong Space).
  - Xóa các logic quản lý `copilotMessages`, `copilotSessionId`.
- [ ] **Nâng cấp Floating Toolbar thành Inline AI Assistant mạnh mẽ**:
  - Giữ nguyên popup nổi tự động xuất hiện khi bôi đen đoạn văn bản trong `textarea`:
    - ✨ **Sắc nét (Improve)**: Viết lại đoạn văn trau chuốt, mạch lạc hơn.
    - ✂️ **Tóm tắt (Summarize)**: Rút ngắn ý chính.
    - 📊 **Tạo Bảng (Table)**: Chuyển dữ liệu liệt kê thành bảng Markdown.
    - 🧜 **Sơ đồ Mermaid (Mermaid)**: Trực quan hóa đoạn văn thành flowchart/sequence diagram.
    - 🌐 **Dịch văn bản (Translate)**: Dịch thuật ngữ/đoạn văn sang Tiếng Việt/Tiếng Anh.
  - Thêm ô nhập Prompt tùy biến nhanh: `[✨ Yêu cầu AI sửa đổi đoạn này...]` (người dùng nhập: "thêm số liệu", "viết theo giọng văn châm biếm", "đổi ngôi thứ nhất").
  - Cho phép xem trước diff và bấm `Áp dụng` hoặc `Hủy` trực tiếp tại chỗ.
- [ ] **Dọn dẹp `SpacePageEditor.tsx` & `SpaceWorkspace.tsx`**:
  - Xóa bỏ các nút "Sáng tác cùng AI (Canvas)" gây chuyển hướng vòng vèo sang Chat.
  - Đảm bảo các chế độ Xem / Soạn thảo / Chia đôi và Lịch sử phiên bản hoạt động trơn tru 100%.

---

### Nhiệm vụ 4: Nâng cấp RAG Ngầm Thông minh (Không bắt buộc cấu hình)
**Mục tiêu:** AI trong Chatbot tự động có khả năng tra cứu vào tri thức Living Spaces khi cần thiết, người dùng không cần phải "chọn Space trước khi hỏi".

- [ ] **Mở rộng phạm vi tìm kiếm của Tool `search_space_knowledge` (`src/api/tools/space_tools.py`)**:
  - Cho phép tham số `space_id` là tùy chọn (`Optional[str] = None`).
  - Nếu `space_id` không được truyền: tự động tìm kiếm semantic search trên toàn bộ kho tri thức Living Spaces của người dùng (hoặc giới hạn trong top không gian hoạt động gần nhất).
  - Cho phép Agent nhận diện câu hỏi như: *"Trong tài liệu của tôi...", "Kiến trúc hệ thống được quy định thế nào trong Space...", "Tìm kiếm ghi chú về..."* và tự động gọi tool.
- [ ] **Cập nhật Tool Scoper (`src/agents/tool_scoper.py`)**:
  - Luôn cấp quyền truy cập `search_space_knowledge` cho các Agent nghiên cứu/trợ lý chính trong Chat, không yêu cầu session phải bind cứng với `space_id`.

---

### Nhiệm vụ 5: Kiểm chứng Tự động & Hồi quy (Verification)
- [ ] Chạy kiểm tra TypeScript (`tsc --noEmit`).
- [ ] Cập nhật và chạy bộ test frontend vitest (`tests/spaces_*.test.ts`, `tests/chat_*.test.ts`).
- [ ] Chạy bộ test backend pytest (`tests/test_living_spaces_evolution.py`).
- [ ] Kiểm thử luồng người dùng thực tế:
  1. Vào Chat: Giao diện rộng rãi, không có dropdown Space, chat bình thường.
  2. Bấm nút `[📥 Lưu vào Space]` dưới tin nhắn dài -> Modal hiện lên -> Chọn Space -> Lưu thành công.
  3. Vào Living Spaces: Toàn màn hình, bôi đen văn bản -> Toolbar nổi hiện lên -> Bấm trau chuốt / tạo bảng -> Nội dung cập nhật tại chỗ mượt mà.
  4. Xuất bản PDF/EPUB/DOCX hoạt động hoàn hảo.
