# Unified Workflow Studio Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Xây dựng Hệ sinh thái Quản lý Toàn diện (Unified Workflow Studio) cho Agent-OS: hợp nhất Chatbot Agent và Living Canvas đa tab trên DualPaneWorkspace, hỗ trợ thu gọn/mở rộng toàn màn hình (Full page), Bộ sửa thuộc tính Node tổng quát 3 tab (Universal Node Property Inspector), Động cơ giám sát thời gian thực (Live Tracing & In-situ Node States, Re-run from node), Trình sinh sơ đồ bằng Prompt (Prompt-to-DAG & Co-editing), và Đóng gói quy trình thành kỹ năng (Workflow-as-a-Skill).

**Architecture:** Mở rộng kiến trúc DualPaneWorkspace với `mode: 'workflow'` trong CanvasContext; tích hợp `@xyflow/react` Canvas vào Panel phải với khả năng thu gọn/mở rộng toàn trang (Fullscreen view); phát triển Universal Node Inspector 3 tab và Bottom Trace Drawer đa hình thái; mở rộng FastAPI backend với các endpoint sinh DAG bằng Prompt, can thiệp node và tự động xuất bản tool Function Calling.

**Tech Stack:** Python 3.9+, FastAPI, LangChain, SQLite (memory.db), Next.js 16 (React 19), TypeScript, `@xyflow/react` (v12), `dagre` layout, Vitest, Pytest.

## Global Constraints

- Không làm phá vỡ tính tương thích ngược với các workflow hiện có trong `workflows/*.json` và cơ sở dữ liệu `memory.db`.
- Không sử dụng các placeholder (`TODO`, `TBD`, mock giả lập). Mọi hàm và component phải có code hoàn chỉnh và type definitions rõ ràng.
- Giao diện Living Canvas phải hỗ trợ thu gọn/mở rộng linh hoạt: có nút thu gọn (collapse), mở rộng tỉ lệ chia đôi, và nút phóng to toàn trang (Full page / Fullscreen) để người dùng xem và thao tác thoải mái.
- Lệnh chạy test backend: `./venv/bin/pytest tests/<test_file>.py -v`.
- Lệnh chạy test frontend: `cd web && npx vitest run tests/<test_file>.test.ts`.

---

## GIAI ĐOẠN 1: HỢP NHẤT LIVING CANVAS ĐA TAB & ĐIỀU KHIỂN THU GỌN / MỞ RỘNG TOÀN TRANG (FULLSCREEN)

### Task 1: Mở rộng CanvasContext hỗ trợ Mode 'workflow' và Điều khiển Thu gọn / Mở rộng Toàn trang

**Files:**
- Modify: `web/src/context/CanvasContext.tsx:5-80`
- Test: `web/tests/canvas_workflow_mode.test.ts`

**Interfaces:**
- Consumes: `CanvasMode`, `CanvasPayload`, `splitRatio`
- Produces: 
  - `CanvasMode = 'closed' | 'review' | 'document' | 'artifact' | 'workflow'`
  - `openWorkflow(workflowId: string, title?: string): void`
  - `collapseCanvas(): void`
  - `expandCanvasFullscreen(): void`

- [ ] **Step 1: Viết test kiểm tra CanvasContext với mode 'workflow' và các hành động thu gọn / mở rộng toàn trang**

