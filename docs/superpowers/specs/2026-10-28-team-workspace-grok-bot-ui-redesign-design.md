# Design Specification: Universal Team Workspace Grok Bot UI Redesign

**Date**: 2026-10-28  
**Status**: Approved  
**Topic**: Universal Multi-Domain Overhaul of Team Workspace UI based on xAI Grok Bot Paradigm (Agent-OS)  
**Style Paradigm**: Grok Hybrid Clean (Adaptive Light & Dark, Minimalist Monospace & Inter Typography, Domain-Adaptive Multi-Widget Canvas)

---

## 1. Executive Summary & Problem Analysis

### 1.1 The Problems
1. **Broken Right Pane Canvas Across All Domains**:
   - `AdaptiveWarRoomCanvas.tsx` and all 5 widgets (`SpreadsheetGridWidget`, `PipelineKanbanWidget`, `ScorecardMatrixWidget`, `RichDocEditorWidget`, `RedlineDiffViewerWidget`) were written with Tailwind CSS utility classes (`bg-slate-900/60`, `border-slate-800`, `flex`, `gap-2`).
   - The `web` frontend is built on **Vanilla CSS** (`globals.css`) and does not compile Tailwind CSS in its build pipeline (`package.json`).
   - Consequently, in every domain (Finance, HR, Sales, Writing, Software), the browser stripped all Tailwind classes, rendering plain HTML buttons with default black borders, broken margins, unaligned columns, and raw unformatted text.
2. **Hardcoded Software-Centric Assumptions**:
   - Previous designs often assumed the right pane was only for "Code Diff", while Agent-OS natively supports 5 distinct enterprise domains:
     - **Finance & Accounting**: Debt reconciliation (`reconciliation.csv`), VAT invoices, Cashflow P&L.
     - **HR & Recruitment**: Candidate funnel (`candidates_funnel.json`), Interview scorecards (`scorecard.json`), JDs, Onboarding plans.
     - **Sales & Outbound Pipeline**: Deals pipeline (`deals.json`), Commercial proposals (`quotation_proposal.md`), Pricing calculator (`pricing_calculator.csv`).
     - **Writing & Content Studio**: Living book chapters (`draft.md`), 10-chapter outline, Character profiles, Editor critique notes.
     - **Software Engineering & Architecture**: Technical specs (`specs.md`), Tasks Kanban, QA Security audits, and Code diffs (`diff.patch`).
3. **Redundant & Cluttered Layout**:
   - Double back buttons: A global back button at the top and a redundant back button in the subheader.
   - Stacked horizontal bars consuming excessive vertical real estate.
   - Raw emoji labels (`📖`, `⚚`, `🪟`) instead of crisp vector SVG icons.
   - Cluttered chips ("Ủy quyền: @...") spamming the chat stream.

### 1.2 The Universal Grok Bot Solution
- **Unified Single Header**: Consolidates navigation, active crew selector, Domain category badge, Chief of Staff identity (adapting to CFO Bot, HR Director, Sales Director, Editor-in-Chief, Tech Lead), live A2A bus status, and an interactive goal pill.
- **Adaptive Multi-Domain Canvas**: Complete migration of all 5 domain widgets to Vanilla CSS (`globals.css` design system tokens), guaranteeing stunning, high-contrast, professional SaaS presentation for spreadsheets, kanbans, scorecards, rich documents, and code diffs alike.
- **Domain-Tailored Prompt Chips & Action Approvals**: Dynamically loads domain-specific steering actions and high-visibility approval cards based on the active crew's domain.

---

## 2. Universal Multi-Domain Matrix

| Domain ID | Display Name & Category | Chief of Staff | Primary Canvas Widgets | Key Artifacts | Example Prompt Chips |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **FINANCE_ACCOUNTING** | Kế Toán & Đối Soát (BUSINESS) | `emp_cfo_bot` (CFO Bot) | `SpreadsheetGridWidget`<br>`RichDocEditorWidget` | `reconciliation.csv`<br>`cashflow_forecast.md`<br>`tax_audit.md` | 🧾 Đối soát công nợ tuần này<br>🔍 Rà soát hóa đơn rủi ro<br>📊 Dự báo dòng tiền 30 ngày |
| **HR_RECRUITMENT** | Nhân Sự & Tuyển Dụng (BUSINESS) | `emp_hr_manager` (HR Director) | `PipelineKanbanWidget`<br>`ScorecardMatrixWidget`<br>`RichDocEditorWidget` | `candidates_funnel.json`<br>`scorecard.json`<br>`job_description.md` | 👥 Sàng lọc hồ sơ nộp vào<br>🏆 Lập câu hỏi & thang điểm phỏng vấn<br>✉️ Soạn thư mời nhận việc (Offer) |
| **SALES_OUTBOUND** | Kinh Doanh & Deals (BUSINESS) | `emp_sales_director` (Sales Director) | `PipelineKanbanWidget`<br>`RichDocEditorWidget`<br>`SpreadsheetGridWidget` | `deals.json`<br>`quotation_proposal.md`<br>`pricing_calculator.csv` | 🎯 Kịch bản Cold Call<br>💰 Soạn báo giá 3 gói dịch vụ<br>🥊 Xử lý phản hồi chê giá đắt |
| **WRITING_STUDIO** | Studio Viết Sách (CREATIVE) | `emp_editor_in_chief` (Tổng Biên Tập) | `RichDocEditorWidget`<br>`RichDocEditorWidget` (Outline) | `draft.md`<br>`outline.md`<br>`editor_notes.md` | 📖 Lập dàn ý 10 chương<br>✍️ Viết tiếp chương kế tiếp<br>🔍 Rà soát văn phong & nhặt sạn |
| **SOFTWARE_ENGINEERING**| Kỹ Thuật Phần Mềm (TECHNICAL) | `emp_projects_manager_01` (Project CoS) | `RedlineDiffViewerWidget`<br>`RichDocEditorWidget`<br>`PipelineKanbanWidget` | `diff.patch`<br>`specs.md`<br>`qa_audit.md` | 🚀 Thiết kế API & DB Schema<br>💻 Viết code & tạo diff patch<br>🛡️ Chạy Pytest & Audit bảo mật |

