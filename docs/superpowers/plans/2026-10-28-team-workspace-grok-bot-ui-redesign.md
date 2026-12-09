# Universal Team Workspace Grok Bot UI Redesign & Dynamic Squad Assembly Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Overhaul the Team Workspace UI in `agent-os` web frontend to adopt a clean, minimalist Grok Bot SaaS aesthetic across all 5 enterprise domains (Finance, HR, Sales, Writing, Software), eliminate layout clutter, replace broken Tailwind classes with native Vanilla CSS in the Right Canvas, and empower users with Dynamic Squad Assembly (add/remove agents on-the-fly to meet changing goals).

**Architecture:** 
1. Backend: Implement `DELETE /api/v1/crews/{crew_id}/members/{member_id}` and `remove_crew_member` in `crew_repo.py` & `crews_router.py`.
2. Design Tokens: Build a comprehensive Vanilla CSS design system in `web/src/app/globals.css` using CSS custom properties (`var(--panel-bg)`, `var(--border-color)`, `var(--text-primary)`, etc.).
3. Unified Header & Dynamic Squad Assembly: Refactor `TeamRoom.tsx` into a single-level Grok Studio header with breadcrumb, domain badge, active bot counter, and a Dynamic Squad Assembly popover/modal to add/remove specialists.
4. Streamlined Multi-Agent Chat Stream: Clean message cards, role avatar colors, inline delegation traces, domain-adaptive prompt chips, and interactive action approvals.
5. Canvas & Multi-Domain Widgets: Migrate `AdaptiveWarRoomCanvas.tsx` and all 5 widgets (`RedlineDiffViewerWidget`, `RichDocEditorWidget`, `SpreadsheetGridWidget`, `PipelineKanbanWidget`, `ScorecardMatrixWidget`) to native CSS classes for flawless rendering in both Light and Dark themes.

**Tech Stack:** Next.js 16, React 19, Vanilla CSS (CSS Variables in `globals.css`), FastAPI (Python), SQLite, Lucide React icons, ReactMarkdown, RemarkGFM.

## Global Constraints

- **No Tailwind CSS**: The repository does not compile Tailwind CSS; all styling must use Vanilla CSS with classes defined in `web/src/app/globals.css` or clean inline styles leveraging CSS variables.
- **Support All 5 Domains**: Must dynamically adapt to `FINANCE_ACCOUNTING`, `HR_RECRUITMENT`, `SALES_OUTBOUND`, `WRITING_STUDIO`, and `SOFTWARE_ENGINEERING`.
- **Theme Compatibility**: Must look crisp and legible in both Light mode (`:root`) and Dark mode (`[data-theme='dark']`).
- **Dynamic Squad Assembly**: Allow adding specialist bots from bot catalog and removing them on-the-fly with live A2A chat updates.
- **TypeScript Strictness**: `npx tsc --noEmit` must pass with 0 errors.

---

### Task 1: Backend Dynamic Squad Assembly API (`crew_repo.py` & `crews_router.py`)

**Files:**
- Modify: `src/repositories/crew_repo.py:155-166`
- Modify: `src/api/crews_router.py:133-146`
- Test: `tests/repositories/test_crew_repo.py`

**Interfaces:**
- Produces:
  - `CrewRepo.remove_crew_member(crew_id: str, member_id: str) -> bool`
  - `DELETE /api/v1/crews/{crew_id}/members/{member_id}`

- [x] **Step 1: Write test for removing crew member**
- [x] **Step 2: Implement `remove_crew_member` in `crew_repo.py` and `crews_router.py`**
- [x] **Step 3: Run pytest and verify pass (`tests/repositories/test_crew_repo.py` - 100% PASSED)**
- [x] **Step 4: Commit Task 1 (`commit 3875f5c7f`)**

---

### Task 2: Design System CSS Foundations (`globals.css`)

**Files:**
- Modify: `web/src/app/globals.css`

**Interfaces:**
- Produces: CSS class suite `.tw-*` (Team Workspace tokens: `.tw-unified-header`, `.tw-breadcrumb-pill`, `.tw-domain-badge`, `.tw-goal-pill`, `.tw-pulse-dot`, `.tw-canvas-container`, `.tw-canvas-tabs-header`, `.tw-tab-item`, `.tw-canvas-body`, `.tw-diff-card`, `.tw-diff-header`, `.tw-diff-content`, `.tw-diff-line`, `.tw-doc-container`, `.tw-doc-toolbar`, `.tw-doc-content`, `.tw-spreadsheet-container`, `.tw-grid-table`, `.tw-kanban-board`, `.tw-kanban-col`, `.tw-kanban-card`, `.tw-command-bar`, `.tw-input-textarea`, `.tw-prompt-chips-container`, `.tw-prompt-chip`, `.tw-approval-card`, `.tw-roster-modal`).

- [x] **Step 1: Add Team Workspace Design Tokens to `web/src/app/globals.css`**
- [x] **Step 2: Verify CSS builds and passes lint**
- [x] **Step 3: Commit Task 2 (`commit 8ea28e0`)**

---

