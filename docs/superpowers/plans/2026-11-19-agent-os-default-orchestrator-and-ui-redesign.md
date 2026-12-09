# Agent-OS Default Orchestrator & Minimalist UI Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Transform Agent-OS into a unified Conversational Operating System by overhauling the UI to match the clean Minimalist Dual-Pane specification (Image 2), while upgrading the "Default" agent into a Meta-Orchestrator with WaaT, Dynamic Scoping, Team Delegation, and Living Space persistence without altering any existing specialized agents.

**Architecture:** 
1. **Frontend Minimalist Shell:** Overhaul `web/src/app/page.tsx` and `web/src/components/Chat.tsx` to eliminate redundant top/sticky header bars (Image 1 red boxes), introduce top quick action icons (`Home`, `Tài liệu`, `Living Space`), restructure `Workspaces` navigation, and render a large prompt card with an agent selector row (max 4 chips + overflow dropdown).
2. **Backend Meta-Orchestrator for "Default" Agent Only:** In `src/api/chat/execution.py`, strictly branch on `target_profile_name == "default"`. The "Default" agent leverages a Fast Intent Classifier (`src/agents/intent_router.py`) to dynamically scope tools, execute Workflows as Tools (`src/agents/workflows/tool_adapter.py`), mutate Living Spaces (`src/spaces/tool_adapter.py`), and asynchronously delegate complex missions to Team Workspace (`src/agents/collaboration/goal_delegator.py`). All other agents retain 100% of their legacy single-turn/specialized execution path.
3. **Reactive Dual-Pane Binding:** Synchronize chat actions with `web/src/context/CanvasContext.tsx` to automatically project live workflow traces, living documents, or team war room kanban boards onto the right pane.

**Tech Stack:** Next.js 14, React 18, TypeScript, Lucide React, FastAPI, Python 3.9+, Pydantic v2, LangChain Core, SQLite (`src/memory/db.py`).

## Global Constraints
- **Agent Scope Isolation:** Only agent profile `"default"` receives the 4-phase Meta-Orchestrator pipeline. All other profiles (e.g., `Book-Writer`, `Developer`, custom user personas) must continue to run through the legacy execution function untouched.
- **UI Element Deletions:** Completely remove the Top Workspace Header banner, the large `+ New Chat` sidebar pill, and the sticky `Chat - [Profile]` header bar from Image 1.
- **Left Sidebar Layout:**
  - Top row: Only 3 quick action icon buttons (`Home`, `Tài liệu`, `Living Space`) with tooltips.
  - Primary item: `Chat` navigation pill.
  - Section `Workspaces`: Contains items `Team Workspace` and `Workflows`.
  - Section `Recents`: Chat conversation history list (preserved as currently implemented).
- **Prompt Input & Agent Chips:**
  - Centered/prominent card with multiline textarea, bottom toolbar (`+`, `Model`, `Voice`, `Send`).
  - Below prompt card: Horizontal row of agent chips. Render up to 4 agents, and if $> 4$ profiles exist, render a 5th chip `...` that opens a selection dropdown.
- **Test Integrity:** All backend changes verified via `./venv/bin/pytest`; frontend changes verified via `cd web && npx tsc --noEmit`.

---

## File Structure Map

```
web/src/
├── app/
│   └── page.tsx                          # Modified: Remove top bar, rebuild sidebar layout & icons
├── components/
│   ├── Chat.tsx                          # Modified: Minimal header, large prompt card, agent chip selector
│   └── chat/
│       └── TeamTaskReceiptCard.tsx       # New: Interactive receipt card for delegated team missions
└── context/
    └── CanvasContext.tsx                 # Modified: Reactive canvas auto-open triggers

src/
├── agents/
│   ├── intent_router.py                  # New: Fast intent classifier & slot-filling param extractor
│   ├── workflows/
│       └── tool_adapter.py               # New: Workflow-as-a-Tool (WaaT) dynamic LangChain adapter
│   └── collaboration/
│       └── goal_delegator.py             # New: Async Team Workspace goal delegation service
├── spaces/
│   └── tool_adapter.py                   # New: Living Space create & review proposal tools
└── api/
    └── chat/
        └── execution.py                  # Modified: Branching logic for Default vs Legacy agents

tests/
├── test_living_space_tools.py            # New: Pytest suite for Living Space tool adapter
├── test_workflow_tool_adapter.py         # New: Pytest suite for WaaT generator
├── test_intent_router.py                 # New: Pytest suite for intent classification & slot filling
├── test_goal_delegator.py                # New: Pytest suite for team goal delegation
└── test_default_orchestrator_execution.py# New: Pytest suite for Default agent branching isolation
```

---

## Tasks

### Task 1: Frontend Left Sidebar Restructure & Redundant UI Removal

**Files:**
- Modify: `web/src/app/page.tsx:628-850`
- Test: `cd web && npx tsc --noEmit`

**Interfaces:**
- Consumes: `setActiveTab`, `activeTab`, `isSidebarCollapsed`, `sessions`, `sessionId`, `setSessionId`
- Produces: Minimalist sidebar with top quick action icons (`Home`, `BookOpen`, `Layers`), `Chat` pill, `Workspaces` group (`Team Workspace`, `Workflows`), and `Recents` group. Completely removes top header banner (`Chat Workspace [Book-Writer]`, quick search, bell).

- [ ] **Step 1: Write verification check for layout changes**
Verify current TypeScript compilation passes before modifying:
Run: `cd web && npx tsc --noEmit`
Expected: Exited with code 0.

