# Design Specification: Chatbot Profile Management UI Restoration

**Date:** 2026-10-11  
**Author:** Antigravity  
**Topic:** Chatbot Profile Management (AgentsManager) UI Restoration & Seamless Integration  
**Status:** Approved by User  

---

## 1. Problem Statement & Objectives

### 1.1 Context
In AgentOS, the Chatbot operates according to selected agent profiles (e.g., `Book-Writer`, `coder`, `researcher`, `default`). Each profile configures:
- Persona & soul prompt (`soul_content`)
- LLM Provider & Model override (e.g., OpenRouter, OpenAI, local models)
- Execution settings: LLM Timeout, Max Iterations, Auto-Resume behavior
- Profile-specific memories (Key-Value persistent memory store in `/memory/profile/...`)
- Profile color & badge representation

Previously, AgentOS had a dedicated UI component (`AgentsManager.tsx`) for managing these profiles. When the primary sidebar navigation was consolidated into core workspace items (`Chat`, `Kanban Board`, `Workflows`, `Tài liệu & Tri thức`, `AI Agents & Hub`), the direct sidebar link to `activeTab === 'agents'` was removed. As a result:
- The profile management UI became inaccessible to the user.
- In `Chat.tsx`, the profile dropdown allows selecting existing profiles, but provides no way to view, edit, or configure the active profile or create new profiles.

### 1.2 Objectives
1. **Restore Full Access to Profile Management**:
   Integrate the existing `AgentsManager` into the system in a logical, intuitive location.
2. **Implement Hybrid Access Model**:
   - Primary destination: A dedicated sub-tab `Hồ sơ Chatbot (Profiles)` inside the **AI Agents & Hub** (`AICompanyHub`) workspace.
   - Quick shortcut: A settings gear icon button (⚙️) directly next to the profile selector in the **Chat** header, allowing instantaneous navigation to profile management with a 1-click return to Chat.
3. **Zero Regression / Non-destructive**:
   - Absolutely no breaking changes to existing Chatbot functionality: message streaming, SSE events, history loading, tool execution, session sync, and active profile state remain 100% intact.
   - Reuse existing, tested components (`AgentsManager.tsx`, `ProfileCard.tsx`, `ProfileModal.tsx`) and backend endpoints (`/api/profiles`, `/api/profiles/{name}/active`).

---

## 2. Architecture & Component Interaction

```mermaid
graph TD
    subgraph Primary Navigation
        Nav["Sidebar: AI Agents & Hub (company)"]
    end

    subgraph Chat Screen [Chat.tsx]
        Select["Profile Select Dropdown (Book-Writer, coder, ...)"]
        GearBtn["⚙️ Quick Settings Button"]
    end

    subgraph AI Company Hub [AICompanyHub.tsx]
        Tab1["👥 AI Workforce (EmployeesStudio)"]
        Tab2["🔄 Quy trình phối hợp (PatternStudio)"]
        Tab3["📁 Dự án (Projects)"]
        Tab4["🎭 Hồ sơ Chatbot (AgentsManager)"]
    end

    subgraph Backend API
        API["/api/profiles & /api/profiles/{name}/active"]
        MemoryAPI["/memory/profile/..."]
    end

    Nav -->|"activeTab = 'company'"| Tab1
    GearBtn -->|"Jump to profiles"| Tab4
    Tab4 -->|"Read / Write Profiles"| API
    Tab4 -->|"Read / Write Memories"| MemoryAPI
    Tab4 -->|"Quay lại Chat"| Chat Screen
```

---

## 3. Detailed UI & Functional Specifications

### 3.1 AICompanyHub Integration (`web/src/components/AICompanyHub.tsx`)
1. **Sub-Tab Definition**:
   - Update `AICompanyHubProps` to include:
     - `initialTab?: 'workforce' | 'patterns' | 'projects' | 'profiles'`
     - `onActivateProfile?: (name: string) => void`
   - Add new entry to `menuItems`:
     - `id`: `'profiles'`
     - `label`: `'Hồ sơ Chatbot (Profiles)'`
     - `icon`: `'🎭'`
     - `description`: `'Quản lý Personas, Prompt, Model & Bộ nhớ'`
