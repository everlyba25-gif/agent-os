# Freeform Prompt & Markdown Crew and Bots Creation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Enable users to define and assemble custom AI crews and specialized bots via freeform text or Markdown prompts in a maximized modal UI (`width: min(96vw, 1260px)`, `height: min(92vh, 880px)`), with automatic extraction, visual preview cards, and one-click database instantiation, while 100% preserving the existing preset/manual workflow.

**Architecture:** 
- A dedicated backend synthesizer (`src/agents/collaboration/crew_synthesizer.py`) implementing deterministic pattern parsing for standard bot/squad templates and semantic keyword matching for freeform text, with automatic tool mapping and House Rules injection.
- A new API endpoint `POST /api/v1/crews/synthesize-from-prompt` exposing this capability.
- An expanded frontend modal (`web/src/components/crews/CreateCrewModal.tsx`) featuring a 2-tab navigation bar (Tab 1: Presets & Manual; Tab 2: Freeform Prompt & Markdown), quick snippet insertion, an interactive preview section with individual bot cards, and an atomic creation loop saving bots to `/employees` and linking them into `/api/v1/crews`.

**Tech Stack:** FastAPI, Python 3.10+, Pydantic, React (Next.js client component), Lucide React, Pytest.

## Global Constraints

- **Preserve Existing Flow**: Tab 1 must retain 100% of current functionality, presets, state management, and submit handling.
- **Maximized Modal Dimensions**: Modal shell must use `width: min(96vw, 1260px)` and `height: min(92vh, 880px)` with flexbox layout.
- **House Rules Safety**: Every bot synthesized from natural language or markdown must have immutable House Rules injected into its `soul_markdown` and have `require_human_approval = True`.
- **Vanilla CSS Consistency**: All styles must use inline styles or existing `globals.css` variables without introducing external Tailwind dependencies.

---

### Task 1: Backend Synthesizer Engine & Unit Tests

**Files:**
- Create: `src/agents/collaboration/crew_synthesizer.py`
- Create: `tests/test_crew_prompt_synthesizer.py`

**Interfaces:**
- Produces: `synthesize_crew_and_bots(prompt: str) -> Dict[str, Any]` returning `{"status": "success", "crew": {...}, "bots": [...]}`.

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_crew_prompt_synthesizer.py
import pytest
from src.agents.collaboration.crew_synthesizer import synthesize_crew_and_bots

def test_synthesize_from_structured_bot_template():
    raw_prompt = """
    Tạo đội ngũ phát triển sản phẩm SaaS mới.
    
    Create a new Bot called "Payment Hunter".
    Its one job: Rà soát các giao dịch thanh toán Stripe bất thường và đối soát hóa đơn VAT.

    Description: Phụ trách toàn bộ webhook thanh toán và đối soát giao dịch; tuyệt đối không tự ý hoàn tiền khi chưa có lệnh.

    Access: stripe_api, read_file, write_file, web_search. Don't give it access to anything else.

    Approval rule: always ask me before sending, buying, posting, deleting or submitting anything.

    Remember: Doanh nghiệp chỉ dùng tiền tệ VND và USD. Khách hàng VIP được miễn phí chuyển khoản.

    When it's created, run the job once with me watching. Then save the method as a skill called "payment_hunter_skill".
    """
    result = synthesize_crew_and_bots(raw_prompt)
    assert result["status"] == "success"
    assert "crew" in result
    assert "bots" in result
    assert len(result["bots"]) == 1
    
    bot = result["bots"][0]
    assert bot["name"] == "Payment Hunter"
    assert "Stripe" in bot["one_job"] or "thanh toán" in bot["one_job"]
    assert "read_file" in bot["access"]
    assert "write_file" in bot["access"]
    assert bot["require_human_approval"] is True
    assert "QUY TẮC VẬN HÀNH BẤT BIẾN" in bot["soul_markdown"] or "HOUSE RULES" in bot["soul_markdown"]
    assert bot["skill"] == "payment_hunter_skill"