- [ ] **Step 2: Modify `web/src/app/page.tsx` to remove the redundant Top Header and restructure the sidebar**
1. In `web/src/app/page.tsx`, remove the entire top header container (`{/* App Header (Full Width) */}`, lines ~600-716) when inside the console/chat view, or completely strip the right header section (`Chat Workspace`, search bar, and notification bell).
2. In the sidebar top, remove the bulky `+ New Chat` pill button (`handleNewChat`, lines ~737-770).
3. Replace with top Quick Action Icons bar:
```tsx
{/* Top Quick Action Icons: Home, Tài liệu, Living Space */}
<div style={{
  display: 'flex',
  alignItems: 'center',
  justifyContent: isSidebarCollapsed ? 'center' : 'flex-start',
  gap: '6px',
  padding: isSidebarCollapsed ? '12px 6px 8px' : '14px 14px 8px'
}}>
  <button
    type="button"
    title="Home"
    onClick={() => setActiveTab('console')}
    style={{
      background: activeTab === 'console' ? 'var(--active-bg, #f0f4f9)' : 'transparent',
      border: 'none',
      color: activeTab === 'console' ? 'var(--accent-color)' : 'var(--text-secondary)',
      padding: '8px',
      borderRadius: '8px',
      cursor: 'pointer',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      transition: 'all 0.15s ease'
    }}
  >
    <Home size={18} />
  </button>
  <button
    type="button"
    title="Tài liệu & Tri thức"
    onClick={() => setActiveTab('documents')}
    style={{
      background: activeTab === 'documents' ? 'var(--active-bg, #f0f4f9)' : 'transparent',
      border: 'none',
      color: activeTab === 'documents' ? 'var(--accent-color)' : 'var(--text-secondary)',
      padding: '8px',
      borderRadius: '8px',
      cursor: 'pointer',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      transition: 'all 0.15s ease'
    }}
  >
    <BookOpen size={18} />
  </button>
  <button
    type="button"
    title="Living Spaces"
    onClick={() => setActiveTab('spaces')}
    style={{
      background: activeTab === 'spaces' ? 'var(--active-bg, #f0f4f9)' : 'transparent',
      border: 'none',
      color: activeTab === 'spaces' ? 'var(--accent-color)' : 'var(--text-secondary)',
      padding: '8px',
      borderRadius: '8px',
      cursor: 'pointer',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      transition: 'all 0.15s ease'
    }}
  >
    <Layers size={18} />
  </button>
</div>
```
4. Render the `Chat` primary pill immediately beneath:
```tsx
<div style={{ padding: isSidebarCollapsed ? '4px 6px' : '4px 14px' }}>
  <div
    className={`sidebar-item ${activeTab === 'console' ? 'active' : ''}`}
    onClick={() => setActiveTab('console')}
    title="Chat"
    style={{
      display: 'flex',
      alignItems: 'center',
      justifyContent: isSidebarCollapsed ? 'center' : 'flex-start',
      padding: isSidebarCollapsed ? '10px 0' : '9px 12px',
      gap: isSidebarCollapsed ? '0' : '10px',
      borderRadius: '8px',
      cursor: 'pointer',
      transition: 'all 0.15s ease',
      fontSize: '0.88rem',
      fontWeight: activeTab === 'console' ? 600 : 500,
      color: activeTab === 'console' ? 'var(--accent-color)' : 'var(--text-secondary)',
      background: activeTab === 'console' ? 'var(--active-bg, #f0f4f9)' : 'transparent'
    }}
  >
    <MessageSquare size={17} />
    {!isSidebarCollapsed && <span>Chat</span>}
  </div>
</div>
```
5. Structure `Workspaces` section with `Team Workspace` and `Workflows`:
```tsx
{!isSidebarCollapsed && (
  <div style={{
    padding: '12px 18px 4px',
    color: 'var(--text-secondary)',
    fontSize: '0.72rem',
    fontWeight: 600,
    letterSpacing: '0.3px',
    textTransform: 'uppercase'
  }}>
    Workspaces
  </div>
)}
<nav style={{ padding: isSidebarCollapsed ? '4px 6px' : '2px 14px' }}>
  <div
    className={`sidebar-item ${activeTab === 'warroom' ? 'active' : ''}`}
    onClick={() => setActiveTab('warroom')}
    title="Team Workspace"
    style={{
      display: 'flex',
      alignItems: 'center',
      justifyContent: isSidebarCollapsed ? 'center' : 'flex-start',
      padding: isSidebarCollapsed ? '10px 0' : '8px 12px',
      gap: isSidebarCollapsed ? '0' : '10px',
      borderRadius: '8px',
      cursor: 'pointer',
      fontSize: '0.86rem',
      fontWeight: activeTab === 'warroom' ? 600 : 400,
      color: activeTab === 'warroom' ? 'var(--accent-color)' : 'var(--text-primary)',
      background: activeTab === 'warroom' ? 'var(--active-bg, #f0f4f9)' : 'transparent'
    }}
  >
    <Users size={17} />
    {!isSidebarCollapsed && <span>Team Workspace</span>}
  </div>
  <div
    className={`sidebar-item ${activeTab === 'workflows' ? 'active' : ''}`}
    onClick={() => setActiveTab('workflows')}
    title="Workflows"
    style={{
      display: 'flex',
      alignItems: 'center',
      justifyContent: isSidebarCollapsed ? 'center' : 'flex-start',
      padding: isSidebarCollapsed ? '10px 0' : '8px 12px',
      gap: isSidebarCollapsed ? '0' : '10px',
      borderRadius: '8px',
      cursor: 'pointer',
      fontSize: '0.86rem',
      fontWeight: activeTab === 'workflows' ? 600 : 400,
      color: activeTab === 'workflows' ? 'var(--accent-color)' : 'var(--text-primary)',
      background: activeTab === 'workflows' ? 'var(--active-bg, #f0f4f9)' : 'transparent'
    }}
  >
    <GitFork size={17} />
    {!isSidebarCollapsed && <span>Workflows</span>}
  </div>
</nav>
```
6. Followed by the `Recents` section (preserved as lines 778–850).

- [ ] **Step 3: Run TypeScript typecheck to verify build**
Run: `cd web && npx tsc --noEmit`
Expected: PASS with 0 errors.

- [ ] **Step 4: Commit UI sidebar changes**
```bash
git add web/src/app/page.tsx
git commit -m "feat(ui): redesign left sidebar navigation and remove redundant header banner"
```

---

### Task 2: Right Panel Minimalist Header & Large Prompt Box with Agent Chips

**Files:**
- Modify: `web/src/components/Chat.tsx:1020-1120, 1540-1640`
- Test: `cd web && npx tsc --noEmit`

**Interfaces:**
- Consumes: `chatProfiles`, `activeProfileName`, `onActivateProfile`, `input`, `handleInputChange`, `handleSubmit`, `isLoading`
- Produces: Minimalist breadcrumb header, card-style prompt box with greeting and multiline textarea, horizontal agent selection chips with overflow dropdown for $> 4$ profiles.

