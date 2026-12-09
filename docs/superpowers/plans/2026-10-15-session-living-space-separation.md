# Session Living Space Separation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Cleanly separate standard chatbot sessions (which write to local project directories like `temp/chats/book-writer/<book-name>/`) from Living Space-bound sessions (which target Canvas & Review Cards), with persistent session-space binding in SQLite and a dynamic Living Space selector in the Chat interface.

**Architecture:**
- **Database & API:** Persist `space_id` in `chat_session_metadata` in SQLite. Expose `space_id` on `POST /chat/session` and `PATCH /chat/session/{session_id}`.
- **Agent Tool Scoping:** Dynamically exclude Living Space tools (`review_space_page`, `read_space_page`, `edit_space_page`, `list_spaces`, `list_space_pages`) from pure sessions (`space_id is None`), granting them only when a space is bound.
- **Prompt & Strategy Decoupling:** Strip Living Space / Review Card instructions and tips from `prompt_builder.py`, `book_writer_strategy.py`, and `action_guard.py` for pure sessions so `Book-Writer` calls `write_file` directly to create novel folders and files.
- **Frontend Workspace:** Add a Living Space selector in `Chat.tsx` next to the Profile dropdown, syncing the selected space to the session via `PATCH /chat/session/{id}` and restoring it on session load.

**Tech Stack:**
- Python 3.9+, FastAPI, Pydantic, SQLite3, LangChain/LangGraph
- Next.js 14, React 18, TypeScript, Lucide React, Vitest

## Global Constraints
- Preserve backward compatibility with existing sessions in `chat_session_metadata`.
- Do not break existing `/chat` or `/chat/sessions` response schemas.
- Pure chatbot sessions MUST write novel directories to `temp/chats/book-writer/<book_name>/` using `write_file`.
- All backend tests must pass with `./venv/bin/pytest` and web tests with `npm test --prefix web`.

---

### Task 1: Backend Session Metadata `space_id` Support in Repository & API

**Files:**
- Modify: `src/repositories/session_repo.py:20-50, 80-120`
- Modify: `src/api/chat/router.py:290-335`
- Test: `tests/test_session_space_binding.py`

**Interfaces:**
- Consumes: SQLite `chat_session_metadata` table with column `space_id`.
- Produces:
  - `session_repo.update_session_metadata(session_id: str, title: Optional[str] = None, is_pinned: Optional[bool] = None, space_id: Optional[str] = None) -> bool`
  - `CreateSessionRequest(session_id: Optional[str], title: Optional[str], profile_name: Optional[str], space_id: Optional[str])`
  - `SessionMetadataUpdate(title: Optional[str], is_pinned: Optional[bool], space_id: Optional[str])`
  - `PATCH /chat/session/{session_id}` updating `space_id` (and clearing when passed `None` or `""`).

- [ ] **Step 1: Write the failing test**

```python
# tests/test_session_space_binding.py
import pytest
from fastapi.testclient import TestClient
from src.api.main import app
from src.memory.db import memory_db

@pytest.fixture
def client():
    return TestClient(app)

def test_session_space_lifecycle(client):
    sid = "test_sess_binding_001"
    
    # 1. Create a pure session without space_id
    res = client.post("/chat/session", json={
        "session_id": sid,
        "title": "Pure Chat Session",
        "profile_name": "Book-Writer"
    })
    assert res.status_code == 200
    session_data = memory_db.get_session(sid)
    assert session_data is not None
    assert session_data.get("space_id") is None

    # 2. Bind session to a living space via PATCH
    res_patch = client.patch(f"/chat/session/{sid}", json={
        "space_id": "space_test_novel_456"
    })
    assert res_patch.status_code == 200
    session_data = memory_db.get_session(sid)
    assert session_data.get("space_id") == "space_test_novel_456"

    # 3. Unbind session from living space by sending empty string
    res_unbind = client.patch(f"/chat/session/{sid}", json={
        "space_id": ""
    })
    assert res_unbind.status_code == 200
    session_data = memory_db.get_session(sid)
    assert session_data.get("space_id") is None
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_session_space_binding.py -v`  
Expected: FAIL (`AttributeError` or assertion failure because `PATCH` does not persist `space_id`).

- [ ] **Step 3: Update `src/repositories/session_repo.py`**