### Task 3: Unified Navigation Header & Dynamic Squad Assembly Modal (`TeamRoom.tsx`)

**Files:**
- Modify: `web/src/components/crews/TeamRoom.tsx`

**Interfaces:**
- Consumes: `crews`, `activeCrew`, `domainType`, `goals`, `activeGoalId`, `crewMembers`.
- Produces: Single unified `.tw-unified-header` removing the second back button, breadcrumb with crew popover, domain category badge, interactive goal pill, CoS card, and a dynamic Squad Assembly Manager modal allowing add/remove agents with immediate state sync.

- [x] **Step 1: Consolidate header and eliminate double back buttons**
- [x] **Step 2: Implement Dynamic Squad Assembly popover/modal with Add Agent & Remove Agent actions**
- [x] **Step 3: Test TypeScript build with `npx tsc --noEmit` (0 errors)**
- [x] **Step 4: Commit Task 3 (`commit c17cf79`)**

---

### Task 4: Streamline Multi-Agent Chat Stream & Floating Command Bar (`TeamRoom.tsx`)

**Files:**
- Modify: `web/src/components/crews/TeamRoom.tsx`
- Create: `web/src/components/crews/PromptChipsBar.tsx`

**Interfaces:**
- Consumes: `messages`, `approvals`, `inputText`, `sending`, active domain prompt chips.
- Produces: Clean message cards with role avatar colors, collapsible delegation traces, interactive artifact chips switching right canvas tabs, Action Approval cards, and horizontal prompt chips.

- [x] **Step 1: Refactor message cards & delegation traces with `.tw-delegation-trace` and `.tw-artifact-chip`**
- [x] **Step 2: Streamline Command Bar & Domain Prompt Chips via `PromptChipsBar.tsx`**
- [x] **Step 3: Test and commit Task 4 (`commit c17cf79`)**

---

### Task 5: Overhaul Adaptive War Room Canvas & Segmented Tabs (`AdaptiveWarRoomCanvas.tsx`)

**Files:**
- Modify: `web/src/components/crews/AdaptiveWarRoomCanvas.tsx`

**Interfaces:**
- Consumes: `crewId`, `goalId`, `domainType`, `refreshTrigger`, `isExpanded`.
- Produces: Native Vanilla CSS `.tw-canvas-container`, segmented tabs header with Lucide vector icons, dynamic tab switching, and artifact refresh.

- [x] **Step 1: Replace Tailwind classes with `.tw-canvas-*` classes**
- [x] **Step 2: Test and commit Task 5 (`commit 88f16bf`)**

---

### Task 6: Refactor Code Diff & Rich Doc Widgets (`RedlineDiffViewerWidget.tsx` & `RichDocEditorWidget.tsx`)

**Files:**
- Modify: `web/src/components/crews/widgets/RedlineDiffViewerWidget.tsx`
- Modify: `web/src/components/crews/widgets/RichDocEditorWidget.tsx`

**Interfaces:**
- Consumes: Unified diff text (patch) or Markdown content.
- Produces: Dual line-number gutter GitHub PR-style diff viewer and formatted Markdown editor without Tailwind dependencies.

- [x] **Step 1: Rewrite `RedlineDiffViewerWidget.tsx` with dual line numbers & syntax highlights**
- [x] **Step 2: Rewrite `RichDocEditorWidget.tsx` with clean Vanilla CSS layout**
- [x] **Step 3: Test and commit Task 6 (`commit d72879b`)**

---

### Task 7: Refactor Multi-Domain Widgets: Spreadsheet, Kanban, Scorecard (`SpreadsheetGridWidget.tsx`, `PipelineKanbanWidget.tsx`, `ScorecardMatrixWidget.tsx`)

**Files:**
- Modify: `web/src/components/crews/widgets/SpreadsheetGridWidget.tsx`
- Modify: `web/src/components/crews/widgets/PipelineKanbanWidget.tsx`
- Modify: `web/src/components/crews/widgets/ScorecardMatrixWidget.tsx`
- Create: `web/src/components/crews/widgets/index.ts`

**Interfaces:**
- Consumes: CSV data, Kanban stages/cards JSON, Scorecard matrix JSON.
- Produces: Pure Vanilla CSS widgets for Finance, HR, and Sales domains.

- [x] **Step 1: Rewrite `SpreadsheetGridWidget.tsx`**
- [x] **Step 2: Rewrite `PipelineKanbanWidget.tsx`**
- [x] **Step 3: Rewrite `ScorecardMatrixWidget.tsx`**
- [x] **Step 4: Test and commit Task 7 (`commits e4f6fdc, d47b6e3`)**

---

### Task 8: End-to-End Build & Visual Verification

**Files:**
- Verify: `web/` and `src/`

- [x] **Step 1: Run pytest backend test suite (`pytest tests/repositories/test_crew_repo.py -v` -> 100% PASSED)**
- [x] **Step 2: Run `npx tsc --noEmit` in `web/` (0 errors)**
- [x] **Step 3: Run `npm run build` in `web/` (Next.js Turbopack production build succeeded)**
- [x] **Step 4: Commit all changes and verify final UI**