def test_synthesize_from_multi_bot_markdown():
    raw_prompt = """
    # Squad Tăng Trưởng B2B
    Mục tiêu: Tìm kiếm khách hàng tiềm năng và gửi đề xuất hợp tác.
    
    Create a new Bot called "Lead Prospector".
    Its one job: Cào dữ liệu doanh nghiệp từ web và lập danh sách 50 khách hàng tiềm năng.
    Description: Sở hữu danh sách leads; không tự ý gửi email.
    Access: web_search, read_file, write_file.
    Approval rule: Hỏi tôi trước khi xuất file.
    Remember: Ưu tiên ngành Logistics.
    
    Create a new Bot called "Email Drafter".
    Its one job: Soạn email chào hàng cá nhân hóa cho từng lead.
    Description: Viết thư nháp; không gửi email thật.
    Access: read_file, write_file.
    Approval rule: Luôn trình duyệt trước khi gửi.
    Remember: Tone giọng lịch sự, chuyên nghiệp.
    """
    result = synthesize_crew_and_bots(raw_prompt)
    assert result["status"] == "success"
    assert len(result["bots"]) == 2
    names = [b["name"] for b in result["bots"]]
    assert "Lead Prospector" in names
    assert "Email Drafter" in names
    assert result["crew"]["domain_type"] == "SALES_OUTBOUND"

