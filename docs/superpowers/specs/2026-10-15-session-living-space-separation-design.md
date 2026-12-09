# Technical Design: Session Living Space Relationship & Pure Chatbot Separation

**Date:** 2026-10-15  
**Topic:** Explicit separation of standard chatbot sessions (local workspace file creation) from Living Space-scoped sessions (Canvas & Review Cards), with persistent session-space binding in SQLite and dynamic UI dropdown.

---

## 1. Context & Motivation

### Current Problem
Recently, Living Space and Canvas review card capabilities were injected broadly across the system. This caused regressions in standard chatbot sessions:
1. The `Book-Writer` profile was unconditionally granted Living Space tools (`review_space_page`, `read_space_page`, `edit_space_page`, `list_spaces`, `list_space_pages`).
2. System prompts and `BookWriterStrategy` injected instructions pushing the model to generate "Thẻ Thẩm Định (Review Cards)" and save to Living Spaces even when the user just started a regular novel writing session intended for the local directory `temp/chats/book-writer/<book-name>/`.
3. Consequently, the agent outputted conversational claims about "Thẻ Thẩm Định" instead of invoking `write_file` to create the book outline and chapter directory.
4. Furthermore, there was no intuitive way in the Chat interface to explicitly associate a chat session with an existing Living Space, or persist and reload that association across sessions.

### Objectives
1. **Case A (Pure Chatbot Session - Default / No Space Selected):**
   - The session operates as a traditional chatbot with local file management.
   - For `Book-Writer`, the model strictly uses file I/O tools (`write_file`, `read_file`, `merge_book_chapters`, `web_search`, etc.) and automatically creates book directories under `temp/chats/book-writer/<book-title>/`.
   - Complete exclusion of Space tools (`review_space_page`, `read_space_page`, etc.) from the active toolset.
   - Elimination of all Living Space, Review Card, and Canvas prompt instructions for this session.
2. **Case B (Living Space Bound Session - Space Selected):**
   - The user selects a Living Space from a dropdown in the Chat header (or it is pre-bound).
   - The relationship between `session_id` and `space_id` is immediately persisted in `chat_session_metadata` in SQLite.
   - Space-specific tools are dynamically granted to the agent.
   - The system prompt receives space context and guidelines to submit drafts to `review_space_page`.
   - Reopening the session from the sidebar or page reload restores the bound `space_id` and dropdown selection.

---

## 2. Architecture & System Flow

```mermaid
flowchart TD
    subgraph UI ["Frontend (Chat Header & Sidebar)"]
        A[Chat Header Dropdown] -->|Select Space| B[Update Active Space State]
        B -->|PATCH /chat/session/:id| C[API Server]
        Sidebar[Sidebar Session Click] -->|Fetch Session Metadata| D[Restore Space in Dropdown]
    end

    subgraph Backend ["Backend API & Execution Engine"]
        C -->|Persist space_id| E[(SQLite: chat_session_metadata)]
        F[Incoming /chat Message] --> G{Session has space_id?}
        E -.->|Query session metadata| G
        
        G -->|No Space ID / Empty| H[Standard Profile Mode]
        H --> H1[Tools: File I/O Only (write_file, read_file, merge...)]
        H --> H2[Prompt: Standard Guidelines, No Space/Review Hints]
        H --> H3[BookWriter: Direct File Generation into temp/chats/book-writer/]

        G -->|Has space_id| S[Space Bound Mode]
        S --> S1[Tools: Grant Space Tools (review_space_page, etc.)]
        S --> S2[Prompt: Space Context & Review Card Instructions]
    end
```

---

## 3. Detailed Component Specifications

### 3.1 Backend Schema & API Updates
1. **`src/repositories/session_repo.py` & `src/database/migrations/schema.py`:**
   - Verify `chat_session_metadata` contains `space_id TEXT DEFAULT NULL`.
   - Update `update_session_metadata(session_id: str, title: Optional[str] = None, is_pinned: Optional[bool] = None, space_id: Optional[str] = None)` to allow setting or clearing `space_id`.
2. **`src/api/chat/router.py`:**
   - Update `CreateSessionRequest`:
     ```python
     class CreateSessionRequest(BaseModel):
         session_id: Optional[str] = None
         title: Optional[str] = "Cuộc trò chuyện mới"
         profile_name: Optional[str] = None
         space_id: Optional[str] = None
     ```
   - Update `SessionMetadataUpdate`:
     ```python
     class SessionMetadataUpdate(BaseModel):
         title: Optional[str] = None
         is_pinned: Optional[bool] = None
         space_id: Optional[str] = None
     ```
   - In `update_session_metadata_endpoint`, pass `body.space_id` to repository method.

