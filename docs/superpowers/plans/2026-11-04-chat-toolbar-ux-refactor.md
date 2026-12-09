# Chat Toolbar UX Refactor (Architecture & Role-Based Action Bar) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Refactor the Chat workspace toolbar according to Senior Architect recommendations: role-gate the Sandbox button for technical agents only, move Continuous Learning to proper management contexts (Skills Manager & More dropdown), and streamline Voice Call into an intuitive button at the chat input bar.

**Architecture:** Implement role-detection logic (`isTechnicalAgent`) in `Chat.tsx` based on agent name, department, role title, and tool capabilities. Replace the prominent header buttons (`Gọi thoại`, `Sandbox`, `Learning`) with context-aware actions: `Sandbox` only appears for technical personas, `Gọi thoại` moves to a sleek input-bar button, and a clean "More Options" (`...`) menu houses secondary actions including `Continuous Learning` and profile settings. Also expose Continuous Learning proposals in `SkillsManager.tsx`.

**Tech Stack:** React 18, Next.js, TypeScript, Vitest, Lucide React (`Phone`, `MoreHorizontal`, `Sparkles`, `Settings`, `Brain`, `Terminal`).

## Global Constraints
- Preserve all existing functionality and modal flows (`TakeoverModal`, `LearningSkillsModal`, `CallViewModal`, `LivingCanvas`).
- Do not break existing vitest suites in `web/tests/`.
- Ensure clean dark/light mode compatibility using CSS variables (`var(--border-color)`, `var(--text-secondary)`, `var(--accent-color)`).
- Ensure dropdown menus handle click-outside properly.

---

### Task 1: Write Unit Test for Role-Based Detection and Toolbar Structure

**Files:**
- Create: `web/tests/chat_toolbar_refactor.test.ts`

**Interfaces:**
- Consumes: `isTechnicalAgent` helper logic and `Chat.tsx` layout structure.
- Produces: Test suite validating role-based gating and UI placement.

- [ ] **Step 1: Write the failing test**
Create `web/tests/chat_toolbar_refactor.test.ts` testing:
1. `isTechnicalAgent` returns false for `Book-Writer`, `Creative Writer`, `Marketing Lead`, `Sales Rep`.
2. `isTechnicalAgent` returns true for `emp_developer`, `Fullstack Engineer`, `DevOps Specialist`, `QA Reviewer`.
3. `Chat.tsx` contains `isTechnicalAgent` check, input bar voice button, and more options menu.

- [ ] **Step 2: Run test to confirm failure**
Run `cd web && npx vitest run tests/chat_toolbar_refactor.test.ts` to verify it fails before implementation.

---

### Task 2: Implement Role-Based Toolbar and Streamlined Voice in `Chat.tsx`

**Files:**
- Modify: `web/src/components/Chat.tsx`

**Interfaces:**
- Consumes: `activeProfileName`, `profileList`, `handleStartVoiceCall`, `setIsTakeoverModalOpen`, `setIsLearningModalOpen`.
- Produces: Clean, contextual header and intuitive input-bar voice trigger.

- [ ] **Step 1: Add `isTechnicalAgent` memoized check**
Analyze `activeProfileName` and the matching profile in `profileList`. Return true if the agent is in engineering/tech/devops/qa or has developer tools; return false for creative/business/writing agents like `Book-Writer`.

- [ ] **Step 2: Refactor header toolbar**
1. Remove the static `[📞 Gọi thoại]` header button.
2. Conditionally render `[🎮 Sandbox]` only when `isTechnicalAgent` is true.
3. Remove the static `[🧠 Learning]` header button.
4. Keep `[✨ Canvas]` as the primary creation workspace button.
5. Add a "More Options" (`...` - `MoreHorizontal`) dropdown menu with click-outside listener:
   - `🧠 Đề xuất Kỹ năng tự học (Continuous Learning)`
   - When not `isTechnicalAgent`: `🎮 Môi trường Sandbox & Can thiệp`
   - `📞 Gọi thoại thời gian thực (WebRTC)`
   - `⚙️ Cài đặt Agent Profiles`

- [ ] **Step 3: Add streamlined voice button to Chat Input Bar**
In the input box bottom toolbar, add a clean circular button with `Phone` (or `Mic`) icon next to the send/stop button. It triggers `handleStartVoiceCall()` with tooltip "Gọi thoại thời gian thực với Agent".

- [ ] **Step 4: Run test to verify passes**
Run `cd web && npx vitest run tests/chat_toolbar_refactor.test.ts`.

---

### Task 3: Expose Continuous Learning Proposals in `SkillsManager.tsx`

**Files:**
- Modify: `web/src/components/SkillsManager.tsx`

**Interfaces:**
- Consumes: `LearningSkillsModal` component.
- Produces: Button in Skills Manager toolbar to open and review AI Continuous Learning proposals.

- [ ] **Step 1: Import `LearningSkillsModal` into `SkillsManager.tsx`**
Add state `isLearningModalOpen` in `SkillsManager.tsx`.

- [ ] **Step 2: Add trigger button in SkillsManager header**
Add a button "🧠 Đề xuất Tự học (Continuous Learning)" next to the Drafted / Installed skills view, allowing admins and engineers to review AI-generated skill proposals in their natural administrative home.

- [ ] **Step 3: Run web tests**
Run `cd web && npm test` to ensure all tests pass cleanly.

