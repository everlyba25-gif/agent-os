# Design Specification: Team Workspace Modern SaaS Redesign (Linear & Cursor Style)

**Date**: 2026-10-20  
**Status**: Approved  
**Topic**: Modern Redesign of Team Workspace UI (Agent-OS)  
**Style Paradigm**: Linear & Cursor Modern SaaS (Dark/Light Neutral Theme, High Contrast, Vector Icons, GitHub-style Code Diff)

---

## 1. Overview & Objectives

The "Team Workspace" is the collaborative multi-agent execution hub in Agent-OS where a human operator interacts with a Chief of Staff agent and specialist worker bots (Senior Developer, QA Engineer, Figma Bro, etc.) under the Grok Bot & Guaca paradigm.

The current interface suffered from:
- A redundant back button in the subheader.
- Bare and unstyled controls (raw emoji `👥 \/`, raw database ID `emp_projects_manager_01`, oversized green badge).
- An unpolished empty state with bare emojis and plain text.
- Basic, uninspired action chips and input controls.
- A raw, unformatted code diff box in the canvas pane without line numbers or syntax badges.

This design overhauls the frontend components (`web/src/components/crews/TeamRoom.tsx` and `web/src/components/crews/WarRoomCanvas.tsx`, along with `web/src/app/page.tsx`) to achieve a modern, premium SaaS aesthetic.

---

## 2. Component Design & Layout

### 2.1 Top Navigation & Header
- **Page Header**:
  - Displays cleanly as `Team Workspace` (without redundant paradigm suffix or clutter).
  - Keeps the top application back arrow (`ArrowLeft`) to return to the Console view.
- **TeamRoom Subheader**:
  - Remove the inner redundant `←` button.
  - **Crew Selector**: Styled as an interactive pill with a subtle border, Lucide `Users` icon, active crew name, and `ChevronDown`.
  - **Chief of Staff Identity Card**: Small rounded avatar badge with a gradient accent, displaying a human-readable title (`Project Manager (Hermes)`) instead of raw ID `emp_projects_manager_01`.
  - **A2A Bus Status Indicator**: Compact 11px badge with a glowing pulse green dot (`● A2A Active`).

### 2.2 Left Pane: Collaborative Stream & Steering
- **Empty State (Onboarding Hero)**:
  - Clean hero card with an elegant icon container (`Layers` or `Bot` + `Sparkles`).
  - Clear heading: *“Team Workspace sẵn sàng phối hợp”*.
  - Subtitle explaining the role of Chief of Staff and autonomous specialist bots.
  - **3 Quick-Start Action Cards** with hover lift effect:
    1. `📋 Tạo Spec Tính Năng`: Triggers prompt to Chief of Staff to draft interface contracts and specifications.
    2. `🔍 Review Kiến Trúc & Code`: Triggers Senior Dev & QA bot to analyze current diff.
    3. `🧪 Viết Bộ Test Tự Động`: Asks QA engineer to generate automated integration tests.
- **Message Stream**:
  - **User Messages**: Sleek rounded bubble aligned to the right, using accent or dark slate background with clear typography.
  - **Bot Messages**: Aligned to the left with distinctive circular role avatars:
    - Chief of Staff: Violet/Purple
    - Senior Dev: Blue
    - QA Engineer: Emerald Green
    - UI/Figma: Rose/Amber
  - **Action Approval Card**:
    - High-visibility interactive card with an amber/accent left border.
    - Title of the pending action, detailed reasoning/context.
    - Two clean action buttons: `✓ Phê duyệt (Approve)` (accent/emerald) and `✕ Từ chối (Reject)` (subtle muted red/gray).
- **Steering Actions Bar & Message Input**:
  - **Quick Steering Chips**: Lucide icons (`Pause`, `Play`, `Compass`, `TestTube`) with clean rounded pill styling and smooth hover states.
  - **Chat Input Card**:
    - Multi-line textarea with auto-resizing.
    - Mention helper popover or placeholder (`Nhập chỉ thị hoặc @mention bot...`).
    - Modern send button with keyboard shortcut indicator (`↵`).

### 2.3 Right Pane: Workspace Canvas (GitHub PR & VS Code Style)
- **Canvas Tab Navigation**:
  - Lucide vector icons replacing system emojis:
    - `<GitPullRequest size={15} /> Code Diff (.patch)`
    - `<FileCode size={15} /> Spec Sheet (specs.md)`
    - `<ShieldCheck size={15} /> QA & Security Audit`
    - `<GitBranch size={15} /> Git Workspace`
  - Subtle active tab indicator bar and hover transitions.
- **Tab 1: Code Diff Viewer**:
  - **Toolbar**:
    - File path breadcrumb (`workspaces/default/artifacts/diff.patch`).
    - GitHub-style diff statistics: `+X` in green pill, `-Y` in red pill.
    - Action buttons: Copy Diff (`Copy`), View Mode toggle, Expand full-screen.
  - **Diff Rendering**:
    - Clean dual-column line numbers (Old / New).
    - Added lines highlighted with soft green tint (`rgba(34, 197, 94, 0.12)`) and green `+` prefix.
    - Deleted lines highlighted with soft red tint (`rgba(239, 68, 68, 0.12)`) and red `-` prefix.
    - Monospace programming font (JetBrains Mono, Fira Code, Menlo, or system monospace).
- **Tab 2: Spec Sheet**:
  - Formatted technical markdown document with typography hierarchy (H1, H2, tables, interface blocks).
- **Tab 3: QA & Security Audit**:
  - KPI summary metric cards (Passed Tests, Security Flaws: 0, Peer Review: Validated, Circuit Breaker: Healthy).
- **Tab 4: Git Workspace**:
  - Branch indicator badge (`feature/checkout`), Git status table with clean state tags (`M`, `A`, `D`), and commit readiness.

---

## 3. Data Flow & State Management

- **TeamRoom Component**:
  - Connects to `/api/v1/crews`, `/api/v1/crews/{id}/messages`, and `/api/v1/crews/{id}/approvals`.
  - Sends user chat & steering commands via `POST /api/v1/crews/{id}/messages`.
  - Resolves approvals via `POST /api/v1/crews/{id}/approvals/{approval_id}/resolve`.
- **WarRoomCanvas Component**:
  - Receives `specsContent`, `diffContent`, `auditContent`, and `gitStatus` props.
  - Parses Unified Diff hunks to render line numbers and syntax highlighting cleanly.

---

## 4. Testing & Verification

1. **TypeScript Type Safety**:
   - `npx tsc --noEmit` must pass with 0 errors.
2. **Next.js Production Build**:
   - `npm run build` must succeed without warnings or SSR breakage.
3. **UI Visual Checks**:
   - Verify that double back buttons are eliminated.
   - Verify that Chief of Staff display name is friendly and styled.
   - Verify that Diff viewer renders line numbers and diff colors properly.
   - Verify that empty state quick action cards submit prompts into the input stream seamlessly.
