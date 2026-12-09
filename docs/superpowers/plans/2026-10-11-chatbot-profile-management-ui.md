# Chatbot Profile Management UI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Restore access to the full Chatbot Profile management UI (`AgentsManager`) by embedding it as a dedicated sub-tab in `AICompanyHub` and providing a 1-click shortcut from the Chat header, without modifying or regressing existing chatbot functionality.

**Architecture:** 
1. Embed the existing, fully featured `AgentsManager.tsx` as a 4th tab (`profiles`) in `AICompanyHub.tsx` (`AI Agents & Hub`).
2. Add a quick configuration shortcut button (⚙️) next to the active profile dropdown in `Chat.tsx` that navigates directly to the `profiles` sub-tab.
3. Coordinate state in `page.tsx` (`companySubTab`, `activeProfileName`) to maintain bi-directional synchronization between Chat and Profile management.

**Tech Stack:** Next.js (React 19 / TypeScript), Lucide React icons, Tailwind/CSS modules, FastAPI backend (`/api/profiles`).

## Global Constraints
- **Preserve Chatbot Functionality**: Do NOT alter existing chat messaging, streaming (SSE), session persistence, prompt compilation, or tool calling logic.
- **Component Reuse**: Reuse existing `AgentsManager.tsx`, `ProfileCard.tsx`, `ProfileModal.tsx`, and backend `/api/profiles` endpoints without unnecessary rewrites.
- **Strict Verification**: Frontend must pass `npm --prefix web run build` with zero TypeScript errors. Backend must pass all pytest tests in `tests/test_chatbot_agents_comprehensive.py`.

---

### Task 1: Integrate `AgentsManager` into `AICompanyHub`

**Files:**
- Modify: `web/src/components/AICompanyHub.tsx`
- Reference: `web/src/components/AgentsManager.tsx`

**Interfaces:**
- Consumes: `AgentsManager` from `@/components/AgentsManager` with props `onActivateProfile?: (name: string) => void`, `onNavigateToChat: () => void`.
- Produces: Updated `AICompanyHubProps` supporting `initialTab?: 'workforce' | 'patterns' | 'projects' | 'profiles'` and `onActivateProfile?: (name: string) => void`.

- [ ] **Step 1: Update `AICompanyHubProps` interface and state types**

In `web/src/components/AICompanyHub.tsx`:
```typescript
interface AICompanyHubProps {
  onBack: () => void;
  initialTab?: 'workforce' | 'patterns' | 'projects' | 'profiles';
  isSidebarCollapsed?: boolean;
  onActivateProfile?: (name: string) => void;
}
```
Update `activeSubTab` state:
```typescript
const [activeSubTab, setActiveSubTab] = useState<'workforce' | 'patterns' | 'projects' | 'profiles'>(initialTab);

useEffect(() => {
  if (initialTab) {
    setActiveSubTab(initialTab);
  }
}, [initialTab]);
```

- [ ] **Step 2: Add AgentsManager import and menu item**

Import `AgentsManager`:
```typescript
import AgentsManager from '@/components/AgentsManager';
```
Add to `menuItems`:
```typescript
    {
      id: 'profiles' as const,
      label: 'Hồ sơ Chatbot (Profiles)',
      icon: '🎭',
      description: 'Quản lý Personas, Prompt, Model & Bộ nhớ'
    },
```

- [ ] **Step 3: Render AgentsManager in the content pane**

In the right pane (`COLUMN 2: Content View Pane`):
```tsx
        <div style={{ flex: 1, height: '100%', overflow: 'hidden' }}>
          {activeSubTab === 'workforce' && <EmployeesStudio />}
          {activeSubTab === 'patterns' && <PatternStudio />}
          {activeSubTab === 'profiles' && (
            <AgentsManager
              onActivateProfile={(name) => {
                onActivateProfile?.(name);
              }}
              onNavigateToChat={onBack}
            />
          )}
          {activeSubTab === 'projects' && (
```

- [ ] **Step 4: Verify TypeScript compilation**

Run: `npx --prefix web tsc --noEmit`
Expected: PASS (zero type errors in `AICompanyHub.tsx`).

- [ ] **Step 5: Commit**

```bash
git add web/src/components/AICompanyHub.tsx
git commit -m "feat(web): embed AgentsManager as profiles sub-tab in AICompanyHub"
```

---

### Task 2: Add Quick Settings Shortcut to Chat Header

**Files:**
- Modify: `web/src/components/Chat.tsx`

**Interfaces:**
- Consumes: `Settings` icon from `lucide-react`.
- Produces: `ChatProps.onManageProfiles?: () => void`.

- [ ] **Step 1: Extend `ChatProps` interface**

In `web/src/components/Chat.tsx`:
```typescript
interface ChatProps {
  sessionId: string;
  setSessionId: (id: string) => void;
  sessions: ChatSession[];
  loadSessions: () => Promise<void>;
  handleNewChat: () => void;
  activeProfileName?: string;
  onActivateProfile?: (name: string) => void;
  onManageProfiles?: () => void;
}
```

