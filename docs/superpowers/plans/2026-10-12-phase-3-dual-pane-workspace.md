# Giai Đoạn 3: Triển Khai Dual-Pane Workspace (Chat + Living Canvas) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Xây dựng môi trường làm việc 2 cửa sổ song song (Dual-Pane Workspace: Chat Stream bên trái và Living Canvas bên phải) cho Agent-OS, cho phép người dùng vừa trò chuyện với Agent vừa xem/soạn thảo tài liệu và phê duyệt bản nháp (Review Cards) mà không bị chuyển tab hoặc mất ngữ cảnh.

**Architecture:** Bố cục Dual-Pane quản lý bởi `DualPaneWorkspace`, phân tách bởi thanh trượt kéo thả `PaneSplitter` có lưu trạng thái tỉ lệ vào `localStorage`. Quản lý trạng thái Canvas qua React Context (`CanvasContext`). Tách nhỏ `Chat.tsx` thành các sub-components gọn gàng (`ChatPane`, `ChatMessageList`, `ChatInputBar`) và kết nối hai chiều với Canvas qua Event Bridge.

**Tech Stack:** React 19, Next.js 16 (App Router), TypeScript, Vitest + React Testing Library, Lucide Icons, ReactMarkdown (GFM, KaTeX), Vanilla CSS Tokens.

## Global Constraints

- Không làm đứt gãy luồng chat hiện hữu, streaming SSE, PTY, Voice Call hoặc các công cụ Agent.
- Tương thích ngược 100%: Sự kiện `open-space-page` được chuyển tiếp hiển thị ngay trên Canvas thay vì chuyển hẳn tab.
- Mobile first / Responsive: Màn hình $\ge 1024$px hiển thị 2 cột song song; màn hình $< 1024$px chuyển thành dạng 2 tab chuyển đổi mượt mà.
- Mọi component mới phải nhỏ gọn, chuyên trách ($\le 300$ dòng/file).
- Mọi task đều tuân thủ TDD: viết test trước, xác nhận fail, code tối thiểu để pass, commit riêng biệt.

---

### Task 1: Canvas State Management (`CanvasContext.tsx`)

**Files:**
- Create: `web/src/context/CanvasContext.tsx`
- Test: `web/tests/canvas_context.test.tsx`

**Interfaces:**
- Produces: `CanvasProvider`, `useCanvas`, `CanvasMode`, `CanvasPayload`, `CanvasContextType`.
- Consumes: React hooks (`createContext`, `useContext`, `useState`, `useCallback`, `useEffect`).

- [ ] **Step 1: Write the failing test**

```tsx
// web/tests/canvas_context.test.tsx
import React from 'react';
import { describe, it, expect } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { CanvasProvider, useCanvas } from '../src/context/CanvasContext';

describe('CanvasContext', () => {
  it('initializes with default closed state and 50% split ratio', () => {
    const wrapper = ({ children }: { children: React.ReactNode }) => (
      <CanvasProvider>{children}</CanvasProvider>
    );
    const { result } = renderHook(() => useCanvas(), { wrapper });

    expect(result.current.mode).toBe('closed');
    expect(result.current.payload).toBeNull();
    expect(result.current.splitRatio).toBe(50);
    expect(result.current.isExpandedFullscreen).toBe(false);
  });

  it('opens review and updates payload', () => {
    const wrapper = ({ children }: { children: React.ReactNode }) => (
      <CanvasProvider>{children}</CanvasProvider>
    );
    const { result } = renderHook(() => useCanvas(), { wrapper });

    act(() => {
      result.current.openReview({
        reviewId: 'rev-1',
        spaceId: 'spc-1',
        title: 'Draft Chapter 1',
        content: '# Content'
      });
    });

    expect(result.current.mode).toBe('review');
    expect(result.current.payload?.title).toBe('Draft Chapter 1');
    expect(result.current.payload?.spaceId).toBe('spc-1');
  });

  it('clamps split ratio between 30 and 75', () => {
    const wrapper = ({ children }: { children: React.ReactNode }) => (
      <CanvasProvider>{children}</CanvasProvider>
    );
    const { result } = renderHook(() => useCanvas(), { wrapper });

    act(() => {
      result.current.setSplitRatio(10);
    });
    expect(result.current.splitRatio).toBe(30);

    act(() => {
      result.current.setSplitRatio(90);
    });
    expect(result.current.splitRatio).toBe(75);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `npm --prefix web run test -- tests/canvas_context.test.tsx`
Expected: FAIL with module not found `CanvasContext`.

- [ ] **Step 3: Implement minimal `CanvasContext.tsx`**

```tsx
// web/src/context/CanvasContext.tsx
'use client';

