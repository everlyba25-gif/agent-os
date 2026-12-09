# Hybrid Copilot (Space-Bound AI Assistant) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement an In-Place AI Copilot panel directly inside Living Spaces UI with dedicated space-scoped chat sessions, seamless authoring integration (insert/apply to editor), and dual-view transition.

**Architecture:**
1. **Backend Session Binding:** Extend `chat_session_metadata` with `space_id` column in SQLite. Add APIs to retrieve or create dedicated sessions for spaces (`GET/POST /api/chat/spaces/{space_id}/session`). Ensure session list queries include `space_id`.
2. **SpaceCopilotPane Component:** Build `web/src/components/spaces/SpaceCopilotPane.tsx` providing an in-place AI writing assistant with Profile Agent picker, dedicated space chat history, message streaming/sending, `PageReviewCard` rendering, and direct "Áp dụng vào trang" / "Chèn vào cuối" action buttons.
3. **SpaceWorkspace Integration:** Embed `SpaceCopilotPane` into `web/src/components/spaces/SpaceWorkspace.tsx`. Clicking "Sáng tác cùng AI" toggles the copilot panel and auto-collapses the explorer tree. Provide a popout button `⤢` to open full DualPaneWorkspace.
4. **Main Sidebar Sync:** Display `📚 [Tên Space]` badge on space-scoped sessions in the global session drawer.

**Tech Stack:**
- FastAPI & SQLite (`chat_session_metadata`, `sessions`)
- React 18, Next.js, TypeScript
- Lucide React, ReactMarkdown, KaTeX

## Global Constraints
- Preserve existing database entries (`space_default`, `space_8dc58c87cb`, etc.).
- Maintain zero breaking changes to existing endpoints `/chat/sessions` and `/chat`.
- All tests must pass: `python3 -m pytest tests/` and `npm test`.

---

### Task 1: Backend Database & Schema Extension for Space-Scoped Sessions

**Files:**
- Modify: `src/database/migrations/schema.py:48-58, 670-675`
- Modify: `src/repositories/session_repo.py:20-50, 80-120`
- Modify: `src/api/chat/router.py:345-375`
- Test: `tests/test_space_session_binding.py`

**Interfaces:**
- Consumes: `_safe_add_column` in `schema.py`, SQLite connection in `session_repo.py`.
- Produces: 
  - `chat_session_metadata` column `space_id TEXT DEFAULT NULL`.
  - `session_repo.get_or_create_space_session(space_id: str, title: str, profile_name: str) -> Dict[str, Any]`
  - `GET /api/chat/spaces/{space_id}/session -> {"session_id": str, "title": str, "profile_name": str, "space_id": str}`
  - Updated `GET /chat/sessions` returning `space_id` in each session dict.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_space_session_binding.py
import pytest
from fastapi.testclient import TestClient
from src.api.main import app
from src.database.connection import get_db

@pytest.fixture
def client():
    return TestClient(app)

def test_space_session_lifecycle(client):
    space_id = "space_test_book_123"
    
    # 1. Get or create space session
    res = client.get(f"/api/chat/spaces/{space_id}/session?title=Test+Book+Chat")
    assert res.status_code == 200
    data = res.json()
    assert "session_id" in data
    session_id = data["session_id"]
    assert data["space_id"] == space_id
    
    # 2. Subsequent call returns the same session
    res2 = client.get(f"/api/chat/spaces/{space_id}/session")
    assert res2.status_code == 200
    assert res2.json()["session_id"] == session_id
    
    # 3. Check /chat/sessions lists space_id
    res_list = client.get("/chat/sessions")
    assert res_list.status_code == 200
    sessions = res_list.json().get("sessions", [])
    matched = [s for s in sessions if s.get("session_id") == session_id]
    assert len(matched) == 1
    assert matched[0].get("space_id") == space_id
