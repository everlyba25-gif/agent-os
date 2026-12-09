# Design Specification: Freeform Prompt & Markdown Crew and Bots Creation

**Date**: 2026-10-29  
**Status**: Draft (Ready for User Review)  
**Topic**: Maximized Create Crew Modal with Dual-Mode (Presets/Manual & Freeform Prompt/Markdown) and Hybrid Bot Extractor  
**Target Platform**: Agent-OS Web (`web/src/components/crews/CreateCrewModal.tsx`) & API (`src/api/crews_router.py`)

---

## 1. Executive Summary & Problem Analysis

### 1.1 The Problems
1. **Rigid Squad Setup Constraints**:
   - The current `CreateCrewModal` relies strictly on fixed domain presets (Finance, HR, Sales, Writing, Software) and selecting from predefined system bots or manually creating one bot at a time.
   - Real-world enterprise goals and bespoke agentic workflows require open-ended squad compositions that cannot be cleanly captured by generic presets.
2. **Lack of Freeform / Natural Language / Markdown Input**:
   - Users frequently possess rich text prompts, job briefs, or structured specifications describing what the squad must accomplish and how individual bots should behave (e.g. name, one job, scope, tools/access, approval rules, memory preferences, and skills).
   - Currently, there is no way to paste or write these markdown specifications to automatically synthesize an entire squad and its specialized bots in one step.
3. **Constrained Modal Real Estate**:
   - The existing modal is hardcoded to `maxWidth: 680px` and `maxHeight: 90vh`. This compact width feels cramped when composing detailed instructions, reviewing multiple bots, or inspecting safety boundaries.

### 1.2 The Solution
- **Maximized Responsive Modal Container**: Expand the modal to `width: min(96vw, 1260px)` and `height: min(92vh, 880px)` with an expansive, modern layout.
- **Dual-Mode Tabbed Architecture**:
  - **Tab 1: "Chọn Mẫu & Thủ Công" (`presets_manual`)**: 100% preservation of the existing preset selection, naming, Chief of Staff assignment, and manual bot checklist / inline creation.
  - **Tab 2: "Mô tả Tự do (Prompt / Markdown)" (`freeform_prompt`)**: A powerful new creation interface allowing users to describe squad objectives and specialist bots in plain text or Markdown.
- **Quick Template Snippets Bar**: One-click insertion of standardized bot and squad specification templates into the editor.
- **Backend Hybrid Extractor (`POST /api/v1/crews/synthesize-from-prompt`)**: Deterministic pattern parser supporting the user's standardized bot template plus semantic fallback to synthesize:
  - Squad name, mission, and domain type.
  - Chief of Staff selection.
  - Specialist bot list with `name`, `role_title`, `one_job`, `description` (scope/non-goals), `access` (mapped to safe tools), `approval_rule`, `remember` (stored in `user_prefs`), and `skill`.
- **Visual Preview Cards & One-Click Instantiation**: Interactive preview of extracted bots before database creation, allowing removal or adjustment, followed by single-click creation of all new bots, squad generation, initial goal assignment, and transition into the Team War Room.

---

## 2. UI & Modal Architecture

### 2.1 Maximized Shell
```tsx
// Outer Container Dimensions
{
  position: 'relative',
  width: 'min(96vw, 1260px)',
  height: 'min(92vh, 880px)',
  background: 'var(--panel-bg)',
  border: '1px solid var(--border-color)',
  borderRadius: '18px',
  boxShadow: '0 25px 60px rgba(0, 0, 0, 0.5), 0 0 0 1px rgba(255, 255, 255, 0.05)',
  display: 'flex',
  flexDirection: 'column',
  overflow: 'hidden'
}
```

### 2.2 Segmented Tab Bar
Positioned below the modal header:
- **Tab 1: "Chọn Mẫu & Thủ Công"**:
  - Icon: `<Sliders size={16} />`
  - Badge: "Mẫu sẵn có"
- **Tab 2: "Mô tả Tự do (Prompt / Markdown)"**:
  - Icon: `<Sparkles size={16} />`
  - Badge: "AI / Tự động sinh Bots"

---

## 3. Tab 1: Presets & Manual Configuration (Preserved)