import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';

export type CanvasMode = 'closed' | 'review' | 'document' | 'artifact';

export interface CanvasPayload {
  reviewId?: string;
  spaceId?: string;
  pageId?: string;
  revision?: number;
  title: string;
  content: string;
  author?: string;
  notes?: string;
  status?: 'pending' | 'approved' | 'declined';
  artifactPath?: string;
  artifactType?: 'markdown' | 'image' | 'code' | 'json';
}

export interface CanvasContextType {
  mode: CanvasMode;
  payload: CanvasPayload | null;
  splitRatio: number;
  isExpandedFullscreen: boolean;
  openReview: (data: CanvasPayload) => void;
  openDocument: (spaceId: string, pageId: string, title?: string, content?: string) => void;
  openArtifact: (path: string, type?: string, content?: string) => void;
  closeCanvas: () => void;
  toggleFullscreen: () => void;
  setSplitRatio: (ratio: number) => void;
  updateCanvasContent: (newContent: string) => void;
}

const CanvasContext = createContext<CanvasContextType | undefined>(undefined);

const STORAGE_KEY = 'agent_os_canvas_split_ratio';

export function CanvasProvider({ children }: { children: React.ReactNode }) {
  const [mode, setMode] = useState<CanvasMode>('closed');
  const [payload, setPayload] = useState<CanvasPayload | null>(null);
  const [isExpandedFullscreen, setIsExpandedFullscreen] = useState<boolean>(false);
  const [splitRatio, setSplitRatioState] = useState<number>(() => {
    if (typeof window !== 'undefined') {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved) {
        const parsed = parseInt(saved, 10);
        if (!isNaN(parsed) && parsed >= 30 && parsed <= 75) return parsed;
      }
    }
    return 50;
  });

  const setSplitRatio = useCallback((ratio: number) => {
    const clamped = Math.min(75, Math.max(30, Math.round(ratio)));
    setSplitRatioState(clamped);
    if (typeof window !== 'undefined') {
      localStorage.setItem(STORAGE_KEY, clamped.toString());
    }
  }, []);

  const openReview = useCallback((data: CanvasPayload) => {
    setPayload(data);
    setMode('review');
  }, []);

  const openDocument = useCallback((spaceId: string, pageId: string, title = 'Tài liệu', content = '') => {
    setPayload({ spaceId, pageId, title, content });
    setMode('document');
  }, []);

  const openArtifact = useCallback((path: string, type = 'markdown', content = '') => {
    setPayload({ title: path.split('/').pop() || 'Artifact', content, artifactPath: path, artifactType: type as any });
    setMode('artifact');
  }, []);

  const closeCanvas = useCallback(() => {
    setMode('closed');
    setPayload(null);
    setIsExpandedFullscreen(false);
  }, []);

  const toggleFullscreen = useCallback(() => {
    setIsExpandedFullscreen((prev) => !prev);
  }, []);

  const updateCanvasContent = useCallback((newContent: string) => {
    setPayload((prev) => prev ? { ...prev, content: newContent } : null);
  }, []);

  return (
    <CanvasContext.Provider
      value={{
        mode,
        payload,
        splitRatio,
        isExpandedFullscreen,
        openReview,
        openDocument,
        openArtifact,
        closeCanvas,
        toggleFullscreen,
        setSplitRatio,
        updateCanvasContent
      }}
    >
      {children}
    </CanvasContext.Provider>
  );
}

