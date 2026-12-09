# Agent-OS Minimalist UI Redesign (Gemini & Qwen Style) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Transform Agent-OS web UI into an ultra-clean, minimalist interface inspired by Google Gemini and Qwen, replacing all emoji icons with monochrome vector line icons, consolidating 8 fragmented configuration screens into a unified Settings dialog, and polishing the sidebar and chat input capsule.

**Architecture:** Decompose navigation into two tiers: (1) an airy left sidebar containing primary operational workflows and conversation history with Lucide vector icons, and (2) a modular `UnifiedSettingsModal` consolidating all 8 administrative and configuration views (General, Models, Skills, MCP, Channels, Environment, System, Profile). Update global CSS variables for subtle borders, ample whitespace, and floating pill styling.

**Tech Stack:** Next.js 16 (App Router), React 19, TypeScript, Vanilla CSS (tokens in `globals.css`), `lucide-react` (v1.25.0), Vitest 5.

## Global Constraints

- **No Colored Emojis:** Replace all colored emoji icons (`📋`, `⏰`, `⚡`, `🧠`, `🧩`, `🔐`, `🔌`, `💬`, `🏢`, `📄`, `🖼️`) in navigation and headers with 1.5px monochrome stroke Lucide SVG icons.
- **Preserve All Functionality:** Retain all backend API hooks, websockets, local storage session caching, and component properties across existing managers (`ModelsManager`, `SkillsManager`, `EnvManager`, etc.).
- **Light & Dark Theme Parity:** Both light and dark themes must remain supported via `[data-theme='dark']` CSS custom properties with balanced contrast.
- **Zero Build Regressions:** `npm test` and `npm run build` in `web/` must pass cleanly without TypeScript or ESLint errors.

---

### Task 1: Design Tokens & Base CSS Modernization

**Files:**
- Modify: `web/src/app/globals.css:1-120`
- Create: `web/tests/theme_tokens.test.ts`

**Interfaces:**
- Produces: CSS variables `--sidebar-bg`, `--border-light`, `--hover-bg`, `--active-bg`, `--pill-shadow`, `--card-border-radius`, and responsive modal tokens.

- [x] **Step 1: Write the failing test**

```typescript
// web/tests/theme_tokens.test.ts
import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';

describe('Global CSS Theme Tokens for Gemini/Qwen Aesthetic', () => {
  const cssPath = path.resolve(__dirname, '../src/app/globals.css');
  const cssContent = fs.readFileSync(cssPath, 'utf8');

  it('defines refined sidebar and active/hover state variables in :root', () => {
    expect(cssContent).toContain('--sidebar-bg:');
    expect(cssContent).toContain('--hover-bg:');
    expect(cssContent).toContain('--active-bg:');
    expect(cssContent).toContain('--border-light:');
    expect(cssContent).toContain('--pill-shadow:');
  });

  it('defines dark theme overrides for new tokens', () => {
    expect(cssContent).toMatch(/\[data-theme=['"]dark['"]\][\s\S]*?--sidebar-bg:/);
    expect(cssContent).toMatch(/\[data-theme=['"]dark['"]\][\s\S]*?--active-bg:/);
  });

  it('defines styles for unified settings modal and floating capsule input', () => {
    expect(cssContent).toContain('.unified-settings-overlay');
    expect(cssContent).toContain('.unified-settings-dialog');
    expect(cssContent).toContain('.chat-input-capsule');
  });
});
```

- [x] **Step 2: Run test to verify it fails**

Run: `cd web && npx vitest run tests/theme_tokens.test.ts`
Expected: FAIL with missing CSS token assertions.

- [x] **Step 3: Update `globals.css` with minimalist design tokens and modal classes**

Add to `:root`:
```css
  --sidebar-bg: #f9fafb;
  --border-light: #f3f4f6;
  --hover-bg: #f3f4f6;
  --active-bg: #f0f4f9;
  --pill-shadow: 0 4px 20px rgba(0, 0, 0, 0.06);
  --modal-backdrop: rgba(15, 23, 42, 0.45);
```

Add to `[data-theme='dark']`:
```css
  --sidebar-bg: #161b22;
  --border-light: #21262d;
  --hover-bg: rgba(255, 255, 255, 0.06);
  --active-bg: rgba(88, 166, 255, 0.12);
  --pill-shadow: 0 4px 24px rgba(0, 0, 0, 0.35);
  --modal-backdrop: rgba(0, 0, 0, 0.75);
```

