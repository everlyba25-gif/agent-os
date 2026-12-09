# Team Workspace Modern Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Overhaul the Team Workspace UI to a modern SaaS (Linear & Cursor / GitHub PR) aesthetic with vector icons, onboarding hero cards, rich code diff with line numbers, and clean subheaders without redundant buttons.

**Architecture:** Refactor `TeamRoom.tsx` (left pane stream, Chief of Staff identity, approval cards, input bar) and `WarRoomCanvas.tsx` (right pane tabs, GitHub-style diff viewer, KPI audit cards, git explorer). Ensure strict alignment with Next.js Turbopack and existing Tailwind/CSS variable theme tokens.

**Tech Stack:** React 19, Next.js 16 (App Router), Lucide React vector icons, CSS variables / Vanilla CSS.

## Global Constraints

- Header title must remain cleanly as `Team Workspace` without redundant suffixes.
- Do not duplicate back buttons (the top application bar already provides a back navigation button).
- Maintain all existing API endpoints (`/api/v1/crews`, `/api/v1/crews/{id}/messages`, `/api/v1/crews/{id}/approvals/{id}/resolve`).
- TypeScript compile (`npx tsc --noEmit`) and Next.js build (`npm run build`) must pass with 0 errors.

---

### Task 1: Redesign `TeamRoom.tsx` Left Collaborative Stream Pane

**Files:**
- Modify: `web/src/components/crews/TeamRoom.tsx`
- Test: `web/tests/team_workspace_ui.test.ts` (or `npx tsc --noEmit`)

**Interfaces:**
- Consumes: `Crew`, `CrewMessage`, `ActionApproval` types, `getApiUrl` utility.
- Produces: Polished subheader (crew selector pill, Chief of Staff avatar & friendly name, compact pulse A2A badge), Welcome Hero onboarding card with 3 clickable quick starters, styled message list with role-colored avatars, Linear-style Action Approval Card, and sleek input area with Lucide steering chips.

- [ ] **Step 1: Write test or verification check for TeamRoom UI structure**

Create or update test file verifying key elements exist:
- Removal of inner redundant back button when onBack is passed or handled gracefully.
- Chief of Staff display name helper (`Project Manager` instead of raw ID).
- Welcome Hero onboarding cards (`Tạo Spec Tính Năng`, `Review Kiến Trúc & Code`, `Viết Bộ Test Tự Động`).

- [ ] **Step 2: Update subheader and identity badges in `TeamRoom.tsx`**

Replace lines 185-234:
- Remove inner `←` back button.
- Wrap crew selector in an interactive pill with `<Users size={15} />` and `<ChevronDown size={13} />`.
- Replace raw `emp_projects_manager_01` with an avatar circle (violet gradient) and friendly name `Project Director (Hermes)`.
- Replace bulky green pill with a sleek 11px badge with a glowing pulse dot: `<span className="pulse-dot" /> A2A Active`.

- [ ] **Step 3: Replace bare empty state with Welcome Hero Onboarding Card**

Replace lines 240-249:
- Card with subtle glassmorphic or panel background and border.
- Header: Icon container (`<Bot size={20} />` or `<Sparkles size={20} />`) + title *"Team Workspace sẵn sàng phối hợp"*.
- Subtitle: *"Chief of Staff điều phối các bot chuyên gia (Senior Dev, QA, Figma Bro) cùng thực thi và phản hồi trên Canvas thời gian thực."*
- 3 Interactive Quick Starters:
  1. `📋 Tạo Spec Tính Năng`: Prefills and sends *"@chief_of_staff Hãy phân tích yêu cầu và chỉ đạo Senior Developer soạn thảo Technical Spec Sheet (specs.md)."*
  2. `🔍 Review Kiến Trúc & Code`: Prefills and sends *"@chief_of_staff Hãy yêu cầu QA Bot và Senior Dev audit diff hiện tại và báo cáo kiểm thử."*
  3. `🧪 Viết Bộ Test Tự Động`: Prefills and sends *"@chief_of_staff Chỉ định QA Engineer tạo thêm test suites cho các luồng thanh toán và xác thực."*

- [ ] **Step 4: Polish Action Approval Card and Steering Input Bar**