Tab 1 maintains 100% backward compatibility:
1. **1. Chọn Mẫu Đội ngũ**: Grid of 5 domain presets (Finance, HR, Sales, Writing, Software Engineering) with respective color gradients and preset specialist lists.
2. **2. Tên & Sứ mệnh Đội Ngũ**: Text inputs for `name` and `description`.
3. **3. Biên chế Đội ngũ Bots**:
   - CoS Leader pill: Alex (Hermes).
   - Specialist bots checkbox grid with search/scroll.
   - Inline Quick Bot Creator (`+ Tạo Bot mới`) saving to `/employees`.
4. **Action Buttons**: "Hủy" and "Tạo mới".

---

## 4. Tab 2: Freeform Prompt & Markdown Creation

Tab 2 provides a dual-column layout (on desktop) or vertically stacked sections (on narrow screens):

### 4.1 Left Pane: Editor & Snippet Toolbar
1. **Quick Template Snippets Bar**:
   - `📋 Mẫu Bot chuẩn`: Inserts a structured template:
     ```markdown
     Create a new Bot called "[Tên Bot]".
     Its one job: [Nhiệm vụ cốt lõi duy nhất mà bot này phụ trách].

     Description: [Một câu tóm tắt phạm vi sở hữu và những việc tuyệt đối không đụng vào].

     Access: [Các ứng dụng, công cụ hoặc file cần cấp quyền: read_file, write_file, web_search, terminal].

     Approval rule: Luôn hỏi tôi trước khi gửi, mua, đăng, xóa hoặc gửi bất kỳ thông tin nào ra bên ngoài.

     Remember: [Các sở thích, nguyên tắc, danh sách người liên quan hoặc ngoại lệ cần nhớ].

     When it's created, run the job once with me watching. Then save the method as a skill called "[Tên Bot] skill".
     ```
   - `👥 Mẫu Đội ngũ đa tác tử`: Inserts a complete scenario (e.g. E-Commerce Squad with Growth Bot, Support Bot, and Risk Auditor).
   - `🧹 Xóa nội dung`: Clears the editor.
2. **Expanded Markdown Textarea**:
   - Multi-line textarea taking full available vertical height (`minHeight: 380px`, flexible).
   - Monospace/Clean typography with character and line count indicators.
   - Placeholder guiding users on how to describe goals and bots in natural language or structured blocks.
3. **Action Button**:
   - `⚡ Phân tích & Trích xuất Đội ngũ`: Triggers the extraction endpoint with loading spinner and status feedback.

### 4.2 Right Pane: Extracted Preview & Review Cards
Displays once extraction completes:
1. **Squad Overview Card**:
   - **Tên Đội Ngũ**: Editable text input (defaults to extracted name).
   - **Sứ Mệnh**: Editable textarea (defaults to extracted mission).
   - **Lĩnh Vực / Domain Type**: Badge indicator (`SOFTWARE_ENGINEERING`, `FINANCE_ACCOUNTING`, `HR_RECRUITMENT`, `SALES_OUTBOUND`, `WRITING_STUDIO`, or `GENERAL`).
   - **Chief of Staff**: Pill showing designated CoS.
2. **Extracted Bot Cards List**:
   - Each card contains:
     - Avatar icon (auto-assigned based on role: 💻, 📊, 🛡️, ✍️, 💼, 🤖).
     - Bot Name and Role Title.
     - Remove button (`✕`) to discard unwanted bots before creation.
     - **🎯 One Job**: Core mission.
     - **📋 Scope**: Description / Non-goals.
     - **🔑 Access**: Badges for allowed tools (`read_file`, `write_file`, `web_search`, `terminal`, `memory`).
     - **🛡️ Approval**: Approval rule with House Rules indicator.
     - **🧠 Remember**: Stored preferences and exceptions.
     - **⚡ Skill**: Target skill to save.
3. **Final Instantiation Button**:
   - `🚀 Khởi tạo Đội ngũ & Tạo tự động [N] Bots`.
   - Disables during execution, displays progress ("Đang tạo Bot 1/N...", "Đang khởi tạo Crew...").

---

## 5. Backend Architecture & Hybrid Synthesizer Engine

### 5.1 Endpoint Specification
- **Method**: `POST`
- **Route**: `/api/v1/crews/synthesize-from-prompt`
- **Request Body**:
  ```json
  {
    "prompt": "string (raw markdown or plain text)"
  }
  ```