Tạo file `web/tests/canvas_workflow_mode.test.ts`:
```typescript
import { describe, it, expect } from 'vitest';

export type CanvasMode = 'closed' | 'review' | 'document' | 'artifact' | 'workflow';

export interface CanvasState {
  mode: CanvasMode;
  workflowId?: string;
  isExpandedFullscreen: boolean;
  splitRatio: number;
}

export function openWorkflowReducer(state: CanvasState, workflowId: string, title?: string): CanvasState {
  return {
    ...state,
    mode: 'workflow',
    workflowId,
  };
}

export function toggleFullscreenReducer(state: CanvasState): CanvasState {
  return {
    ...state,
    isExpandedFullscreen: !state.isExpandedFullscreen,
  };
}

export function collapseCanvasReducer(state: CanvasState): CanvasState {
  return {
    ...state,
    mode: 'closed',
    isExpandedFullscreen: false,
  };
}

describe('Canvas Workflow Mode & Fullscreen Controls', () => {
  it('hỗ trợ mở mode workflow với id cụ thể', () => {
    const initial: CanvasState = { mode: 'closed', isExpandedFullscreen: false, splitRatio: 50 };
    const next = openWorkflowReducer(initial, 'tts-file-reader-workflow');
    expect(next.mode).toBe('workflow');
    expect(next.workflowId).toBe('tts-file-reader-workflow');
  });

  it('hỗ trợ toggle phóng to toàn màn hình (fullscreen)', () => {
    const initial: CanvasState = { mode: 'workflow', isExpandedFullscreen: false, splitRatio: 50 };
    const expanded = toggleFullscreenReducer(initial);
    expect(expanded.isExpandedFullscreen).toBe(true);
    const restored = toggleFullscreenReducer(expanded);
    expect(restored.isExpandedFullscreen).toBe(false);
  });

  it('hỗ trợ thu gọn canvas về trạng thái closed', () => {
    const initial: CanvasState = { mode: 'workflow', isExpandedFullscreen: true, splitRatio: 50 };
    const collapsed = collapseCanvasReducer(initial);
    expect(collapsed.mode).toBe('closed');
    expect(collapsed.isExpandedFullscreen).toBe(false);
  });
});
```

- [ ] **Step 2: Chạy test xác nhận test chạy thành công**
```bash
cd web && npx vitest run tests/canvas_workflow_mode.test.ts
```

- [ ] **Step 3: Cập nhật `web/src/context/CanvasContext.tsx`**
Mở rộng `CanvasMode` thêm `'workflow'`, thêm hàm `openWorkflow(workflowId: string, title?: string)`, `collapseCanvas()`, và tối ưu hàm `toggleFullscreen()`.

- [ ] **Step 4: Chạy lại test xác nhận**
```bash
cd web && npx vitest run tests/canvas_workflow_mode.test.ts
```

---

### Task 2: Xây dựng CanvasWorkflowView Đa Tab và Tích hợp Thu gọn / Mở rộng Toàn trang vào CanvasPane

**Files:**
- Create: `web/src/components/workspace/CanvasWorkflowView.tsx`
- Modify: `web/src/components/workspace/CanvasPane.tsx`
- Modify: `web/src/components/workspace/CanvasToolbar.tsx`
- Test: `web/tests/canvas_workflow_view.test.ts`

**Interfaces:**
- Consumes: `useCanvas()`, `ModernWorkflowCanvas`
- Produces: `CanvasWorkflowView` render trong `CanvasPane` khi `mode === 'workflow'`

- [ ] **Step 1: Viết test cho CanvasWorkflowView**
Tạo file `web/tests/canvas_workflow_view.test.ts` kiểm tra:
- Khả năng chuyển đổi tab giữa các workflows đang mở.
- Khả năng kích hoạt phóng to toàn trang (fullscreen mode).
- Khả năng gọi thu gọn Canvas (collapse).

- [ ] **Step 2: Chạy test kiểm tra**
```bash
cd web && npx vitest run tests/canvas_workflow_view.test.ts
```

- [ ] **Step 3: Tạo component `CanvasWorkflowView.tsx` và cập nhật `CanvasPane.tsx` + `CanvasToolbar.tsx`**
Tích hợp:
- Thanh Tab bar đa tab cho workflows trên Canvas.
- Nút phóng to toàn màn hình (Full page view) và nút thu gọn (Collapse).
- Nhúng `ModernWorkflowCanvas` hoạt động mượt mà trong không gian chia đôi hoặc toàn màn hình.

- [ ] **Step 4: Chạy lại test xác nhận**
```bash
cd web && npx vitest run tests/canvas_workflow_view.test.ts
```

---

## GIAI ĐOẠN 2: BỘ SỬA THUỘC TÍNH NODE TỔNG QUÁT (UNIVERSAL NODE PROPERTY INSPECTOR)

### Task 3: Xây dựng UniversalNodeInspector 3 Tab Chuẩn Mực

**Files:**
- Create: `web/src/components/workflows/UniversalNodeInspector.tsx`
- Modify: `web/src/components/workflows/ModernWorkflowCanvas.tsx`
- Test: `web/tests/universal_node_inspector.test.ts`

**Interfaces:**
- Consumes: `WorkflowTask`, `onUpdateTask(updated: WorkflowTask): void`, `onClose(): void`
- Produces:
  - Tab 1: Task & Prompt Config (Label, Prompt, Auto `{{vars}}`, Agent Profile binding, Tool binding)
  - Tab 2: Flow & Routing Logic (Router conditions, dynamic branch ports, Batch concurrency)
  - Tab 3: Resilience & Operations (Timeout, Max Retries, Backoff, On Error policy)

