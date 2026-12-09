# Document Hub UI Redesign Design Specification

- **Date:** 2026-11-23
- **Author:** Senior Software Architect
- **Status:** Approved
- **Target Application:** Agent-OS (`web`)

---

## 1. Executive Summary & Problem Statement

Currently, the "Tài liệu & Tri thức" (Knowledge & Documents) interface in Agent-OS (`web/src/components/DocumentHub.tsx`) utilizes a rigid, 3-column monolithic layout:
1. Column 1 (Left): Project List sidebar (260px)
2. Column 2 (Middle): Folder & File Tree Explorer (~320px)
3. Column 3 (Right): Assistant / SmartNotes Studio Chat panel

### Key Problems:
* **Visual Congestion:** On standard 13"-15" laptop screens, 3 fixed columns squeeze both the chat area and the document list, causing poor readability and horizontal overflow.
* **Context Overload:** When actively working in a specific project (e.g., "Toán 10"), viewing all other unrelated projects ("Kế toán", "Tử vi", "Yahoo Market") is unnecessary cognitive overhead.
* **Lack of Visual Hierarchy:** Modern knowledge workspaces (such as Google NotebookLM, Claude Projects, Perplexity Spaces) separate the **Project Management** phase from the **Deep Work / RAG Exploration** phase.

### Goal:
Transform the Knowledge & Documents module into a clean, 2-tier hierarchy:
1. **Tier 1 (Hub / Gallery):** A spacious, NotebookLM-style grid of project cards with emoji icons, source counts, last updated timestamp, and quick-action menus.
2. **Tier 2 (Project Workspace):** A dedicated 2-panel workspace containing:
   * **Left Panel:** Document & Source Management with upload, file status indicators, and RAG context checkboxes.
   * **Right Panel:** Full-featured AI Assistant (Chat, Agent Profile selector, Thinking process, SmartNotes Studio toggle).
   * **Collapsible Viewer Drawer:** On-demand document preview when inspecting source files or clicking citations.

---

## 2. Architecture & User Flow

```
[ User navigates to "Tài liệu & Tri thức" ]
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│ TIER 1: PROJECT GALLERY (HUB VIEW)                          │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ Header: Title, Search, Sort (Date/Name/Sources), View   │ │
│ ├─────────────────────────────────────────────────────────┤ │
│ │ Grid of Cards:                                          │ │
│ │ [ + Tạo Dự án Mới ]  [ 🤖 Tương Lai AI ]  [ 🎓 Toán 10 ]│ │
│ │                      [ 14 sources · Oct]  [ 5 sources ] │ │
│ └─────────────────────────────────────────────────────────┘ │
└───────────────────────────┬─────────────────────────────────┘
                            │ (Select Project)
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ TIER 2: PROJECT WORKSPACE (2-PANEL + DRAWER)                │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ Top Bar: [<- Danh sách]  📁 Toán 10 [▼]    [SmartNotes] │ │
│ ├─────────────────────────┬───────────────────────────────┤ │
│ │ SOURCES SIDEBAR (~300px)│ ASSISTANT ENGINE (Flex 1)     │ │
│ │ - Upload files & URLs   │ - Agent Profile Dropdown      │ │
│ │ - [✓] Select for RAG    │ - Thinking Chain Display      │ │
│ │ - Status: Ready/Process │ - Markdown Chat + Citations   │ │
│ │ - File list             │ - SmartNotes Studio Tab       │ │
│ └─────────────────────────┴───────────────────────────────┘ │
│ [Optional Slide-over: Document Preview Drawer for Reading]  │
└─────────────────────────────────────────────────────────────┘
```

---

## 3. Component Hierarchy & Module Decomposition

To eliminate the monolithic 3,000+ line `DocumentHub.tsx`, the component structure is modularized under `web/src/components/documents/`:

```
web/src/components/documents/
├── DocumentHub.tsx                      # Main controller managing active project selection & shared state
├── types.ts                             # Shared TypeScript interfaces (Project, Document, Profile, Message)
│
├── gallery/                             # TIER 1: PROJECT GALLERY
│   ├── ProjectGalleryView.tsx           # Gallery container with search, sort, and grid rendering
│   ├── ProjectGalleryHeader.tsx         # Search bar, sort dropdown, grid/list view switcher
│   ├── ProjectCard.tsx                  # Individual project card (Icon, Name, Metadata, 3-dot menu)
│   ├── ProjectCardCreate.tsx            # "+ Tạo dự án mới" action card
│   └── CreateProjectModal.tsx           # Modal for creating or editing projects (name, icon, color)
│
└── workspace/                           # TIER 2: PROJECT WORKSPACE
    ├── ProjectWorkspaceView.tsx         # Main 2-panel layout coordinator
    ├── ProjectTopBar.tsx                # Breadcrumb, Quick Project Switcher, Mode Toggle (Chat / Studio)
    ├── sources/
    │   ├── SourceSidebar.tsx            # Left column container: Upload button, search, file tree
    │   ├── SourceFileItem.tsx           # File item row with RAG checkbox, status badge, action menu
    │   └── SourceUploadModal.tsx        # File dropzone & Web/URL addition modal
    ├── viewer/
    │   └── DocumentViewerDrawer.tsx     # Slide-over preview for reading documents & citations
    └── assistant/
        ├── AssistantView.tsx            # Right column chat container with message thread & input
        └── ProfileSelector.tsx          # Agent profile switcher dropdown (Legal, Researcher, etc.)
```