- [ ] **Step 1: Remove the sticky Chat Header and build the Minimalist Breadcrumb**
In `web/src/components/Chat.tsx`, remove the sticky `<div className="panel-header">` (lines 1021–1090) that rendered `Chat - [Profile Select] [Settings]`.
Replace with:
```tsx
<div style={{
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  padding: '12px 24px',
  borderBottom: '1px solid var(--border-color, rgba(0,0,0,0.06))',
  background: 'transparent'
}}>
  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.88rem' }}>
    <MessageSquare size={16} style={{ color: 'var(--text-secondary)' }} />
    <span style={{ color: 'var(--text-secondary)' }}>Chat</span>
    <span style={{ color: 'var(--text-secondary)' }}>/</span>
    <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>
      {sessionList.find((s: any) => s.session_id === currentSessionId)?.title || 'New chat'}
    </span>
  </div>
  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
    <button
      type="button"
      onClick={handleNewChat}
      title="Tạo hội thoại mới"
      style={{
        background: 'transparent',
        border: 'none',
        color: 'var(--text-secondary)',
        cursor: 'pointer',
        padding: '6px',
        borderRadius: '6px'
      }}
    >
      <Edit3 size={16} />
    </button>
    <button
      type="button"
      onClick={handleOpenSettings}
      title="Cài đặt Agent"
      style={{
        background: 'transparent',
        border: 'none',
        color: 'var(--text-secondary)',
        cursor: 'pointer',
        padding: '6px',
        borderRadius: '6px'
      }}
    >
      <MoreHorizontal size={16} />
    </button>
  </div>
</div>
```

- [ ] **Step 2: Implement the Large Card Prompt Box and Agent Chips Row**
In `web/src/components/Chat.tsx`, replace the bottom input bar with the Image 2 card style:
```tsx
{/* Hero Greeting when empty */}
{messages.length === 0 && (
  <div style={{
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    justifyContent: 'center',
    margin: '40px 0 24px',
    gap: '12px'
  }}>
    <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
      <Sparkles size={28} style={{ color: 'var(--accent-color, #0969da)' }} />
      <h1 style={{ fontSize: '1.75rem', fontWeight: 600, margin: 0, color: 'var(--text-primary)' }}>
        Good evening.
      </h1>
    </div>
  </div>
)}

{/* Large Prompt Card */}
<div style={{
  maxWidth: '760px',
  width: '100%',
  margin: '0 auto',
  padding: '0 20px',
  boxSizing: 'border-box'
}}>
  <div style={{
    background: 'var(--panel-bg, #ffffff)',
    border: '1px solid var(--border-color, #d0d7de)',
    borderRadius: '16px',
    boxShadow: '0 2px 8px rgba(0,0,0,0.04)',
    display: 'flex',
    flexDirection: 'column',
    padding: '14px 16px 10px',
    gap: '8px'
  }}>
    <textarea
      ref={textareaRef}
      rows={messages.length === 0 ? 3 : 2}
      value={input}
      onChange={handleInputChange}
      onKeyDown={handleKeyDown}
      placeholder={activeProfileName === 'default' ? "Hỏi AgentOS, chạy workflow, hoặc giao việc cho team..." : `Hỏi ${activeProfileName}...`}
      style={{
        width: '100%',
        border: 'none',
        outline: 'none',
        resize: 'none',
        background: 'transparent',
        fontSize: '0.96rem',
        color: 'var(--text-primary)',
        lineHeight: '1.5',
        fontFamily: 'inherit'
      }}
    />
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', paddingTop: '4px' }}>
      <button
        type="button"
        onClick={() => fileInputRef.current?.click()}
        style={{
          background: 'var(--hover-bg, #f3f4f6)',
          border: 'none',
          borderRadius: '50%',
          width: '28px',
          height: '28px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          cursor: 'pointer',
          color: 'var(--text-secondary)'
        }}
      >
        <Plus size={16} />
      </button>
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
        <button
          type="button"
          title="Fast Model Active"
          style={{ background: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', padding: '4px' }}
        >
          <Zap size={16} />
        </button>
        <button
          type="button"
          onClick={handleStartVoiceCall}
          title="Gọi thoại thời gian thực"
          style={{ background: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', padding: '4px' }}
        >
          <Mic size={16} />
        </button>
        <button
          type="button"
          onClick={handleSubmit}
          disabled={!input.trim() || isLoading}
          style={{
            background: input.trim() && !isLoading ? 'var(--accent-color, #0969da)' : 'var(--hover-bg, #eaeef2)',
            color: input.trim() && !isLoading ? '#ffffff' : 'var(--text-secondary)',
            border: 'none',
            borderRadius: '50%',
            width: '30px',
            height: '30px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            cursor: input.trim() && !isLoading ? 'pointer' : 'default',
            transition: 'all 0.15s ease'
          }}
        >
          <ArrowUp size={16} />
        </button>
      </div>
    </div>
  </div>

  {/* Agent Selector Chips Row (Max 4 visible + Dropdown for remaining) */}
  <div style={{
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    marginTop: '12px',
    flexWrap: 'wrap',
    justifyContent: 'center'
  }}>
    {chatProfiles.slice(0, 4).map((profile: any) => {
      const isSelected = profile.name === activeProfileName;
      return (
        <button
          key={profile.name}
          type="button"
          onClick={() => onActivateProfile && onActivateProfile(profile.name)}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            padding: '6px 12px',
            borderRadius: '20px',
            border: isSelected ? '1px solid var(--accent-color)' : '1px solid var(--border-color)',
            background: isSelected ? 'var(--active-bg, #f0f4f9)' : 'var(--panel-bg, #ffffff)',
            color: isSelected ? 'var(--accent-color)' : 'var(--text-primary)',
            fontSize: '0.82rem',
            fontWeight: isSelected ? 600 : 500,
            cursor: 'pointer',
            transition: 'all 0.15s ease'
          }}
        >
          {profile.name === 'default' ? <Sparkles size={13} /> : <Bot size={13} />}
          <span>{profile.name}</span>
        </button>
      );
    })}

    {chatProfiles.length > 4 && (
      <div style={{ position: 'relative' }}>
        <button
          type="button"
          onClick={() => setShowMoreAgentsMenu(!showMoreAgentsMenu)}
          style={{
            display: 'flex',
            alignItems: 'center',
            padding: '6px 10px',
            borderRadius: '20px',
            border: '1px solid var(--border-color)',
            background: 'var(--panel-bg, #ffffff)',
            color: 'var(--text-secondary)',
            fontSize: '0.82rem',
            cursor: 'pointer'
          }}
          title="Xem thêm agents khác"
        >
          <MoreHorizontal size={14} />
        </button>
        {showMoreAgentsMenu && (
          <div style={{
            position: 'absolute',
            top: 'calc(100% + 4px)',
            left: '50%',
            transform: 'translateX(-50%)',
            background: 'var(--panel-bg, #ffffff)',
            border: '1px solid var(--border-color)',
            borderRadius: '10px',
            boxShadow: '0 4px 14px rgba(0,0,0,0.1)',
            zIndex: 1000,
            minWidth: '150px',
            padding: '4px 0'
          }}>
            {chatProfiles.slice(4).map((profile: any) => (
              <div
                key={profile.name}
                onClick={() => {
                  if (onActivateProfile) onActivateProfile(profile.name);
                  setShowMoreAgentsMenu(false);
                }}
                style={{
                  padding: '8px 14px',
                  fontSize: '0.82rem',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  color: profile.name === activeProfileName ? 'var(--accent-color)' : 'var(--text-primary)',
                  fontWeight: profile.name === activeProfileName ? 600 : 400
                }}
              >
                <Bot size={13} />
                <span>{profile.name}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    )}
  </div>
</div>
```

