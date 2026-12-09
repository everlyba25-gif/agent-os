# Agent Workforce Settings & Chatbot Configuration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Integrate the Agent Workforce / Bot Templates into the Settings UI (Settings Modal), restore full profile execution configurations (timeout, auto-resumes, model parameters, tools), remove the unused Org Chart / department / reports_to hierarchy, add a "Use for Chatbot" checkbox to filter the Chat Workspace header combobox, and wire the gear button to open the agent management UI.

**Architecture:**
1. Backend: Enhance SQLite `agent_profiles` and `ai_employees` with `is_chat_enabled` flag and execution limits (`llm_timeout`, `max_iterations`, `auto_resume`, `max_auto_resumes`, `base_url`, `api_key`). Implement `PUT /api/v1/workforce/agents/{agent_id}` and `POST /api/v1/workforce/agents/{agent_id}/toggle-chat`. Deprecate `department` and `reports_to`.
2. Frontend UI:
   - Embed `WorkforceStudio` inside `UnifiedSettingsModal` under the new "Đội ngũ Tác nhân" tab (`agents`).
   - Remove Org Chart tab and canvas from `WorkforceStudio`, focusing on a clean, responsive Bot Templates grid with search and status badges.
   - Restore comprehensive configuration tabs inside `AgentDrawer` (Profile, Model & Provider, Persona / SOUL, Execution & Safety).
   - Add a direct "Dùng cho Chatbot" checkbox on `AgentCard` and inside `AgentDrawer`.
   - Update `Chat.tsx` header combobox to filter profiles by `is_chat_enabled !== false`.
   - Wire the green/blue gear icon in `Chat.tsx` header to trigger `onManageProfiles` which opens `UnifiedSettingsModal` at the `agents` tab.

**Tech Stack:** FastAPI, SQLite, Next.js 16 (App Router), React 19, TypeScript, Vitest, Pytest.

---

## File Structure & Responsibilities

| File | Responsibility |
| --- | --- |
| `src/memory/db.py` | Add `is_chat_enabled` column to `agent_profiles` & `ai_employees`; persist execution limits in CRUD |
| `src/api/workforce_router.py` | Update `AgentEntity`, add `PUT /agents/{id}` and `POST /agents/{id}/toggle-chat`; remove department/reports_to dependencies |
| `src/api/main.py` | Ensure `/api/profiles` supports `is_chat_enabled` |
| `tests/test_workforce_api.py` | Backend test suite for agent updates, execution limits, and chatbot filtering |
| `web/src/lib/workforce-types.ts` | TypeScript interface definitions for agents, payloads, and execution configs |
| `web/src/utils/workforce-api.ts` | Frontend API client for fetching, activating, updating, and toggling agent chat flag |
| `web/src/components/workforce/AgentCard.tsx` | Card component with "Dùng cho Chatbot" checkbox, execution badges, and action buttons |
| `web/src/components/workforce/AgentDrawer.tsx` | Full-featured drawer restoring all old profile fields (Timeout, Auto-Resume, Model, SOUL) |
| `web/src/components/workforce/WorkforceStudio.tsx` | Main bot template manager (without Org Chart or department filter), searchable and responsive |
| `web/src/components/settings/UnifiedSettingsModal.tsx` | Add "Đội ngũ Tác nhân" tab embedding `WorkforceStudio` |
| `web/src/components/Chat.tsx` | Filter combobox by `is_chat_enabled !== false` and wire gear button to open settings |
| `web/src/app/page.tsx` | Pass `handleOpenManageProfiles` to open `UnifiedSettingsModal` with tab `agents` |
| `web/tests/workforce_studio.test.ts` | Vitest suite verifying AgentCard, AgentDrawer tabs, and chatbot filter behavior |

---

## Tasks

### Task 1: Backend Database & Workforce API Expansion

**Files:**
- Modify: `src/memory/db.py`
- Modify: `src/api/workforce_router.py`
- Modify: `src/api/main.py`
- Create/Update: `tests/test_workforce_api.py`