---

## 3. Component Architecture & UI Specifications

### 3.1 Unified Top Navigation & Header
- **Single Level Header**:
  - Left: Back arrow `←` (returns to Main Console).
  - Breadcrumb: `Team Workspace / [ Active Crew Name ▾ ]`.
  - Domain Badge: Subtle pill showing the active domain category (e.g., `🏢 Tài Chính`, `👥 Nhân Sự`, `💼 Kinh Doanh`, `✍️ Viết Sách`, `💻 Kỹ Thuật`).
  - Crew Switcher Popover: Dropdown to switch crews or rename the active crew with inline pencil icon. Beside it, a compact `+ Tạo mới` button to spawn a new crew.
  - Interactive Goal Pill: Replaces bulky 60px banner. Shows active goal title with status badge (`⏱ Đang thực thi` / `✓ Hoàn thành`). Clicking opens a goal selector modal or popover.
  - Right:
    - **Chief of Staff Identity**: Avatar circle (`CoS`), label adapting to domain: `Alex (Hermes) • Tech CoS` or `CFO Bot • Tài Chính` or `Minh Thư • Nhân Sự` or `Hải Đăng • Kinh Doanh` or `Hoài Nam • Tổng Biên Tập`.
    - **Active Agents Counter**: Avatar stack badge (`3 Bots Active`).
    - **A2A Bus Indicator**: Neon pulse green dot (`● A2A Active`).
- **CSS Tokens**:
  - Background: `var(--header-bg)` with subtle glassmorphism backdrop blur.
  - Border: Bottom border `1px solid var(--border-color)`.

### 3.2 Left Pane: Multi-Agent Chat Stream & Command Hub
- **Universal Message Bubbles**:
  - User messages: Right-aligned, `var(--user-msg-bg)`, `var(--user-msg-border)`, `var(--user-msg-text)`.
  - Agent messages: Left-aligned, `var(--panel-bg)`, `var(--border-color)`, with role-based avatar colors:
    - Chief of Staff: `#8b5cf6` (Purple)
    - Specialists / Workers: `#3b82f6` (Blue)
    - Reviewers / Auditors / Critics: `#10b981` (Emerald)
    - Creatives / Prospectors: `#f43f5e` (Rose)
  - **Inline Delegation Traces**: Replaces cluttered chips with an inline collapsible trace:
    `↳ Điều phối thực thi: @cv_screener ➔ @talent_evaluator`.
  - **Universal Artifact Card**: Interactive file chip (e.g., `📊 reconciliation.csv`, `👥 candidates_funnel.json`, `📄 draft.md`, `💻 diff.patch`). Clicking switches the Right Canvas to that artifact and tab automatically.
- **Domain-Aware Action Approval Card**:
  - High-visibility card with amber left border (`4px solid #f59e0b`).
  - Summarizes the pending action (Financial transfer, Sending offer letter, Issuing discount proposal, Publishing book chapter, or Applying code patch).
  - Two buttons: `✓ Phê duyệt (Approve)` (Emerald accent) and `✕ Từ chối (Reject)` (Ghost neutral).
- **Domain-Adaptive Command Bar & Prompt Chips**:
  - Dynamically fetches and displays prompt chips matching the active crew's domain from `DomainBlueprint`.
  - Horizontal scrolling row above input: clean rounded pills with smooth hover states.
  - Input container: Floating textarea with auto-resizing, `@mention` popup for quick bot targeting, and Send button with `↵` shortcut.

### 3.3 Right Pane: Adaptive War Room Canvas (Universal Multi-Widget Suite)
- **Segmented Tabs Header**:
  - Pure Vanilla CSS styling with Lucide vector icons matching widget types:
    - `spreadsheet` -> `<Table size={14} />`
    - `kanban` -> `<Columns3 size={14} />`
    - `scorecard` -> `<Award size={14} />`
    - `rich_doc` -> `<BookOpen size={14} />` or `<FileText size={14} />`
    - `code_diff` -> `<GitPullRequest size={14} />`
  - Active tab: Background `var(--active-bg)`, text `var(--text-primary)`, bottom highlight border.
  - Canvas controls: Refresh button with spin animation, Expand/Collapse split view toggle.

