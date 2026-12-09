# Document Hub UI Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Transform the monolithic 3-column "Tài liệu & Tri thức" interface into a modern 2-tier architecture featuring a NotebookLM-style Project Gallery (Tier 1) and a focused 2-Panel Workspace with Source Management and AI Assistant (Tier 2).

**Architecture:** Decompose the 3,000-line `DocumentHub.tsx` into modular components under `web/src/components/documents/`. Tier 1 renders `ProjectGalleryView` (Card Grid, Search, Sort, Modal). Tier 2 renders `ProjectWorkspaceView` (TopBar Breadcrumb, Left SourceSidebar with RAG selection, Right AssistantView with SmartNotes Studio, and Collapsible Document Viewer Drawer).

**Tech Stack:** Next.js (App Router), React 19, TypeScript, Framer Motion, Lucide React, KaTeX/ReactMarkdown, Vitest.

## Global Constraints

- Preserve all existing REST endpoints: `/api/topics`, `/api/documents`, `/api/documents/upload`, `/api/documents/:id/process`, `/api/documents/profiles`, `/api/sessions`, `/api/chat`, `/api/topics/:id/smartnotes`.
- Maintain full feature parity with existing SmartNotes Studio and Chat message streams.
- All styles must use clean inline style tokens or Tailwind utility classes consistent with the existing theme variables (`s.themeBg`, `s.panelBg`, `s.borderColor`, `s.textPrimary`, `s.textSecondary`).
- Zero regressions in existing test suite (`web/tests`).

---

### Task 1: Core Types & Interfaces

**Files:**
- Create: `web/src/components/documents/types.ts`
- Test: `web/tests/components/documents/document_types.test.ts`

**Interfaces:**
- Produces: `ProjectItem`, `DocumentFile`, `DocumentProfile`, `ChatMessage`, `TutorSession`, `DocumentHubProps`

- [ ] **Step 1: Write the failing test**

```typescript
// web/tests/components/documents/document_types.test.ts
import { describe, it, expect } from 'vitest';
import * as Types from '../../src/components/documents/types';

describe('Document Hub Types', () => {
  it('exports required type guards and constants', () => {
    expect(Types.DEFAULT_PROJECT_ICON).toBeDefined();
    expect(Array.isArray(Types.AVAILABLE_TOOLS_CATALOG)).toBe(true);
  });
});
```

- [ ] **Step 2: Run test to make sure it fails**
```bash
cd web && npx vitest run tests/components/documents/document_types.test.ts
```

- [ ] **Step 3: Implement `web/src/components/documents/types.ts`**
Export `ProjectItem`, `DocumentFile`, `DocumentProfile`, `ChatMessage`, `TutorSession`, `DEFAULT_PROJECT_ICON`, and `AVAILABLE_TOOLS_CATALOG`.

- [ ] **Step 4: Run test to make sure it passes**
```bash
cd web && npx vitest run tests/components/documents/document_types.test.ts
```

- [ ] **Step 5: Commit task changes**
```bash
git add web/src/components/documents/types.ts web/tests/components/documents/document_types.test.ts
git commit -m "feat(documents): define shared types and constants for Document Hub"
```

---

### Task 2: ProjectCard & ProjectCardCreate Components

**Files:**
- Create: `web/src/components/documents/gallery/ProjectCard.tsx`
- Create: `web/src/components/documents/gallery/ProjectCardCreate.tsx`
- Test: `web/tests/components/documents/ProjectCard.test.tsx`

**Interfaces:**
- Consumes: `ProjectItem` from `../types`
- Produces: `ProjectCard(project, onSelect, onEdit, onDelete)`, `ProjectCardCreate(onClick)`

- [ ] **Step 1: Write the failing test**

```typescript
// web/tests/components/documents/ProjectCard.test.tsx
import { describe, it, expect } from 'vitest';
import ProjectCard from '../../src/components/documents/gallery/ProjectCard';
import ProjectCardCreate from '../../src/components/documents/gallery/ProjectCardCreate';
import fs from 'fs';
import path from 'path';

describe('Project Cards Components', () => {
  it('exports ProjectCard and ProjectCardCreate components', () => {
    expect(typeof ProjectCard).toBe('function');
    expect(typeof ProjectCardCreate).toBe('function');
  });

  it('ProjectCard has card layout, icon, metadata and menu trigger', () => {
    const content = fs.readFileSync(path.resolve(__dirname, '../../src/components/documents/gallery/ProjectCard.tsx'), 'utf8');
    expect(content).toContain('data-testid="project-card"');
    expect(content).toContain('sources');
    expect(content).toContain('onSelect');
  });

  it('ProjectCardCreate has dashed border and create button', () => {
    const content = fs.readFileSync(path.resolve(__dirname, '../../src/components/documents/gallery/ProjectCardCreate.tsx'), 'utf8');
    expect(content).toContain('data-testid="project-card-create"');
  });
});
```