### 3.2 Dynamic Tool Scoping (`src/agents/tool_scoper.py`)
- In `scope_agent_tools(profile_name, surface, user_prompt, session_id=None)`:
  - Check whether `session_id` is bound to a `space_id` by querying `session_repo.get_session(session_id)`.
  - For `book-writer` (and writing profiles):
    - **If `space_id` is None/empty**:
      ```python
      selected_names = {
          "read_file",
          "write_file",
          "merge_book_chapters",
          "web_search",
          "read_skill",
          "run_skill",
      }
      ```
      Exclude `review_space_page`, `read_space_page`, `edit_space_page`, `list_spaces`, `list_space_pages`.
    - **If `space_id` is valid**:
      Include `review_space_page`, `read_space_page`, `edit_space_page`, `list_spaces`, `list_space_pages`.

### 3.3 Prompt & Strategy Decoupling
1. **`src/api/prompt_builder.py`:**
   - In `build_affirmative_tool_guidelines(scoped_tool_names)`:
     - ONLY append the `## Living Spaces & Canvas` guideline section if `scoped_tool_names` explicitly contains space tools (e.g., `"review_space_page"`).
     - If `scoped_tool_names is None` or does NOT contain space tools, do NOT include any Living Space instructions.
2. **`src/agents/profiles/book_writer_strategy.py`:**
   - In `build_resumption_prompt()`:
     - Check if current session has a `space_id`.
     - When NO `space_id`:
       - Remove `review_space_page` and Living Canvas tip.
       - Directive strictly instructs: `You MUST IMMEDIATELY invoke write_file to create and write Chapter {next_ch} into '{target_path}' on step 1!`.
     - When `space_id` is present:
       - Can mention drafting with `review_space_page` into the linked space.
3. **`src/agents/action_guard.py`:**
   - Only trigger review card checks if `"review_space_page"` is present in the session's scoped tools.

### 3.4 Frontend Chat UI (`web/src/components/Chat.tsx` & `web/src/app/page.tsx`)
1. **Living Space Selector in Chat Header:**
   - Fetch available spaces from `GET /api/spaces`.
   - Render a custom select element immediately next to the Chatbot Profile dropdown:
     ```tsx
     <div className="chat-space-selector">
       <Layers size={14} />
       <select value={currentSpaceId || ''} onChange={(e) => handleSpaceChange(e.target.value)}>
         <option value="">Không gian: Không chọn (Lưu tệp)</option>
         {spaces.map(s => <option key={s.id} value={s.id}>🪐 {s.name}</option>)}
       </select>
     </div>
     ```
2. **Persistent Association:**
   - On change, fire `PATCH /chat/session/{sessionId}` with `{ space_id: newSpaceId || null }`.
   - When switching sessions in sidebar or loading a session, update `currentSpaceId` from the session object's `space_id`.
   - When creating a new chat (`handleNewChat`), reset `currentSpaceId` to `null` (or inherit currently selected space if explicitly desired).
3. **Prompt Cleanliness:**
   - In `handleSubmit`: Do NOT inject `[Ngữ cảnh trang Canvas hiện tại...]` when `currentSpaceId` is null/empty.

---

## 4. Verification & Testing Plan

### Automated Tests
1. **`tests/test_session_space_binding.py`:**
   - Create session without `space_id` -> verify `space_id` is None in DB.
   - Update session with `space_id` via `PATCH /chat/session/{id}` -> verify DB is updated.
   - Clear `space_id` with empty string/None -> verify cleared.
2. **`tests/test_tool_scoper_space_separation.py`:**
   - Verify `book-writer` profile with NO `space_id` receives only file tools (`write_file`, `read_file`, etc.) and does NOT contain `review_space_page`.
   - Verify `book-writer` profile WITH `space_id` receives `review_space_page` and space tools.
3. **`tests/test_prompt_builder_space_separation.py`:**
   - Verify `build_affirmative_tool_guidelines` without space tools produces NO "Living Spaces & Canvas" text.
   - Verify `book_writer_strategy` without space produces clean `write_file` resumption directives without review card tips.

### Manual / End-to-End Verification
1. Start new session without space: Ask Book-Writer to outline a novel -> verify files and directories are created in `temp/chats/book-writer/<book_name>/` and NO "Thẻ Thẩm Định" message is outputted.
2. Select an existing space from the dropdown -> verify badge shows on sidebar session, and page review tools are available.
3. Reload page -> verify selected space is remembered.
