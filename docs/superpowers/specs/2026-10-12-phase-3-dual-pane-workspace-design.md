# Thiết Kế Kỹ Thuật Giai Đoạn 3: Triển Khai Dual-Pane Workspace (Chat + Living Canvas)

- **Tác giả:** Antigravity Senior Software Architect
- **Ngày tạo:** 2026-10-12
- **Trạng thái:** Sẵn sàng phê duyệt (Draft Approved)
- **Tài liệu nền tảng:**
  - `docs/plans/2026-10-12-agent-os-architecture-and-ux-refactoring-proposal.md`
  - `docs/superpowers/specs/2026-10-12-phase-1-sidebar-and-workforce-unification-design.md`
  - `docs/superpowers/specs/2026-10-12-phase-2-backend-core-and-api-standardization-design.md`

---

## 1. BỐI CẢNH & MỤC TIÊU (CONTEXT & OBJECTIVES)

### 1.1. Thực trạng hiện tại của Agent-OS
1. **Gãy đứt dòng chảy công việc khi xem tài liệu (Broken Focus Flow):**
   - Hiện tại, giao diện chính phân chia rời rạc: Tab `console` (Chat), Tab `spaces` (Living Spaces), Tab `documents` (Document Hub), Tab `kanban` (Kanban).
   - Khi Agent tạo bản nháp tài liệu (thông qua `review_space_page`), hệ thống render một card nhỏ `PageReviewCard` bên trong luồng tin nhắn chat. Nếu tài liệu dài nhiều trang (chương sách, báo cáo tài chính, tài liệu kiến trúc), card làm ngập tràn (pollute) luồng chat.
   - Khi người dùng nhấn nút *"Mở trong Living Spaces"*, hệ thống phát `CustomEvent('open-space-page')` và gọi `setActiveTab('spaces')` trong `web/src/app/page.tsx`. Thao tác này **đá người dùng ra khỏi màn hình chat hoàn toàn**, làm mất ngữ cảnh trao đổi với Agent, buộc người dùng phải click qua lại giữa các tab liên tục.
2. **Thiếu khả năng tương tác đồng thời (No Simultaneous Interaction):**
   - Người dùng không thể vừa đọc bản thảo/tài liệu ở chế độ xem đầy đủ, vừa ra lệnh bổ sung cho Agent ở khung chat ("Sửa mục 2.1 thêm dữ liệu phân tích").
3. **Mã nguồn `Chat.tsx` phình to:**
   - File `web/src/components/Chat.tsx` hiện có dung lượng hơn 60KB (~1.400 dòng), ôm đồm cả logic websocket/SSE, quản lý danh sách tin nhắn, voice call, render review card, và layout tổng thể.

### 1.2. Mục tiêu kỹ thuật & Trải nghiệm (Core Goals)
- **Kiến trúc Dual-Pane Workspace (Bố cục 2 cửa sổ song song):**
  - **Left Pane (50% mặc định, linh hoạt 30% - 70%):** Dành trọn vẹn cho dòng trao đổi, streaming tin nhắn, câu lệnh và tương tác với Agent.
  - **Right Pane (50% mặc định, có thể thu gọn/mở rộng toàn màn hình):** Dành cho **Living Canvas** (xem/soạn thảo tài liệu markdown, kiểm tra bản nháp review card, theo dõi tiến độ nhiệm vụ hoặc xem artifact).
- **Phân cách Resizable (PaneSplitter):** Cho phép kéo thả điều chỉnh độ rộng giữa hai cửa sổ mượt mà, lưu tỉ lệ kích thước vào `localStorage`.
- **Tương tác hai chiều mượt mà (Bidirectional Sync):**
  - Khi Agent phát sinh tài liệu nháp (`review_space_page`) hoặc người dùng click tài liệu: Tự động mở hoặc cập nhật trên Right Canvas.
  - Người dùng có thể bôi đen (select text) một đoạn văn trên Canvas và nhấn *"Hỏi Agent"* hoặc *"Yêu cầu sửa đoạn này"*, câu trích dẫn sẽ tự động điền vào ô chat bên trái.
- **Tương thích hoàn hảo trên thiết bị di động / màn hình hẹp:**
  - Màn hình rộng (Desktop $\ge$ 1024px): Hiển thị song song 2 cột (Dual-Pane).
  - Màn hình hẹp (Mobile/Tablet < 1024px): Tự động chuyển thành dạng 2 Tab chuyển đổi linh hoạt (Toggle Tabs: "Trò chuyện" | "Tài liệu").