Add modal and capsule classes:
```css
/* Unified Settings Modal */
.unified-settings-overlay {
  position: fixed;
  inset: 0;
  background: var(--modal-backdrop);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  padding: 20px;
}

.unified-settings-dialog {
  background: var(--panel-bg);
  border: 1px solid var(--border-color);
  border-radius: 16px;
  width: 100%;
  max-width: 980px;
  height: 680px;
  max-height: 90vh;
  display: flex;
  overflow: hidden;
  box-shadow: 0 20px 48px rgba(0, 0, 0, 0.18);
}

.chat-input-capsule {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  background: var(--panel-bg);
  border: 1px solid var(--border-color);
  border-radius: 28px;
  padding: 8px 16px;
  box-shadow: var(--pill-shadow);
  transition: border-color 0.2s, box-shadow 0.2s;
}

.chat-input-capsule:focus-within {
  border-color: var(--accent-color);
  box-shadow: 0 4px 24px rgba(9, 105, 218, 0.15);
}
```

- [x] **Step 4: Run test to verify it passes**

Run: `cd web && npx vitest run tests/theme_tokens.test.ts`
Expected: PASS.

- [x] **Step 5: Commit**

```bash
git add web/src/app/globals.css web/tests/theme_tokens.test.ts
git commit -m "style: add Gemini/Qwen minimalist theme tokens and modal styling"
```

---

### Task 2: Create Unified Settings Hub (`UnifiedSettingsModal.tsx` & `SettingsGeneral.tsx`)

**Files:**
- Create: `web/src/components/settings/SettingsGeneral.tsx`
- Create: `web/src/components/settings/UnifiedSettingsModal.tsx`
- Create: `web/tests/unified_settings.test.ts`

**Interfaces:**
- Consumes:
  - `ModelsManager` from `@/components/ModelsManager`
  - `SkillsManager` from `@/components/SkillsManager`
  - `McpManager` from `@/components/McpManager`
  - `ChannelsManager` from `@/components/ChannelsManager`
  - `EnvManager` from `@/components/EnvManager`
  - `SystemMonitor` from `@/components/SystemMonitor`
  - `UserProfile` from `@/components/UserProfile`
  - Email settings props & systemd daemon toggle props.
- Produces:
  ```typescript
  export type SettingsTabId = 'general' | 'models' | 'skills' | 'mcp' | 'channels' | 'env' | 'system' | 'profile';

  export interface UnifiedSettingsModalProps {
    isOpen: boolean;
    onClose: () => void;
    initialTab?: SettingsTabId;
    theme: 'light' | 'dark';
    onToggleTheme: () => void;
    systemdActive: boolean;
    onToggleSystemd: () => void;
    emailSettings: Record<string, string>;
    setEmailSettings: React.Dispatch<React.SetStateAction<Record<string, string>>>;
    emailLoading: boolean;
    onSaveEmailSettings: () => Promise<void>;
  }
  ```

- [x] **Step 1: Write the failing test**

```typescript
// web/tests/unified_settings.test.ts
import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';

describe('Unified Settings Modal Component Structure', () => {
  const modalPath = path.resolve(__dirname, '../src/components/settings/UnifiedSettingsModal.tsx');
  const generalPath = path.resolve(__dirname, '../src/components/settings/SettingsGeneral.tsx');

  it('verifies SettingsGeneral component exists and handles email/systemd config', () => {
    expect(fs.existsSync(generalPath)).toBe(true);
    const generalContent = fs.readFileSync(generalPath, 'utf8');
    expect(generalContent).toContain('Cấu hình Email SMTP & IMAP');
    expect(generalContent).toContain('Systemd Auto-start Service');
    expect(generalContent).not.toMatch(/[📋⏰⚡🧠🧩🔐🔌💬]/); // No emoji icons
  });

  it('verifies UnifiedSettingsModal imports managers and handles all 8 tabs', () => {
    expect(fs.existsSync(modalPath)).toBe(true);
    const modalContent = fs.readFileSync(modalPath, 'utf8');
    expect(modalContent).toContain('ModelsManager');
    expect(modalContent).toContain('SkillsManager');
    expect(modalContent).toContain('McpManager');
    expect(modalContent).toContain('ChannelsManager');
    expect(modalContent).toContain('EnvManager');
    expect(modalContent).toContain('SystemMonitor');
    expect(modalContent).toContain('UserProfile');
    expect(modalContent).toContain('SettingsGeneral');
    expect(modalContent).not.toMatch(/[📋⏰⚡🧠🧩🔐🔌💬]/); // No emoji icons in tabs
  });
});
```