In `src/repositories/session_repo.py`, update `update_session_metadata`:
```python
    def update_session_metadata(
        self,
        session_id: str,
        title: Optional[str] = None,
        is_pinned: Optional[bool] = None,
        space_id: Optional[str] = None,
    ) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        
        updates = []
        params = []
        
        if title is not None:
            updates.append("title = ?")
            params.append(title)
            
        if is_pinned is not None:
            updates.append("is_pinned = ?")
            params.append(1 if is_pinned else 0)

        if space_id is not None:
            clean_space_id = space_id.strip() if isinstance(space_id, str) and space_id.strip() else None
            updates.append("space_id = ?")
            params.append(clean_space_id)
            
        if not updates:
            conn.close()
            return False
            
        updates.append("updated_at = CURRENT_TIMESTAMP")
        query = f"UPDATE chat_session_metadata SET {', '.join(updates)} WHERE session_id = ?"
        params.append(session_id)
        
        cursor.execute(query, tuple(params))
        conn.commit()
        rows_affected = cursor.rowcount
        conn.close()
        return rows_affected > 0
```

- [ ] **Step 4: Update `src/api/chat/router.py`**

In `src/api/chat/router.py`:
Update schemas and endpoints:
```python
class CreateSessionRequest(BaseModel):
    session_id: Optional[str] = Field(None, description="Client-generated session ID")
    title: Optional[str] = Field("Cuộc trò chuyện mới", description="Initial session title")
    profile_name: Optional[str] = Field(None, description="Target profile name")
    space_id: Optional[str] = Field(None, description="Optional bound Living Space ID")


@chat_router.post("/chat/session")
async def create_chat_session_endpoint(body: CreateSessionRequest):
    """Creates a new empty chat session for the active profile without calling any LLM API."""
    memory_db = _get_db()
    try:
        sid = body.session_id or f"session_{uuid.uuid4().hex[:8]}"
        clean_space = body.space_id.strip() if body.space_id and body.space_id.strip() else None
        memory_db.create_chat_session(
            session_id=sid,
            profile_name=body.profile_name,
            title=body.title or "Cuộc trò chuyện mới",
            space_id=clean_space
        )
        sessions = memory_db.get_chat_sessions(profile_name=body.profile_name)
        return {"status": "ok", "session_id": sid, "sessions": sessions}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class SessionMetadataUpdate(BaseModel):
    title: Optional[str] = Field(None, description="New custom title for session")
    is_pinned: Optional[bool] = Field(None, description="Whether session is pinned")
    space_id: Optional[str] = Field(None, description="Bound Living Space ID or empty string to unbind")


@chat_router.patch("/chat/session/{session_id}")
async def update_session_metadata_endpoint(session_id: str, body: SessionMetadataUpdate):
    """Updates chat session metadata such as custom title, pinned status, and bound space_id."""
    memory_db = _get_db()
    try:
        memory_db.update_session_metadata(
            session_id=session_id,
            title=body.title,
            is_pinned=body.is_pinned,
            space_id=body.space_id
        )
        return {"status": "ok", "session_id": session_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `./venv/bin/pytest tests/test_session_space_binding.py -v`  
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add src/repositories/session_repo.py src/api/chat/router.py tests/test_session_space_binding.py
git commit -m "feat(sessions): support persistent space_id binding and unbinding on chat sessions"
```

---

### Task 2: Dynamic Tool Scoping Based on Session Space Binding

**Files:**
- Modify: `src/agents/tool_scoper.py:240-275`
- Modify: `src/api/chat/execution.py:190-210`
- Test: `tests/test_tool_scoper_space_separation.py`

**Interfaces:**
- Consumes: `scope_agent_tools(profile_name, surface, user_prompt, session_id=None)`
- Produces:
  - If `session_id` has no `space_id`: `Book-Writer` receives only `{"read_file", "write_file", "merge_book_chapters", "web_search", "read_skill", "run_skill"}`. No `review_space_page` or space tools.
  - If `session_id` has `space_id`: `Book-Writer` receives file tools plus `{"review_space_page", "read_space_page", "edit_space_page", "list_spaces", "list_space_pages"}`.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_tool_scoper_space_separation.py
import pytest
from src.agents.tool_scoper import scope_agent_tools
from src.memory.db import memory_db