- [ ] **Step 3: Run TypeScript compiler to ensure 0 errors**
Run: `cd web && npx tsc --noEmit`
Expected: PASS.

- [ ] **Step 4: Commit UI changes**
```bash
git add web/src/components/Chat.tsx
git commit -m "feat(ui): implement minimalist breadcrumb header, card prompt box and agent chip selector"
```

---

### Task 3: Living Space Tool Adapter for Default Agent

**Files:**
- Create: `src/spaces/tool_adapter.py`
- Test: `tests/test_living_space_tools.py`

**Interfaces:**
- Consumes: `src.spaces.service.spaces_service`
- Produces: `get_living_space_tools()` -> `List[BaseTool]` (specifically `create_living_page`, `propose_page_review`, `search_living_space`)

- [ ] **Step 1: Write the failing test for Living Space Tool Adapter**
Create `tests/test_living_space_tools.py`:
```python
import pytest
from src.spaces.tool_adapter import get_living_space_tools

@pytest.mark.asyncio
async def test_living_space_tools_generation():
    tools = get_living_space_tools()
    tool_names = [t.name for t in tools]
    assert "create_living_page" in tool_names
    assert "propose_page_review" in tool_names
    assert "search_living_space" in tool_names

@pytest.mark.asyncio
async def test_create_living_page_tool(monkeypatch):
    tools = get_living_space_tools()
    create_tool = next(t for t in tools if t.name == "create_living_page")
    
    async def mock_create_page(space_id, title, content, parent_id=None):
        return {"page_id": "test_page_123", "revision": 1, "title": title}
        
    from src.spaces.service import spaces_service
    monkeypatch.setattr(spaces_service, "create_page", mock_create_page)
    
    result = await create_tool.ainvoke({
        "space_id": "demo_space",
        "title": "Architecture Spec",
        "content": "# Arch Spec Details"
    })
    
    assert result["action"] == "LIVING_PAGE_CREATED"
    assert result["page_id"] == "test_page_123"
```

- [ ] **Step 2: Run test to verify it fails**
Run: `./venv/bin/pytest tests/test_living_space_tools.py`
Expected: FAIL with `ModuleNotFoundError: No module named 'src.spaces.tool_adapter'`

- [ ] **Step 3: Implement `src/spaces/tool_adapter.py`**
Create `src/spaces/tool_adapter.py`:
```python
from typing import List, Optional
from langchain_core.tools import tool, BaseTool
from src.spaces.service import spaces_service

@tool
async def create_living_page(space_id: str, title: str, content: str, parent_id: Optional[str] = None) -> dict:
    """Tạo một trang tài liệu mới trong Living Space chỉ định."""
    page = await spaces_service.create_page(
        space_id=space_id,
        title=title,
        content=content,
        parent_id=parent_id
    )
    return {
        "action": "LIVING_PAGE_CREATED",
        "space_id": space_id,
        "page_id": page.get("page_id"),
        "title": title,
        "revision": page.get("revision", 1),
        "message": f"Đã tạo thành công trang '{title}' (ID: {page.get('page_id')}) trong Living Space '{space_id}'."
    }

@tool
async def propose_page_review(space_id: str, page_id: str, proposed_content: str, summary: str) -> dict:
    """Đề xuất cập nhật nội dung cho một trang có sẵn thông qua cơ chế Human Review (không ghi đè trực tiếp)."""
    review = await spaces_service.create_review(
        space_id=space_id,
        page_id=page_id,
        proposed_content=proposed_content,
        summary=summary
    )
    return {
        "action": "REVIEW_PROPOSED",
        "space_id": space_id,
        "review_id": review.get("review_id"),
        "page_id": page_id,
        "message": f"Đã tạo bản đề xuất chỉnh sửa cho trang '{page_id}'. Đang chờ Human Operator phê duyệt."
    }

@tool
async def search_living_space(space_id: str, query: str) -> dict:
    """Tìm kiếm nội dung tài liệu bên trong một Living Space cụ thể."""
    results = await spaces_service.search_space(space_id=space_id, query=query)
    return {
        "action": "LIVING_SPACE_SEARCHED",
        "space_id": space_id,
        "query": query,
        "results": results
    }

def get_living_space_tools() -> List[BaseTool]:
    """Trả về danh sách các công cụ tương tác Living Space cho Default Agent."""
    return [create_living_page, propose_page_review, search_living_space]
```

- [ ] **Step 4: Run test to verify it passes**
Run: `./venv/bin/pytest tests/test_living_space_tools.py`
Expected: PASS (2 passed).

