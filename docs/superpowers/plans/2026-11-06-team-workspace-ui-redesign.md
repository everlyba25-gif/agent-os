# Team Workspace UI Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Redesign the Team Workspace UI to place the Team Selector & Add Team button on the Top-Header, dedicate the Left Panel to Team Members (Bots) with direct chatbot mode, add a `+` button next to "Mục tiêu" and support the `/goal` command in chat.

**Architecture:** 
- Render the Team Selector & `+` button into the right section of the top-header (via `top-header` actions portal in `page.tsx` with fallback).
- Redesign the Left Panel in `TeamRoom.tsx` to list all bots (All members, Alex/CoS, Specialist bots) with active selection state.
- In Middle Panel, filter messages for the selected bot and switch prompt input to 1-on-1 chatbot direct execution mode.
- In `GoalSelector.tsx`, add an inline `+` button beside "Mục tiêu", and in `TeamRoom.tsx` input bar detect `/goal` command to open the Create Goal dialog.
- Retain the right panel in its default collapsed state (50px).

**Tech Stack:** Next.js, React (TypeScript), Lucide Icons, CSS-in-JS style objects, ReactMarkdown, FastAPI backend.

## Global Constraints
- Do NOT break existing API endpoints (`/api/v1/crews`, `/api/v1/crews/{id}/goals`, `/api/v1/crews/{id}/messages`).
- Persist `activeCrewId` in `sessionStorage` and `localStorage` under `team_workspace_active_crew`.
- Maintain full compatibility with dark/light themes via CSS variables (`--panel-bg`, `--border-color`, `--text-primary`, `--text-secondary`, `--bg-color`).
- Keep all unit tests passing and verify build via `npm run build` or Next.js dev server.

---

### Task 1: Create `TeamSelectorDropdown` Component

**Files:**
- Create: `web/src/components/crews/TeamSelectorDropdown.tsx`

**Interfaces:**
- Produces:
  ```tsx
  export interface TeamSelectorDropdownProps {
    crews: Array<{
      id: string;
      name: string;
      domain_type?: string;
      status?: string;
      members_count?: number;
      members?: any[];
      goals_count?: number;
    }>;
    activeCrewId: string;
    onSelectCrew: (crewId: string) => void;
    onCreateCrew: () => void;
  }
  export default function TeamSelectorDropdown(props: TeamSelectorDropdownProps): JSX.Element;
  ```

- [ ] **Step 1: Write `TeamSelectorDropdown.tsx`**
  Implement the dropdown selector showing:
  - Current team trigger button: Domain icon, Team name, badge/bot count, ChevronDown icon.
  - Plus `+` button beside it: `#4f46e5` background, white plus icon, tooltip "Tạo đội ngũ mới (+)".
  - Popover dropdown list: Search box if > 3 teams, list of teams with domain icon, name, bot count, goal count, active checkmark, and "+ Tạo đội ngũ mới" button at bottom.
  - Close dropdown when clicking outside.

- [ ] **Step 2: Verify component compiles**
  Run: `cd web && npx tsc --noEmit src/components/crews/TeamSelectorDropdown.tsx`
  Expected: Clean compilation with no errors.

- [ ] **Step 3: Commit**
  ```bash
  git add web/src/components/crews/TeamSelectorDropdown.tsx
  git commit -m "feat(crews): create TeamSelectorDropdown component"
  ```

---

### Task 2: Mount Header Portal in `page.tsx` and Wire Top-Header

**Files:**
- Modify: `web/src/app/page.tsx:520-560` and `635-680`

**Interfaces:**
- Consumes: `TeamSelectorDropdown`
- Produces: `<div id="team-workspace-header-actions" />` container in `top-header` right area when `activeTab === 'warroom'`.

- [ ] **Step 1: Add portal anchor in `page.tsx`**
  Inside `page.tsx`:
  When `activeTab === 'warroom'`, in the right header section of `top-header`:
  Render `<div id="team-workspace-header-actions" style={{ display: 'flex', alignItems: 'center', gap: '8px', marginLeft: 'auto' }} />`.
  Hide the generic search input and bell when in `warroom` to give full prominence to the Team Selector and Create Team button.