- [ ] **Step 2: Run test to make sure it fails**
```bash
cd web && npx vitest run tests/components/documents/ProjectCard.test.tsx
```

- [ ] **Step 3: Implement `ProjectCard.tsx` and `ProjectCardCreate.tsx`**
Implement the rounded card with emoji icon, project name, last updated date, sources count, 3-dot dropdown menu, and the create action card.

- [ ] **Step 4: Run test to make sure it passes**
```bash
cd web && npx vitest run tests/components/documents/ProjectCard.test.tsx
```

- [ ] **Step 5: Commit task changes**
```bash
git add web/src/components/documents/gallery/ web/tests/components/documents/ProjectCard.test.tsx
git commit -m "feat(documents): implement ProjectCard and ProjectCardCreate components"
```

---

### Task 3: ProjectGalleryHeader & CreateProjectModal Components

**Files:**
- Create: `web/src/components/documents/gallery/ProjectGalleryHeader.tsx`
- Create: `web/src/components/documents/gallery/CreateProjectModal.tsx`
- Test: `web/tests/components/documents/ProjectGalleryHeader.test.tsx`

**Interfaces:**
- Produces: `ProjectGalleryHeader(searchQuery, onSearchChange, sortBy, onSortChange, viewMode, onViewModeChange, onCreateClick, projectCount)`
- Produces: `CreateProjectModal(isOpen, onClose, onSubmit, initialData)`

- [ ] **Step 1: Write the failing test**

```typescript
// web/tests/components/documents/ProjectGalleryHeader.test.tsx
import { describe, it, expect } from 'vitest';
import ProjectGalleryHeader from '../../src/components/documents/gallery/ProjectGalleryHeader';
import CreateProjectModal from '../../src/components/documents/gallery/CreateProjectModal';
import fs from 'fs';
import path from 'path';

describe('Project Gallery Header & Modal', () => {
  it('exports ProjectGalleryHeader and CreateProjectModal', () => {
    expect(typeof ProjectGalleryHeader).toBe('function');
    expect(typeof CreateProjectModal).toBe('function');
  });

  it('ProjectGalleryHeader includes search, sort, and view switcher', () => {
    const content = fs.readFileSync(path.resolve(__dirname, '../../src/components/documents/gallery/ProjectGalleryHeader.tsx'), 'utf8');
    expect(content).toContain('data-testid="project-gallery-header"');
    expect(content).toContain('data-testid="project-search-input"');
  });
});
```

- [ ] **Step 2: Run test to make sure it fails**
```bash
cd web && npx vitest run tests/components/documents/ProjectGalleryHeader.test.tsx
```

- [ ] **Step 3: Implement `ProjectGalleryHeader.tsx` and `CreateProjectModal.tsx`**

- [ ] **Step 4: Run test to make sure it passes**
```bash
cd web && npx vitest run tests/components/documents/ProjectGalleryHeader.test.tsx
```

- [ ] **Step 5: Commit task changes**
```bash
git add web/src/components/documents/gallery/ web/tests/components/documents/ProjectGalleryHeader.test.tsx
git commit -m "feat(documents): implement ProjectGalleryHeader and CreateProjectModal"
```

---

### Task 4: ProjectGalleryView Component (Tier 1 Complete)

**Files:**
- Create: `web/src/components/documents/gallery/ProjectGalleryView.tsx`
- Test: `web/tests/components/documents/ProjectGalleryView.test.tsx`

**Interfaces:**
- Consumes: `ProjectCard`, `ProjectCardCreate`, `ProjectGalleryHeader`, `CreateProjectModal`
- Produces: `ProjectGalleryView(projects, onSelectProject, onCreateProject, onUpdateProject, onDeleteProject, isLoading)`

- [ ] **Step 1: Write the failing test**

