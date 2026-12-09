# Design Specification: Hybrid File and Folder Path Picker Component

- **Date:** 2026-10-09
- **Author:** Antigravity AI & Pair Programmer
- **Status:** Approved for Implementation

---

## 1. Problem Statement & Motivation

Agent OS operates across various deployment scenarios:
1. **Local Desktop / Workstation (macOS/Linux/Windows):** Users run Agent OS directly on their machine. In this environment, navigating through the operating system's native file dialog (such as macOS Finder with Column View, Spotlight Search, Quick Look, and Bookmarks) provides the fastest and most familiar user experience.
2. **Container / Remote Server (Docker, VPS, Headless):** Agent OS runs inside a container or remote server without a local display server. In this environment, triggering an OS native GUI dialog will either fail or display on a headless server invisible to the remote browser user.

Previously, web applications could not easily obtain local absolute paths from standard `<input type="file">` due to browser sandbox security. However, because Agent OS runs with a local Python backend, it can communicate directly with the host OS when available.

To provide the optimal experience across all deployment targets, Agent OS requires a **Hybrid File & Folder Picker**:
- **Native Finder Integration:** Uses the host OS's native open file/folder dialog (macOS Finder via AppleScript) when running locally.
- **In-App Workspace Browser:** Falls back to or complements with an in-app file/folder explorer modal dialog (`FileFolderBrowserModal`) for browsing files inside the project workspace.
- **Environment Awareness:** Automatically detects Docker / containerized / headless environments and switches to the web browser modal while exposing clear configuration overrides via `.env`.

---

## 2. Goals & Non-Goals

### Goals
- **Dual-Action UI (Local Desktop):** When running locally with GUI support, render a primary button for **Native Finder** (`📁 Finder`) alongside a secondary button for **Workspace Explorer** (`📂 Workspace`).
- **Graceful Fallback (Docker / Remote):** When running in Docker or headless mode, automatically hide the Native button and provide only the Workspace Explorer button.
- **Automatic Environment Detection & Configuration:**
  - Auto-detect Docker (`/.dockerenv`, `DOCKER_CONTAINER=true`) and headless environments.
  - Support manual configuration override via `.env` (`AGENT_OS_FILE_PICKER_MODE=auto|native|workspace`).
- **Safe Native Invocation:**
  - On macOS, invoke `osascript` with `choose file` or `choose folder`.
  - Gracefully handle user cancellation (Esc or Cancel button) without error.
  - Return both absolute POSIX paths and workspace-relative paths (if within workspace).
  - Include execution timeout (120s) to prevent hanging backend requests.
- **Retain Manual Input:** Keep the standard text input accessible so users can always paste or type paths manually.

### Non-Goals
- Remote SFTP/FTP/S3 file browsing within the picker.
- Remote GUI forwarding (X11 forwarding/VNC).

---

## 3. Architecture & Data Flow

```
+-----------------------------------------------------------------------+
|  Frontend Form / Workflows.tsx                                         |
|  <FilePickerInput mode="file"|"folder" />                             |
+-----------------------------------+-----------------------------------+
                                    |
            +-----------------------+-----------------------+
            | (On Mount) Query Capabilities                 |
            v                                               |
+---------------------------------------+                   |
| GET /api/workspace/capabilities       |                   |
| Returns: native_picker_supported,     |                   |
|          resolved_mode, platform      |                   |
+-------------------+-------------------+                   |
                    |                                       |
    +---------------+---------------+                       |
    |                               |                       |
[Local Desktop: native=true]   [Docker/Remote: native=false]|
    |                               |                       |
    v                               v                       |
Render:                         Render:                     |
[Text] [📁 Finder] [📂 Proj]    [Text] [📂 Duyệt Workspace] |
    |               |               |                       |
    | (Click)       | (Click)       | (Click)               |
    v               +---------------+                       |
+---------------------------------------+                   |
| POST /api/workspace/native-picker     |                   |
| - osascript (macOS)                   |                   |
| - returns: { canceled, path, rel }    |                   |
+---------------------------------------+                   |
                    |                                       |
                    | (Opens FileFolderBrowserModal)        |
                    v                                       v
    +-------------------------------------------------------+
    | GET /api/workspace/fs (Lists local workspace files)   |
    +-------------------------------------------------------+
```

---

## 4. API Specification

### 4.1 Endpoint: `GET /api/workspace/capabilities`
Determines which file picking mechanisms are available in the current environment.