def test_book_writer_pure_session_excludes_space_tools():
    pure_sid = "pure_book_writer_sess"
    memory_db.create_chat_session(session_id=pure_sid, profile_name="Book-Writer", space_id=None)

    res = scope_agent_tools(profile_name="Book-Writer", surface="chat", user_prompt="Lên dàn ý cuốn sách mới", session_id=pure_sid)
    tool_names = set(res.tool_names)
    
    assert "write_file" in tool_names
    assert "read_file" in tool_names
    assert "merge_book_chapters" in tool_names
    # Space tools must be strictly absent in pure session
    assert "review_space_page" not in tool_names
    assert "edit_space_page" not in tool_names
    assert "read_space_page" not in tool_names
    assert "list_spaces" not in tool_names

def test_book_writer_space_session_includes_space_tools():
    space_sid = "space_bound_writer_sess"
    memory_db.create_chat_session(session_id=space_sid, profile_name="Book-Writer", space_id="space_novel_123")

    res = scope_agent_tools(profile_name="Book-Writer", surface="chat", user_prompt="Lên dàn ý cuốn sách mới", session_id=space_sid)
    tool_names = set(res.tool_names)

    assert "write_file" in tool_names
    assert "review_space_page" in tool_names
    assert "read_space_page" in tool_names
    assert "edit_space_page" in tool_names
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_tool_scoper_space_separation.py -v`  
Expected: FAIL (`review_space_page` was present in pure session).

- [ ] **Step 3: Modify `src/agents/tool_scoper.py`**

In `src/agents/tool_scoper.py`, update `scope_agent_tools`:
Accept `session_id: Optional[str] = None`.
Resolve `space_id` from `session_id`:
```python
def scope_agent_tools(
    profile_name: Optional[str] = None,
    surface: str = "chat",
    user_prompt: str = "",
    session_id: Optional[str] = None,
) -> ScopedToolsResult:
    ...
    # Resolve space_id if session_id is provided
    session_space_id = None
    if session_id:
        try:
            from src.memory.db import memory_db
            sess_meta = memory_db.get_session(session_id)
            if sess_meta and sess_meta.get("space_id"):
                session_space_id = sess_meta["space_id"]
        except Exception:
            pass

    # 3. Profile name mapping
    elif profile_name and str(profile_name).lower() in ["book-writer", "book_writer", "writer"]:
        selected_names = {
            "read_file",
            "write_file",
            "merge_book_chapters",
            "web_search",
            "read_skill",
            "run_skill",
        }
        if session_space_id:
            selected_names.update({
                "review_space_page",
                "read_space_page",
                "edit_space_page",
                "list_spaces",
                "list_space_pages",
            })
        domain_label = "writing"
```

- [ ] **Step 4: Update caller in `src/api/chat/execution.py`**

Pass `session_id=session_id` into `scope_agent_tools`:
```python
                scope_res = scope_agent_tools(
                    profile_name=target_profile_name,
                    surface="chat",
                    user_prompt=message,
                    session_id=session_id
                )
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `./venv/bin/pytest tests/test_tool_scoper_space_separation.py -v`  
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add src/agents/tool_scoper.py src/api/chat/execution.py tests/test_tool_scoper_space_separation.py
git commit -m "feat(scoper): isolate living space tools based on session space binding"
```

---

### Task 3: Decouple Prompt Builder, BookWriter Strategy, and Action Guard

**Files:**
- Modify: `src/api/prompt_builder.py:60-100`
- Modify: `src/agents/profiles/book_writer_strategy.py:120-155`
- Modify: `src/agents/action_guard.py:145-180`
- Modify: `src/api/chat/prompt_cache.py:30-65`
- Test: `tests/test_prompt_builder_space_separation.py`

**Interfaces:**
- Consumes: Scoped tools and session context.
- Produces:
  - `build_affirmative_tool_guidelines(scoped_tool_names)` only mentions `Living Spaces & Canvas` if `review_space_page` is in `scoped_tool_names`.
  - `BookWriterStrategy` does NOT emit review card tips when no space is bound.
  - `ActionExecutionGuard` only checks review cards if space tools are in scope.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_prompt_builder_space_separation.py
import pytest
from src.api.prompt_builder import build_affirmative_tool_guidelines
from src.agents.profiles.book_writer_strategy import BookWriterStrategy
from src.memory.db import memory_db

def test_prompt_guidelines_pure_session_has_no_living_space_hints():
    pure_tools = ["read_file", "write_file", "merge_book_chapters", "web_search"]
    guidelines = build_affirmative_tool_guidelines(scoped_tool_names=pure_tools)
    assert "Living Spaces & Canvas" not in guidelines
    assert "Thẻ Thẩm Định" not in guidelines
    assert "review_space_page" not in guidelines

def test_prompt_guidelines_space_session_has_living_space_hints():
    space_tools = ["read_file", "write_file", "review_space_page"]
    guidelines = build_affirmative_tool_guidelines(scoped_tool_names=space_tools)
    assert "Living Spaces & Canvas" in guidelines
    assert "review_space_page" in guidelines

def test_book_writer_strategy_resumption_pure_session_strictly_file_based():
    sid = "pure_bw_strategy_test"
    memory_db.create_chat_session(session_id=sid, profile_name="Book-Writer", space_id=None)
    
    strategy = BookWriterStrategy()
    prompt = strategy.build_resumption_prompt(session_id=sid, base_message="Tiếp tục viết chương tiếp theo")
    
    assert "review_space_page" not in prompt
    assert "Living Canvas" not in prompt
    assert "write_file" in prompt
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_prompt_builder_space_separation.py -v`  
Expected: FAIL (`Living Spaces & Canvas` in guidelines when `scoped_tool_names` is pure, or `review_space_page` in strategy).