```typescript
// web/tests/components/documents/ProjectGalleryView.test.tsx
import { describe, it, expect } from 'vitest';
import ProjectGalleryView from '../../src/components/documents/gallery/ProjectGalleryView';
import fs from 'fs';
import path from 'path';

describe('ProjectGalleryView', () => {
  it('exports ProjectGalleryView component', () => {
    expect(typeof ProjectGalleryView).toBe('function');
  });

  it('renders grid container and handles project selection', () => {
    const content = fs.readFileSync(path.resolve(__dirname, '../../src/components/documents/gallery/ProjectGalleryView.tsx'), 'utf8');
    expect(content).toContain('data-testid="project-gallery-view"');
    expect(content).toContain('ProjectCard');
    expect(content).toContain('ProjectCardCreate');
  });
});
```

- [ ] **Step 2: Run test to make sure it fails**
```bash
cd web && npx vitest run tests/components/documents/ProjectGalleryView.test.tsx
```

- [ ] **Step 3: Implement `ProjectGalleryView.tsx`**
Wire together header filtering, sorting, grid cards rendering, empty state, and modal triggers.

- [ ] **Step 4: Run test to make sure it passes**
```bash
cd web && npx vitest run tests/components/documents/ProjectGalleryView.test.tsx
```

- [ ] **Step 5: Commit task changes**
```bash
git add web/src/components/documents/gallery/ProjectGalleryView.tsx web/tests/components/documents/ProjectGalleryView.test.tsx
git commit -m "feat(documents): complete Tier 1 ProjectGalleryView"
```

---

### Task 5: SourceSidebar & SourceFileItem (Tier 2 Left Panel)

**Files:**
- Create: `web/src/components/documents/workspace/sources/SourceFileItem.tsx`
- Create: `web/src/components/documents/workspace/sources/SourceSidebar.tsx`
- Test: `web/tests/components/documents/SourceSidebar.test.tsx`

**Interfaces:**
- Consumes: `DocumentFile` from `../../types`
- Produces: `SourceSidebar(projectName, files, selectedDocIds, onToggleDoc, onToggleAll, onUpload, onDeleteFile, onPreviewFile, isUploading)`

- [ ] **Step 1: Write the failing test**

```typescript
// web/tests/components/documents/SourceSidebar.test.tsx
import { describe, it, expect } from 'vitest';
import SourceSidebar from '../../src/components/documents/workspace/sources/SourceSidebar';
import SourceFileItem from '../../src/components/documents/workspace/sources/SourceFileItem';
import fs from 'fs';
import path from 'path';

describe('SourceSidebar Components', () => {
  it('exports SourceSidebar and SourceFileItem', () => {
    expect(typeof SourceSidebar).toBe('function');
    expect(typeof SourceFileItem).toBe('function');
  });

  it('SourceSidebar includes upload trigger, RAG checkbox controls, and file items', () => {
    const content = fs.readFileSync(path.resolve(__dirname, '../../src/components/documents/workspace/sources/SourceSidebar.tsx'), 'utf8');
    expect(content).toContain('data-testid="source-sidebar"');
    expect(content).toContain('selectedDocIds');
    expect(content).toContain('onToggleDoc');
  });
});
```

- [ ] **Step 2: Run test to make sure it fails**
```bash
cd web && npx vitest run tests/components/documents/SourceSidebar.test.tsx
```

- [ ] **Step 3: Implement `SourceFileItem.tsx` and `SourceSidebar.tsx`**
Includes file type badge, processing status spinner/check, RAG context selection checkbox, and file action buttons.

- [ ] **Step 4: Run test to make sure it passes**
```bash
cd web && npx vitest run tests/components/documents/SourceSidebar.test.tsx
```

- [ ] **Step 5: Commit task changes**
```bash
git add web/src/components/documents/workspace/sources/ web/tests/components/documents/SourceSidebar.test.tsx
git commit -m "feat(documents): implement SourceSidebar and SourceFileItem"
```

---

### Task 6: ProjectTopBar & DocumentViewerDrawer

**Files:**
- Create: `web/src/components/documents/workspace/ProjectTopBar.tsx`
- Create: `web/src/components/documents/workspace/viewer/DocumentViewerDrawer.tsx`
- Test: `web/tests/components/documents/ProjectTopBar.test.tsx`

**Interfaces:**
- Produces: `ProjectTopBar(project, projects, onBack, onSwitchProject, workspaceTab, onTabChange, onNewSession)`
- Produces: `DocumentViewerDrawer(isOpen, onClose, document, citation)`

- [ ] **Step 1: Write the failing test**