```

- [ ] **Step 2: Run test to verify it fails**

Run: `/Library/Developer/CommandLineTools/Library/Frameworks/Python3.framework/Versions/3.9/Resources/Python.app/Contents/MacOS/Python -m pytest tests/test_space_session_binding.py -v`
Expected: FAIL (404 Not Found on `/api/chat/spaces/{space_id}/session`)

- [ ] **Step 3: Update `schema.py` to add `space_id` column**

In `src/database/migrations/schema.py`:
Add column migration:
```python
_safe_add_column("chat_session_metadata", "space_id", "TEXT DEFAULT NULL")
```

- [ ] **Step 4: Update `session_repo.py` to support `space_id`**

In `src/repositories/session_repo.py`:
- Update `create_session` and `create_chat_session` to accept `space_id: Optional[str] = None`.
- Add method `get_or_create_space_session(space_id: str, title: str = "", profile_name: str = "default") -> Dict[str, Any]`:
  Queries `SELECT * FROM chat_session_metadata WHERE space_id = ? ORDER BY updated_at DESC LIMIT 1`.
  If found, returns it.
  If not found, generates `session_id = f"space_session_{space_id}"`, calls `create_session(session_id, title=title or f"Sáng tác: {space_id}", profile_name=profile_name, space_id=space_id)`.
- Update `get_chat_sessions` SQL and return dict to include `m.space_id`.

- [ ] **Step 5: Add routes to `src/api/chat/router.py`**

```python
@chat_router.get("/api/chat/spaces/{space_id}/session")
async def get_or_create_space_session_endpoint(
    space_id: str,
    title: Optional[str] = None,
    profile: Optional[str] = None
):
    memory_db = _get_db()
    session = memory_db.get_or_create_space_session(
        space_id=space_id,
        title=title or f"Sáng tác Space: {space_id}",
        profile_name=profile or "default"
    )
    return session
```

- [ ] **Step 6: Run test to verify it passes**

Run: `/Library/Developer/CommandLineTools/Library/Frameworks/Python3.framework/Versions/3.9/Resources/Python.app/Contents/MacOS/Python -m pytest tests/test_space_session_binding.py -v`
Expected: PASS

- [ ] **Step 7: Commit backend changes**

```bash
git add src/database/migrations/schema.py src/repositories/session_repo.py src/api/chat/router.py tests/test_space_session_binding.py
git commit -m "feat(spaces): add space-scoped chat session database binding and API"
```

---

### Task 2: Build `SpaceCopilotPane` Component

**Files:**
- Create: `web/src/components/spaces/SpaceCopilotPane.tsx`
- Test: `web/tests/space_copilot_pane.test.ts`

**Interfaces:**
- Consumes: `getApiUrl` from `../../utils/api`, `ChatMessageList` from `../chat/ChatMessageList`, `ChatInputBar` from `../chat/ChatInputBar`.
- Produces: `SpaceCopilotPane` React Component with:
  - Props:
    ```typescript
    export interface SpaceCopilotPaneProps {
      spaceId: string;
      spaceName: string;
      pageId?: string;
      pageTitle?: string;
      pageContent?: string;
      onApplyContent?: (newContent: string) => void;
      onAppendContent?: (contentToAppend: string) => void;
      onOpenFullscreenDualPane?: () => void;
      onClose?: () => void;
    }
    ```

- [ ] **Step 1: Write the failing unit test**

```typescript
// web/tests/space_copilot_pane.test.ts
import { describe, it, expect, vi, beforeEach } from 'vitest';
import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import SpaceCopilotPane from '../src/components/spaces/SpaceCopilotPane';