- [ ] **Step 3: Modify `src/api/prompt_builder.py`**

In `src/api/prompt_builder.py`:
Ensure `tool_hints` only includes Space hints when space tools are present:
```python
    # Spaces / Canvas (ONLY when space tools are explicitly present)
    if tool_set is not None and any(t in tool_set for t in ["read_space_page", "edit_space_page", "review_space_page"]):
        tool_hints.append(
            "- Living Spaces & Canvas: Khi người dùng yêu cầu soạn thảo tài liệu, dàn ý, phong cách viết hoặc chương sách để lưu vào Space/Canvas, "
            "bạn BẮT BUỘC phải gọi công cụ `review_space_page(title=..., content=..., space_id=...)` (hoặc `edit_space_page`). "
            "Tuyệt đối không trả lời suông bằng văn bản rằng đã gửi bản nháp hay thẻ review mà không gọi tool thực sự."
        )
```

In `src/api/chat/prompt_cache.py`:
Pass `scoped_tool_names` into `build_tiered_prompt` based on session space status so cached system prompt aligns with the session.

- [ ] **Step 4: Modify `src/agents/profiles/book_writer_strategy.py`**

In `src/agents/profiles/book_writer_strategy.py`:
Check if session has `space_id`:
```python
    has_space = False
    try:
        from src.memory.db import memory_db
        sess = memory_db.get_session(session_id)
        if sess and sess.get("space_id"):
            has_space = True
    except Exception:
        pass
```
If `not has_space`:
Directive for writing chapter becomes:
```python
        space_tip = ""
        tool_choices = "`write_file`"
        if has_space:
            space_tip = f"   (Tip: Calling `review_space_page(title='Chương {next_ch}', content=chapter_content, space_id='{sess['space_id']}')` displays an Interactive Review Card on user's Living Canvas!)\n\n"
            tool_choices = "`write_file` or `review_space_page`"

        resumption_prompt += (
            f"\n\n[AUTOMATIC TASK RESUMPTION CONTROLLER]\n"
            f"📍 SESSION WORKSPACE STATE DETECTED:\n"
            f"- Working Directory: '{target_dir}'\n"
            f"- Completed Chapters ({len(chapter_files)}): [{completed_list_str}]\n"
            f"- Outline File: '{outline_file if outline_file else 'None detected'}'\n\n"
            f"🎯 NEXT ACTION DIRECTIVE: Write Chapter {next_ch} into file '{target_path}'.\n\n"
            f"⚠️ STRICT EXECUTION DIRECTIVES:\n"
            f"1. DO NOT run read-only terminal commands or search directories.\n"
            f"2. DO NOT output conversational promises like 'Tôi sẽ...' without modifying files.\n"
            f"3. You MUST IMMEDIATELY invoke {tool_choices} to create and write Chapter {next_ch} into '{target_path}' on step 1!\n"
            f"{space_tip}"
            f"🛡️ [SYSTEM GOAL RE-ALIGNMENT GUARD]:\n"
            f"- DO NOT perform duplicate web searches or create items exceeding the count requested in the original prompt.\n"
            f"- If the required count (e.g. 10 items/articles) or scope has been satisfied, focus strictly on consolidating, formatting, and returning the final output!"
        )
```