- [ ] **Step 1.1: Write failing pytest for workforce agent update and chat flag**
  Create `tests/test_workforce_api.py` testing:
  - Agent creation with `is_chat_enabled=True`, `llm_timeout=45`, `max_iterations=30`, `auto_resume=True`, `max_auto_resumes=2`.
  - `PUT /api/v1/workforce/agents/{agent_id}` updating timeout, auto-resume, and chat flag.
  - `POST /api/v1/workforce/agents/{agent_id}/toggle-chat` toggling chat availability.
  - Verification that `/api/profiles` returns `is_chat_enabled`.

- [ ] **Step 1.2: Run pytest to verify failure**
  Run: `./venv/bin/pytest tests/test_workforce_api.py` (Must fail with missing endpoint or fields).

- [ ] **Step 1.3: Update `src/memory/db.py`**
  - Add dynamic column check in `_init_db()`:
    ```python
    try:
        cursor.execute("ALTER TABLE agent_profiles ADD COLUMN is_chat_enabled INTEGER DEFAULT 1")
    except sqlite3.OperationalError:
        pass
    try:
        cursor.execute("ALTER TABLE ai_employees ADD COLUMN is_chat_enabled INTEGER DEFAULT 1")
    except sqlite3.OperationalError:
        pass
    ```
  - Update `create_profile` and `update_profile` to accept and store `is_chat_enabled: Optional[bool] = True`.
  - Ensure `get_profiles()` includes `is_chat_enabled` (defaulting to 1 if None).

- [ ] **Step 1.4: Update `src/api/workforce_router.py` & `src/api/main.py`**
  - Update `AgentEntity`, `AgentCreatePayload`, and add `AgentUpdatePayload` with:
    - `is_chat_enabled: bool = True`
    - `llm_timeout: int = 15`
    - `max_iterations: Optional[int] = 15`
    - `auto_resume: Optional[bool] = None`
    - `max_auto_resumes: Optional[int] = None`
    - `api_key: Optional[str] = ""`
    - `base_url: Optional[str] = ""`
    - `fallback_model: Optional[str] = None`
  - Remove mandatory `department` and `reports_to` requirements (default them to empty or "General" without requiring them in UI).
  - Implement `PUT /agents/{agent_id}` to update both `agent_profiles` and `ai_employees`.
  - Implement `POST /agents/{agent_id}/toggle-chat`.
  - In `src/api/main.py`, accept `is_chat_enabled` in `ProfileCreateBody` and `ProfileUpdateBody`.

- [ ] **Step 1.5: Run pytest and verify pass**
  Run: `./venv/bin/pytest tests/test_workforce_api.py` (Should PASS 100%).

- [ ] **Step 1.6: Commit backend changes**
  Run: `git add src/memory/db.py src/api/workforce_router.py src/api/main.py tests/test_workforce_api.py && git commit -m "feat(workforce): add is_chat_enabled flag, agent update endpoint, and execution limits"`

---

### Task 2: Frontend Types & Workforce API Client

**Files:**
- Modify: `web/src/lib/workforce-types.ts`
- Modify: `web/src/utils/workforce-api.ts`

- [ ] **Step 2.1: Update `web/src/lib/workforce-types.ts`**
  - Update `AgentEntity`:
    ```typescript
    export interface AgentEntity {
      id: string;
      name: string;
      avatar: string;
      color: string;
      role_title?: string;
      is_human?: boolean;
      llm_provider: string;
      model: string;
      fallback_model?: string | null;
      base_url?: string;
      api_key?: string;
      temperature: number;
      soul_markdown: string;
      max_iterations: number;
      llm_timeout: number;
      auto_resume?: boolean | null;
      max_auto_resumes?: number | null;
      allowed_tools: string[];
      allowed_skills: string[];
      require_human_approval: boolean;
      is_active: boolean;
      is_chat_enabled?: boolean;
    }
    ```
  - Define `UpdateAgentPayload` matching all configurable fields.