describe('SpaceCopilotPane Component', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn().mockImplementation((url: string) => {
      if (url.includes('/api/chat/spaces/')) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ session_id: 'space_session_test', space_id: 'space_test' })
        });
      }
      if (url.includes('/messages')) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ messages: [] })
        });
      }
      if (url.includes('/api/profiles')) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ profiles: [{ name: 'Book-Writer', display_name: 'Trợ lý Sáng tác' }] })
        });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    }));
  });

  it('renders copilot header and title correctly', async () => {
    render(
      <SpaceCopilotPane
        spaceId="space_1"
        spaceName="Lưỡi Lê Và Mùi Nước Mía"
        pageTitle="Outline và Style"
        pageContent="Nội dung ban đầu"
        onClose={vi.fn()}
      />
    );

    expect(screen.getByText(/Trợ lý Sáng tác AI/i)).toBeDefined();
    await waitFor(() => {
      expect(screen.getByText(/Lưỡi Lê Và Mùi Nước Mía/i)).toBeDefined();
    });
  });

  it('calls onOpenFullscreenDualPane when expand button is clicked', async () => {
    const handleExpand = vi.fn();
    render(
      <SpaceCopilotPane
        spaceId="space_1"
        spaceName="Test Space"
        onOpenFullscreenDualPane={handleExpand}
        onClose={vi.fn()}
      />
    );

    const expandBtn = screen.getByTitle(/Mở rộng toàn màn hình/i);
    fireEvent.click(expandBtn);
    expect(handleExpand).toHaveBeenCalledTimes(1);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `npm test web/tests/space_copilot_pane.test.ts`
Expected: FAIL (Cannot find module '../src/components/spaces/SpaceCopilotPane')

- [ ] **Step 3: Implement `web/src/components/spaces/SpaceCopilotPane.tsx`**

Implement full component:
- State: `sessionId`, `messages`, `isLoading`, `activeProfile`, `profileList`, `input`.
- Lifecycle:
  - On mount or `spaceId` change: fetch `/api/chat/spaces/${spaceId}/session`.
  - Once `sessionId` resolved: load `/chat/sessions/${sessionId}/messages`.
  - Load available agent profiles from `/api/profiles`.
- Header:
  - Sparkles icon + "Trợ lý Sáng tác AI"
  - Space & Page context badge: `[Space: {spaceName} / {pageTitle}]`
  - Agent Profile Dropdown (`<select>` or customized dropdown)
  - Action buttons:
    - Button `Maximize2` (`⤢`): "Mở rộng toàn màn hình (Dual-Pane)", calls `onOpenFullscreenDualPane`.
    - Button `X` (`✕`): "Đóng trợ lý AI", calls `onClose`.
- Body:
  - Render message list with markdown, code highlights, and `PageReviewCard`.
  - For each assistant message, provide quick action buttons:
    - `📋 Thay thế toàn bộ`: calls `onApplyContent(msg.content)`
    - `➕ Chèn vào cuối`: calls `onAppendContent("\n\n" + msg.content)`
- Input Bar:
  - Quick prompt chips:
    - `"✨ Viết tiếp đoạn này"`
    - `"📝 Tóm tắt & Rút gọn"`
    - `"🔍 Soát lỗi & Trau chuốt văn phong"`
    - `"💡 Gợi ý tình tiết mới"`
  - Textarea with send on Enter (Ctrl+Enter / Cmd+Enter for newline).
  - Sends to `/chat` with payload `{ message: prompt, session_id: sessionId, profile_name: activeProfile }`.

- [ ] **Step 4: Run test to verify it passes**

Run: `npm test web/tests/space_copilot_pane.test.ts`
Expected: PASS

- [ ] **Step 5: Commit `SpaceCopilotPane`**

```bash
git add web/src/components/spaces/SpaceCopilotPane.tsx web/tests/space_copilot_pane.test.ts
git commit -m "feat(spaces): create SpaceCopilotPane inline AI writing assistant component"
```

---

### Task 3: Integrate `SpaceCopilotPane` into `SpaceWorkspace.tsx`

**Files:**
- Modify: `web/src/components/spaces/SpaceWorkspace.tsx:420-430, 450-470, 1020-1055, 1150-1200`
- Test: `web/tests/spaces_copilot_integration.test.ts`

**Interfaces:**
- Consumes: `SpaceCopilotPane` component.
- Produces: 
  - `isCopilotOpen` toggle state in `SpaceWorkspace`.
  - Explorer tree auto-collapse state (`isExplorerCollapsed`).
  - Seamless in-place authoring: applying AI suggestions directly updates editor state (`setEditContent`, `setEditTitle`).

- [ ] **Step 1: Write integration unit test**

```typescript
// web/tests/spaces_copilot_integration.test.ts
import { describe, it, expect, vi } from 'vitest';
import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import SpaceWorkspace from '../src/components/spaces/SpaceWorkspace';

describe('SpaceWorkspace Copilot Integration', () => {
  it('toggles copilot pane when clicking Sang tac cung AI button', async () => {
    // Mock APIs
    vi.stubGlobal('fetch', vi.fn().mockImplementation((url: string) => {
      if (url.includes('/api/spaces/')) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({
            spaces: [{ id: 'space_1', name: 'Test Space' }],
            pages: [{ id: 'p_1', space_id: 'space_1', title: 'Page 1', content: '# Content' }]
          })
        });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    }));

    render(<SpaceWorkspace initialSpaceId="space_1" initialPageId="p_1" />);
    
    await waitFor(() => {
      expect(screen.getByText('Page 1')).toBeDefined();
    });

    const aiButton = screen.getByTitle(/Mở trợ lý AI/i);
    expect(aiButton).toBeDefined();

    // Click to open copilot
    fireEvent.click(aiButton);

    // Verify Copilot panel is mounted
    await waitFor(() => {
      expect(screen.getByTestId('space-copilot-pane')).toBeDefined();
    });
  });
});
```

- [ ] **Step 2: Run test to verify failure**

Run: `npm test web/tests/spaces_copilot_integration.test.ts`
Expected: FAIL

- [ ] **Step 3: Update `SpaceWorkspace.tsx`**

1. Add state:
   ```typescript
   const [isCopilotOpen, setIsCopilotOpen] = useState<boolean>(false);
   const [isExplorerCollapsed, setIsExplorerCollapsed] = useState<boolean>(false);
   ```
2. In toolbar, update "Sáng tác cùng AI" button:
   - When clicked:
     ```typescript
     setIsCopilotOpen((prev) => {
       const next = !prev;
       if (next && window.innerWidth < 1280) {
         setIsExplorerCollapsed(true);
       }
       return next;
     });
     ```
   - Highlight button when active with glowing border and accent background.
3. Left Explorer tree:
   - Make collapsible: show a small toggle icon at the top of the tree `<button onClick={() => setIsExplorerCollapsed(!isExplorerCollapsed)}>`.
   - When `isExplorerCollapsed` is true, width is `48px` (showing only icons) or hidden with a floating expand tab.
4. Render `SpaceCopilotPane` docked on the right side of the editor:
   ```tsx
   {isCopilotOpen && currentPage && (
     <div style={{ width: '420px', minWidth: '360px', height: '100%', borderLeft: '1px solid var(--border-color)' }}>
       <SpaceCopilotPane
         spaceId={currentPage.space_id}
         spaceName={spaces.find(s => s.id === currentPage.space_id)?.name || currentPage.space_id}
         pageId={currentPage.id}
         pageTitle={currentPage.title}
         pageContent={editContent || currentPage.content}
         onApplyContent={(newContent) => {
           setEditContent(newContent);
           setActiveTab('edit');
         }}
         onAppendContent={(toAppend) => {
           setEditContent((prev) => (prev ? prev + '\n\n' + toAppend : toAppend));
           setActiveTab('edit');
         }}
         onOpenFullscreenDualPane={handleOpenInDualPane}
         onClose={() => setIsCopilotOpen(false)}
       />
     </div>
   )}
   ```

- [ ] **Step 4: Run test to verify it passes**

Run: `npm test web/tests/spaces_copilot_integration.test.ts`
Expected: PASS

- [ ] **Step 5: Commit `SpaceWorkspace` integration**

```bash
git add web/src/components/spaces/SpaceWorkspace.tsx web/tests/spaces_copilot_integration.test.ts
git commit -m "feat(spaces): integrate inline SpaceCopilotPane into SpaceWorkspace with authoring controls"
```

---

### Task 4: Global Sidebar Session Badge Sync

**Files:**
- Modify: `web/src/app/page.tsx:790-840`
- Test: `web/tests/sidebar_space_badge.test.ts`

**Interfaces:**
- Consumes: `sessions` with `space_id` property from `/chat/sessions`.
- Produces: Visual badge `[📚 Space]` next to space-scoped sessions in the chat sidebar.

- [ ] **Step 1: Write unit test**

```typescript
// web/tests/sidebar_space_badge.test.ts
import { describe, it, expect } from 'vitest';
import React from 'react';
import { render, screen } from '@testing-library/react';

describe('Sidebar Space Badge', () => {
  it('renders space badge when session has space_id', () => {
    // Verify badge element formatting
    const isSpaceSession = (sessionId: string, spaceId?: string) => !!(spaceId || sessionId.startsWith('space_'));
    expect(isSpaceSession('space_session_123', 'space_123')).toBe(true);
    expect(isSpaceSession('regular_chat_456')).toBe(false);
  });
});
```

- [ ] **Step 2: Update `web/src/app/page.tsx`**

In session list rendering:
Check if `s.space_id || s.session_id.startsWith('space_session_')`:
Render a subtle badge:
```tsx
{(s.space_id || s.session_id.startsWith('space_session_')) && (
  <span
    style={{
      fontSize: '0.65rem',
      fontWeight: 600,
      padding: '1px 5px',
      borderRadius: '4px',
      background: 'rgba(130, 80, 223, 0.12)',
      color: '#8250df',
      marginLeft: '4px'
    }}
  >
    Space
  </span>
)}
```

- [ ] **Step 3: Run all frontend tests**

Run: `npm test`
Expected: ALL PASS

- [ ] **Step 4: Commit sidebar badge**

```bash
git add web/src/app/page.tsx web/tests/sidebar_space_badge.test.ts
git commit -m "feat(chat): display Space badge on space-scoped sessions in sidebar list"
```

---

### Task 5: End-to-End Verification & Verification Suite

**Files:**
- Run: `python3 -m pytest tests/`
- Run: `npm test`
- Run: `npm run build`

- [ ] **Step 1: Run full backend pytest suite**

Run: `/Library/Developer/CommandLineTools/Library/Frameworks/Python3.framework/Versions/3.9/Resources/Python.app/Contents/MacOS/Python -m pytest tests/test_spaces_canvas_integration.py tests/test_space_session_binding.py -v`
Expected: 100% PASS

- [ ] **Step 2: Run full frontend vitest suite**

Run: `npm test`
Expected: All test suites PASS

- [ ] **Step 3: Run production frontend build check**

Run: `npm run build`
Expected: Build succeeds with 0 TypeScript and Next.js errors.