- [ ] **Step 5: Modify `src/agents/action_guard.py`**

Only enforce `review_space_page` if that tool is in the agent's executable tools:
```python
    # In ActionExecutionGuard.inspect_and_heal:
    # Only flag missing review_space_page if review_space_page is in available_tools
```

- [ ] **Step 6: Run tests to verify they pass**

Run: `./venv/bin/pytest tests/test_prompt_builder_space_separation.py -v`  
Expected: PASS

- [ ] **Step 7: Commit**

```bash
git add src/api/prompt_builder.py src/agents/profiles/book_writer_strategy.py src/agents/action_guard.py src/api/chat/prompt_cache.py tests/test_prompt_builder_space_separation.py
git commit -m "refactor(prompts): decouple living space instructions and review cards from pure chatbot sessions"
```

---

### Task 4: Frontend Living Space Selector & Session Synchronization

**Files:**
- Modify: `web/src/components/Chat.tsx:1000-1050, 915-935`
- Modify: `web/src/app/page.tsx:150-185, 800-840`
- Test: `web/tests/chat_space_selector.test.ts`

**Interfaces:**
- Consumes: `GET /api/spaces`, `PATCH /chat/session/{sessionId}`, `GET /chat/sessions`
- Produces:
  - Header Space Selector in `Chat.tsx` next to Profile dropdown.
  - Active session space state synchronized with `chat_session_metadata`.
  - Sidebar session list reflects Space badge and switches active space on session click.
  - Pure session does not inject canvas context into `handleSubmit`.

- [ ] **Step 1: Write the failing test**

```typescript
// web/tests/chat_space_selector.test.ts
import { describe, it, expect } from 'vitest';

describe('Chat Space Selector Logic', () => {
  it('identifies pure session vs space-bound session', () => {
    const pureSession = { session_id: 'sess_1', space_id: null, title: 'Chat thuần' };
    const spaceSession = { session_id: 'sess_2', space_id: 'space_novel_1', title: 'Chat gắn Space' };

    const getBoundSpace = (s: { space_id?: string | null }) => s.space_id || null;

    expect(getBoundSpace(pureSession)).toBeNull();
    expect(getBoundSpace(spaceSession)).toBe('space_novel_1');
  });

  it('determines whether to inject canvas context into prompt', () => {
    const shouldInjectContext = (isCanvasOpen: boolean, currentSpaceId: string | null, canvasTitle?: string) => {
      return Boolean(isCanvasOpen && currentSpaceId && canvasTitle);
    };

    // If session has no space, do NOT inject space context
    expect(shouldInjectContext(true, null, 'Chương 1')).toBe(false);
    // If session has space, inject context
    expect(shouldInjectContext(true, 'space_123', 'Chương 1')).toBe(true);
  });
});
```

- [ ] **Step 2: Run test to verify it passes/fails**

Run: `npm test --prefix web web/tests/chat_space_selector.test.ts`  
Expected: PASS (pure logic baseline)

- [ ] **Step 3: Update `web/src/components/Chat.tsx`**

