# Hybrid File and Folder Path Picker Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement a hybrid file and folder path picker that combines the native operating system dialog (macOS Finder via AppleScript) with the in-app Workspace Browser modal, including automatic environment detection (Docker/Remote vs Local) and configuration overrides.

**Architecture:**
- **Backend:** `GET /api/workspace/capabilities` detects Docker / headless environment vs local GUI and respects `AGENT_OS_FILE_PICKER_MODE`. `POST /api/workspace/native-picker` invokes `osascript` on macOS and returns the selected path or cancellation state.
- **Frontend:** `FilePickerInput.tsx` queries capabilities on mount. On local GUI machines, it renders a dual-button interface (`📁 Finder` + `📂 Workspace`). In Docker or remote mode, it renders a single `📂 Duyệt Workspace` button opening `FileFolderBrowserModal`.

**Tech Stack:** Python 3.9+ (FastAPI), React 18, TypeScript, AppleScript (`osascript`).

---

### Task 1: Environment Variable & Capabilities Detection

**Files:**
- Modify: `.env`
- Modify: `src/api/workspace_router.py`
- Test: `tests/test_workspace_api.py`

- [ ] **Step 1: Update `.env` with `AGENT_OS_FILE_PICKER_MODE=auto`**
- [ ] **Step 2: Implement `GET /api/workspace/capabilities` in `workspace_router.py`**
  - Check container status (`/.dockerenv`, `DOCKER_CONTAINER=true`).
  - Check GUI availability (macOS `sys.platform == 'darwin'`, `osascript`).
  - Read `AGENT_OS_FILE_PICKER_MODE` env var (`auto`, `native`, `workspace`).
  - Return `{ native_picker_supported, platform, is_container, picker_mode, resolved_mode }`.

---

### Task 2: Native Picker Endpoint

**Files:**
- Modify: `src/api/workspace_router.py`
- Test: `tests/test_workspace_api.py`

- [ ] **Step 1: Implement `POST /api/workspace/native-picker`**
  - Accept `{ mode: "file" | "folder", initial_path?: str, prompt?: str }`.
  - Validate native picker capability.
  - Execute `osascript` on macOS with appropriate choose file/folder command.
  - Handle user cancellation gracefully (return `{ canceled: true, path: null }`).
  - Resolve relative path if inside workspace root.
  - Enforce 120s timeout.

---

### Task 3: Backend Unit Tests

**Files:**
- Modify: `tests/test_workspace_api.py`

- [ ] **Step 1: Add tests for capabilities endpoint**
  - Test default auto-detection response.
  - Test `AGENT_OS_FILE_PICKER_MODE=workspace` override.
- [ ] **Step 2: Add tests for native-picker endpoint**
  - Test validation when native picker is disabled.
  - Test cancellation handling with mock/subprocess.
- [ ] **Step 3: Run pytest**
  - Run `./venv/bin/pytest tests/test_workspace_api.py -v`

---

### Task 4: Frontend Dual-Button UI in `FilePickerInput.tsx`

**Files:**
- Modify: `web/src/components/common/FilePickerInput.tsx`

- [ ] **Step 1: Query capabilities in `FilePickerInput`**
  - Fetch `/api/workspace/capabilities` on component mount or cache globally.
  - Track `isNativeSupported` and `isLoadingNative` states.
- [ ] **Step 2: Update rendering logic**
  - If `isNativeSupported === true`:
    - Render text input.
    - Render Primary Button `📁 Finder` (shows spinner `Đang mở...` when awaiting dialog).
    - Render Secondary Button `📂 Workspace` (opens `FileFolderBrowserModal`).
  - If `isNativeSupported === false`:
    - Render text input.
    - Render Single Button `📂 Duyệt Workspace` (opens `FileFolderBrowserModal`).
- [ ] **Step 3: Verify TypeScript & build**
  - Run `npm --prefix web run build`

---

### Task 5: End-to-End Verification

- [ ] **Step 1: Run complete test suite**
- [ ] **Step 2: Verify production build**