---

## 4. Detailed Component Specifications

### 4.1. Tier 1: Project Gallery

#### `ProjectCard.tsx`
* **Visuals:**
  * Background: `#ffffff`, border: `1px solid #e2e8f0`, border radius: `16px` (`rounded-2xl`).
  * Hover: `shadow-md`, `-translate-y-0.5`, smooth transition (200ms).
  * Padding: `20px`.
* **Elements:**
  1. Top row: Icon / Emoji badge (size `32px` or emoji font `1.75rem`) + Action Menu button (`MoreVertical`, `16px`).
  2. Middle row: Project Name (`font-semibold text-slate-800 text-base leading-snug line-clamp-2`).
  3. Bottom row: Metadata string (e.g. `Nov 5, 2026 · 5 sources`).
* **Menu Actions:**
  * Rename project
  * Change icon / color
  * Export / Download summary
  * Delete project (with confirmation dialog)

#### `ProjectCardCreate.tsx`
* **Visuals:**
  * Border: `2px dashed #cbd5e1`, hover: `border-blue-500 bg-blue-50/40`.
  * Center aligned: Plus icon (`Plus`, `24px`), text "Tạo dự án mới", subtitle "Nhập tài liệu & xây dựng tri thức".

### 4.2. Tier 2: Project Workspace

#### `ProjectTopBar.tsx`
* **Height:** `48px`, border bottom: `1px solid #e2e8f0`.
* **Left:**
  * Back button: `< ArrowLeft size={16} />` returning to Gallery.
  * Breadcrumb: `Tài liệu & Tri thức / ` + Project Name + ChevronDown.
  * Dropdown: Fast project switcher listing other projects.
* **Right:**
  * Mode Segment: Toggle between `[⚡ Trợ lý AI]` and `[📖 SmartNotes Studio]`.
  * New Chat Session button (`+`).

#### `SourceSidebar.tsx` (Left Panel - 280px to 320px)
* **Header:**
  * Title: `Nguồn tài liệu` + Badge `({selectedCount}/{totalCount})`.
  * Quick Upload button (`Upload` / `Plus`).
* **Search / Filter:** Input filtering documents by name or extension.
* **Batch Controls:** "Chọn tất cả" / "Bỏ chọn tất cả" for RAG context selection.
* **File Item (`SourceFileItem.tsx`):**
  * Checkbox: Toggle inclusion in AI RAG retrieval query.
  * File icon based on extension (`.pdf`, `.docx`, `.xlsx`, `.md`, `.txt`).
  * File name (truncated with tooltip).
  * Indexing indicator:
    * `processed`: Green check / subtle dot.
    * `processing`: Blue rotating spinner.
    * `failed`: Red exclamation with retry tooltip.
  * Hover action: Preview button (`Eye`) and Delete button (`Trash2`).

#### `AssistantView.tsx` (Right Panel - Flex 1)
* Seamlessly renders the existing Agent-OS chat engine with full feature parity:
  * Profile Selector (`DocumentProfile`).
  * Collapsible AI reasoning chain ("Xem quá trình suy nghĩ của AI").
  * Rich Markdown rendering with Math (KaTeX), tables, and syntax-highlighted code blocks.
  * Input bar with multi-line expand, audio transcription hook, and submit trigger.

#### `DocumentViewerDrawer.tsx` (Slide-over / Collapsible)
* Width: `450px` - `600px` (or adjustable split).
* Triggered by: Clicking a document row or clicking a citation pill `[Doc: Chapter 1, p. 4]`.
* Header: Document title, page number, close button (`X`).
* Body: Formatted text / Markdown / PDF rendering with the referenced chunk highlighted.

---

## 5. Data Flow & API Compatibility

All existing backend APIs in Agent-OS are fully preserved:
* `GET /api/topics` $\rightarrow$ Fetches all topics/projects.
* `POST /api/topics` $\rightarrow$ Creates a new project.
* `PUT /api/topics/:id` $\rightarrow$ Updates project title/icon.
* `DELETE /api/topics/:id` $\rightarrow$ Deletes project.
* `GET /api/documents?projectId=:id` $\rightarrow$ Lists files under a project.
* `POST /api/documents/upload` $\rightarrow$ Ingests files.
* `POST /api/documents/:id/process` $\rightarrow$ Triggers vector embedding.
* `GET /api/documents/profiles` $\rightarrow$ Retrieves agent profiles.
* `POST /api/chat` $\rightarrow$ Sends query with `project_id` and optional scoped `document_ids`.

---

## 6. Verification & Quality Assurance

* **Unit Testing:** Vitest component tests verifying:
  1. `ProjectCard` renders name, icon, date, and source count.
  2. `ProjectGalleryView` handles project search filtering and "+ Tạo dự án mới" click.
  3. `ProjectWorkspaceView` renders the 2-panel layout and properly toggles between Chat and SmartNotes Studio.
  4. RAG source checkbox toggles update the active document selection state.
* **Regression Testing:** Ensure existing sessions, chat histories, and SmartNotes remain intact.
