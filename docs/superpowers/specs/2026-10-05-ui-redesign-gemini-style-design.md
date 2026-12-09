# Design Specification: Agent-OS Minimalist UI Redesign (Gemini & Qwen Style)

- **Date:** 2026-10-05
- **Status:** Approved by User
- **Target Repository:** `agent-os` (`/Users/dmhoang/.gemini/antigravity/scratch/agent-os`)
- **Key Modules Affected:** `web/src/app/page.tsx`, `web/src/app/globals.css`, `web/src/components/settings/`

---

## 1. Executive Summary & Motivation

### Current Limitations
The current `agent-os` web interface suffers from visual clutter, inconsistent visual density, and fragmented information architecture:
1. **Emoji Clutter:** The left navigation relies on colorful, disparate emojis (`📋`, `⏰`, `⚡`, `🧠`, `🧩`, `🔐`, `🔌`, `💬`) rather than unified monochrome vector iconography.
2. **Sidebar Fragmentation:** The sidebar contains over 15 distinct navigation items divided into arbitrary sections (`CONFIGURATION`, `INTEGRATIONS`, `MONITORING`), forcing users to mentally scan technical infrastructure alongside core daily tasks.
3. **Scattered Configuration:** Settings are fragmented across 8 independent top-level views: *Settings (Email/Systemd), Models Manager, Skills Manager, Env & Secrets, MCP Servers, Channels Manager, System Monitor, and User Profile*.
4. **Chat Space Clutter:** The chat area and top header have dashed borders (`1px dashed`), heavyweight headers, and boxy input areas lacking modern breathing room.

### Redesign Goals (Inspired by Google Gemini & Qwen)
1. **Ultra-Clean Left Sidebar:** Slim, elegant sidebar with unified 1.5px monochrome stroke SVG icons, a smooth `+ New Chat` pill button, core operational workspace tabs, and a structured `Recents` conversation history with hover actions.
2. **Unified Settings Hub (`UnifiedSettingsModal`):** Consolidate all 8 administrative and configuration views into a modern macOS/ChatGPT/Gemini-style settings dialog with dedicated tabs.
3. **Airy, Elegant Chat Workspace:** Spacious, centered layout with breathing room, floating pill prompt bar (`floating capsule`), subtle thought-process accordion, and clean typography.
4. **No Breaking Changes:** Retain all backend integrations, API hooks, and component functionalities while elevating visual ergonomics.

---

## 2. Architecture & Information Architecture

### 2.1 Information Architecture Comparison

```
[Current Fragmented Architecture]
├── Top Header Tabs: Agents | Tài liệu (dashed) | 🏢 AI Company
├── Sidebar Items:
│   ├── Chat (console)
│   ├── 📋 Kanban Board
│   ├── ⏰ Cron Jobs
│   ├── ⚡ Workflows (DAG)
│   ├── 👤 Profiles
│   ├── 🧠 Memory
│   ├── 🗂️ History Archive
│   ├── 📊 Analytics
│   ├── [CONFIGURATION] ⚙️ Settings | 🧩 Skills | 🧠 Models | 🔐 Env | 👤 Profile
│   ├── [INTEGRATIONS]  🔌 MCP Servers | 💬 Channels
│   └── [MONITORING]    📊 System Monitor

                    ▼ RESTRUCTURED INTO ▼

[New Gemini/Qwen-Inspired Architecture]
├── Minimalist Left Sidebar
│   ├── Header: Logo (AgentOS spark icon) + Sidebar Toggle Button
│   ├── Primary Action: [+ New Chat] (Sleek pill button)
│   ├── Quick Search: [🔍 Search Chats / Workflows]
│   ├── Core Workspace Navigation:
│   │   ├── 💬 Chat
│   │   ├── 📋 Kanban Board
│   │   ├── ⚡ Workflows (DAG)
│   │   ├── 📄 Knowledge & Docs (Merged Hub)
│   │   └── 👥 AI Agents & Company Hub
│   ├── Recents (Collapsible timeline list: Today, Previous 7 Days)
│   └── Footer Bar:
│       ├── User Profile Badge (Avatar + Name)
│       └── ⚙️ Settings Trigger Button (Opens Unified Settings Hub)
│
└── ⚙️ Unified Settings Hub (Modal / Overlay)
    ├── General & Email (SMTP, IMAP, Systemd daemon, Network endpoints, Theme)
    ├── AI Models (Provider keys, custom endpoints, active model selector)
    ├── Skills & Plugins (Enable/disable skills, parameters)
    ├── MCP Servers (Model Context Protocol endpoints & tool servers)
    ├── Channels (Telegram, Discord, Slack, Webhook bridges)
    ├── Environment (.env secrets & runtime environment variables)
    ├── System Monitor (CPU, RAM, Background processes, Bridge status)
    └── User Profile (Profile metadata, preferences)
```

---

## 3. Component Design & Specifications