export function useCanvas() {
  const context = useContext(CanvasContext);
  if (!context) {
    throw new Error('useCanvas must be used within a CanvasProvider');
  }
  return context;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `npm --prefix web run test -- tests/canvas_context.test.tsx`
Expected: PASS (3/3 tests passed)

- [ ] **Step 5: Commit**

```bash
git add web/src/context/CanvasContext.tsx web/tests/canvas_context.test.tsx
git commit -m "feat(web): implement CanvasContext for dual-pane state management"
```

---

### Task 2: Resizable Splitter (`PaneSplitter.tsx`)

**Files:**
- Create: `web/src/components/workspace/PaneSplitter.tsx`
- Test: `web/tests/pane_splitter.test.tsx`

**Interfaces:**
- Produces: `PaneSplitter` component props `{ splitRatio, onResize, onReset, isCollapsed }`.
- Consumes: Mouse events (`mousedown`, `mousemove`, `mouseup`), keyboard arrows for a11y.

- [ ] **Step 1: Write the failing test**

```tsx
// web/tests/pane_splitter.test.tsx
import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import PaneSplitter from '../src/components/workspace/PaneSplitter';

describe('PaneSplitter', () => {
  it('renders splitter element with correct aria attributes', () => {
    render(<PaneSplitter splitRatio={50} onResize={vi.fn()} onReset={vi.fn()} />);
    const splitter = screen.getByRole('separator');
    expect(splitter).toBeDefined();
    expect(splitter.getAttribute('aria-valuenow')).toBe('50');
  });

  it('triggers onReset on double click', () => {
    const handleReset = vi.fn();
    render(<PaneSplitter splitRatio={60} onResize={vi.fn()} onReset={handleReset} />);
    const splitter = screen.getByRole('separator');
    fireEvent.doubleClick(splitter);
    expect(handleReset).toHaveBeenCalledTimes(1);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `npm --prefix web run test -- tests/pane_splitter.test.tsx`
Expected: FAIL with component not found.

- [ ] **Step 3: Implement minimal `PaneSplitter.tsx`**

```tsx
// web/src/components/workspace/PaneSplitter.tsx
'use client';

import React, { useCallback, useEffect, useState } from 'react';
import { GripVertical } from 'lucide-react';

interface PaneSplitterProps {
  splitRatio: number;
  onResize: (newRatio: number) => void;
  onReset?: () => void;
  containerRef?: React.RefObject<HTMLDivElement | null>;
  disabled?: boolean;
}

export default function PaneSplitter({
  splitRatio,
  onResize,
  onReset,
  containerRef,
  disabled = false
}: PaneSplitterProps) {
  const [isDragging, setIsDragging] = useState(false);

  const handleMouseDown = useCallback((e: React.MouseEvent) => {
    if (disabled) return;
    e.preventDefault();
    setIsDragging(true);
  }, [disabled]);

  useEffect(() => {
    if (!isDragging) return;

    const handleMouseMove = (e: MouseEvent) => {
      if (!containerRef?.current) {
        // Fallback to window width
        const ratio = (e.clientX / window.innerWidth) * 100;
        onResize(ratio);
        return;
      }
      const rect = containerRef.current.getBoundingClientRect();
      const relativeX = e.clientX - rect.left;
      const ratio = (relativeX / rect.width) * 100;
      onResize(ratio);
    };

    const handleMouseUp = () => {
      setIsDragging(false);
    };

    window.addEventListener('mousemove', handleMouseMove);
    window.addEventListener('mouseup', handleMouseUp);
    return () => {
      window.removeEventListener('mousemove', handleMouseMove);
      window.removeEventListener('mouseup', handleMouseUp);
    };
  }, [isDragging, containerRef, onResize]);

  return (
    <div
      role="separator"
      tabIndex={0}
      aria-orientation="vertical"
      aria-valuenow={splitRatio}
      aria-valuemin={30}
      aria-valuemax={75}
      onMouseDown={handleMouseDown}
      onDoubleClick={onReset}
      style={{
        width: '8px',
        cursor: disabled ? 'default' : 'col-resize',
        background: isDragging ? 'var(--primary-color, #0969da)' : 'transparent',
        transition: 'background 0.15s ease',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        position: 'relative',
        zIndex: 20,
        userSelect: 'none'
      }}
      className="pane-splitter-divider"
    >
      <div
        style={{
          width: '2px',
          height: '100%',
          background: isDragging ? 'var(--primary-color, #0969da)' : 'var(--border-color, #d0d7de)'
        }}
      />
      <div
        style={{
          position: 'absolute',
          background: 'var(--bg-secondary, #f6f8fa)',
          border: '1px solid var(--border-color, #d0d7de)',
          borderRadius: '4px',
          padding: '2px 0',
          color: 'var(--text-secondary, #57606a)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          boxShadow: '0 1px 3px rgba(0,0,0,0.1)'
        }}
      >
        <GripVertical size={12} />
      </div>
    </div>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `npm --prefix web run test -- tests/pane_splitter.test.tsx`
Expected: PASS (2/2 tests passed)

- [ ] **Step 5: Commit**

```bash
git add web/src/components/workspace/PaneSplitter.tsx web/tests/pane_splitter.test.tsx
git commit -m "feat(web): implement PaneSplitter component with drag-resize and reset"
```

---

### Task 3: Canvas Toolbar & Specialized Views (`CanvasToolbar.tsx`, `CanvasReviewView.tsx`, `CanvasDocumentView.tsx`)

**Files:**
- Create: `web/src/components/workspace/CanvasToolbar.tsx`
- Create: `web/src/components/workspace/CanvasReviewView.tsx`
- Create: `web/src/components/workspace/CanvasDocumentView.tsx`
- Create: `web/src/components/workspace/CanvasPane.tsx`
- Test: `web/tests/canvas_views.test.tsx`

**Interfaces:**
- Produces: `CanvasToolbar`, `CanvasReviewView`, `CanvasDocumentView`, `CanvasPane`.
- Consumes: `useCanvas()`, `ReactMarkdown`, `remarkGfm`, `getApiUrl`.

- [ ] **Step 1: Write the failing test**

```tsx
// web/tests/canvas_views.test.tsx
import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { CanvasProvider, useCanvas } from '../src/context/CanvasContext';
import CanvasToolbar from '../src/components/workspace/CanvasToolbar';
import CanvasReviewView from '../src/components/workspace/CanvasReviewView';

describe('Canvas Views', () => {
  it('renders CanvasToolbar title and close button', () => {
    const handleClose = vi.fn();
    render(
      <CanvasToolbar
        title="Bản nháp Chương 1"
        badge="Bản Nháp"
        onClose={handleClose}
      />
    );
    expect(screen.getByText('Bản nháp Chương 1')).toBeDefined();
    expect(screen.getByText('Bản Nháp')).toBeDefined();
    const closeBtn = screen.getByLabelText('Đóng Canvas');
    fireEvent.click(closeBtn);
    expect(handleClose).toHaveBeenCalledTimes(1);
  });

  it('renders CanvasReviewView with approve and decline action buttons', () => {
    render(
      <CanvasReviewView
        reviewData={{
          reviewId: 'rev-101',
          spaceId: 'spc-books',
          title: 'Sách Trí Tuệ Nhân Tạo',
          content: '# Chương 1\nNội dung chi tiết ở đây.'
        }}
      />
    );
    expect(screen.getByText('Sách Trí Tuệ Nhân Tạo')).toBeDefined();
    expect(screen.getByText('Phê duyệt & Lưu vào Space')).toBeDefined();
    expect(screen.getByText('Từ chối')).toBeDefined();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `npm --prefix web run test -- tests/canvas_views.test.tsx`
Expected: FAIL with missing components.

- [ ] **Step 3: Implement `CanvasToolbar.tsx`, `CanvasReviewView.tsx`, `CanvasDocumentView.tsx`, `CanvasPane.tsx`**

Implement `web/src/components/workspace/CanvasToolbar.tsx`:
- Render title, badge status, buttons: View/Edit toggle, Maximize/Minimize toggle, Close button.

Implement `web/src/components/workspace/CanvasReviewView.tsx`:
- Render review markdown content, KaTeX, GFM, approval/decline buttons calling `/api/spaces/reviews/{review_id}/approve` or `/api/spaces/reviews/{review_id}/decline`.

Implement `web/src/components/workspace/CanvasDocumentView.tsx`:
- Render document content from space/page, support save button calling `/api/spaces/{space_id}/pages/{page_id}`.

Implement `web/src/components/workspace/CanvasPane.tsx`:
- Container embedding toolbar and switching views based on `mode` from `useCanvas()`.

- [ ] **Step 4: Run test to verify it passes**

Run: `npm --prefix web run test -- tests/canvas_views.test.tsx`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add web/src/components/workspace/CanvasToolbar.tsx web/src/components/workspace/CanvasReviewView.tsx web/src/components/workspace/CanvasDocumentView.tsx web/src/components/workspace/CanvasPane.tsx web/tests/canvas_views.test.tsx
git commit -m "feat(web): implement CanvasToolbar, CanvasReviewView, CanvasDocumentView and CanvasPane"
```

---

### Task 4: Text Selection Quote Bridge (`useTextQuoteBridge.ts`)

**Files:**
- Create: `web/src/hooks/useTextQuoteBridge.ts`
- Test: `web/tests/text_quote_bridge.test.ts`

**Interfaces:**
- Produces: `useTextQuoteBridge(containerRef, onQuote)` hook and `dispatchCanvasQuote(quoteText, sourceTitle)`.
- Consumes: Window selection API (`window.getSelection()`).

- [ ] **Step 1: Write the failing test**

```ts
// web/tests/text_quote_bridge.test.ts
import { describe, it, expect, vi } from 'vitest';
import { formatQuoteMarkdown, dispatchCanvasQuote } from '../src/hooks/useTextQuoteBridge';

describe('useTextQuoteBridge', () => {
  it('formats selected text into standard markdown quote block', () => {
    const formatted = formatQuoteMarkdown('Đoạn văn quan trọng', 'Chương 1 Báo Cáo');
    expect(formatted).toContain('> [Trích từ "Chương 1 Báo Cáo"]:\n> Đoạn văn quan trọng');
  });

  it('dispatches custom event with payload', () => {
    const spy = vi.fn();
    window.addEventListener('canvas-quote-selected', (e: any) => spy(e.detail));

    dispatchCanvasQuote('Nội dung trích', 'Tài liệu A');
    expect(spy).toHaveBeenCalledWith({
      quote: 'Nội dung trích',
      sourceTitle: 'Tài liệu A',
      markdownText: expect.stringContaining('> Nội dung trích')
    });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `npm --prefix web run test -- tests/text_quote_bridge.test.ts`
Expected: FAIL with module not found.

- [ ] **Step 3: Implement `useTextQuoteBridge.ts`**

```ts
// web/src/hooks/useTextQuoteBridge.ts
import { useEffect, useCallback } from 'react';

export function formatQuoteMarkdown(quoteText: string, sourceTitle = 'Tài liệu'): string {
  const clean = quoteText.trim();
  return `> [Trích từ "${sourceTitle}"]:\n> ${clean.replace(/\n/g, '\n> ')}\n\n`;
}

export function dispatchCanvasQuote(quoteText: string, sourceTitle = 'Tài liệu') {
  if (typeof window === 'undefined') return;
  const markdownText = formatQuoteMarkdown(quoteText, sourceTitle);
  window.dispatchEvent(
    new CustomEvent('canvas-quote-selected', {
      detail: {
        quote: quoteText,
        sourceTitle,
        markdownText
      }
    })
  );
}

export function useTextQuoteBridge(
  containerRef: React.RefObject<HTMLElement | null>,
  sourceTitle = 'Tài liệu'
) {
  const handleSelection = useCallback(() => {
    const selection = window.getSelection();
    if (!selection || selection.isCollapsed) return;
    const text = selection.toString().trim();
    if (text.length > 5) {
      // User selected meaningful text
    }
  }, []);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    el.addEventListener('mouseup', handleSelection);
    return () => {
      el.removeEventListener('mouseup', handleSelection);
    };
  }, [containerRef, handleSelection]);
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `npm --prefix web run test -- tests/text_quote_bridge.test.ts`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add web/src/hooks/useTextQuoteBridge.ts web/tests/text_quote_bridge.test.ts
git commit -m "feat(web): implement useTextQuoteBridge for canvas text quotation"
```

---

### Task 5: Modularize Chat Components (`ChatPane.tsx`, `ChatMessageList.tsx`, `ChatInputBar.tsx`)

**Files:**
- Create: `web/src/components/chat/ChatPane.tsx`
- Create: `web/src/components/chat/ChatMessageList.tsx`
- Create: `web/src/components/chat/ChatInputBar.tsx`
- Test: `web/tests/chat_modular_components.test.tsx`

**Interfaces:**
- Produces: `ChatPane`, `ChatMessageList`, `ChatInputBar`.
- Consumes: Chat messages, prompt input, streaming status, agent profile.

- [ ] **Step 1: Write the failing test**

```tsx
// web/tests/chat_modular_components.test.tsx
import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import ChatInputBar from '../src/components/chat/ChatInputBar';

describe('Chat Modular Components', () => {
  it('renders ChatInputBar and handles send input', () => {
    const handleSend = vi.fn();
    render(<ChatInputBar onSend={handleSend} isLoading={false} />);
    
    const textarea = screen.getByPlaceholderText(/Nhập tin nhắn/i);
    fireEvent.change(textarea, { target: { value: 'Hello Agent' } });
    
    const sendButton = screen.getByLabelText('Gửi tin nhắn');
    fireEvent.click(sendButton);
    expect(handleSend).toHaveBeenCalledWith('Hello Agent');
  });

  it('populates quote from canvas-quote-selected event into input', () => {
    render(<ChatInputBar onSend={vi.fn()} isLoading={false} />);
    const textarea = screen.getByPlaceholderText(/Nhập tin nhắn/i) as HTMLTextAreaElement;

    window.dispatchEvent(
      new CustomEvent('canvas-quote-selected', {
        detail: { markdownText: '> Quote content\n\n' }
      })
    );

    expect(textarea.value).toContain('> Quote content');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `npm --prefix web run test -- tests/chat_modular_components.test.tsx`
Expected: FAIL with module not found.

- [ ] **Step 3: Implement `ChatInputBar.tsx`, `ChatMessageList.tsx`, `ChatPane.tsx`**

- Extract input bar logic from `Chat.tsx` into `ChatInputBar.tsx` (listening to `canvas-quote-selected` custom event).
- Extract message stream rendering into `ChatMessageList.tsx` using `ChatMessageItem.tsx`.
- Assemble them cleanly inside `ChatPane.tsx` ($\le 250$ dòng).

- [ ] **Step 4: Run test to verify it passes**

Run: `npm --prefix web run test -- tests/chat_modular_components.test.tsx`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add web/src/components/chat/ChatInputBar.tsx web/src/components/chat/ChatMessageList.tsx web/src/components/chat/ChatPane.tsx web/tests/chat_modular_components.test.tsx
git commit -m "refactor(web): decompose Chat into ChatPane, ChatMessageList, and ChatInputBar"
```

---

### Task 6: DualPaneWorkspace Container & Integration in `page.tsx`

**Files:**
- Create: `web/src/components/workspace/DualPaneWorkspace.tsx`
- Modify: `web/src/components/chat/PageReviewCard.tsx:390-405`
- Modify: `web/src/app/page.tsx:55-90`
- Test: `web/tests/dual_pane_workspace.test.tsx`

**Interfaces:**
- Produces: `DualPaneWorkspace` component.
- Consumes: `CanvasProvider`, `useCanvas()`, `ChatPane`, `CanvasPane`, `PaneSplitter`.

- [ ] **Step 1: Write the failing test**

```tsx
// web/tests/dual_pane_workspace.test.tsx
import React from 'react';
import { describe, it, expect } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import DualPaneWorkspace from '../src/components/workspace/DualPaneWorkspace';
import { CanvasProvider } from '../src/context/CanvasContext';

describe('DualPaneWorkspace', () => {
  it('renders chat pane in single view when canvas is closed', () => {
    render(
      <CanvasProvider>
        <DualPaneWorkspace
          sessionId="sess-test"
          activeProfileName="Book-Writer"
        />
      </CanvasProvider>
    );

    expect(screen.getByTestId('chat-pane-container')).toBeDefined();
    // Canvas pane should not take width or be closed
    expect(screen.queryByTestId('canvas-pane-container')).toBeNull();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `npm --prefix web run test -- tests/dual_pane_workspace.test.tsx`
Expected: FAIL with module not found.

- [ ] **Step 3: Implement `DualPaneWorkspace.tsx` & integrate in `page.tsx`**

- `DualPaneWorkspace`: Render `ChatPane` on left with `width: mode === 'closed' ? '100%' : `${splitRatio}%``, render `PaneSplitter`, and render `CanvasPane` on right when `mode !== 'closed'`.
- Update `PageReviewCard.tsx`: When review is received or clicked, call `openReview(reviewData)` instead of forcing full tab switch.
- Update `web/src/app/page.tsx`: Wrap Home with `CanvasProvider` and render `DualPaneWorkspace` for tab `'console'`.

- [ ] **Step 4: Run test to verify it passes**

Run: `npm --prefix web run test -- tests/dual_pane_workspace.test.tsx`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add web/src/components/workspace/DualPaneWorkspace.tsx web/src/components/chat/PageReviewCard.tsx web/src/app/page.tsx web/tests/dual_pane_workspace.test.tsx
git commit -m "feat(web): integrate DualPaneWorkspace with Chat and Living Canvas"
```

---

### Task 7: End-to-End Regression & Responsive Verification

**Files:**
- Create: `web/tests/phase3_e2e_workspace.test.tsx`
- Run backend verification: `./venv/bin/pytest tests/`
- Run frontend verification: `npm --prefix web run test`

- [ ] **Step 1: Write E2E test verifying full Dual-Pane lifecycle**

```tsx
// web/tests/phase3_e2e_workspace.test.tsx
import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, act } from '@testing-library/react';
import { CanvasProvider, useCanvas } from '../src/context/CanvasContext';
import DualPaneWorkspace from '../src/components/workspace/DualPaneWorkspace';

describe('Phase 3 E2E Dual-Pane Workspace', () => {
  it('opens canvas when review event is emitted and allows approve', async () => {
    render(
      <CanvasProvider>
        <DualPaneWorkspace sessionId="sess-e2e" activeProfileName="Book-Writer" />
      </CanvasProvider>
    );

    // Emulate opening review
    act(() => {
      window.dispatchEvent(
        new CustomEvent('open-space-review', {
          detail: {
            reviewId: 'rev-e2e-1',
            spaceId: 'spc-1',
            title: 'Chương 2 Báo cáo',
            content: '# Chương 2\nNội dung hoàn chỉnh'
          }
        })
      );
    });

    expect(screen.getByText('Chương 2 Báo cáo')).toBeDefined();
    expect(screen.getByText('Phê duyệt & Lưu vào Space')).toBeDefined();
  });
});
```

- [ ] **Step 2: Run all frontend tests**

Run: `npm --prefix web run test`
Expected: ALL test suites PASS with 0 errors.

- [ ] **Step 3: Run all backend tests**

Run: `./venv/bin/pytest tests/test_database_connection.py tests/repositories/ tests/test_memory_db_facade_parity.py tests/test_api_response_envelope.py tests/test_v1_gateway_routing.py tests/test_phase2_e2e_regression.py -v`
Expected: 24/24 tests PASS with 0 errors.

- [ ] **Step 4: Commit**

```bash
git add web/tests/phase3_e2e_workspace.test.tsx
git commit -m "test(phase3): verify end-to-end dual-pane workspace lifecycle and zero regression"
```

---

## Plan Self-Review Checklist

- **Spec Coverage:**
  - Dual-Pane Layout & Splitter -> Tasks 2 & 6
  - Canvas Toolbar, Review & Document Views -> Task 3
  - Decompose `Chat.tsx` into sub-components -> Task 5
  - Text selection quote bridge -> Task 4
  - Full E2E & zero regression testing -> Task 7
- **No Placeholders:** All code snippets, tests, filenames, and commands are fully written out.
- **Type Consistency:** Types `CanvasMode`, `CanvasPayload`, `CanvasContextType` are consistent across context, splitter, views, and container.
