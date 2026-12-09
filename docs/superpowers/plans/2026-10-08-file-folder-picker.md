# File and Folder Path Picker Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Provide an intuitive file and folder path picker in the Agent OS web UI that directly browses and selects paths on the system without unnecessary file uploads, while maintaining an optional upload fallback.

**Architecture:** A FastAPI backend endpoint (`GET /api/workspace/fs`) lists files/directories securely within the project repository with path-traversal safeguards. A reusable React component (`FilePickerInput` & `FileFolderBrowserModal`) provides an interactive dialog with breadcrumb navigation and path-only selection, seamlessly integrated into `Workflows.tsx`'s variable modal.

**Tech Stack:** Python 3.9+ (FastAPI), React 18, TypeScript, Vanilla CSS (matching Agent OS dark glassmorphic theme).

## Global Constraints
- Path-only selection as the default: no network file uploads unless explicitly requested.
- Path traversal protection: requests outside the project root must return 403 Forbidden.
- Sensitive files/directories must be excluded: `.git`, `venv`, `.env*`, `__pycache__`, `node_modules`.
- Preserve existing manual typing capability in inputs.

---

### Task 1: Backend Workspace Filesystem API

**Files:**
- Create: `src/api/workspace_router.py`
- Modify: `src/api/main.py`
- Test: `tests/test_workspace_api.py`

**Interfaces:**
- Produces: `GET /api/workspace/fs`, `POST /api/workspace/upload`
- Request query: `path: str = "temp"`, `mode: str = "all"`, `extensions: str = ""`
- Response: `{"current_path": str, "parent_path": str, "items": [{"name": str, "path": str, "is_dir": bool, "size": int, "extension": str, "modified_at": str}]}`

- [ ] **Step 1: Write failing test for workspace API**

Create `tests/test_workspace_api.py` testing directory listing, path-traversal protection, and hidden file exclusions:

```python
import pytest
from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)

def test_workspace_fs_list_temp():
    res = client.get("/api/workspace/fs?path=temp")
    assert res.status_code == 200
    data = res.json()
    assert "current_path" in data
    assert "items" in data
    assert isinstance(data["items"], list)

def test_workspace_fs_traversal_blocked():
    res = client.get("/api/workspace/fs?path=../../etc")
    assert res.status_code == 403
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_workspace_api.py -v`
Expected: FAIL with 404 Not Found (endpoint not yet mounted).

- [ ] **Step 3: Implement workspace_router.py and register in src/api/main.py**

Create `src/api/workspace_router.py` with path sanitization, traversal checking, and folder/file listing. Register `app.include_router(workspace_router)` in `src/api/main.py`.

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_workspace_api.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/api/workspace_router.py src/api/main.py tests/test_workspace_api.py
git commit -m "feat: add secure workspace filesystem browser api"
```

---

### Task 2: Frontend FileFolderBrowserModal & FilePickerInput Components

**Files:**
- Create: `web/src/components/common/FileFolderBrowserModal.tsx`
- Create: `web/src/components/common/FilePickerInput.tsx`

**Interfaces:**
- `FileFolderBrowserModal`:
  - Props: `isOpen: boolean`, `onClose: () => void`, `onSelect: (path: string) => void`, `initialPath?: string`, `mode?: 'file' | 'folder' | 'both'`, `extensions?: string[]`, `allowUpload?: boolean`
- `FilePickerInput`:
  - Props: `value: string`, `onChange: (val: string) => void`, `placeholder?: string`, `mode?: 'file' | 'folder' | 'both'`, `allowUpload?: boolean`

- [ ] **Step 1: Create FileFolderBrowserModal.tsx**

Implement directory navigation with breadcrumbs, quick filtering, file/folder selection buttons, and optional upload tab.

- [ ] **Step 2: Create FilePickerInput.tsx**

Implement text input with integrated `📁 Duyệt...` button triggering `FileFolderBrowserModal`.

- [ ] **Step 3: Run TypeScript / build verification**

Run: `npm --prefix web run build`
Expected: Build succeeds with no syntax or type errors.

- [ ] **Step 4: Commit**

```bash
git add web/src/components/common/FileFolderBrowserModal.tsx web/src/components/common/FilePickerInput.tsx
git commit -m "feat: add reusable FilePickerInput and FileFolderBrowserModal components"
```

---

### Task 3: Integrate FilePickerInput into Workflow Run Modal

**Files:**
- Modify: `web/src/components/Workflows.tsx:1420-1435`

**Interfaces:**
- Consumes: `<FilePickerInput />` from `web/src/components/common/FilePickerInput`
- Condition: Variable name matches `/file|path|folder|dir|source|document/i`

- [ ] **Step 1: Import and render FilePickerInput in Workflows.tsx**

Detect variable type:
- If variable matches folder (`/folder|dir/i`): `mode="folder"`.
- If variable matches file (`/file|path|source|document/i`): `mode="file"`.
- Default: `allowUpload={false}` for direct path-only selection.

- [ ] **Step 2: Run frontend build verification**

Run: `npm --prefix web run build`
Expected: PASS.

- [ ] **Step 3: Commit**

```bash
git add web/src/components/Workflows.tsx
git commit -m "feat: integrate FilePickerInput into workflow run modal"
```

---

### Task 4: End-to-End Verification

**Files:**
- Test: `tests/test_workspace_api.py`
- Manual workflow check: verify `tts-file-reader-workflow` modal renders file browser.

- [ ] **Step 1: Run complete test suite for backend workspace API**

Run: `./venv/bin/pytest tests/test_workspace_api.py -v`
Expected: 100% PASS.

- [ ] **Step 2: Verify frontend builds cleanly**

Run: `npm --prefix web run build`
Expected: PASS.