- [ ] **Step 2.2: Update `web/src/utils/workforce-api.ts`**
  - Add `updateWorkforceAgent(agentId: string, payload: UpdateAgentPayload): Promise<AgentEntity>`.
  - Add `toggleWorkforceAgentChat(agentId: string, enabled: boolean): Promise<boolean>`.

- [ ] **Step 2.3: Verify TypeScript builds without type errors**
  Run: `npm --prefix web run test` to confirm compilation.

- [ ] **Step 2.4: Commit types and API client**
  Run: `git -C web add src/lib/workforce-types.ts src/utils/workforce-api.ts && git -C web commit -m "feat(workforce): expand agent types and add update/toggle API methods"`

---

### Task 3: Restoring Full Profile Configurations in `AgentDrawer` & Streamlining `AgentCard`

**Files:**
- Modify: `web/src/components/workforce/AgentDrawer.tsx`
- Modify: `web/src/components/workforce/AgentCard.tsx`

- [ ] **Step 3.1: Overhaul `AgentDrawer.tsx` to restore full profile configuration**
  - Implement tabs inside Drawer:
    - **Tab 1: Hồ sơ & Nhận diện (Profile)**: Name, Role title, Avatar emoji picker/input, Color palette, Checkbox "Dùng cho Chatbot".
    - **Tab 2: Mô hình & Kết nối (Model & Provider)**: Provider dropdown (`Default (Models Manager)`, `OpenRouter`, `Anthropic`, `Gemini`, `Groq`, `NVIDIA`, `Local`), Model, Fallback Model, Base URL, API Key, Temperature slider (0.0 - 1.0).
    - **Tab 3: Persona (SOUL)**: Textarea for System Prompt / Soul Markdown with starter templates.
    - **Tab 4: Thực thi & An toàn (Execution & Safety)**:
      - `llm_timeout` (Timeout s, default 15s - 60s).
      - `max_iterations` (Số bước tối đa / lượt, default 15 - 50).
      - `auto_resume` (Tự động nối tiếp tác vụ dài: Default / Bật / Tắt).
      - `max_auto_resumes` (Số lần tự nối tiếp tối đa: 1 - 20).
      - `require_human_approval` (Cần con người phê duyệt).
      - Tools & Skills multi-select chips.
  - Support both Create new agent and Edit existing agent (`onSave(payload, agentId)`).

- [ ] **Step 3.2: Streamline `AgentCard.tsx`**
  - Remove department tag.
  - Add **"Dùng cho Chatbot"** checkbox on top-right of card with instant toggle.
  - Add execution badges (e.g. `⏱️ 15s`, `⚡ Auto-Resume: On`, `🔄 25 steps`).
  - Keep "Chọn cho Chatbot" (`onActivate`), "Chỉnh sửa" (`onEdit`), and "Xóa" (`onDelete`) buttons.

- [ ] **Step 3.3: Commit AgentCard and AgentDrawer**
  Run: `git -C web add src/components/workforce/AgentDrawer.tsx src/components/workforce/AgentCard.tsx && git -C web commit -m "feat(workforce): restore full profile execution settings in AgentDrawer and add chatbot toggle in AgentCard"`

---

### Task 4: Streamlining `WorkforceStudio` (Remove Org Chart) and Integrating into Settings Modal

**Files:**
- Modify: `web/src/components/workforce/WorkforceStudio.tsx`
- Modify: `web/src/components/settings/UnifiedSettingsModal.tsx`
- Modify: `web/src/app/page.tsx`

- [ ] **Step 4.1: Streamline `WorkforceStudio.tsx`**
  - Remove Org Chart tab buttons and state (`activeView === 'org'`).
  - Remove `OrgChartCanvas` import and rendering.
  - Remove department dropdown filter; keep clean search bar.
  - Implement quick toggle for `agent.is_chat_enabled` directly updating local state and calling `toggleWorkforceAgentChat`.
  - When saving via `AgentDrawer`, call `updateWorkforceAgent` if editing, or `createWorkforceAgent` if creating.
  - Support a `compact?: boolean` prop for embedding smoothly inside modals.