- Action Approval Card: Add amber/emerald accent border, clear action summary, and high-contrast `✓ Phê duyệt` and `✕ Từ chối` buttons.
- Steering Chips: Lucide icons (`<Pause size={12} />`, `<Play size={12} />`, `<Compass size={12} />`, `<TestTube size={12} />`) with subtle rounded borders and hover transitions.
- Chat Input: Multi-line textarea with auto-focus, subtle border focus ring, placeholder *"Nhập chỉ thị điều phối hoặc @mention bot..."*, and send button with shortcut hint `↵`.

- [ ] **Step 5: Verify TypeScript compilation**

Run: `cd web && npx tsc --noEmit`  
Expected: 0 errors.

- [ ] **Step 6: Commit Task 1 changes**

```bash
git add web/src/components/crews/TeamRoom.tsx
git commit -m "feat(ui): redesign TeamRoom left collaborative stream with Linear/Cursor aesthetics"
```

---

### Task 2: Redesign `WarRoomCanvas.tsx` Right Workspace Canvas Pane

**Files:**
- Modify: `web/src/components/crews/WarRoomCanvas.tsx`
- Test: `cd web && npx tsc --noEmit`

**Interfaces:**
- Consumes: `WarRoomCanvasProps` (`crewId`, `specsContent`, `diffContent`, `auditContent`, `gitStatus`).
- Produces: Vector tab bar (Lucide icons), GitHub PR-style Diff Viewer with line numbers and diff coloring, clean Spec Sheet viewer, KPI Dashboard Audit report, and Git workspace status explorer.

- [ ] **Step 1: Replace tab bar emojis with Lucide vector icons**

Replace lines 38-57 with:
- `<GitPullRequest size={14} /> Code Diff`
- `<FileCode size={14} /> Spec Sheet`
- `<ShieldCheck size={14} /> QA & Security`
- `<GitBranch size={14} /> Git Workspace`
Style with subtle active bottom border or pill indicator, neutral secondary color for inactive tabs.

- [ ] **Step 2: Build GitHub PR-style Code Diff viewer with Line Numbers**

Create a diff parser and renderer inside `WarRoomCanvas.tsx`:
- Parse unified diff lines (`@@ -x,y +a,b @@`, `+`, `-`, ` `).
- Calculate and render two line number columns: Old Line Number and New Line Number.
- Style lines:
  - Header lines (`---`, `+++`, `@@`): Slate blue/gray background with monospace text.
  - Added lines (`+`): Background `rgba(34, 197, 94, 0.12)`, text `#22c55e`, green `+` prefix.
  - Deleted lines (`-`): Background `rgba(239, 68, 68, 0.12)`, text `#ef4444`, red `-` prefix.
  - Normal lines (` `): Neutral text.
- Top toolbar:
  - File path badge: `workspaces/default/artifacts/diff.patch`.
  - Additions/Deletions counters: `+6` (green chip), `-1` (red chip).
  - Copy button with copy feedback tooltip.

- [ ] **Step 3: Polish Spec Sheet, QA Audit, and Git Workspace tabs**

- **Spec Sheet**: Styled markdown preview container with border, code block background, clean typography.
- **QA & Security Audit**: 4 KPI summary cards at top (Total Tests, Passed, Vulnerabilities: 0, Peer Review: Validated) + formatted audit report body.
- **Git Workspace**: Current branch badge (`gitStatus.branch`), Clean status indicator, and table of modified/untracked files with Git status badges (`M`, `A`, `D`).

- [ ] **Step 4: Verify TypeScript compilation**

Run: `cd web && npx tsc --noEmit`  
Expected: 0 errors.

- [ ] **Step 5: Commit Task 2 changes**

```bash
git add web/src/components/crews/WarRoomCanvas.tsx
git commit -m "feat(ui): redesign WarRoomCanvas with GitHub PR diff viewer and KPI audit cards"
```

---

### Task 3: Full Build Verification, Service Restart & Live E2E Check

**Files:**
- Modify: `web/src/app/page.tsx` (if any final styling adjustments needed)
- Submodule & Root commits

- [ ] **Step 1: Run full production build**

Run: `cd web && npm run build`  
Expected: Production build succeeds with all routes valid.

- [ ] **Step 2: Restart Agent-OS services**

Run: `./agent-os restart`  
Expected: Backend on 127.0.0.1:8050 and Web on localhost:5020 start successfully.

- [ ] **Step 3: Verify HTTP 200 and visual state**

Run: `curl -s -I http://localhost:5020`  
Check that both left stream and right canvas render cleanly.

- [ ] **Step 4: Commit root repository update**

```bash
git add web
git commit -m "chore: update web submodule with modern Team Workspace redesign"
```