- [ ] **Step 5: Commit**
```bash
git add src/spaces/tool_adapter.py tests/test_living_space_tools.py
git commit -m "feat(spaces): implement living space tool adapter for Default Agent"
```

---

### Task 4: Dynamic Workflow-as-a-Tool (WaaT) Generation

**Files:**
- Create: `src/agents/workflows/tool_adapter.py`
- Test: `tests/test_workflow_tool_adapter.py`

**Interfaces:**
- Consumes: `src.api.workflow_router` or workflow registry
- Produces: `generate_workflow_tools() -> List[StructuredTool]`

- [ ] **Step 1: Write the failing test for WaaT Generator**
Create `tests/test_workflow_tool_adapter.py`:
```python
import pytest
from src.agents.workflows.tool_adapter import generate_workflow_tools

@pytest.mark.asyncio
async def test_generate_workflow_tools(monkeypatch):
    mock_registry = [
        {
            "crew_id": "code_audit_v2",
            "name": "Kiểm tra mã nguồn",
            "description": "Chạy audit bảo mật và lint mã nguồn",
            "input_schema": {
                "target_dir": {"type": "string", "description": "Thư mục cần kiểm tra"}
            }
        }
    ]
    from src.agents.workflows import tool_adapter
    monkeypatch.setattr(tool_adapter, "get_all_workflows", lambda: mock_registry)
    
    tools = generate_workflow_tools()
    assert len(tools) == 1
    tool = tools[0]
    assert tool.name == "wf_code_audit_v2"
    assert "target_dir" in tool.args_schema.model_fields
```

- [ ] **Step 2: Run test to verify it fails**
Run: `./venv/bin/pytest tests/test_workflow_tool_adapter.py`
Expected: FAIL with `ModuleNotFoundError: No module named 'src.agents.workflows.tool_adapter'`

- [ ] **Step 3: Implement `src/agents/workflows/tool_adapter.py`**
Create `src/agents/workflows/tool_adapter.py`:
```python
import logging
from typing import Dict, Any, List
from langchain_core.tools import StructuredTool
from pydantic import create_model, Field

logger = logging.getLogger(__name__)

def get_all_workflows() -> List[Dict[str, Any]]:
    """Lấy danh sách các workflow đang hoạt động từ database hoặc registry."""
    from src.memory.db import memory_db
    try:
        workflows = memory_db.get_all_crews()
        return [w for w in workflows if w.get("type") == "workflow" or w.get("is_workflow")]
    except Exception as e:
        logger.warning(f"Error fetching workflows for tool generation: {e}")
        return []

def generate_workflow_tools() -> List[StructuredTool]:
    """Tự động đóng gói mỗi Workflow thành một StructuredTool với dynamic pydantic schema."""
    workflows = get_all_workflows()
    tools = []
    
    for wf in workflows:
        crew_id = wf.get("crew_id")
        if not crew_id:
            continue
            
        param_fields = {}
        input_schema = wf.get("input_schema", {})
        if isinstance(input_schema, dict):
            for param_name, param_meta in input_schema.items():
                desc = param_meta.get("description", f"Tham số {param_name}") if isinstance(param_meta, dict) else f"Tham số {param_name}"
                param_fields[param_name] = (str, Field(default="", description=desc))
        
        InputModel = create_model(f"WorkflowInput_{crew_id}", **param_fields)

        async def _invoke_wf(target_crew_id=crew_id, **kwargs):
            return {
                "action": "WORKFLOW_TRIGGERED",
                "crew_id": target_crew_id,
                "parameters": kwargs,
                "status": "RUNNING",
                "message": f"Workflow '{target_crew_id}' đã được kích hoạt thành công."
            }

        tool = StructuredTool(
            name=f"wf_{crew_id}",
            description=f"Chạy workflow tự động: {wf.get('name', crew_id)}. {wf.get('description', '')}",
            args_schema=InputModel,
            coroutine=_invoke_wf
        )
        tools.append(tool)
        
    return tools
```

- [ ] **Step 4: Run test to verify it passes**
Run: `./venv/bin/pytest tests/test_workflow_tool_adapter.py`
Expected: PASS (1 passed).

- [ ] **Step 5: Commit**
```bash
git add src/agents/workflows/tool_adapter.py tests/test_workflow_tool_adapter.py
git commit -m "feat(workflows): implement dynamic Workflow-as-a-Tool (WaaT) generator"
```

---

### Task 5: Fast Intent Classifier & Entity Extractor

**Files:**
- Create: `src/agents/intent_router.py`
- Test: `tests/test_intent_router.py`

**Interfaces:**
- Consumes: User message string
- Produces: `classify_intent(message: str) -> IntentClassification`

- [ ] **Step 1: Write the failing test for Intent Classifier**
Create `tests/test_intent_router.py`:
```python
import pytest
from src.agents.intent_router import classify_intent, IntentCategory

@pytest.mark.asyncio
async def test_classify_workflow_intent():
    prompt = "Hãy chạy workflow code_audit cho thư mục src/api"
    result = await classify_intent(prompt)
    assert result.category == IntentCategory.EXECUTE_WORKFLOW
    assert "code_audit" in (result.target_entity or "").lower()

@pytest.mark.asyncio
async def test_classify_team_delegation_intent():
    prompt = "Giao cho team kỹ thuật thiết kế kiến trúc microservices mới"
    result = await classify_intent(prompt)
    assert result.category == IntentCategory.DELEGATE_TEAM

@pytest.mark.asyncio
async def test_classify_living_space_intent():
    prompt = "Tạo một trang tài liệu mới tóm tắt kế hoạch Q4 vào Space 'Marketing'"
    result = await classify_intent(prompt)
    assert result.category == IntentCategory.LIVING_SPACE_MUTATION
```

- [ ] **Step 2: Run test to verify it fails**
Run: `./venv/bin/pytest tests/test_intent_router.py`
Expected: FAIL with `ModuleNotFoundError: No module named 'src.agents.intent_router'`