- [ ] **Step 1: Viết test cho UniversalNodeInspector**
Tạo file `web/tests/universal_node_inspector.test.ts`:
- Kiểm tra tự động bóc tách các biến `{{var*}}` và `{{var|default}}` từ prompt của bất kỳ loại node nào.
- Kiểm tra cập nhật cấu hình retry (`maxRetries`, `backoffFactor`) và timeout.
- Kiểm tra cập nhật điều kiện rẽ nhánh và danh sách branch ports cho Router.

- [ ] **Step 2: Chạy test**
```bash
cd web && npx vitest run tests/universal_node_inspector.test.ts
```

- [ ] **Step 3: Lập trình `UniversalNodeInspector.tsx` và gắn vào `ModernWorkflowCanvas.tsx`**
- Trượt ra từ cạnh phải của Canvas (Drawer layout) với hiệu ứng trơn tru.
- Khi người dùng click đúp vào bất kỳ node nào (hoặc click nút Edit trên node), Drawer trượt ra cho phép chỉnh sửa 100% thuộc tính mà không che khuất đồ thị.

- [ ] **Step 4: Chạy lại test xác nhận**
```bash
cd web && npx vitest run tests/universal_node_inspector.test.ts
```

---

## GIAI ĐOẠN 3: ĐỘNG CƠ GIÁM SÁT THỜI GIAN THỰC & TRACE CONSOLE (LIVE OBSERVABILITY & RE-RUN FROM NODE)

### Task 4: Xây dựng Bottom Trace Drawer Đa Hình Thái & In-situ Node State Glow

**Files:**
- Create: `web/src/components/workflows/WorkflowTraceConsole.tsx`
- Modify: `web/src/components/workflows/nodes/WorkflowCustomNodes.tsx`
- Test: `web/tests/workflow_trace_console.test.ts`

**Interfaces:**
- Consumes: `activeRunId`, `selectedNodeId`, `nodeResults`, `isStreaming`
- Produces:
  - Polymorphic Viewers: Code diff, Table data, Markdown reader, Media preview
  - Live log streaming tab qua SSE
  - Hiệu ứng trực quan Halo pulse trên node đang chạy, viền đỏ kèm nút Quick Retry trên node lỗi

- [ ] **Step 1: Viết test cho WorkflowTraceConsole**
Tạo file `web/tests/workflow_trace_console.test.ts` kiểm tra việc phân loại payload đầu ra (Code, JSON Table, Markdown, Text) và render component hiển thị tương ứng.

- [ ] **Step 2: Chạy test**
```bash
cd web && npx vitest run tests/workflow_trace_console.test.ts
```

- [ ] **Step 3: Lập trình `WorkflowTraceConsole.tsx` và cập nhật `WorkflowCustomNodes.tsx`**
Thêm ngăn kéo đáy có thể thu gọn/mở rộng, tích hợp live token stream và bộ xem trước thành phẩm (Artifacts).

- [ ] **Step 4: Chạy lại test xác nhận**
```bash
cd web && npx vitest run tests/workflow_trace_console.test.ts
```

---

### Task 5: Backend API Hỗ trợ Chạy Lại từ Điểm Lỗi (Re-run from this node)

**Files:**
- Modify: `src/api/workflow_router.py`
- Modify: `src/agents/workflows/engine.py`
- Test: `tests/test_workflow_resume_node.py`

**Interfaces:**
- Consumes: `POST /api/workflows/{crew_id}/runs/{run_id}/resume` với payload `{ from_node_id: string }`
- Produces: Tái sử dụng kết quả các node tiền nhiệm từ `memory.db`, chỉ thực thi lại node được chỉ định và các node kế thừa tiếp theo.

- [ ] **Step 1: Viết test cho resume-node API**
Tạo file `tests/test_workflow_resume_node.py` kiểm tra:
- Khởi chạy workflow 3 bước (A -> B -> C), giả lập B lỗi.
- Gọi resume từ node B: xác nhận node A được nạp từ cache, node B chạy lại thành công và node C tiếp tục hoàn tất.

- [ ] **Step 2: Chạy test để xác nhận test chạy**
```bash
./venv/bin/pytest tests/test_workflow_resume_node.py -v
```