- [x] **Step 2: Run test to verify it fails**

Run: `cd web && npx vitest run tests/unified_settings.test.ts`
Expected: FAIL with files not found.

- [x] **Step 3: Implement `SettingsGeneral.tsx`**

Extract Email SMTP/IMAP configuration form, Systemd Auto-start service toggle, theme switcher, and network bridge status from `page.tsx` into a clean, modern form with Lucide icons (`Mail`, `Server`, `Sun`, `Moon`, `Network`, `Check`).

- [x] **Step 4: Implement `UnifiedSettingsModal.tsx`**

Build the modal with:
1. Header: "Cài đặt hệ thống" (Settings) + Lucide `X` close button + ESC key listener.
2. Left Tab List:
   - General & Email (`Sliders` / `Mail` icon)
   - AI Models (`Bot` icon)
   - Skills & Plugins (`Sparkles` / `Layers` icon)
   - MCP Servers (`Plug` icon)
   - Channels (`MessageSquare` icon)
   - Environment (.env) (`Key` / `Lock` icon)
   - System Monitor (`Activity` icon)
   - Profile (`User` icon)
3. Right Tab Content Area:
   - Dynamic render based on `activeTab` with smooth transition and scrollable container.

- [x] **Step 5: Run test to verify it passes**

Run: `cd web && npx vitest run tests/unified_settings.test.ts`
Expected: PASS.

- [x] **Step 6: Commit**

```bash
git add web/src/components/settings/ web/tests/unified_settings.test.ts
git commit -m "feat(ui): add UnifiedSettingsModal consolidating all 8 setting views"
```

---

### Task 3: Modern Minimalist Left Sidebar & Top Header in `web/src/app/page.tsx`

**Files:**
- Modify: `web/src/app/page.tsx`
- Create: `web/tests/sidebar_navigation.test.ts`

**Interfaces:**
- Consumes: `UnifiedSettingsModal`, `lucide-react` icons.
- Produces: Cleaned-up primary navigation, removed emoji icons, removed CONFIGURATION/INTEGRATIONS/MONITORING clutter, integrated Settings modal trigger at bottom.

- [x] **Step 1: Write the failing test**

```typescript
// web/tests/sidebar_navigation.test.ts
import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';

describe('Sidebar Navigation in page.tsx', () => {
  const pagePath = path.resolve(__dirname, '../src/app/page.tsx');
  const pageContent = fs.readFileSync(pagePath, 'utf8');

  it('does not contain colorful emojis in sidebar items', () => {
    // Check that sidebar items use Lucide SVG components instead of raw emoji characters
    expect(pageContent).not.toContain("icon: '📋'");
    expect(pageContent).not.toContain("icon: '⏰'");
    expect(pageContent).not.toContain("icon: '⚡'");
    expect(pageContent).not.toContain("icon: '🧠'");
    expect(pageContent).not.toContain("icon: '🗂️'");
    expect(pageContent).not.toContain("icon: '📊'");
    expect(pageContent).not.toContain("<span>🏢</span>");
  });

  it('imports and integrates UnifiedSettingsModal', () => {
    expect(pageContent).toContain('UnifiedSettingsModal');
    expect(pageContent).toContain('isSettingsOpen');
  });

  it('contains + New Chat pill button and streamlined core workspace items', () => {
    expect(pageContent).toContain('New Chat');
    expect(pageContent).toContain('Kanban');
    expect(pageContent).toContain('Workflows');
  });
});
```

- [x] **Step 2: Run test to verify it fails**

Run: `cd web && npx vitest run tests/sidebar_navigation.test.ts`
Expected: FAIL due to emoji icons still existing in `page.tsx`.

- [x] **Step 3: Refactor `web/src/app/page.tsx`**