- [ ] **Step 2: Verify layout in browser/build**
  Run: `cd web && npm run build` (or `npx next build`)
  Expected: Builds without errors.

- [ ] **Step 3: Commit**
  ```bash
  git add web/src/app/page.tsx
  git commit -m "feat(crews): mount team workspace header actions portal in page.tsx"
  ```

---

### Task 3: Enhance `GoalSelector.tsx` with Inline `+` Button and External Open Trigger

**Files:**
- Modify: `web/src/components/crews/GoalSelector.tsx:25-70`, `170-215`

**Interfaces:**
- Produces:
  ```tsx
  export interface GoalSelectorProps {
    crewId: string;
    goals: CrewGoal[];
    activeGoalId?: string;
    onSelectGoal: (goalId: string) => void;
    onGoalCreated?: (newGoal: CrewGoal) => void;
    onGoalUpdated?: (updatedGoal: CrewGoal) => void;
    // New props for external modal trigger:
    isCreateModalOpen?: boolean;
    initialNewGoalTitle?: string;
    onCloseCreateModal?: () => void;
  }
  ```

- [ ] **Step 1: Add the inline `+` button right beside "Mục tiêu ☰"**
  In `GoalSelector.tsx`, directly to the right of the `button` labeled "Mục tiêu":
  ```tsx
  <button
    type="button"
    onClick={() => setShowModal(true)}
    title="Tạo mục tiêu mới (+)"
    style={{
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      width: '32px',
      height: '32px',
      borderRadius: '8px',
      background: 'rgba(99, 102, 241, 0.1)',
      border: '1px solid rgba(99, 102, 241, 0.25)',
      color: '#4f46e5',
      cursor: 'pointer',
      transition: 'all 0.15s ease'
    }}
    onMouseEnter={e => {
      e.currentTarget.style.background = '#4f46e5';
      e.currentTarget.style.color = '#ffffff';
    }}
    onMouseLeave={e => {
      e.currentTarget.style.background = 'rgba(99, 102, 241, 0.1)';
      e.currentTarget.style.color = '#4f46e5';
    }}
  >
    <Plus size={16} />
  </button>
  ```

- [ ] **Step 2: Support external open via props / effect**
  When `isCreateModalOpen` is true or changes, sync `setShowModal(true)` and prefill `newTitle` with `initialNewGoalTitle`.

- [ ] **Step 3: Verify build**
  Run: `cd web && npx tsc --noEmit`
  Expected: No type errors.

- [ ] **Step 4: Commit**
  ```bash
  git add web/src/components/crews/GoalSelector.tsx
  git commit -m "feat(crews): add inline + button and external trigger to GoalSelector"
  ```

---

### Task 4: Redesign `TeamRoom.tsx` Left Panel (Members / Bots List) & Top-Header Portal Integration

**Files:**
- Modify: `web/src/components/crews/TeamRoom.tsx`

**Interfaces:**
- Consumes: `TeamSelectorDropdown`, `GoalSelector`, `CreateCrewModal`, `EditCrewModal`

- [ ] **Step 1: Connect `TeamSelectorDropdown` via Portal to Top-Header**
  In `TeamRoom.tsx`:
  - Locate `document.getElementById('team-workspace-header-actions')`.
  - Use `createPortal` to render `<TeamSelectorDropdown crews={crews} activeCrewId={activeCrewId} onSelectCrew={handleSelectCrew} onCreateCrew={() => setIsCreateCrewOpen(true)} />`.
  - Ensure `activeCrewId` is stored in both `localStorage` and `sessionStorage` under `team_workspace_active_crew`.