- [ ] **Step 4.2: Add "Đội ngũ Tác nhân" Tab to `UnifiedSettingsModal.tsx`**
  - Import `WorkforceStudio` and `Users` icon.
  - Add `{ id: 'agents', label: 'Đội ngũ Tác nhân', icon: <Users size={18} /> }` to `tabs` list (between AI Models and Skills & Plugins).
  - Render `{activeTab === 'agents' && <WorkforceStudio onActivateProfile={onActivateProfile} />}` in the right pane.

- [ ] **Step 4.3: Update `web/src/app/page.tsx`**
  - Ensure `handleOpenManageProfiles` sets `setSettingsTab('agents')` and opens `setIsSettingsOpen(true)`.
  - Pass `onActivateProfile={setActiveProfileName}` to `UnifiedSettingsModal`.

- [ ] **Step 4.4: Commit WorkforceStudio and UnifiedSettingsModal**
  Run: `git -C web add src/components/workforce/WorkforceStudio.tsx src/components/settings/UnifiedSettingsModal.tsx src/app/page.tsx && git -C web commit -m "feat(settings): embed WorkforceStudio into UnifiedSettingsModal and remove unused org chart"`

---

### Task 5: Chat Header Combobox Filtering & Gear Icon Integration

**Files:**
- Modify: `web/src/components/Chat.tsx`
- Create/Update: `web/tests/workforce_studio.test.ts`

- [ ] **Step 5.1: Update `Chat.tsx` header combobox and gear button**
  - In `fetchProfilesList()` in `Chat.tsx`:
    - Filter profiles by:
      ```typescript
      const validProfiles = (json.profiles || []).filter((p: any) => {
        const name = (p.name || '').toLowerCase();
        const notTest = !name.startsWith('test_') && !name.startsWith('test-') && !name.includes('test_agent');
        const chatEnabled = p.is_chat_enabled !== false && p.is_chat_enabled !== 0;
        return notTest && chatEnabled;
      });
      ```
  - Verify that the blue/green gear button next to the combobox calls `onManageProfiles` (opening the Settings Modal at `agents` tab).
  - Add an event listener or reload hook so when a profile is activated or toggled in Settings, `fetchProfilesList()` refreshes the combobox options immediately.

- [ ] **Step 5.2: Write frontend Vitest tests in `web/tests/workforce_studio.test.ts`**
  - Test that `UnifiedSettingsModal` includes the `agents` tab.
  - Test that `AgentCard` renders the "Dùng cho Chatbot" checkbox.
  - Test that `AgentDrawer` contains fields for `llm_timeout`, `max_iterations`, and `auto_resume`.
  - Test that `Chat.tsx` filters out profiles where `is_chat_enabled === false`.

- [ ] **Step 5.3: Run all Vitest and Pytest tests**
  - Run: `./venv/bin/pytest tests/test_workforce_api.py`
  - Run: `npm --prefix web run test`

- [ ] **Step 5.4: Commit and update submodules**
  - Commit in `web`: `git -C web add -A && git -C web commit -m "feat(chat): filter chat combobox by is_chat_enabled and wire gear button to settings"`
  - Update submodule ref at root: `git add web && git commit -m "chore(submodule): update web submodule with agent workforce settings integration"`

---

### Task 6: Pre-Completion Verification & Service Restart

- [ ] **Step 6.1: Restart background services**
  Run: `PYTHONPATH=. ./venv/bin/python src/cli/main.py restart` to ensure new endpoints and frontend compile cleanly.
- [ ] **Step 6.2: Verify running app via curl and logs**
  Check `var/log/backend.log` and `var/log/web.log` for zero runtime errors.
- [ ] **Step 6.3: Present completed work and walkthrough to user.**