def test_synthesize_from_freeform_vietnamese_text():
    raw_prompt = "Tôi muốn lập một đội ngũ kế toán gồm 1 bot chuyên đọc hóa đơn PDF và 1 bot lập báo cáo doanh thu Excel hàng tháng."
    result = synthesize_crew_and_bots(raw_prompt)
    assert result["status"] == "success"
    assert len(result["bots"]) >= 2
    assert result["crew"]["domain_type"] == "FINANCE_ACCOUNTING"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_crew_prompt_synthesizer.py -v`  
Expected: FAIL with `ModuleNotFoundError: No module named 'src.agents.collaboration.crew_synthesizer'`

- [ ] **Step 3: Implement `src/agents/collaboration/crew_synthesizer.py`**

Implement deterministic pattern parsing regex for:
- Bot blocks: `Create a new Bot called ["']?(.*?)["']?` or `### Bot: (.*)`
- Properties: `Its one job:`, `Description:`, `Access:`, `Approval rule:`, `Remember:`, `Skill:` or `skill called ["']?(.*?)["']?`
- Tool mapping: Maps keywords (`read`, `write`, `search`, `terminal`, `code`, `memory`) to valid tools (`read_file`, `write_file`, `web_search`, `terminal`, `memory`).
- House Rules injection: Appends `HOUSE_RULES` from `src.agents.collaboration.house_rules`.
- Fallback heuristic extraction for freeform paragraphs.
- Squad classification into domain types: `FINANCE_ACCOUNTING`, `HR_RECRUITMENT`, `SALES_OUTBOUND`, `WRITING_STUDIO`, `SOFTWARE_ENGINEERING`, or `GENERAL`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_crew_prompt_synthesizer.py -v`  
Expected: PASS with 3 passed tests.

- [ ] **Step 5: Commit**

```bash
git add src/agents/collaboration/crew_synthesizer.py tests/test_crew_prompt_synthesizer.py
git commit -m "feat(crews): implement backend crew and bots prompt synthesizer engine"
```

---

### Task 2: Backend API Endpoint `POST /api/v1/crews/synthesize-from-prompt`

**Files:**
- Modify: `src/api/crews_router.py:40-75`
- Test: `tests/test_crew_prompt_synthesizer.py`

**Interfaces:**
- Consumes: `synthesize_crew_and_bots` from `src.agents.collaboration.crew_synthesizer`.
- Produces: `POST /api/v1/crews/synthesize-from-prompt` accepting `{"prompt": str}` and returning parsed JSON.

- [ ] **Step 1: Add API test case to `tests/test_crew_prompt_synthesizer.py`**

```python
from fastapi.testclient import TestClient
from src.api.main import app

def test_api_synthesize_endpoint():
    client = TestClient(app)
    response = client.post("/api/v1/crews/synthesize-from-prompt", json={
        "prompt": "Create a new Bot called \"Security Guard\". Its one job: Audit source code for vulnerabilities."
    })
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert len(data["bots"]) == 1
    assert data["bots"][0]["name"] == "Security Guard"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_crew_prompt_synthesizer.py::test_api_synthesize_endpoint -v`  
Expected: FAIL with 404 or 405 Method Not Allowed.

- [ ] **Step 3: Implement endpoint in `src/api/crews_router.py`**

Add endpoint:
```python
class SynthesizeCrewPromptPayload(BaseModel):
    prompt: str

@crews_router.post("/synthesize-from-prompt")
async def synthesize_crew_from_prompt_api(payload: SynthesizeCrewPromptPayload):
    """Parses a natural language or Markdown prompt into structured Crew & Bots definitions."""
    if not payload.prompt or len(payload.prompt.strip()) < 5:
        raise HTTPException(status_code=400, detail="Vui lòng cung cấp nội dung mô tả ít nhất 5 ký tự.")
    
    from src.agents.collaboration.crew_synthesizer import synthesize_crew_and_bots
    try:
        return synthesize_crew_and_bots(payload.prompt)
    except Exception as e:
        logger.exception("Failed to synthesize crew from prompt")
        raise HTTPException(status_code=500, detail=str(e))
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_crew_prompt_synthesizer.py -v`  
Expected: All tests pass.

- [ ] **Step 5: Commit**

```bash
git add src/api/crews_router.py tests/test_crew_prompt_synthesizer.py
git commit -m "feat(api): add POST /api/v1/crews/synthesize-from-prompt endpoint"
```

---

### Task 3: Modal Dimension Maximization & 2-Tab Navigation

**Files:**
- Modify: `web/src/components/crews/CreateCrewModal.tsx`

**Interfaces:**
- Consumes: Modal props `isOpen`, `onClose`, `onCrewCreated`.
- Produces: Expanded modal shell `width: min(96vw, 1260px)`, `height: min(92vh, 880px)` and tab switcher between `presets_manual` and `freeform_prompt`.

- [ ] **Step 1: Add tab state and update modal container styles**

In `web/src/components/crews/CreateCrewModal.tsx`:
- Add state: `const [activeTab, setActiveTab] = useState<'presets_manual' | 'freeform_prompt'>('presets_manual');`
- Update modal shell style:
  ```tsx
  width: 'min(96vw, 1260px)',
  height: 'min(92vh, 880px)',
  maxHeight: '94vh',
  ```
- Add Segmented Tab Control directly below modal Header:
  - Tab 1: "Chọn Mẫu & Thủ Công" (`presets_manual`)
  - Tab 2: "Mô tả Tự do (Prompt / Markdown)" (`freeform_prompt`)
- Wrap existing preset selection and form fields inside `{activeTab === 'presets_manual' && (...)}`.

- [ ] **Step 2: Verify existing Tab 1 renders cleanly without regression**

Check that opening the modal shows the tabs and Tab 1 still contains all previous inputs, presets, CoS, bot checkboxes, and submit buttons.

- [ ] **Step 3: Commit**

```bash
git add web/src/components/crews/CreateCrewModal.tsx
git commit -m "feat(web): expand CreateCrewModal dimensions and add 2-tab navigation"
```

---

### Task 4: Frontend Tab 2: Editor, Quick Templates & Synthesizer Call

**Files:**
- Modify: `web/src/components/crews/CreateCrewModal.tsx`

**Interfaces:**
- Consumes: `getApiUrl('/api/v1/crews/synthesize-from-prompt')`.
- Produces: Freeform markdown editor with quick template insertion, character count, and extraction trigger.

- [ ] **Step 1: Add state variables for Tab 2 in `CreateCrewModal.tsx`**

```tsx
const [freeformPrompt, setFreeformPrompt] = useState<string>('');
const [isSynthesizing, setIsSynthesizing] = useState<boolean>(false);
const [synthesizedCrew, setSynthesizedCrew] = useState<any | null>(null);
const [synthesizedBots, setSynthesizedBots] = useState<any[]>([]);
const [synthError, setSynthError] = useState<string | null>(null);
```

- [ ] **Step 2: Add quick template insertion handlers**

```tsx
const handleInsertBotTemplate = () => {
  const template = `Create a new Bot called "Bot Name".
Its one job: [Mô tả nhiệm vụ duy nhất bot phụ trách].

Description: [Phạm vi sở hữu và những việc tuyệt đối không đụng vào].

Access: read_file, write_file, web_search. Ask me to connect anything it doesn't have yet. Don't give it access to anything else.

Approval rule: always ask me before sending, buying, posting, deleting or submitting anything.

Remember: [Các nguyên tắc, sở thích, người liên quan hoặc ngoại lệ cần nhớ].

When it's created, run the job once with me watching. Then save the method as a skill called "bot_name_skill".
`;
  setFreeformPrompt(prev => prev ? `${prev}\n\n${template}` : template);
};

const handleInsertFullSquadTemplate = () => {
  const squadTemplate = `# Đội Ngũ Tăng Trưởng Doanh Số & Vận Hành Khách Hàng
Mục tiêu: Quản lý phễu khách hàng, chuẩn bị báo giá tự động và kiểm toán hợp đồng.

Create a new Bot called "Growth Specialist".
Its one job: Phân tích nguồn khách hàng tiềm năng và xếp hạng mức độ ưu tiên.
Description: Quản lý dữ liệu phễu; không tự ý gửi email marketing hàng loạt.
Access: web_search, read_file, write_file.
Approval rule: Luôn xin ý kiến trước khi gửi bất kỳ liên hệ nào ra bên ngoài.
Remember: Tập trung vào khách hàng phân khúc B2B tại Việt Nam.

Create a new Bot called "Contract Auditor".
Its one job: Soát lỗi điều khoản pháp lý và cảnh báo nghĩa vụ phạt trong hợp đồng.
Description: Đọc và phân tích file PDF hợp đồng; không chỉnh sửa file gốc.
Access: read_file, memory.
Approval rule: Báo cáo ngay mọi rủi ro tài chính trên 50 triệu VNĐ.
Remember: Áp dụng chuẩn luật thương mại hiện hành.
`;
  setFreeformPrompt(squadTemplate);
};
```

- [ ] **Step 3: Implement `handleSynthesize` API call**

```tsx
const handleSynthesize = async () => {
  if (!freeformPrompt.trim()) {
    setSynthError('Vui lòng nhập nội dung mô tả đội ngũ hoặc bot.');
    return;
  }
  setIsSynthesizing(true);
  setSynthError(null);
  try {
    const res = await fetch(getApiUrl('/api/v1/crews/synthesize-from-prompt'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ prompt: freeformPrompt })
    });
    if (!res.ok) {
      const errData = await res.json();
      throw new Error(errData.detail || 'Không thể phân tích mô tả.');
    }
    const data = await res.json();
    setSynthesizedCrew(data.crew);
    setSynthesizedBots(data.bots || []);
  } catch (err: any) {
    setSynthError(err.message || 'Lỗi khi phân tích prompt.');
  } finally {
    setIsSynthesizing(false);
  }
};
```

- [ ] **Step 4: Commit**

```bash
git add web/src/components/crews/CreateCrewModal.tsx
git commit -m "feat(web): implement Tab 2 editor, template snippets, and synthesis call"
```

---

### Task 5: Frontend Tab 2: Visual Preview Cards & Atomic Instantiation

**Files:**
- Modify: `web/src/components/crews/CreateCrewModal.tsx`

**Interfaces:**
- Consumes: Extracted `synthesizedCrew` and `synthesizedBots`.
- Produces: Editable Squad Summary Card, Bot Preview Cards with deletion, and batch instantiation to `/employees` and `/api/v1/crews`.

- [ ] **Step 1: Render Visual Preview Cards**

Build the preview UI:
- **Squad Summary Card**:
  - Editable Crew Name and Description inputs.
  - Domain Badge (e.g. `SOFTWARE_ENGINEERING`, `FINANCE_ACCOUNTING`, etc.).
  - CoS indicator.
- **Extracted Bot Cards Grid**:
  - Each card shows:
    - Avatar, Name, Role Title.
    - Delete button (`✕`) calling `setSynthesizedBots(prev => prev.filter(b => b.id !== bot.id))`.
    - 🎯 **One Job**: Highlighted box.
    - 📋 **Description**: Scope & boundaries.
    - 🔑 **Access / Tools**: Badges for allowed tools (`read_file`, `write_file`, `web_search`, etc.).
    - 🛡️ **Approval Rule**: Tag showing human approval requirement.
    - 🧠 **Remember**: Note pill.
    - ⚡ **Skill**: Target skill badge.

- [ ] **Step 2: Implement One-Click Batch Creation (`handleLaunchFromPrompt`)**

```tsx
const handleLaunchFromPrompt = async () => {
  if (!synthesizedCrew || !synthesizedCrew.name.trim()) return;
  setLoading(true);
  setError(null);
  try {
    // 1. Create each synthesized Bot via /employees
    const createdBotIds: string[] = [];
    for (const bot of synthesizedBots) {
      try {
        const empRes = await fetch(getApiUrl('/employees'), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            id: bot.id,
            name: bot.name,
            role_title: bot.role_title,
            department: bot.department || 'Operations',
            avatar: bot.avatar || '🤖',
            is_human: false,
            soul_markdown: bot.soul_markdown,
            allowed_tools: bot.access || ['read_file', 'write_file', 'memory'],
            allowed_skills: bot.skill ? [bot.skill] : [],
            user_prefs: { remember: bot.remember },
            require_human_approval: true,
            model: 'deepseek/deepseek-v4-flash'
          })
        });
        if (empRes.ok) {
          createdBotIds.push(bot.id);
        }
      } catch (botErr) {
        console.warn(`Failed to save bot ${bot.name}:`, botErr);
      }
    }

    // 2. Create Crew record
    const crewRes = await fetch(getApiUrl('/api/v1/crews'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: synthesizedCrew.name.trim(),
        description: synthesizedCrew.description.trim(),
        chief_of_staff_id: synthesizedCrew.chief_of_staff_id || 'emp_projects_manager_01',
        status: 'active',
        domain_type: synthesizedCrew.domain_type || 'GENERAL'
      })
    });
    if (!crewRes.ok) {
      const data = await crewRes.json();
      throw new Error(data.detail || 'Không thể tạo đội ngũ.');
    }
    const createdCrew = await crewRes.json();

    // 3. Link Bots to Crew as SPECIALIST members
    for (const botId of createdBotIds) {
      await fetch(getApiUrl(`/api/v1/crews/${createdCrew.id}/members`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          employee_id: botId,
          role_type: 'SPECIALIST',
          priority_order: 1
        })
      });
    }

    // 4. Create Initial Goal
    await fetch(getApiUrl(`/api/v1/crews/${createdCrew.id}/goals`), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        title: `Mục Tiêu Điều Hành — ${createdCrew.name}`,
        description: synthesizedCrew.description || `Mục tiêu khởi tạo cho ${createdCrew.name}`,
        priority: 'HIGH'
      })
    });

    onCrewCreated(createdCrew);
    onClose();
  } catch (err: any) {
    setError(err.message || 'Lỗi khi khởi tạo Đội ngũ từ mô tả.');
  } finally {
    setLoading(false);
  }
};
```

- [ ] **Step 3: Commit**

```bash
git add web/src/components/crews/CreateCrewModal.tsx
git commit -m "feat(web): complete visual preview cards and batch crew instantiation"
```

---

### Task 6: End-to-End Verification & Polish

**Files:**
- Test: `tests/test_crew_prompt_synthesizer.py`
- Modify: `web/src/components/crews/CreateCrewModal.tsx`

- [ ] **Step 1: Run complete backend test suite**

Run: `pytest tests/test_crew_prompt_synthesizer.py -v`  
Expected: All tests PASS.

- [ ] **Step 2: Verify responsive styling & scrolling behavior**

- Modal header stays fixed while both left and right panes scroll smoothly when content overflows.
- In desktop mode (>900px), Tab 2 renders side-by-side (Left: editor, Right: preview).
- If no bots have been parsed yet, the right pane displays an informative helper placeholder with clear guidance.

- [ ] **Step 3: Commit final updates**

```bash
git add web/src/components/crews/CreateCrewModal.tsx tests/
git commit -m "chore(crews): polish responsive layout and verify end-to-end crew creation"
```