### 3.1 `UnifiedSettingsModal.tsx`
- **Location:** `web/src/components/settings/UnifiedSettingsModal.tsx`
- **Props:**
  ```typescript
  interface UnifiedSettingsModalProps {
    isOpen: boolean;
    onClose: () => void;
    initialTab?: 'general' | 'models' | 'skills' | 'mcp' | 'channels' | 'env' | 'system' | 'profile';
    theme: 'light' | 'dark';
    onToggleTheme: () => void;
  }
  ```
- **Layout:**
  - Responsive backdrop blur (`backdrop-filter: blur(8px)`, `background: rgba(0,0,0,0.4)`).
  - Center card: `max-width: 960px`, `height: 640px` (or 85vh), rounded corners (`border-radius: 16px`), subtle 1px border.
  - Left navigation list (width: 240px) with icons and active highlight indicator.
  - Right content pane (flex: 1, scrollable) dynamically hosting:
    - `SettingsGeneral` (Email SMTP/IMAP, Systemd daemon, Theme toggle, Bridge status)
    - `<ModelsManager />`
    - `<SkillsManager />`
    - `<McpManager />`
    - `<ChannelsManager />`
    - `<EnvManager />`
    - `<SystemMonitor />`
    - `<UserProfile />`

### 3.2 Refined Left Sidebar in `web/src/app/page.tsx`
- **Iconography:** Replace all emojis with crisp inline SVG icons:
  - Chat: Chat bubble outline
  - Kanban: Column grid outline
  - Workflows: Network / node graph outline
  - Documents & Knowledge: Book / document outline
  - AI Agents: Sparkle / users outline
  - Settings: Thin mechanical gear outline
- **Interactive States:**
  - Default: Color `var(--text-secondary)`, hover background `var(--hover-bg, #f3f4f6)`, font-weight 400.
  - Active: Background `var(--active-bg, #f0f4f9)`, color `var(--accent-color, #1a73e8)`, font-weight 600.
  - Sidebar collapse: Smooth transition between `260px` and `64px`.

### 3.3 Enhanced Floating Pill Input & Chat View
- Remove legacy dashed borders in the header.
- Centered chat thread container (`max-width: 840px`, margin: `0 auto`).
- Bottom input box styled as floating capsule:
  - Rounded pill shape (`border-radius: 28px`).
  - Subtle drop shadow (`box-shadow: 0 4px 24px rgba(0, 0, 0, 0.06)`).
  - Clear file upload icon (`+`), auto-resizing textarea, model indicator badge, and circular submit button.

---

## 4. Visual Tokens & CSS System (`globals.css`)

### Typography & Palette Updates:
```css
:root {
  --bg-color: #ffffff;
  --sidebar-bg: #f9fafb;
  --panel-bg: #ffffff;
  --border-color: #e5e7eb;
  --border-light: #f3f4f6;
  --text-primary: #111827;
  --text-secondary: #6b7280;
  --accent-color: #1a73e8;
  --accent-light: #e8f0fe;
  --hover-bg: #f3f4f6;
  --active-bg: #f0f4f9;
}

[data-theme='dark'] {
  --bg-color: #111418;
  --sidebar-bg: #181c20;
  --panel-bg: #1e2227;
  --border-color: #2e343b;
  --border-light: #22262c;
  --text-primary: #e6edf3;
  --text-secondary: #8b949e;
  --accent-color: #58a6ff;
  --accent-light: rgba(88, 166, 255, 0.15);
  --hover-bg: rgba(255, 255, 255, 0.05);
  --active-bg: rgba(88, 166, 255, 0.12);
}
```

---

## 5. Implementation Phases

1. **Phase 1: Design Tokens & CSS Cleanup**
   - Refine CSS variables in `globals.css` for lighter, crisper borders and modern typography.
   - Define styles for modal overlay, tabs, and pill buttons.
2. **Phase 2: Unified Settings Hub Creation**
   - Create `web/src/components/settings/UnifiedSettingsModal.tsx`.
   - Extract and embed existing configuration components (`ModelsManager`, `SkillsManager`, `EnvManager`, `McpManager`, `ChannelsManager`, `SystemMonitor`, `UserProfile`, and Email/Systemd controls).
3. **Phase 3: Sidebar & Layout Modernization**
   - Refactor `web/src/app/page.tsx` sidebar to clean SVG icons, remove clutter, organize into primary operational modules.
   - Add Settings trigger at the bottom of the sidebar.
   - Integrate `UnifiedSettingsModal`.
4. **Phase 4: Chat Area & Input Capsule Polish**
   - Streamline top header (remove dashed tabs, add model selector).
   - Polish chat floating input bar and session list items.
5. **Phase 5: Verification & Testing**
   - Run Next.js lint & build (`npm run build`).
   - Validate modal opening/closing, tab switching, and responsiveness.

---

## 6. Verification Criteria
- [ ] No emoji icons remain in the primary left navigation or settings tabs.
- [ ] Clicking Settings opens the unified dialog with all 8 configuration panels working seamlessly.
- [ ] Main chat flow, sessions creation/deletion, and model streaming remain fully functional.
- [ ] Both Light and Dark themes look crisp and well-balanced.
- [ ] Next.js compiles with zero build errors.
