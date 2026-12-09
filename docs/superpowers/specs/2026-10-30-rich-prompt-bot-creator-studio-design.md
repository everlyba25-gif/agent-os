# Design Specification: Rich Prompt Bot Creator Studio in Crew Setup

**Date**: 2026-10-30  
**Status**: Draft (Ready for User Review)  
**Topic**: Upgrading the Inline Bot Creator in Tab 1 into a Rich Prompt & Markdown Studio with Concise Vietnamese Labels and Icon-First Minimalism  
**Target File**: `web/src/components/crews/CreateCrewModal.tsx`

---

## 1. Executive Summary & Problem Analysis

### 1.1 The Problem
- The current inline bot creator inside Tab 1 ("3. BIÊN CHẾ ĐỘI NGŨ BOTS") only asks for a name, a role title, and an avatar.
- This creates an incomplete bot profile without defined core mission (*One Job*), boundaries (*Scope & Non-goals*), safe tool permissions (*Access*), approval protocols (*Approval Rules*), memory preferences (*Remember*), or target skills.
- The UI was overly simplistic and did not match the rigorous, freeform prompt capabilities available in Tab 2.

### 1.2 The Solution
- Replace the simplistic 2-field form with a **Rich Prompt Bot Creator Studio** directly inside Tab 1.
- Provide quick template buttons to insert structured bot definitions matching the user's standardized format.
- Integrate automatic extraction via the existing backend synthesizer (`/api/v1/crews/synthesize-from-prompt`), parsing the text into a structured profile with **House Rules** automatically injected.
- Render an **Extracted Bot Preview Card** with clear attributes (One Job, Scope, Access, Rule, Remember, Skill).
- Allow one-click saving to `/employees` and automatically select the new bot into the crew's specialists list.
- **Language & UX Principle**: Use concise, natural Vietnamese labels; leverage clean vector icons for self-explanatory actions (e.g. `X`, `Trash2`, `Copy`, `Plus`) to avoid visual clutter.

---

## 2. UI & UX Specifications

### 2.1 Concise Vietnamese Labels & Icon-First Minimalism
- Action buttons:
  - Close: `<X size={15} />` (icon-only with tooltip) or compact `"Đóng"`.
  - Clear: `<Trash2 size={14} />` (icon-only).
  - Extract/Parse: `<Sparkles size={14} /> Phân tích`.
  - Save & Add to Crew: `<Plus size={14} /> Thêm vào đội`.
- Attribute Section Labels (Concise Vietnamese):
  - **🎯 Nhiệm vụ chính** (*One Job*): Khung viền nhấn màu tím, tóm tắt việc duy nhất bot làm.
  - **📋 Ranh giới** (*Scope & Non-goals*): Những việc bot phụ trách và tuyệt đối không đụng vào.
  - **🔑 Công cụ** (*Access*): Chip công cụ (`read_file`, `write_file`, `web_search`, `terminal`, `memory`).
  - **🛡️ Phê duyệt** (*Approval rule*): Huy hiệu cảnh báo yêu cầu người duyệt kèm House Rules.
  - **🧠 Ghi nhớ** (*Remember*): Thẻ ghi nhớ quy tắc/ngoại lệ.
  - **⚡ Kỹ năng** (*Skill*): Tên kỹ năng dự kiến lưu lại.

### 2.2 Template Snippets
Quick-insert chips with clear, short Vietnamese titles:
- `📋 Mẫu chuẩn`:
  ```markdown
  Create a new Bot called "[Tên Bot]".
  Its one job: [Nhiệm vụ duy nhất bot phụ trách].

  Description: [Phạm vi sở hữu và những việc tuyệt đối không đụng vào].

  Access: read_file, write_file, web_search. Don't give it access to anything else.

  Approval rule: Luôn hỏi tôi trước khi gửi, mua, đăng, xóa hoặc gửi bất kỳ thông tin nào.

  Remember: [Các nguyên tắc, sở thích, người liên quan hoặc ngoại lệ cần nhớ].

  When it's created, run the job once with me watching. Then save the method as a skill called "[Tên Bot] skill".
  ```
- `🥊 Phản biện` (*Sparring Partner*): Bot rà soát lỗ hổng chiến lược.
- `📋 Trợ lý điều hành` (*Executive Assistant*): Bot tổng hợp báo cáo sáng và điều phối.
- `🔍 Kiểm toán phễu` (*Funnel Auditor*): Bot kiểm toán trải nghiệm người dùng và tỷ lệ chuyển đổi.

---

## 3. Component Architecture & State Flow

### 3.1 State Management in `CreateCrewModal.tsx`
```tsx
// Inline Bot Creator State
const [botPrompt, setBotPrompt] = useState<string>('');
const [isParsingBot, setIsParsingBot] = useState<boolean>(false);
const [parsedBot, setParsedBot] = useState<SynthesizedBotCardData | null>(null);
const [botParseError, setBotParseError] = useState<string | null>(null);
```

### 3.2 Parsing Flow
1. User enters or edits text in `botPrompt`.
2. User clicks `<Sparkles size={14} /> Phân tích`.
3. Calls `POST /api/v1/crews/synthesize-from-prompt` with `{ prompt: botPrompt }`.
4. If `data.bots && data.bots.length > 0`, takes the first extracted bot and sets `setParsedBot(data.bots[0])`.
5. Renders the interactive preview card.

### 3.3 Persistence & Squad Selection Flow
1. User clicks `<Plus size={14} /> Thêm vào đội`.
2. Posts full employee payload to `/employees`:
   - `id`: `parsedBot.id`
   - `name`: `parsedBot.name`
   - `role_title`: `parsedBot.role_title`
   - `department`: `parsedBot.department || 'Operations'`
   - `avatar`: `parsedBot.avatar || '🤖'`
   - `is_human`: `false`
   - `soul_markdown`: `parsedBot.soul_markdown`
   - `allowed_tools`: `parsedBot.access`
   - `allowed_skills`: `parsedBot.skill ? [parsedBot.skill] : []`
   - `user_prefs`: `{ remember: parsedBot.remember }`
   - `require_human_approval`: `true`
   - `model`: `'deepseek/deepseek-v4-flash'`
3. Appends new bot to `availableBots` state.
4. Appends `parsedBot.id` to `selectedSpecialists`.
5. Closes the inline creator and resets prompt state.

---

## 4. Verification & Testing

1. **Unit & API Testing**: Backend `tests/test_crew_prompt_synthesizer.py` already validates bot prompt extraction.
2. **Frontend Type Safety**: Run `cd web && npx tsc --noEmit` with 0 errors.
3. **Manual Verification**:
   - Open modal, go to Tab 1.
   - Click `+ Tạo Bot mới`.
   - Click `📋 Mẫu chuẩn` -> Prompt fills in.
   - Click `Phân tích` -> Bot preview card appears with One Job, Ranh giới, Công cụ, Phê duyệt, Ghi nhớ.
   - Click `Thêm vào đội` -> Bot is saved to `/employees` and automatically selected in the squad checklist.