- **Response**:
  ```json
  {
    "status": "success",
    "crew": {
      "name": "E-Commerce Growth & Operations Squad",
      "description": "Tối ưu phễu chuyển đổi, tự động đối soát đơn hàng và rà soát rủi ro thanh toán.",
      "domain_type": "SALES_OUTBOUND",
      "chief_of_staff_id": "emp_projects_manager_01"
    },
    "bots": [
      {
        "id": "emp_growth_hunter_a1b2",
        "name": "Growth Hunter",
        "role_title": "Chuyên viên Tối ưu Phễu & Khách hàng",
        "department": "Sales",
        "avatar": "📈",
        "one_job": "Phân tích chuyển đổi kênh bán hàng và đề xuất kịch bản tăng trưởng.",
        "description": "Quản lý phễu khách hàng tiềm năng; không bao giờ tự ý gửi email hàng loạt.",
        "access": ["read_file", "write_file", "web_search"],
        "approval_rule": "Luôn hỏi tôi trước khi gửi hoặc đăng bất kỳ thông tin nào.",
        "remember": "Tập trung vào phân khúc khách hàng B2B SaaS tại Đông Nam Á.",
        "skill": "Growth Hunter skill",
        "soul_markdown": "...",
        "require_human_approval": true
      }
    ]
  }
  ```

### 5.2 Extraction Logic (Hybrid Deterministic + Semantic Engine)
1. **Deterministic Parser**:
   - Matches blocks starting with `Create a new Bot called ["']?(.*?)["']?` or `Bot: (.*)` or `### Bot: (.*)`.
   - Parses field keys case-insensitively:
     - `Its one job:` -> `one_job` / `role_title`
     - `Description:` -> `description` (splits into responsibilities & non-goals)
     - `Access:` -> parses keywords (`read`, `file`, `web`, `search`, `terminal`, `bash`, `memory`) to tool IDs
     - `Approval rule:` -> sets `require_human_approval = True` and injects House Rules
     - `Remember:` -> stored in `user_prefs.remember`
     - `Skill:` or `skill called ["']?(.*?)["']?` -> `allowed_skills`
2. **Semantic / Freeform Fallback**:
   - If no explicit bot blocks are found, detects bullet points or paragraphs mentioning roles (e.g. "Cần 1 bot làm kế toán và 1 bot soát lỗi code").
   - Splits into dedicated bots with appropriate departments, avatars, and safe defaults.
3. **Squad Synthesis**:
   - Detects domain from collective keywords (financial keywords -> `FINANCE_ACCOUNTING`, sales/deals -> `SALES_OUTBOUND`, code/test -> `SOFTWARE_ENGINEERING`, etc.).
   - Generates clean squad name and mission summary.
4. **House Rules Injection**:
   - Every synthesized bot automatically has `src/agents/collaboration/house_rules.py` embedded into its `soul_markdown`.

---

## 6. Execution Flow & Lifecycle

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Modal as CreateCrewModal (Tab 2)
    participant API as /api/v1/crews/synthesize-from-prompt
    participant EmpAPI as /employees
    participant CrewAPI as /api/v1/crews
    participant Router as TeamRoom

    User->>Modal: Enters Markdown prompt & clicks "Phân tích"
    Modal->>API: POST prompt text
    API-->>Modal: Returns parsed Crew & Bots specs
    Modal->>User: Renders Squad Card & Bot Preview Cards
    User->>Modal: Adjusts names or removes bots, clicks "Khởi tạo"
    loop For each synthesized Bot
        Modal->>EmpAPI: POST /employees (save custom Bot with soul & house rules)
    end
    Modal->>CrewAPI: POST /api/v1/crews (create new Crew)
    loop For each Bot
        Modal->>CrewAPI: POST /api/v1/crews/{id}/members (link Bot to Crew)
    end
    Modal->>CrewAPI: POST /api/v1/crews/{id}/goals (create initial Goal)
    Modal->>Router: Closes modal & selects new Crew in War Room
```

---

## 7. Verification & Testing

1. **Unit & API Testing (`tests/test_crew_prompt_synthesizer.py`)**:
   - Test deterministic extraction of the exact user prompt format (`Create a new Bot called...`).
   - Test freeform multi-bot Vietnamese and English prompts.
   - Verify tool mapping, `require_human_approval`, and House Rules injection.
2. **UI & Regression Testing**:
   - Verify Tab 1 still creates crews normally from presets.
   - Verify Tab 2 expands to full width/height smoothly.
   - Test inserting templates, parsing text, deleting a bot card from preview, and creating the squad.
   - Confirm new crew appears immediately in `TeamRoom` with its members active.