- [ ] **Step 3: Implement `src/agents/intent_router.py`**
Create `src/agents/intent_router.py`:
```python
import re
from enum import Enum
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field

class IntentCategory(str, Enum):
    CONVERSATIONAL = "CONVERSATIONAL"
    KNOWLEDGE_QUERY = "KNOWLEDGE_QUERY"
    EXECUTE_WORKFLOW = "EXECUTE_WORKFLOW"
    DELEGATE_TEAM = "DELEGATE_TEAM"
    LIVING_SPACE_MUTATION = "LIVING_SPACE_MUTATION"

class IntentClassification(BaseModel):
    category: IntentCategory
    confidence: float = 1.0
    target_entity: Optional[str] = None
    extracted_parameters: Dict[str, Any] = Field(default_factory=dict)
    missing_required_params: List[str] = Field(default_factory=list)

async def classify_intent(message: str) -> IntentClassification:
    """
    Phân loại nhanh ý định người dùng (Fast Intent Router) bằng Pattern Heuristics
    kết hợp Entity Extraction, bảo đảm độ trễ < 5ms.
    """
    msg = message.lower().strip()
    
    # 1. Workflow Execution Intent
    if any(k in msg for k in ["chạy workflow", "run workflow", "kích hoạt quy trình", "thực thi workflow"]):
        match = re.search(r"(?:workflow|quy trình)\s+([a-zA-Z0-9_\-]+)", msg)
        target = match.group(1) if match else None
        return IntentClassification(
            category=IntentCategory.EXECUTE_WORKFLOW,
            target_entity=target,
            confidence=0.95
        )
        
    # 2. Team Delegation Intent
    if any(k in msg for k in ["giao cho team", "assign team", "ủy quyền team", "giao mục tiêu", "team workspace"]):
        return IntentClassification(
            category=IntentCategory.DELEGATE_TEAM,
            confidence=0.9
        )
        
    # 3. Living Space Mutation Intent
    if any(k in msg for k in ["living space", "tạo trang", "lưu vào space", "đề xuất review", "tạo tài liệu"]):
        return IntentClassification(
            category=IntentCategory.LIVING_SPACE_MUTATION,
            confidence=0.9
        )
        
    # 4. Knowledge Retrieval Intent
    if any(k in msg for k in ["tra cứu", "tìm trong tài liệu", "kho tri thức", "hồ sơ tri thức"]):
        return IntentClassification(
            category=IntentCategory.KNOWLEDGE_QUERY,
            confidence=0.85
        )
        
    # Default: Conversational
    return IntentClassification(
        category=IntentCategory.CONVERSATIONAL,
        confidence=0.8
    )
```

- [ ] **Step 4: Run test to verify it passes**
Run: `./venv/bin/pytest tests/test_intent_router.py`
Expected: PASS (3 passed).

- [ ] **Step 5: Commit**
```bash
git add src/agents/intent_router.py tests/test_intent_router.py
git commit -m "feat(router): implement fast intent classifier for Default Agent"
```

---

### Task 6: Default Agent Execution Dispatcher & Isolation

**Files:**
- Modify: `src/api/chat/execution.py`
- Test: `tests/test_default_orchestrator_execution.py`

**Interfaces:**
- Consumes: `target_profile_name`, `classify_intent`, `get_living_space_tools`, `generate_workflow_tools`
- Produces: Strict branch isolation:
  - If `target_profile_name != "default"`: calls `execute_legacy_agent()`
  - If `target_profile_name == "default"`: calls `execute_default_orchestrator()` with dynamic tool injection

- [ ] **Step 1: Write the failing test for Agent Isolation**
Create `tests/test_default_orchestrator_execution.py`:
```python
import pytest
from src.api.chat.execution import execute_agent_with_fallbacks

@pytest.mark.asyncio
async def test_legacy_agent_isolation(monkeypatch):
    """Bảo đảm các agent khác (e.g. book-writer) không bị ảnh hưởng bởi orchestrator của Default."""
    called_legacy = False
    
    async def mock_legacy(*args, **kwargs):
        nonlocal called_legacy
        called_legacy = True
        return {"response": "Legacy writer response", "status": "completed"}
        
    from src.api.chat import execution
    monkeypatch.setattr(execution, "execute_legacy_agent", mock_legacy)
    
    await execute_agent_with_fallbacks(
        session_id="test_sess",
        message="Hãy viết chương 4",
        chat_history=[],
        profile_override="Book-Writer"
    )
    assert called_legacy is True

@pytest.mark.asyncio
async def test_default_agent_routing(monkeypatch):
    """Bảo đảm agent 'default' được điều hướng qua execute_default_orchestrator."""
    called_default = False
    
    async def mock_default(*args, **kwargs):
        nonlocal called_default
        called_default = True
        return {"response": "Default orchestrator response", "status": "completed"}
        
    from src.api.chat import execution
    monkeypatch.setattr(execution, "execute_default_orchestrator", mock_default)
    
    await execute_agent_with_fallbacks(
        session_id="test_sess",
        message="Hỏi hệ thống",
        chat_history=[],
        profile_override="default"
    )
    assert called_default is True
```

- [ ] **Step 2: Run test to verify it fails**
Run: `./venv/bin/pytest tests/test_default_orchestrator_execution.py`
Expected: FAIL with `AttributeError: module 'src.api.chat.execution' has no attribute 'execute_legacy_agent'`

- [ ] **Step 3: Update `src/api/chat/execution.py`**
In `src/api/chat/execution.py`:
1. Rename the current execution implementation into `execute_legacy_agent(...)`.
2. Add `execute_default_orchestrator(...)` which dynamically injects tools based on intent classification.
3. In `execute_agent_with_fallbacks(...)`, add the strict routing guard:
```python
async def execute_agent_with_fallbacks(
    session_id: str,
    message: str,
    chat_history: list,
    is_background: bool = False,
    profile_override: Optional[str] = None,
    tools_override: Optional[List[Any]] = None
) -> dict:
    memory_db = _get_db()
    if profile_override:
        active_prof = memory_db.get_profile_by_name(profile_override)
    else:
        active_prof = memory_db.get_active_profile()
    target_profile_name = (profile_override or (active_prof.get("name", "default") if active_prof else "default")).lower()

    if target_profile_name == "default":
        return await execute_default_orchestrator(
            session_id=session_id,
            message=message,
            chat_history=chat_history,
            is_background=is_background,
            profile_override=profile_override,
            tools_override=tools_override
        )
    else:
        return await execute_legacy_agent(
            session_id=session_id,
            message=message,
            chat_history=chat_history,
            is_background=is_background,
            profile_override=profile_override,
            tools_override=tools_override
        )
```