- [ ] **Step 2: Replace Left Panel content with Danh Sách Thành Viên (Bots)**
  - Panel header: `"THÀNH VIÊN"` kèm số lượng `(crewMembers.length + 1)`.
  - Nút `Edit2` để mở `EditCrewModal`.
  - Item 1: `"Tất cả thành viên"` (All bots) with `Bot` icon. Selected when `selectedMemberId === null`.
  - Item 2: `"Alex (Orchestrator)"` (Chief of Staff) with avatar badge `CoS`. Selected when `selectedMemberId === 'chief_of_staff'`.
  - Items 3..N: Specialist bots from `crewMembers` and `ENTERPRISE_BOT_TEMPLATES` with custom colored avatars (`DEV`, `QA`, `UI`, `FIN`, etc.).
  - Selecting an item toggles `selectedMemberId`.

- [ ] **Step 3: Verify Panel Left rendering and responsiveness**
  Run: `cd web && npx tsc --noEmit`
  Expected: Clean compilation.

- [ ] **Step 4: Commit**
  ```bash
  git add web/src/components/crews/TeamRoom.tsx
  git commit -m "feat(crews): replace team list with bot members in TeamRoom left panel"
  ```

---

### Task 5: Implement 1-on-1 Direct Chatbot Mode & `/goal` Command in `TeamRoom.tsx`

**Files:**
- Modify: `web/src/components/crews/TeamRoom.tsx`

- [ ] **Step 1: Update Middle Panel Header**
  - Left side:
    - If `selectedMemberId === null`: Display `Users` icon + "Toàn bộ trao đổi đội ngũ".
    - If `selectedMemberId !== null`: Display bot's colored avatar badge, "Trò chuyện trực tiếp: [Bot Name]", role description, and a `✕ Bỏ lọc` button to return to All Members mode.

- [ ] **Step 2: Filter Chat Messages for Direct Bot View**
  - If `selectedMemberId === null`: Show all messages for `activeGoalId`.
  - If `selectedMemberId !== null`:
    - Show messages sent by that bot (`sender_id === selectedMemberId` or template ID).
    - Show messages sent by user that targeted that bot (e.g. `receiver_id === selectedMemberId`, `mentions` contains bot ID, or metadata includes bot target).

- [ ] **Step 3: Direct 1-on-1 Message Dispatching**
  In `handleSendMessage`:
  - When `selectedMemberId !== null`:
    - Set `receiver_id: selectedMemberId`.
    - Set `recipient_type: 'agent'`.
    - In metadata, set `{ direct_chat: true, target_member_id: selectedMemberId }`.
    - If prompt does not already mention the bot, prepend `@${cleanBotId} ` or set in mentions so backend orchestrator routes directly to `execute_specialist_worker_loop`.

- [ ] **Step 4: Implement `/goal` Command Detection**
  In `handleSendMessage` and form submit:
  - If `inputText.trim().startsWith('/goal')`:
    - Prevent standard chat message sending.
    - Extract title: `const customTitle = inputText.trim().replace(/^\/goal\s*/i, '');`.
    - Set `goalModalInitialTitle = customTitle`.
    - Set `isGoalModalOpen = true`.
    - Clear `inputText`.

- [ ] **Step 5: Verify Right Panel default collapsed state**
  - Confirm `isRightPanelOpen` defaults to `false` (width: `50px`).
  - Confirm quick buttons (Sunrise / FolderGit2) open the panel to requested tab (`brief`, `files`).

- [ ] **Step 6: Commit**
  ```bash
  git add web/src/components/crews/TeamRoom.tsx
  git commit -m "feat(crews): implement 1-on-1 bot chat and /goal command in TeamRoom"
  ```

---

### Task 6: End-to-End Verification and Acceptance Testing

**Files:**
- Test files / Manual UI verification in Next.js

- [ ] **Step 1: Run TypeScript type check on entire web project**
  Run: `cd web && npx tsc --noEmit`
  Expected: Zero errors.

- [ ] **Step 2: Run frontend build**
  Run: `cd web && npm run build`
  Expected: Build completes successfully.

- [ ] **Step 3: Run backend API tests**
  Run: `pytest tests/test_team_collaboration_graph.py tests/test_conversational_steering.py -v`
  Expected: All tests pass.

- [ ] **Step 4: Commit any polish and finalize**
  ```bash
  git commit -m "chore: finalize team workspace UI redesign verification"
  ```