**Response (200 OK):**
```json
{
  "native_picker_supported": true,
  "platform": "darwin",
  "is_container": false,
  "picker_mode": "auto",
  "resolved_mode": "native"
}
```

**Detection Logic:**
1. Check `AGENT_OS_FILE_PICKER_MODE` env var:
   - If `"workspace"`: `native_picker_supported = False`, `resolved_mode = "workspace"`.
   - If `"native"`: `native_picker_supported = True`, `resolved_mode = "native"`.
   - If `"auto"` (default):
     - Check container indicators: `os.path.exists('/.dockerenv')` or `os.getenv('DOCKER_CONTAINER') == 'true'` or `os.getenv('CONTAINER') == 'docker'`.
     - Check GUI availability on host OS:
       - macOS (`sys.platform == 'darwin'`): checks if `osascript` executable exists and not in container.
       - Linux: checks `DISPLAY` or `WAYLAND_DISPLAY` environment variables.
       - Windows: checks desktop session.
     - If container or no GUI: `native_picker_supported = False`, `resolved_mode = "workspace"`.
     - Otherwise: `native_picker_supported = True`, `resolved_mode = "native"`.

---

### 4.2 Endpoint: `POST /api/workspace/native-picker`
Triggers the native operating system file/folder picker.

**Request Body (JSON):**
```json
{
  "mode": "file",
  "initial_path": "temp",
  "prompt": "Chọn tệp cho Agent OS"
}
```

**Response (200 OK):**
- **User selected a file:**
  ```json
  {
    "canceled": false,
    "path": "/Users/dmhoang/.gemini/antigravity/scratch/agent-os/temp/document.txt",
    "relative_path": "temp/document.txt"
  }
  ```
- **User clicked Cancel:**
  ```json
  {
    "canceled": true,
    "path": null,
    "relative_path": null
  }
  ```

**Platform Implementations:**
- **macOS:**
  - File: `osascript -e 'set chosenFile to choose file with prompt "Chọn tệp..." default location (POSIX file "<initial_path>")' -e 'POSIX path of chosenFile'`
  - Folder: `osascript -e 'set chosenFolder to choose folder with prompt "Chọn thư mục..." default location (POSIX file "<initial_path>")' -e 'POSIX path of chosenFolder'`
  - Catch `User canceled` (AppleScript error code -128) gracefully.
  - Timeout: 120 seconds.
- **Container / Headless Fallback:**
  - Returns HTTP 400 with `{ "error": "Native picker is not available in container or headless mode. Please use workspace browser." }`.

---

### 4.3 Endpoint: `GET /api/workspace/fs` & `POST /api/workspace/upload`
Maintains existing workspace filesystem browsing and optional upload functionality as documented in the initial spec.

---

## 5. Frontend Component Specifications

### 5.1 `FilePickerInput.tsx`
- **State Management:**
  - Queries `/api/workspace/capabilities` on load (cached).
  - State `isLoadingNative: boolean`: shows spinner and disables button while native dialog is open.
- **Render Modes:**
  1. **Local Desktop (`native_picker_supported === true`):**
     - Text Input: standard text box allowing manual edit/paste.
     - Primary Button: `📁 Finder` (triggers native dialog).
     - Secondary Button: `📂 Workspace` (opens `FileFolderBrowserModal`).
  2. **Container / Remote (`native_picker_supported === false`):**
     - Text Input: standard text box.
     - Single Button: `📂 Duyệt Workspace` (opens `FileFolderBrowserModal`).
- **Value Handling:**
  - When native dialog returns `relative_path` (file is inside project workspace), prefer `relative_path` (e.g. `temp/document.txt`) to keep workflows portable, with option to use full path if outside workspace.

---

## 6. Configuration

Added to `.env`:
```env
# File Picker Mode: auto (auto-detect Docker vs local Mac) | native | workspace
AGENT_OS_FILE_PICKER_MODE=auto
```

---

## 7. Testing Strategy

1. **Backend Tests (`tests/test_workspace_api.py`):**
   - Test `GET /api/workspace/capabilities` returns correct structure and values.
   - Test environment override with `AGENT_OS_FILE_PICKER_MODE=workspace` returning `native_picker_supported = False`.
   - Test `POST /api/workspace/native-picker` handles mock execution and cancellation.
   - Test Docker container detection simulation.
2. **Frontend Build & TypeScript Verification:**
   - Run `npm --prefix web run build`.