1. Replace legacy icon strings with `lucide-react` icons:
   - `MessageSquare` for Chat
   - `Kanban` / `Columns` for Kanban
   - `GitFork` / `Workflow` for Workflows
   - `FileText` / `Database` for Documents & Knowledge
   - `Bot` / `Users` for AI Agents & Company
   - `Settings` for Settings gear trigger
2. Remove separate `configItems`, `integrationItems`, and `monitorItems` from the left sidebar; replace with a dedicated footer row:
   - User avatar pill (`Everly H` / active user)
   - Settings button (opens `UnifiedSettingsModal`)
   - Theme toggle button (Sun / Moon)
3. Connect `UnifiedSettingsModal` state:
   - `const [isSettingsOpen, setIsSettingsOpen] = useState(false);`
   - `const [settingsTab, setSettingsTab] = useState<SettingsTabId>('general');`
4. Clean up the top header:
   - Remove dashed borders (`border: '1px dashed ...'`).
   - Clean sleek logo `AgentOS` with spark icon.
   - Clean search bar with 14px Lucide `Search` icon.

- [x] **Step 4: Run test to verify it passes**

Run: `cd web && npx vitest run tests/sidebar_navigation.test.ts`
Expected: PASS.

- [x] **Step 5: Commit**

```bash
git add web/src/app/page.tsx web/tests/sidebar_navigation.test.ts
git commit -m "feat(ui): modernize sidebar with Lucide icons and settings modal integration"
```

---

### Task 4: Polish Chat Area & Floating Pill Input in `Chat.tsx`

**Files:**
- Modify: `web/src/components/Chat.tsx:1040-1110`
- Modify: `web/src/app/globals.css`

**Interfaces:**
- Consumes: CSS tokens, `lucide-react` icons (`Plus`, `Send`, `Square`, `Paperclip`, `Image`).
- Produces: Floating pill-shaped input capsule matching Gemini/Qwen layout, Lucide icon attachment buttons, clean thought process dropdown.

- [x] **Step 1: Check existing attachment buttons and input styles in `Chat.tsx`**

Examine lines 1045-1100 in `web/src/components/Chat.tsx`. Notice the emoji icons `📄` and `🖼️` in attachment buttons.

- [x] **Step 2: Update `Chat.tsx` input bar to Gemini/Qwen floating pill style**

1. Replace `📄` with `<FileText size={18} />` and `🖼️` with `<Image size={18} />` from `lucide-react`.
2. Wrap the chat form in `.chat-input-capsule` container:
   - Floating pill with soft rounded corners (`border-radius: 28px`), subtle shadow, clean background.
   - Attachment toggle button with sleek `+` icon (`Plus` size 18).
   - Auto-resizing textarea with transparent background and no harsh borders.
   - Circular submit button with `Send` / arrow-up icon (when active) or `Square` (stop when generating).
3. Ensure responsiveness across small and large viewports.

- [x] **Step 3: Run existing web tests**

Run: `cd web && npm test`
Expected: PASS for all tests.

- [x] **Step 4: Commit**

```bash
git add web/src/components/Chat.tsx web/src/app/globals.css
git commit -m "feat(ui): polish chat floating pill input and replace attachment emojis with Lucide icons"
```

---

### Task 5: End-to-End Build, Verification & Lint Check

**Files:**
- Verify: `web/`

- [x] **Step 1: Run full test suite**

Run: `cd web && npm test`
Expected: PASS on all test suites (`theme_tokens.test.ts`, `unified_settings.test.ts`, `sidebar_navigation.test.ts`, `smoke.test.ts`, `api_utils.test.ts`, `chat_utils.test.ts`).

- [x] **Step 2: Run Next.js production build**

Run: `cd web && npm run build`
Expected: `Compiled successfully`, zero TypeScript errors, zero hydration mismatches.

- [x] **Step 3: Verify browser rendering**

Check that:
1. Left sidebar renders slim with Lucide monochrome icons, `+ New Chat` pill button, and no colorful emojis.
2. Clicking the Settings gear icon opens `UnifiedSettingsModal` with all 8 tabs functional.
3. Switching between tabs in Settings displays the correct panel.
4. Chat input appears as a sleek floating capsule.
5. Light and Dark theme toggling works smoothly.

- [x] **Step 4: Final commit and plan completion**

```bash
git add .
git commit -m "chore(ui): complete Gemini/Qwen style UI redesign and verification"
```