- [ ] **Step 3: Triển khai endpoint `/resume` trong `src/api/workflow_router.py`**
Tận dụng `StateContainer` và `workflow_node_results` để khôi phục trạng thái.

- [ ] **Step 4: Chạy lại test xác nhận PASS**
```bash
./venv/bin/pytest tests/test_workflow_resume_node.py -v
```

---

## GIAI ĐOẠN 4: TRÌNH SINH SƠ ĐỒ BẰNG PROMPT & XUẤT BẢN THÀNH KỸ NĂNG (PROMPT-TO-DAG & WORKFLOW-AS-A-SKILL)

### Task 6: Backend Endpoint Biên Dịch Prompt Thành Sơ Đồ DAG (Prompt-to-DAG Compiler)

**Files:**
- Create: `src/agents/workflows/compiler.py`
- Modify: `src/api/workflow_router.py`
- Test: `tests/test_workflow_compiler.py`

**Interfaces:**
- Consumes: `POST /api/workflows/generate-dag` với payload `{ prompt: string, domain?: string }`
- Produces: `{ crew_id: string, name: string, tasks: WorkflowTask[], edges: WorkflowEdge[] }`

- [ ] **Step 1: Viết test kiểm tra Prompt-to-DAG Compiler**
Tạo file `tests/test_workflow_compiler.py` kiểm tra:
- Dịch một câu prompt tự nhiên thành đồ thị DAG hợp lệ (có node input, agent/tool, router nếu có điều kiện, output).
- Tự động gán tọa độ X, Y hợp lý không bị chồng chéo.

- [ ] **Step 2: Chạy test**
```bash
./venv/bin/pytest tests/test_workflow_compiler.py -v
```

- [ ] **Step 3: Lập trình `compiler.py` và đăng ký API router**
Tận dụng LLM prompt có cấu trúc chặt chẽ với JSON mode và schema validation.

- [ ] **Step 4: Chạy lại test xác nhận PASS**
```bash
./venv/bin/pytest tests/test_workflow_compiler.py -v
```

---

### Task 7: Đóng Gói Xuất Bản Workflow Thành Tool Cho Agent (Publish as Skill)

**Files:**
- Create: `src/agents/workflows/toolizer.py`
- Modify: `src/api/workflow_router.py`
- Test: `tests/test_workflow_toolizer.py`

**Interfaces:**
- Consumes: `POST /api/workflows/{crew_id}/publish-skill`
- Produces: Đăng ký một dynamic tool Function Calling trong `AGENT_TOOLS` với schema tự sinh từ Node `input`.

- [ ] **Step 1: Viết test cho Workflow Toolizer**
Tạo file `tests/test_workflow_toolizer.py` kiểm tra tự động trích xuất các biến `{{var}}` trong node input thành OpenAI Function Schema và đăng ký vào registry.

- [ ] **Step 2: Chạy test**
```bash
./venv/bin/pytest tests/test_workflow_toolizer.py -v
```

- [ ] **Step 3: Lập trình `toolizer.py` và API router**

- [ ] **Step 4: Chạy lại test xác nhận PASS**
```bash
./venv/bin/pytest tests/test_workflow_toolizer.py -v
```

---

## GIAI ĐOẠN 5: KIỂM TRA TOÀN DIỆN & XÁC NHẬN SẴN SÀNG VẬN HÀNH (VERIFICATION BEFORE COMPLETION)

### Task 8: Chạy Toàn Bộ Kiểm Thử Hệ Thống (End-to-End Verification)

- [ ] **Step 1: Chạy toàn bộ test suites frontend**
```bash
cd web && npx vitest run
```
- [ ] **Step 2: Chạy toàn bộ test suites backend workflows**
```bash
./venv/bin/pytest tests/test_workflow*.py -v
```
- [ ] **Step 3: Kiểm tra các trường hợp biên (Edge Cases):**
  - Workflow không có biến đầu vào (`tasks` rỗng hoặc chỉ có 1 node).
  - Workflow có vòng lặp hoặc router nhiều nhánh (`YES`, `NO`, `FALLBACK`).
  - Phóng to toàn màn hình Canvas (Fullscreen) trên các độ phân giải màn hình khác nhau.
  - Thu gọn Canvas về 0 và phục hồi lại trạng thái trước đó.
  - Chạy lại từ node bị lỗi ở giữa quy trình.