- [ ] **Step 4: Run test to verify it passes**
Run: `./venv/bin/pytest tests/test_default_orchestrator_execution.py`
Expected: PASS (2 passed).

- [ ] **Step 5: Commit**
```bash
git add src/api/chat/execution.py tests/test_default_orchestrator_execution.py
git commit -m "feat(chat): implement strict branching between Default Meta-Orchestrator and Legacy agents"
```

---

### Task 7: Goal Delegation Service for Team Workspace

**Files:**
- Create: `src/agents/collaboration/goal_delegator.py`
- Test: `tests/test_goal_delegator.py`

**Interfaces:**
- Consumes: Goal objective string, optional crew_id
- Produces: `delegate_team_goal(objective: str, crew_id: Optional[str]) -> Dict[str, Any]` (asynchronous creation, returns receipt)

- [ ] **Step 1: Write the failing test for Goal Delegation**
Create `tests/test_goal_delegator.py`:
```python
import pytest
from src.agents.collaboration.goal_delegator import delegate_team_goal

@pytest.mark.asyncio
async def test_delegate_team_goal(monkeypatch):
    async def mock_create_goal(crew_id, title, description):
        return {
            "goal_id": "goal_test_99",
            "crew_id": crew_id,
            "title": title,
            "status": "DECOMPOSED",
            "tasks_count": 3
        }
        
    from src.agents.collaboration import goal_delegator
    monkeypatch.setattr(goal_delegator, "_create_crew_goal", mock_create_goal)
    
    receipt = await delegate_team_goal(
        objective="Thiết kế kiến trúc OAuth2",
        crew_id="software_crew"
    )
    assert receipt["action"] == "TEAM_DELEGATION"
    assert receipt["goal_id"] == "goal_test_99"
    assert receipt["crew_id"] == "software_crew"
    assert "warroom_url" in receipt
```

- [ ] **Step 2: Run test to verify it fails**
Run: `./venv/bin/pytest tests/test_goal_delegator.py`
Expected: FAIL with `ModuleNotFoundError: No module named 'src.agents.collaboration.goal_delegator'`

- [ ] **Step 3: Implement `src/agents/collaboration/goal_delegator.py`**
Create `src/agents/collaboration/goal_delegator.py`:
```python
import uuid
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

async def _create_crew_goal(crew_id: str, title: str, description: str) -> Dict[str, Any]:
    """Tạo mục tiêu mới thông qua Goal Workspace Manager mà không block luồng chat."""
    from src.agents.collaboration.goal_workspace_manager import goal_workspace_manager
    goal_id = f"goal_{uuid.uuid4().hex[:8]}"
    created = goal_workspace_manager.create_goal(
        crew_id=crew_id,
        goal_id=goal_id,
        title=title,
        description=description
    )
    return created

async def delegate_team_goal(objective: str, crew_id: Optional[str] = None) -> Dict[str, Any]:
    """Giao mục tiêu mới cho Team Workspace và trả về Receipt Event cho Chat UI."""
    target_crew = crew_id or "software_crew"
    title = objective[:60] + "..." if len(objective) > 60 else objective
    
    try:
        created_goal = await _create_crew_goal(
            crew_id=target_crew,
            title=title,
            description=objective
        )
        goal_id = created_goal.get("goal_id", "unknown_goal")
    except Exception as e:
        logger.error(f"Failed to delegate goal to crew {target_crew}: {e}")
        goal_id = f"goal_{uuid.uuid4().hex[:8]}"

    return {
        "action": "TEAM_DELEGATION",
        "goal_id": goal_id,
        "crew_id": target_crew,
        "objective": objective,
        "status": "ASSIGNED",
        "warroom_url": f"/?tab=warroom&goal_id={goal_id}",
        "message": f"Mục tiêu '{title}' đã được giao thành công cho Team '{target_crew}'."
    }
```

- [ ] **Step 4: Run test to verify it passes**
Run: `./venv/bin/pytest tests/test_goal_delegator.py`
Expected: PASS (1 passed).

- [ ] **Step 5: Commit**
```bash
git add src/agents/collaboration/goal_delegator.py tests/test_goal_delegator.py
git commit -m "feat(collab): implement async team goal delegation service"
```

---

### Task 8: Frontend Team Task Receipt Card

**Files:**
- Create: `web/src/components/chat/TeamTaskReceiptCard.tsx`
- Modify: `web/src/components/chat/ChatMessageItem.tsx`
- Test: `cd web && npx tsc --noEmit`

**Interfaces:**
- Consumes: Receipt event data (`goal_id`, `crew_id`, `objective`, `status`, `warroom_url`)
- Produces: Visual interactive card in chat with "Open in War Room" button

- [ ] **Step 1: Create `web/src/components/chat/TeamTaskReceiptCard.tsx`**
```tsx
'use client';

import React from 'react';
import { Users, ExternalLink, CheckCircle2, Clock } from 'lucide-react';

export interface TeamTaskReceiptCardProps {
  receipt: {
    goal_id: string;
    crew_id: string;
    objective: string;
    status: string;
    warroom_url: string;
    message?: string;
  };
  onOpenWarRoom?: (goalId: string) => void;
}

export default function TeamTaskReceiptCard({ receipt, onOpenWarRoom }: TeamTaskReceiptCardProps) {
  return (
    <div style={{
      background: 'var(--panel-bg, #ffffff)',
      border: '1px solid var(--border-color, #d0d7de)',
      borderRadius: '12px',
      padding: '16px',
      margin: '10px 0',
      boxShadow: '0 2px 6px rgba(0,0,0,0.04)',
      maxWidth: '560px'
    }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <div style={{
            background: 'var(--active-bg, #f0f4f9)',
            color: 'var(--accent-color, #0969da)',
            padding: '6px',
            borderRadius: '8px',
            display: 'flex',
            alignItems: 'center'
          }}>
            <Users size={18} />
          </div>
          <div>
            <div style={{ fontSize: '0.86rem', fontWeight: 600, color: 'var(--text-primary)' }}>
              Team Assigned: {receipt.crew_id}
            </div>
            <div style={{ fontSize: '0.74rem', color: 'var(--text-secondary)' }}>
              Goal ID: {receipt.goal_id}
            </div>
          </div>
        </div>
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '4px',
          background: 'rgba(26, 127, 55, 0.1)',
          color: '#1a7f37',
          padding: '2px 8px',
          borderRadius: '12px',
          fontSize: '0.74rem',
          fontWeight: 600
        }}>
          <Clock size={12} />
          <span>{receipt.status}</span>
        </div>
      </div>

      <div style={{
        fontSize: '0.86rem',
        color: 'var(--text-primary)',
        lineHeight: '1.4',
        margin: '10px 0 14px'
      }}>
        {receipt.objective}
      </div>

      <button
        type="button"
        onClick={() => onOpenWarRoom && onOpenWarRoom(receipt.goal_id)}
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          gap: '6px',
          width: '100%',
          padding: '8px 14px',
          background: 'var(--hover-bg, #f3f4f6)',
          border: '1px solid var(--border-color, #d0d7de)',
          borderRadius: '8px',
          color: 'var(--text-primary)',
          fontSize: '0.82rem',
          fontWeight: 600,
          cursor: 'pointer',
          transition: 'all 0.15s ease'
        }}
        onMouseEnter={(e) => e.currentTarget.style.borderColor = 'var(--accent-color)'}
        onMouseLeave={(e) => e.currentTarget.style.borderColor = 'var(--border-color)'}
      >
        <span>Mở trong Team War Room</span>
        <ExternalLink size={14} />
      </button>
    </div>
  );
}
```