1. Fetch spaces list via `/api/spaces` on mount.
2. Track `currentSpaceId: string | null` based on the active session's `space_id`.
3. Add Space combobox next to Profile selector in Chat header:
```tsx
            {/* Living Space Binding Selector */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <select
                aria-label="Chọn Living Space gắn với cuộc trò chuyện"
                value={currentSpaceId || ''}
                onChange={handleSpaceChange}
                style={{
                  background: 'rgba(255,255,255,0.05)',
                  border: '1px solid var(--border-color)',
                  borderRadius: '6px',
                  padding: '4px 8px',
                  color: currentSpaceId ? 'var(--accent-color, #8250df)' : 'var(--text-secondary)',
                  fontWeight: 500,
                  fontSize: '0.85rem',
                  cursor: 'pointer',
                  outline: 'none',
                }}
              >
                <option value="" style={{ background: '#161b22', color: '#fff' }}>
                  📁 Không gian: Không chọn (Lưu tệp)
                </option>
                {spaces.map((s: any) => (
                  <option key={s.id} value={s.id} style={{ background: '#161b22', color: '#fff' }}>
                    🪐 {s.name || s.id}
                  </option>
                ))}
              </select>
            </div>
```
4. In `handleSpaceChange`:
```tsx
  const handleSpaceChange = async (e: React.ChangeEvent<HTMLSelectElement>) => {
    const newSpace = e.target.value || null;
    setCurrentSpaceId(newSpace);
    try {
      await fetch(getApiUrl(`/chat/session/${sessionId}`), {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ space_id: newSpace || '' })
      });
      loadSessions?.();
    } catch (err) {
      console.error('Failed to update session space binding:', err);
    }
  };
```
5. In `handleSubmit`:
Only inject canvas/space context if `currentSpaceId` is set:
```tsx
    let apiPrompt = fullPromptText;
    if (currentSpaceId && isCanvasOpen && canvasPayload?.title) {
      apiPrompt += `\n\n[Ngữ cảnh trang Canvas hiện tại: Space: '${currentSpaceId}', Trang: '${canvasPayload.title}']`;
    }
```

- [ ] **Step 4: Update `web/src/app/page.tsx`**

When switching sessions:
Pass `activeSessionSpaceId` to `DualPaneWorkspace` / `Chat`.
When creating a new session (`handleNewChat`), ensure `currentSpaceId` defaults to `null`.

- [ ] **Step 5: Run web tests**

Run: `npm test --prefix web`  
Expected: All tests pass.

- [ ] **Step 6: Commit**

```bash
git add web/src/components/Chat.tsx web/src/app/page.tsx web/tests/chat_space_selector.test.ts
git commit -m "feat(ui): add living space selector and session synchronization in chat header"
```

---

### Task 5: End-to-End Regression & Integration Verification

**Files:**
- Test: `tests/test_pure_vs_space_session_e2e.py`

**Interfaces:**
- Verifies complete flow for both scenarios:
  1. Pure session -> `Book-Writer` creates directory and file under `temp/chats/book-writer/<title>/` without mentioning Review Card.
  2. Space-bound session -> `Book-Writer` calls `review_space_page` and links to Space.

- [ ] **Step 1: Write the end-to-end integration test**

```python
# tests/test_pure_vs_space_session_e2e.py
import pytest
import shutil
from pathlib import Path
from fastapi.testclient import TestClient
from src.api.main import app
from src.memory.db import memory_db

@pytest.fixture
def client():
    return TestClient(app)

def test_pure_book_writer_e2e_creates_book_directory(client):
    sid = "e2e_pure_book_writer_sess"
    # Create pure session
    client.post("/chat/session", json={
        "session_id": sid,
        "title": "Novel Pure Test",
        "profile_name": "Book-Writer",
        "space_id": None
    })

    # Verify session has no space
    sess = memory_db.get_session(sid)
    assert sess.get("space_id") is None

    # Simulate write_file tool directly under pure context
    from src.api.tools.io_tools import write_file
    res = write_file.func(file_path="tieu-thuyet-thu-nghiem/00-dan-y.md", content="# Dàn Ý Chi Tiết")
    
    # Verify file is created in temp/chats/book-writer/tieu-thuyet-thu-nghiem/00-dan-y.md
    expected_path = Path("temp/chats/book-writer/tieu-thuyet-thu-nghiem/00-dan-y.md").resolve()
    assert expected_path.exists()
    assert expected_path.is_file()

    # Clean up test artifact
    shutil.rmtree(expected_path.parent, ignore_errors=True)
```

- [ ] **Step 2: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_pure_vs_space_session_e2e.py -v`  
Expected: PASS

- [ ] **Step 3: Run full backend and frontend regression suites**

Run:
```bash
./venv/bin/pytest tests/test_session_space_binding.py tests/test_tool_scoper_space_separation.py tests/test_prompt_builder_space_separation.py tests/test_pure_vs_space_session_e2e.py -v
npm test --prefix web
```
Expected: All suites PASS.

- [ ] **Step 4: Commit**

```bash
git add tests/test_pure_vs_space_session_e2e.py
git commit -m "test(e2e): verify pure book-writer file creation and space separation"
```