```typescript
// web/tests/components/documents/ProjectTopBar.test.tsx
import { describe, it, expect } from 'vitest';
import ProjectTopBar from '../../src/components/documents/workspace/ProjectTopBar';
import DocumentViewerDrawer from '../../src/components/documents/workspace/viewer/DocumentViewerDrawer';
import fs from 'fs';
import path from 'path';

describe('ProjectTopBar & DocumentViewerDrawer', () => {
  it('exports ProjectTopBar and DocumentViewerDrawer', () => {
    expect(typeof ProjectTopBar).toBe('function');
    expect(typeof DocumentViewerDrawer).toBe('function');
  });

  it('ProjectTopBar has back navigation, project dropdown, and SmartNotes mode toggle', () => {
    const content = fs.readFileSync(path.resolve(__dirname, '../../src/components/documents/workspace/ProjectTopBar.tsx'), 'utf8');
    expect(content).toContain('data-testid="project-topbar"');
    expect(content).toContain('onBack');
    expect(content).toContain('workspaceTab');
  });
});
```

- [ ] **Step 2: Run test to make sure it fails**
```bash
cd web && npx vitest run tests/components/documents/ProjectTopBar.test.tsx
```

- [ ] **Step 3: Implement `ProjectTopBar.tsx` and `DocumentViewerDrawer.tsx`**

- [ ] **Step 4: Run test to make sure it passes**
```bash
cd web && npx vitest run tests/components/documents/ProjectTopBar.test.tsx
```

- [ ] **Step 5: Commit task changes**
```bash
git add web/src/components/documents/workspace/ProjectTopBar.tsx web/src/components/documents/workspace/viewer/DocumentViewerDrawer.tsx web/tests/components/documents/ProjectTopBar.test.tsx
git commit -m "feat(documents): implement ProjectTopBar and DocumentViewerDrawer"
```

---

### Task 7: AssistantView & ProfileSelector (Tier 2 Right Panel)

**Files:**
- Create: `web/src/components/documents/workspace/assistant/ProfileSelector.tsx`
- Create: `web/src/components/documents/workspace/assistant/AssistantView.tsx`
- Test: `web/tests/components/documents/AssistantView.test.tsx`

**Interfaces:**
- Consumes: `DocumentProfile`, `ChatMessage`, `TutorSession`
- Produces: `ProfileSelector(profiles, selectedProfileId, onSelectProfile)`
- Produces: `AssistantView(messages, profiles, selectedProfileId, onSelectProfile, onSendMessage, onCitationClick, isThinking, isLoading)`

- [ ] **Step 1: Write the failing test**

```typescript
// web/tests/components/documents/AssistantView.test.tsx
import { describe, it, expect } from 'vitest';
import AssistantView from '../../src/components/documents/workspace/assistant/AssistantView';
import ProfileSelector from '../../src/components/documents/workspace/assistant/ProfileSelector';
import fs from 'fs';
import path from 'path';

describe('AssistantView & ProfileSelector', () => {
  it('exports AssistantView and ProfileSelector', () => {
    expect(typeof AssistantView).toBe('function');
    expect(typeof ProfileSelector).toBe('function');
  });

  it('AssistantView includes message thread, thinking process, and prompt input box', () => {
    const content = fs.readFileSync(path.resolve(__dirname, '../../src/components/documents/workspace/assistant/AssistantView.tsx'), 'utf8');
    expect(content).toContain('data-testid="assistant-view"');
    expect(content).toContain('ProfileSelector');
    expect(content).toContain('onSendMessage');
  });
});
```

- [ ] **Step 2: Run test to make sure it fails**
```bash
cd web && npx vitest run tests/components/documents/AssistantView.test.tsx
```

- [ ] **Step 3: Implement `ProfileSelector.tsx` and `AssistantView.tsx`**
Supports agent selection, thinking chain display, markdown message bubbles, and audio/text prompt inputs.

- [ ] **Step 4: Run test to make sure it passes**
```bash
cd web && npx vitest run tests/components/documents/AssistantView.test.tsx
```

- [ ] **Step 5: Commit task changes**
```bash
git add web/src/components/documents/workspace/assistant/ web/tests/components/documents/AssistantView.test.tsx
git commit -m "feat(documents): implement AssistantView and ProfileSelector"
```

---

### Task 8: ProjectWorkspaceView (Tier 2 Integration)

**Files:**
- Create: `web/src/components/documents/workspace/ProjectWorkspaceView.tsx`
- Test: `web/tests/components/documents/ProjectWorkspaceView.test.tsx`