- [ ] **Step 2: Add Settings icon import and header button**

Ensure `Settings` is imported from `lucide-react`:
```typescript
import {
  ...
  Settings,
} from 'lucide-react';
```
Locate the top header profile select block (around line 813-850) and insert the button right after `<select>`:
```tsx
            <button
              type="button"
              onClick={onManageProfiles}
              title="Quản lý Hồ sơ Chatbot (Cấu hình Model, Persona, Bộ nhớ)"
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
                background: 'rgba(255, 255, 255, 0.05)',
                border: '1px solid var(--border-color)',
                borderRadius: '6px',
                padding: '5px 7px',
                color: 'var(--text-secondary)',
                cursor: 'pointer',
                transition: 'all 0.15s ease',
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.color = 'var(--text-primary)';
                e.currentTarget.style.borderColor = 'var(--accent-color)';
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.color = 'var(--text-secondary)';
                e.currentTarget.style.borderColor = 'var(--border-color)';
              }}
            >
              <Settings size={15} />
            </button>
```

- [ ] **Step 3: Verify TypeScript compilation**

Run: `npx --prefix web tsc --noEmit`
Expected: PASS.

- [ ] **Step 4: Commit**

```bash
git add web/src/components/Chat.tsx
git commit -m "feat(web): add quick settings shortcut to Chat header for managing profiles"
```

---

### Task 3: Orchestrate Navigation and Profile Synchronization in `page.tsx`

**Files:**
- Modify: `web/src/app/page.tsx`

**Interfaces:**
- Consumes: `onManageProfiles` from `Chat`, `initialTab` and `onActivateProfile` from `AICompanyHub`.
- Produces: Coordinated state `companySubTab` and synchronization with `activeProfileName`.

- [ ] **Step 1: Add `companySubTab` state and navigation handler in `page.tsx`**

In `web/src/app/page.tsx`:
```typescript
const [companySubTab, setCompanySubTab] = useState<'workforce' | 'patterns' | 'projects' | 'profiles'>('workforce');

const handleOpenManageProfiles = useCallback(() => {
  setCompanySubTab('profiles');
  setActiveTab('company');
}, []);
```

- [ ] **Step 2: Connect `onManageProfiles` to `<Chat>` and update `<AICompanyHub>`**

Pass handler to `<Chat>`:
```tsx
                <Chat 
                  sessionId={sessionId}
                  setSessionId={setSessionId}
                  sessions={sessions}
                  loadSessions={loadSessions}
                  handleNewChat={handleNewChat}
                  activeProfileName={activeProfileName}
                  onActivateProfile={setActiveProfileName}
                  onManageProfiles={handleOpenManageProfiles}
                />
```
Update `<AICompanyHub>` render:
```tsx
            {activeTab === 'company' && (
              <AICompanyHub 
                onBack={() => setActiveTab('console')} 
                isSidebarCollapsed={isSidebarCollapsed}
                initialTab={companySubTab}
                onActivateProfile={setActiveProfileName}
              />
            )}
```

- [ ] **Step 3: Verify TypeScript and Web Build**

Run: `npm --prefix web run build`
Expected: PASS with 0 build errors.

- [ ] **Step 4: Commit**

```bash
git add web/src/app/page.tsx
git commit -m "feat(web): wire up profile navigation and synchronization in main layout"
```

---

### Task 4: Comprehensive Verification & Non-Regression Check

**Files:**
- Test: `tests/test_chatbot_agents_comprehensive.py`

- [ ] **Step 1: Run backend chatbot regression test suite**

Run: `./venv/bin/pytest tests/test_chatbot_agents_comprehensive.py -v`
Expected: PASS (all tests pass, confirming no backend regressions on `/api/profiles` or chatbot state).

- [ ] **Step 2: Verify production build output**

Run: `npm --prefix web run build`
Expected: Compiled successfully with zero errors.

- [ ] **Step 3: Perform live end-to-end check via browser**

Verify in running dev/server environment:
1. Open Chat -> Click ⚙️ next to profile dropdown.
2. Confirm `AI Agents & Hub` opens with `Hồ sơ Chatbot (Profiles)` tab highlighted.
3. Confirm all profiles (`Book-Writer`, `coder`, `researcher`, `default`) load properly with cards, models, and badges.
4. Click "Sửa" on a profile -> Confirm modal opens, tabs (Cơ bản, Persona, Nâng cao, Bộ nhớ) function as expected.
5. Click "Quay lại Chat" -> Confirm view returns seamlessly to Chat without lost messages or reset state.

- [ ] **Step 4: Commit & Final Wrap-up**

```bash
git commit --allow-empty -m "chore: verify chatbot profile management UI restoration passes all tests"
```