#### The 5 Universal Vanilla CSS Widgets:
1. **SpreadsheetGridWidget** (Finance, Accounting, Pricing):
   - High-contrast data grid with row numbers, searchable rows, column sorting, and CSV export.
   - Formula injection protection (`sanitizeCSVCell`).
   - Clean cell borders, header highlights, and smooth cell editing.
2. **PipelineKanbanWidget** (HR Funnel, Sales Deals, Dev Tasks):
   - Multi-column board (e.g. `Mới tiếp nhận`, `Đang phỏng vấn`, `Đề xuất Offer`, `Đã tuyển`).
   - Clean column headers with count badges, scrollable card lists with status chips, priority tags, and assignee avatars.
   - Export to JSON button.
3. **ScorecardMatrixWidget** (HR Candidate Scoring, Quality Evaluation):
   - Multi-criteria evaluation table (e.g. Kỹ năng chuyên môn, Văn hóa, Giao tiếp).
   - Numerical / Star score pills, weighted totals, candidate comparison badges.
4. **RichDocEditorWidget** (Specs, JD, Proposals, Living Book Chapters, Audits):
   - Markdown viewer with live preview / edit mode toggle.
   - Document metrics badge (`wordsCount`, `readingTimeMinutes`).
   - Copy to clipboard and Download (`.md`) buttons.
   - Typography hierarchy (headings, tables, blockquotes, lists).
5. **RedlineDiffViewerWidget** (Code Patches, Revisions, Git Diffs):
   - Dual line-number gutter (Old / New).
   - Soft green added lines (`+`), soft red deleted lines (`-`), monospace code font (`Geist Mono`, `JetBrains Mono`).
   - Header with addition/deletion statistics (`+15`, `-5`) and Copy Diff button.

---

## 4. Technical Implementation & File Changes

| File | Purpose & Changes |
| :--- | :--- |
| `web/src/app/globals.css` | Add dedicated Vanilla CSS classes for War Room Canvas, Spreadsheet Grid, Pipeline Kanban, Scorecard Matrix, Rich Doc Editor, Code Diff Viewer, and Grok Command Bar. |
| `web/src/components/crews/TeamRoom.tsx` | Refactor top navigation into a single unified header with domain badge, clean up chat stream bubbles, inline delegation traces, streamline command bar and prompt chips. |
| `web/src/components/crews/AdaptiveWarRoomCanvas.tsx` | Replace Tailwind classes with native CSS classes, clean segmented tab bar, handle dynamic widget rendering across all 5 domains. |
| `web/src/components/crews/widgets/SpreadsheetGridWidget.tsx` | Rewrite with Vanilla CSS for data grid, search, column sorting, and CSV export. |
| `web/src/components/crews/widgets/PipelineKanbanWidget.tsx` | Rewrite with Vanilla CSS for Kanban columns and cards. |
| `web/src/components/crews/widgets/ScorecardMatrixWidget.tsx` | Rewrite with Vanilla CSS for candidate scorecard criteria and score badges. |
| `web/src/components/crews/widgets/RichDocEditorWidget.tsx` | Rewrite with Vanilla CSS for preview/edit toggle, metrics badge, and markdown typography. |
| `web/src/components/crews/widgets/RedlineDiffViewerWidget.tsx` | Rewrite with Vanilla CSS for GitHub PR-style dual line-number diff viewer. |

---

## 5. Verification & Testing Plan

1. **Domain Diversity Verification**:
   - Verify that switching between crews of different domains (`FINANCE_ACCOUNTING`, `HR_RECRUITMENT`, `SALES_OUTBOUND`, `WRITING_STUDIO`, `SOFTWARE_ENGINEERING`) properly adapts the tabs, widgets, and prompt chips.
   - Verify that `SpreadsheetGridWidget` renders cleanly for Finance reconciliation.
   - Verify that `PipelineKanbanWidget` renders cleanly for HR candidates and Sales deals.
   - Verify that `ScorecardMatrixWidget` renders cleanly for candidate scoring.
   - Verify that `RichDocEditorWidget` renders cleanly for book chapters, JDs, and specs.
   - Verify that `RedlineDiffViewerWidget` renders cleanly for code diffs.
2. **Visual Fidelity Verification**:
   - Verify double back button is eliminated (only 1 clean back button at top left).
   - Verify all Tailwind-dependent unstyled HTML buttons in right panel are completely replaced with styled Vanilla CSS buttons.
   - Verify light mode and dark mode render seamlessly without contrast or border glitches.
3. **TypeScript & Build Checks**:
   - Run `npx tsc --noEmit` inside `web` directory to ensure 0 type errors.
   - Run `npm run build` in `web` to ensure production build succeeds.