**Interfaces:**
- Consumes: `ProjectTopBar`, `SourceSidebar`, `AssistantView`, `DocumentViewerDrawer`, `SmartNotesStudio`
- Produces: `ProjectWorkspaceView(project, projects, onBack, onSwitchProject, ...)`

- [ ] **Step 1: Write the failing test**

```typescript
// web/tests/components/documents/ProjectWorkspaceView.test.tsx
import { describe, it, expect } from 'vitest';
import ProjectWorkspaceView from '../../src/components/documents/workspace/ProjectWorkspaceView';
import fs from 'fs';
import path from 'path';

describe('ProjectWorkspaceView', () => {
  it('exports ProjectWorkspaceView component', () => {
    expect(typeof ProjectWorkspaceView).toBe('function');
  });

  it('integrates 2-panel layout with SourceSidebar and Assistant/SmartNotes panel', () => {
    const content = fs.readFileSync(path.resolve(__dirname, '../../src/components/documents/workspace/ProjectWorkspaceView.tsx'), 'utf8');
    expect(content).toContain('data-testid="project-workspace-view"');
    expect(content).toContain('SourceSidebar');
    expect(content).toContain('SmartNotesStudio');
  });
});
```

- [ ] **Step 2: Run test to make sure it fails**
```bash
cd web && npx vitest run tests/components/documents/ProjectWorkspaceView.test.tsx
```

- [ ] **Step 3: Implement `ProjectWorkspaceView.tsx`**
Coordinates the 2-panel layout, manages document selection state for RAG scoping, toggles SmartNotes Studio, and opens the preview drawer when a file or citation is clicked.

- [ ] **Step 4: Run test to make sure it passes**
```bash
cd web && npx vitest run tests/components/documents/ProjectWorkspaceView.test.tsx
```

- [ ] **Step 5: Commit task changes**
```bash
git add web/src/components/documents/workspace/ProjectWorkspaceView.tsx web/tests/components/documents/ProjectWorkspaceView.test.tsx
git commit -m "feat(documents): complete Tier 2 ProjectWorkspaceView"
```

---

### Task 9: DocumentHub Controller Integration & Cutover

**Files:**
- Modify: `web/src/components/DocumentHub.tsx`
- Test: `web/tests/components/documents/DocumentHubIntegration.test.tsx`

**Interfaces:**
- Produces: `DocumentHub({ onBack, isSidebarCollapsed })`

- [ ] **Step 1: Write the failing test**

```typescript
// web/tests/components/documents/DocumentHubIntegration.test.tsx
import { describe, it, expect } from 'vitest';
import DocumentHub from '../../src/components/DocumentHub';
import fs from 'fs';
import path from 'path';

describe('DocumentHub Controller Integration', () => {
  it('exports DocumentHub component', () => {
    expect(typeof DocumentHub).toBe('function');
  });

  it('switches between ProjectGalleryView and ProjectWorkspaceView based on active project', () => {
    const content = fs.readFileSync(path.resolve(__dirname, '../../src/components/DocumentHub.tsx'), 'utf8');
    expect(content).toContain('ProjectGalleryView');
    expect(content).toContain('ProjectWorkspaceView');
  });
});
```

- [ ] **Step 2: Run test to make sure it fails**
```bash
cd web && npx vitest run tests/components/documents/DocumentHubIntegration.test.tsx
```

- [ ] **Step 3: Refactor `DocumentHub.tsx`**
Refactor `DocumentHub.tsx` into a high-level controller that manages `selectedProject`:
* If `selectedProject === null`: render `ProjectGalleryView` (Tier 1).
* If `selectedProject !== null`: render `ProjectWorkspaceView` (Tier 2).
* Connect backend API synchronization (fetching projects, file uploads, chat sessions).

- [ ] **Step 4: Run test to make sure it passes**
```bash
cd web && npx vitest run tests/components/documents/DocumentHubIntegration.test.tsx
```

- [ ] **Step 5: Commit task changes**
```bash
git add web/src/components/DocumentHub.tsx web/tests/components/documents/DocumentHubIntegration.test.tsx
git commit -m "feat(documents): refactor DocumentHub controller with 2-tier architecture"
```

---

### Task 10: Full Regression Test & Build Verification

**Files:**
- Test: Run complete Vitest suite across all 40+ test files
- Build: Run `npm run build` in `web/`

- [ ] **Step 1: Run all Vitest test suites**
```bash
cd web && npm test -- --run
```

- [ ] **Step 2: Run Next.js production build**
```bash
cd web && npm run build
```

- [ ] **Step 3: Verify clean git status and commit final changes**
```bash
git status
```