- **Tái cấu trúc module hóa (De-monolithization):**
  - Tách nhỏ `Chat.tsx` thành các sub-components độc lập, mỗi file $\le 300$ dòng.

---

## 2. KIẾN TRÚC BỐ CỤC GIAO DIỆN (UI ARCHITECTURE & COMPONENT TREE)

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                                 DualPaneWorkspace                                      │
├────────────────────────────────────────┬────┬──────────────────────────────────────────┤
│           Left Pane: ChatStream        │ || │         Right Pane: LivingCanvas         │
│                 (30% - 70%)            │ || │               (70% - 30%)                │
├────────────────────────────────────────┼────┼──────────────────────────────────────────┤
│ ┌────────────────────────────────────┐ │ || │ ┌──────────────────────────────────────┐ │
│ │ Header: Active Agent & Model       │ │ || │ │ CanvasToolbar:                       │ │
│ ├────────────────────────────────────┤ │ || │ │ [📄 Title] [Rev #] [View/Edit] [⛶][✕]│ │
│ │ ChatMessageList:                   │ │ || │ ├──────────────────────────────────────┤ │
│ │ • User Prompt                      │ │ || │ │ CanvasBody:                          │ │
│ │ • Agent Response (Streaming)       │ │ || │ │  Chế độ 1: PageReview (Review Card)  │ │
│ │ • Inline Review Pill -> [Mở Canvas]│ │ || │ │  Chế độ 2: Living Space Page (Live)  │ │
│ ├────────────────────────────────────┤ │ || │ │  Chế độ 3: Mission / Artifact Viewer │ │
│ │ ChatInputBar:                      │ │ || │ ├──────────────────────────────────────┤ │
│ │ • Prompt text input                │ │ || │ │ CanvasFooter:                        │ │
│ │ • Voice Call Trigger               │ │ || │ │ [✅ Phê duyệt] [✏️ Lưu] [💬 Thảo luận]│ │
│ └────────────────────────────────────┘ │ || │ └──────────────────────────────────────┘ │
└────────────────────────────────────────┴────┴──────────────────────────────────────────┘
```

### 2.1. Phân cấp Component mới (`web/src/components/workspace/`)
```
web/src/
├── context/
│   └── CanvasContext.tsx               # State quản lý Canvas toàn cục (Mở/Đóng, Dữ liệu, Split ratio)
├── components/
│   ├── workspace/
│   │   ├── DualPaneWorkspace.tsx       # Container chính điều phối 2 pane & splitter
│   │   ├── PaneSplitter.tsx            # Divider kéo thả thay đổi kích thước chuột
│   │   ├── CanvasPane.tsx              # Khung cửa sổ bên phải
│   │   ├── CanvasToolbar.tsx           # Thanh điều hướng (Thu phóng, Đóng, Chuyển View/Edit/Diff)
│   │   ├── CanvasReviewView.tsx        # Trình duyệt bản thảo nháp từ Agent (Approve/Decline/Diff)
│   │   ├── CanvasDocumentView.tsx      # Trình soạn thảo & đọc markdown cho Living Spaces
│   │   └── CanvasArtifactView.tsx      # Trình xem sản phẩm xuất bản (Code, Image, Table)
│   └── chat/
│       ├── ChatPane.tsx                # Tách phần luồng chat sạch sẽ ra khỏi layout cũ
│       ├── ChatMessageList.tsx         # Render danh sách tin nhắn và tool calls
│       ├── ChatInputBar.tsx            # Ô nhập liệu, upload file, trigger voice call
│       └── PageReviewCard.tsx          # Card tinh gọn trong chat (bấm vào kích hoạt Canvas bên phải)
```

---

## 3. MÔ HÌNH TRẠNG THÁI & DỮ LIỆU (STATE MANAGEMENT & EVENT BUS)

### 3.1. `CanvasContext` (`web/src/context/CanvasContext.tsx`)
Quản lý trạng thái chia sẻ giữa luồng Chat và Canvas cửa sổ bên phải:

```typescript
export type CanvasMode = 'closed' | 'review' | 'document' | 'artifact';

export interface CanvasPayload {
  // Đối với review nháp từ Agent
  reviewId?: string;
  // Đối với trang trong Living Space
  spaceId?: string;
  pageId?: string;
  revision?: number;
  // Dữ liệu nội dung
  title: string;
  content: string;
  author?: string;
  notes?: string;
  status?: 'pending' | 'approved' | 'declined';
  // Dành cho artifact xuất bản
  artifactPath?: string;
  artifactType?: 'markdown' | 'image' | 'code' | 'json';
}

export interface CanvasContextType {
  mode: CanvasMode;
  payload: CanvasPayload | null;
  splitRatio: number; // Phần trăm bề rộng Left Pane (ví dụ: 50 = 50%)
  isExpandedFullscreen: boolean;
  
  // Actions
  openReview: (reviewData: CanvasPayload) => void;
  openDocument: (spaceId: string, pageId: string) => Promise<void>;
  openArtifact: (path: string, type: string) => void;
  closeCanvas: () => void;
  toggleFullscreen: () => void;
  setSplitRatio: (ratio: number) => void;
  updateCanvasContent: (newContent: string) => void;
}
```

### 3.2. Lưu trữ cấu hình người dùng (Persistence)
- Tỉ lệ `splitRatio` được tự động ghi nhận vào `localStorage.getItem('agent_os_canvas_split_ratio')` (giá trị mặc định: `50`, giới hạn `[30, 75]`).
- Khi người dùng refresh trang, bố cục giữ nguyên tỷ lệ chia màn hình đã chọn.

### 3.3. Tương thích ngược sự kiện (Event Bridge)
- **`open-space-page` CustomEvent:**
  Khi bất kỳ thành phần nào (như `PageReviewCard`, `DocumentHub`, hoặc `SmartNotes`) phát sự kiện `open-space-page`:
  ```typescript
  window.dispatchEvent(new CustomEvent('open-space-page', {
    detail: { spaceId: '...', pageId: '...', mode: 'dual-pane' }
  }));
  ```
  `DualPaneWorkspace` sẽ chặn sự kiện và tự động mở trang đó trên **Canvas Pane bên phải** thay vì gọi `setActiveTab('spaces')` như trước.
- Cung cấp nút *"Phóng to sang Living Spaces"* trên toolbar nếu người dùng có nhu cầu chuyển hẳn sang không gian quản trị thư mục đầy đủ.

---

## 4. CHI TIẾT CÁC TÍNH NĂNG TRÊN LIVING CANVAS (RIGHT PANE)

### 4.1. Chế độ Duyệt Bản Thảo (`CanvasReviewView`)
Khi Agent tạo ra một bản nháp qua tool `review_space_page`:
1. **Header thông tin bản nháp:**
   - Tiêu đề tài liệu, tên Space đích, tag trạng thái (`PENDING REVIEW`, `APPROVED`, `DECLINED`).
   - Ghi chú từ Agent (Prompt rationale).
2. **Body đa chế độ:**
   - **Render Preview:** Hiển thị Markdown chuẩn GitHub Flavored Markdown, hỗ trợ biểu thức toán học KaTeX, Mermaid diagrams, code syntax highlighting.
   - **Side-by-Side Diff (nếu là trang đã tồn tại):** So sánh trực quan giữa phiên bản trước đó (`Revision N-1`) và bản đề xuất của Agent (`Revision N`).
   - **Inline Edit:** Cho phép người dùng chỉnh sửa trực tiếp câu từ trên văn bản trước khi phê duyệt.
3. **Thanh tác vụ (Action Bar):**
   - Nút `[✅ Phê Duyệt & Lưu Vào Space]`: Gọi API `/api/v1/spaces/reviews/{id}/approve` -> Tự động ghi vào Space và cập nhật trạng thái tin nhắn bên Chat.
   - Nút `[❌ Từ Chối]`: Mở modal nhập lý do và gửi phản hồi cho Agent.
   - Nút `[💬 Nhờ Agent Sửa Thêm]`: Chèn prompt vào khung chat yêu cầu Agent hoàn thiện tiếp.

### 4.2. Chế độ Xem & Soạn Thảo Tài Liệu (`CanvasDocumentView`)
- Xem và chỉnh sửa trực tiếp các trang trong Living Space (`SpaceRepository`).
- Tích hợp tính năng **Optimistic Locking**:
  - Khi người dùng bấm `Sửa`, gọi API acquire lock `/api/v1/spaces/pages/{id}/lock` để tránh Agent hoặc phiên làm việc khác ghi đè.
  - Tự động release lock khi đóng Canvas hoặc chuyển trang.
- Nút xem lịch sử phiên bản (`Revision History`) dạng timeline nhỏ gọn.

### 4.3. Tương tác Chọn Văn Bản (Text Selection -> Chat Prompt Quote)
- Khi người dùng bôi đen văn bản trên Canvas bên phải, một popup nhỏ xuất hiện: `[💬 Trích dẫn vào Chat]`.
- Khi bấm: Khung nhập liệu `ChatInputBar` bên trái tự động nhận nội dung:
  ```markdown
  > [Trích từ "Báo cáo xu hướng AI", trang 2]:
  > "Trong năm 2026, các hệ thống AI chuyển dịch sang mô hình multi-agent..."
  
  Hãy giải thích chi tiết hơn và bổ sung ví dụ minh họa cho nhận định này.
  ```

---

## 5. KẾ HOẠCH BẢO ĐẢM TƯƠNG THÍCH & PHÒNG NGỪA RỦI RO (RISK MITIGATION)

| Nguy cơ tiềm ẩn | Biện pháp kỹ thuật kiểm soát |
| :--- | :--- |
| **Giao diện bị giật (Lag) khi resize Splitter** | Sử dụng CSS `will-change: width`, throttling/requestAnimationFrame khi lắng nghe sự kiện `mousemove`, chỉ lưu vào `localStorage` khi `mouseup`. |
| **Bể layout trên màn hình nhỏ (< 1024px)** | CSS Media Query: Trên mobile tự động gập Canvas, hiển thị nút toggle bar nổi `[Xem Bản Thảo (1)]` hoặc full-width drawer. |
| **Conflict giữa Stream tin nhắn và Review Card** | Dùng React Memo và cô lập Context: Việc gõ chat hoặc stream text không làm re-render toàn bộ Markdown Canvas bên phải. |
| **Gãy các chức năng cũ của `Chat.tsx` (Voice, PTY, Tools)** | Giữ nguyên toàn bộ logic xử lý WebSocket, SSE, LLM Fallback và Audio Hook; chỉ tái cấu trúc tầng container và tách nhỏ component hiển thị. |

---

## 6. KẾ HOẠCH TRIỂN KHAI THEO PHƯƠNG THỨC SUBAGENT-DRIVEN (IMPLEMENTATION PLAN PHASING)

Quá trình triển khai Giai đoạn 3 sẽ gồm 7 bước TDD tuần tự:

1. **Bước 1 (Context & State):** Xây dựng `CanvasContext.tsx` và test bộ quản lý trạng thái (`tests/canvas_context.test.tsx`).
2. **Bước 2 (Splitter & Layout):** Xây dựng `PaneSplitter.tsx` và `DualPaneWorkspace.tsx` với cơ chế kéo thả resize và responsive breakpoints.
3. **Bước 3 (Canvas Toolbar & Views):** Xây dựng `CanvasToolbar.tsx`, `CanvasReviewView.tsx`, `CanvasDocumentView.tsx`.
4. **Bước 4 (Modularize Chat):** Tách `Chat.tsx` thành `ChatPane.tsx`, `ChatMessageList.tsx`, `ChatInputBar.tsx`.
5. **Bước 5 (Tích hợp Dual-Pane vào `page.tsx`):** Kết nối `DualPaneWorkspace` làm màn hình chính cho Tab `console` (Trò chuyện & Canvas).
6. **Bước 6 (Text Selection Quote Bridge):** Triển khai cơ chế trích dẫn văn bản từ Canvas vào ô chat.
7. **Bước 7 (E2E Verification & Audit):** Chạy toàn bộ test suites (`Vitest` frontend + `pytest` backend), kiểm tra responsive và kiểm định trước khi hoàn tất.

---

## 7. TIÊU CHÍ NGHIỆM THU (ACCEPTANCE CRITERIA)

- [ ] Khi Agent phát sinh tài liệu nháp (`review_space_page`), cửa sổ Canvas bên phải tự động mở hiển thị bản nháp mà không làm chuyển tab hoặc gián đoạn luồng chat.
- [ ] Người dùng có thể kéo thả thanh `PaneSplitter` để điều chỉnh tỷ lệ 2 pane (ví dụ: 40/60, 50/50, 70/30) và tỷ lệ này được lưu lại qua các phiên làm việc.
- [ ] Người dùng có thể duyệt (Approve) hoặc từ chối (Decline) bản nháp trực tiếp trên Canvas bên phải.
- [ ] Khi chọn văn bản trên Canvas và bấm "Trích dẫn vào Chat", nội dung được format trích dẫn đưa thẳng vào ô chat bên trái.
- [ ] Trên màn hình di động (< 1024px), giao diện tự động chuyển đổi thành dạng tab đơn có thể chuyển qua lại mượt mà không vỡ layout.
- [ ] Toàn bộ 24 backend tests và toàn bộ frontend vitest tests tiếp tục vượt qua 100% không gặp lỗi hồi quy.
