# Grok Bot UI Simplification & Canvas Tab Fix Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Overhaul Team Workspace UI in `agent-os` to eliminate visual clutter and adopt the clean, focused xAI Grok Bot aesthetic, fixing broken Canvas tabs and confusing delegation chips.

**Architecture:**
- Frontend: Normalize Tab schemas (`id` vs `tab_id`) and widget types in `AdaptiveWarRoomCanvas.tsx`, streamline `TeamRoom.tsx` by removing redundant domain badge, action chip button lookalikes, and cluttering control buttons.
- Backend: Deduplicate and normalize bot delegations in `chief_of_staff.py`.
- Tests: Add React component tests for tab switching in Vitest, and verify backend test suites.

**Tech Stack:** Next.js / React, TypeScript, Vanilla CSS (`globals.css`), Python (FastAPI/Pydantic), Vitest, Pytest.

## Global Constraints
- Do not introduce TailwindCSS; use clean Vanilla CSS and CSS custom properties (`var(--...)`).
- Preserve all existing API endpoints and payload backward-compatibility.
- All 21 existing web Vitest suites and Python crew tests must continue to pass.

---

### Task 1: Fix Canvas Tabs Interaction and Widget Type Mapping

**Files:**
- Modify: `web/src/components/crews/AdaptiveWarRoomCanvas.tsx`
- Create: `web/tests/adaptive_canvas_tabs.test.tsx`

**Interfaces:**
- `CanvasTabConfig`: Support both `id?: string` and `tab_id?: string`.
- Tab ID helper: `const getTabId = (tab: CanvasTabConfig): string => tab.id || tab.tab_id || '';`
- Widget type mapping: support `"redline"` as `"code_diff"`.

- [ ] **Step 1: Write unit test for tab switching and widget rendering**

Create `web/tests/adaptive_canvas_tabs.test.tsx` testing that:
1. When tabs have `id` (as returned by `/api/v1/crews/domains/...`), tabs render properly.
2. Clicking a tab updates `activeTabId` and switches the rendered widget.
3. Tab with `widget_type: "redline"` or `"code_diff"` maps correctly.

- [ ] **Step 2: Run test to verify it fails**

Run: `npm --prefix web test -- tests/adaptive_canvas_tabs.test.tsx --run`
Expected: FAIL (tab switching fails with `id`).

- [ ] **Step 3: Update `AdaptiveWarRoomCanvas.tsx`**

- Update `CanvasTabConfig` interface:
  ```ts
  export interface CanvasTabConfig {
    id?: string;
    tab_id?: string;
    label: string;
    widget_type: "spreadsheet" | "kanban" | "scorecard" | "rich_doc" | "code_diff" | "tasks" | "redline";
    artifact_key: string;
    icon?: string;
    description?: string;
  }
  ```
- Define `getTabId(tab: CanvasTabConfig)` helper.
- Update `setActiveTabId` initialization and click handlers to use `getTabId(tab)`.
- Support `redline` in `renderActiveWidget` by rendering `RedlineDiffViewerWidget`.
- Also update `renderTabIcon` to handle `redline` with GitCompare icon.

- [ ] **Step 4: Run test to verify it passes**

Run: `npm --prefix web test -- tests/adaptive_canvas_tabs.test.tsx --run`
Expected: PASS.

---

### Task 2: Deduplicate Delegations and Fix Double Prefix in Chat

**Files:**
- Modify: `src/agents/collaboration/chief_of_staff.py:230-245`
- Modify: `web/src/components/crews/TeamRoom.tsx:1670-1700`
- Test: `tests/test_chief_of_staff_goal_scoping.py`

**Interfaces:**
- `delegations`: List of string `@<bot_id>` with unique bot IDs.
- In `TeamRoom.tsx`: Render delegations as a subtle textual trace (`Phân công: @senior_developer, @qa_security_reviewer`) instead of button-like action chips.

- [ ] **Step 1: Update `chief_of_staff.py` to deduplicate delegations**

In `chief_of_staff.py`:
```python
# Deduplicate bot mentions
seen_bots = set()
delegations = []
for t in decomp.tasks:
    bot_name = t.assigned_bot.lstrip("@")
    if bot_name not in seen_bots:
        seen_bots.add(bot_name)
        delegations.append(f"@{bot_name}")
```

- [ ] **Step 2: Run backend tests to verify compatibility**

Run: `pytest tests/test_chief_of_staff_goal_scoping.py tests/test_structured_chief_of_staff.py`
Expected: PASS.

- [ ] **Step 3: Refactor delegation rendering in `TeamRoom.tsx`**

- Remove the fake button style (`tw-artifact-chip`) from bot delegations.
- Strip any duplicate `@` symbols (`del.replace(/^@+/, '')`).
- Render delegations as a clean inline status note:
  ```tsx
  {m.metadata?.delegations?.length > 0 && (
    <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.76rem', color: 'var(--text-secondary)', marginTop: '8px' }}>
      <Bot size={13} style={{ color: '#818cf8' }} />
      <span>Phân công: {m.metadata.delegations.map(d => `@${d.replace(/^@+/, '')}`).join(', ')}</span>
    </div>
  )}
  ```
- Keep output artifacts (e.g. `specs.md`, `diff.patch`) as clean clickable links to view them in Canvas.

---

### Task 3: Streamline Header & Clean Up Noise in `TeamRoom.tsx` (Grok Bot Aesthetic)

**Files:**
- Modify: `web/src/components/crews/TeamRoom.tsx`
- Modify: `web/src/app/globals.css` (clean up any obsolete utility styles if needed)

- [ ] **Step 1: Simplify Team Workspace Header**

- Remove the dangling static domain badge (`💻 Kỹ Thuật & Kiến Trúc`). If domain info is needed, display it as a subtle tooltip or subtitle under the Crew name.
- Simplify the right side of the header:
  - Clean Chief of Staff pill: `Alex (Hermes) • CoS`
  - Clean Bot roster pill: `3 Bots` (with popover on click)
  - Replace the flashing "A2A LIVE BUS" button with a sleek, subtle live indicator dot.
  - Remove unnecessary top search bar from the subheader.

- [ ] **Step 2: Remove Cluttering Chat Controls & Gợi ý**

- Remove the 4 bottom control buttons ("Tạm dừng", "Tiếp tục", "Đổi kiến trúc", "Thêm test suite") that clutter the input area.
- Streamline the quick suggestion chips into a minimalist horizontal pill bar above the input or inside the empty state.
- Keep the input box clean with auto-expanding textarea, mention indicator, and send button (Grok Bot prompt style).

- [ ] **Step 3: Verify with Web Tests and Build**

Run: `npm --prefix web test -- --run`
Run: `npm --prefix web run build` (or typecheck with `npx tsc --noEmit`)
Expected: All pass with no TypeScript or test errors.

---

### Task 4: End-to-End Visual Verification

**Files:**
- Review: `web/src/components/crews/TeamRoom.tsx`, `web/src/components/crews/AdaptiveWarRoomCanvas.tsx`

- [ ] **Step 1: Test switching between tabs in the Canvas**
- [ ] **Step 2: Verify chat messages render clean delegation status without `@@` and without button chips**
- [ ] **Step 3: Verify header and prompt bar are minimal, sleek, and intuitive**