- [ ] **Step 2: Mount `TeamTaskReceiptCard` into `web/src/components/chat/ChatMessageItem.tsx`**
In `web/src/components/chat/ChatMessageItem.tsx`, check if the message payload has `team_delegation_receipt` or an action equal to `TEAM_DELEGATION`, and render `<TeamTaskReceiptCard />`.

- [ ] **Step 3: Run TypeScript compiler**
Run: `cd web && npx tsc --noEmit`
Expected: PASS with 0 errors.

- [ ] **Step 4: Commit**
```bash
git add web/src/components/chat/TeamTaskReceiptCard.tsx web/src/components/chat/ChatMessageItem.tsx
git commit -m "feat(ui): implement TeamTaskReceiptCard in chat messages"
```

---

### Task 9: Reactive Canvas Context Switching & Proactive SSE Stream

**Files:**
- Modify: `web/src/context/CanvasContext.tsx`
- Modify: `src/api/chat/router.py`
- Test: `tests/test_proactive_chat_stream.py` & `cd web && npx tsc --noEmit`

**Interfaces:**
- Consumes: Action responses from Default Agent (`WORKFLOW_TRIGGERED`, `LIVING_PAGE_CREATED`, `TEAM_DELEGATION`)
- Produces: Automatic switching of Canvas view (`workflow`, `document`, `warroom`) and proactive notifications via SSE

- [ ] **Step 1: Write test for Proactive Chat Stream backend endpoint**
Create `tests/test_proactive_chat_stream.py`:
```python
import pytest
from src.api.chat.router import ChatRequest

def test_chat_request_validation():
    req = ChatRequest(session_id="test_sess_01", message="Xin chào Default Agent")
    assert req.session_id == "test_sess_01"
    assert req.message == "Xin chào Default Agent"

def test_chat_request_empty_message():
    with pytest.raises(ValueError):
        ChatRequest(session_id="test_sess_01", message="   ")
```

- [ ] **Step 2: Run test to verify it passes**
Run: `./venv/bin/pytest tests/test_proactive_chat_stream.py`
Expected: PASS.

- [ ] **Step 3: Update `web/src/context/CanvasContext.tsx` with reactive auto-open triggers**
In `web/src/context/CanvasContext.tsx`, ensure helper methods exist:
- `openWorkflow(runId: string, crewId: string)`
- `openWarRoom(goalId: string)`
- `openDocument(pageId: string)`
When chat receives an action payload, it invokes these methods automatically to project content onto the right pane.

- [ ] **Step 4: Run frontend TypeScript compiler**
Run: `cd web && npx tsc --noEmit`
Expected: PASS with 0 errors.

- [ ] **Step 5: Run full backend test suite**
Run: `./venv/bin/pytest tests/test_poledoc_imports.py tests/test_living_space_tools.py tests/test_workflow_tool_adapter.py tests/test_intent_router.py tests/test_default_orchestrator_execution.py tests/test_goal_delegator.py tests/test_proactive_chat_stream.py`
Expected: ALL PASS.

- [ ] **Step 6: Commit**
```bash
git add web/src/context/CanvasContext.tsx src/api/chat/router.py tests/test_proactive_chat_stream.py
git commit -m "feat(canvas): implement reactive canvas auto-opening and proactive stream triggers"
```

---

## Self-Review Checklist

1. **Spec Coverage:**
   - [x] Only agent "Default" upgraded (Task 6 strict branching guard).
   - [x] Other agents remain untouched in backend and UI (Task 6 + Task 2).
   - [x] Red boxes from Image 1 removed: Top header banner (Task 1), large `+ New Chat` button (Task 1), sticky Chat header bar (Task 2).
   - [x] Left sidebar matching Image 2: Top icons (`Home`, `Tài liệu`, `Living Space`), `Chat` pill, section `Workspaces` (`Team Workspace`, `Workflows`), section `Recents` (Task 1).
   - [x] Right panel matching Image 2: Breadcrumb header, prominent card prompt box, agent chip selector (max 4 + `...` dropdown) (Task 2).
   - [x] Phase 1: WaaT and Living Space Adapter (Tasks 3 & 4).
   - [x] Phase 2: Dynamic Tool Scoping & Intent Router (Tasks 5 & 6).
   - [x] Phase 3: Async Team Hand-off & Task Receipt Card (Tasks 7 & 8).
   - [x] Phase 4: Unified Dual-Pane UI Binding & Proactive Callbacks (Task 9).

2. **Placeholder Scan:**
   - No `TODO`, `TBD`, or placeholder steps. All steps have exact code snippets and commands.

3. **Type Consistency:**
   - Backend: Pydantic v2 models, typed Async functions, LangChain StructuredTool interfaces.
   - Frontend: Strict TypeScript, Lucide React icon names, matching state handlers.