2. **Content View Rendering**:
   - When `activeSubTab === 'profiles'`, render:
     ```tsx
     {activeSubTab === 'profiles' && (
       <AgentsManager
         onActivateProfile={(name) => {
           onActivateProfile?.(name);
         }}
         onNavigateToChat={onBack}
       />
     )}
     ```
   - Clicking *"Quay lại Chat"* inside `AgentsManager` triggers `onNavigateToChat`, seamlessly returning the user to `activeTab = 'console'`.

### 3.2 Chat Header Quick Shortcut (`web/src/components/Chat.tsx`)
1. **Props Extension**:
   - Add optional callback to `ChatProps`:
     ```typescript
     onManageProfiles?: () => void;
     ```
2. **Header Action Button**:
   - Positioned immediately adjacent to `<select value={activeProfileName || 'Book-Writer'} ...>`:
     - Button styling: Subtle dark/light matching button (`padding: 4px 8px`, `border: 1px solid var(--border-color)`), hover effect.
     - Icon: Lucide `Settings` (size 16) or custom SVG gear icon.
     - Title tooltip: `"Quản lý Hồ sơ Chatbot (Cấu hình Model, Persona, Bộ nhớ)"`.
     - `onClick`: calls `onManageProfiles?.()`.

### 3.3 Application Orchestration (`web/src/app/page.tsx`)
1. **State Management**:
   - Add state: `companySubTab`: `'workforce' | 'patterns' | 'projects' | 'profiles'` (defaults to `'workforce'`).
   - Handler `handleOpenManageProfiles`:
     ```typescript
     const handleOpenManageProfiles = useCallback(() => {
       setCompanySubTab('profiles');
       setActiveTab('company');
     }, []);
     ```
2. **Pass Props**:
   - To `<Chat ... onManageProfiles={handleOpenManageProfiles} />`.
   - To `<AICompanyHub ... initialTab={companySubTab} onActivateProfile={setActiveProfileName} />`.

---

## 4. Edge Cases & Safety Constraints

1. **Active Profile Synchronization**:
   - When a user activates a different profile in `AgentsManager`, `onActivateProfile` updates `activeProfileName` in `page.tsx` and persists it to `localStorage.getItem('epa_active_profile')`.
   - The backend `/api/profiles/{name}/active` is updated synchronously by `AgentsManager`.
   - Returning to `Chat` immediately shows the newly selected profile without page reload.
2. **Modal Backdrop & Responsive Layout**:
   - `AgentsManager` has internal scrolling (`overflowY: 'auto'`) that fits neatly within the `AICompanyHub` content view pane (`height: 100%`).
   - `ProfileModal` is rendered with `fixed` position and `zIndex: 1000` / `zIndex: 10000`, functioning correctly without layout clipping.
3. **Zero Chat Degradation**:
   - No modifications to message history, streaming handlers, prompt building, or session management.

---

## 5. Verification Plan

1. **Frontend Compilation**: Run `npm --prefix web run build` to verify TypeScript types and JSX compilation without errors.
2. **Backend Regression Testing**: Run `./venv/bin/pytest tests/test_chatbot_agents_comprehensive.py` to confirm profile APIs are healthy.
3. **Browser Interaction Verification**:
   - Navigate to **AI Agents & Hub** -> Verify sub-tab `Hồ sơ Chatbot (Profiles)` appears and loads all profiles.
   - Edit a profile (e.g., change model/color/persona) -> Save and confirm persistence.
   - Click *"Quay lại Chat"* -> Verify it returns to the Chat view.
   - Click the gear icon `⚙️` beside the profile dropdown in Chat header -> Verify it immediately transitions to the Profiles sub-tab.
