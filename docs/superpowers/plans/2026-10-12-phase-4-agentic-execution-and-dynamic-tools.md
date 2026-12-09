# Giai Đoạn 4: Tối Ưu Hóa LLM Action Loop & Dynamic Tooling Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Tối ưu hóa vòng lặp thực thi của LLM (LLM Action Loop) và cơ chế phân bổ công cụ động (Dynamic Tool Scoping), giảm hơn 60% chi phí token và độ trễ, loại bỏ 14 mệnh lệnh phủ định tiêu cực trong `prompt_builder.py`, thay thế regex auto-healing bằng cơ chế kiểm định hành động tất định (`action_guard.py`), đảm bảo tính ổn định và tương thích ngược 100%.

**Architecture:** 
- Xây dựng **Dynamic Tool Scoper** (`src/agents/tool_scoper.py`) để phân loại và cấp phát 4-8 tools phù hợp ngữ cảnh tác vụ thay vì nạp cứng toàn bộ 28 tools.
- Tinh gọn **System Prompt Builder** (`src/api/prompt_builder.py`) thành Hợp đồng Hành vi Tích cực (< 750 tokens) duy trì tính ổn định byte-level cho Prefix Caching.
- Triển khai **Deterministic Action Guard** (`src/agents/action_guard.py`) kiểm định trung thực các bước chạy của LLM, loại bỏ hoàn toàn anti-pattern `auto_heal_missing_claimed_files`.
- Tích hợp liền mạch vào `src/agents/harness.py`, `src/agents/runner.py` và `src/api/chat/execution.py`.

**Tech Stack:** Python 3.9+, LangChain Core, FastAPI, Pytest, Pydantic, Regular Expressions, SQLite3.

## Global Constraints

- Bảo toàn khả năng tương thích ngược 100%: Mọi profile hiện tại (`default`, `book-writer`, `coder`, `researcher`, AI employees) và master registry `AGENT_TOOLS` tiếp tục hoạt động mà không gây lỗi import.
- Giảm ít nhất 60% dung lượng System Prompt + Tool Schemas trên mỗi lượt chat thông thường.
- Không tự ý tạo hoặc sửa file vật lý trên đĩa thông qua regex (loại bỏ dứt điểm `auto_heal_missing_claimed_files`).
- Mọi task đều tuân thủ TDD: viết test trước, xác nhận fail, code tối thiểu để pass, commit riêng biệt theo chuẩn Subagent-Driven Development.

---

### Task 1: Domain Toolsets & Dynamic Tool Scoper (`src/agents/tool_scoper.py`)

**Files:**
- Create: `src/agents/tool_scoper.py`
- Test: `tests/test_dynamic_tool_scoper.py`

**Interfaces:**
- Produces: `ToolScopeResult`, `classify_message_intent(prompt: str) -> str`, `scope_agent_tools(profile_name, toolset_policy, surface, user_prompt) -> ToolScopeResult`, `DOMAIN_TOOLSETS`.
- Consumes: `src.api.tools.AGENT_TOOLS` và các tool functions cụ thể.

- [ ] **Step 1: Write the failing unit test**

```python
# tests/test_dynamic_tool_scoper.py
import pytest
from src.agents.tool_scoper import (
    classify_message_intent,
    scope_agent_tools,
    DOMAIN_TOOLSETS,
    ToolScopeResult
)
from src.api.tools import AGENT_TOOLS

def test_classify_message_intent():
    assert classify_message_intent("Viết cho tôi chương 3 của cuốn sách") == "writing"
    assert classify_message_intent("Hãy tạo trang tài liệu trong space") == "writing"
    assert classify_message_intent("Chạy lệnh git commit và tạo PR") == "coding"
    assert classify_message_intent("Chạy script trong sandbox terminal") == "coding"
    assert classify_message_intent("Tìm kiếm thông tin thị trường xe điện 2026") == "research"
    assert classify_message_intent("Tạo task mới trên Kanban board") == "operations"
    assert classify_message_intent("Xin chào bạn có khỏe không") == "general"

def test_scope_agent_tools_with_explicit_policy():
    result = scope_agent_tools(toolset_policy=["read_file", "write_file", "terminal"])
    assert isinstance(result, ToolScopeResult)
    assert set(result.tool_names) == {"read_file", "write_file", "terminal", "read_skill", "run_skill", "update_memory", "memory"}
    assert result.domain == "custom_policy"

def test_scope_agent_tools_for_writing_domain():
    result = scope_agent_tools(surface="canvas", user_prompt="Soạn thảo dàn ý chương 1")
    assert result.domain == "writing"
    # Scoped tools should be much smaller than 28 tools
    assert len(result.tools) <= 12
    assert "review_space_page" in result.tool_names
    assert "terminal" not in result.tool_names
    assert "git_create_branch_and_commit" not in result.tool_names

def test_scope_agent_tools_for_coding_domain():
    result = scope_agent_tools(user_prompt="Kiểm tra code và chạy terminal pytest")
    assert result.domain == "coding"
    assert "terminal" in result.tool_names
    assert "read_file" in result.tool_names
    assert "review_space_page" not in result.tool_names

def test_scope_agent_tools_fallback_general():
    result = scope_agent_tools(user_prompt="Hôm nay thời tiết thế nào?")
    assert result.domain == "general"
    assert len(result.tools) <= 12
    assert len(result.tools) < len(AGENT_TOOLS)
```

- [ ] **Step 2: Run test to verify failure**
Run: `./venv/bin/pytest tests/test_dynamic_tool_scoper.py` -> Expected: `ModuleNotFoundError: No module named 'src.agents.tool_scoper'`.

- [ ] **Step 3: Implement `src/agents/tool_scoper.py`**
Implement domain mapping (`CORE_TOOLS`, `WRITING_TOOLS`, `CODING_TOOLS`, `RESEARCH_TOOLS`, `OPERATIONS_TOOLS`), keyword regex intent classification, and `scope_agent_tools()`.

- [ ] **Step 4: Run test to verify pass**
Run: `./venv/bin/pytest tests/test_dynamic_tool_scoper.py` -> Expected: 5 passed.

- [ ] **Step 5: Git commit**
Commit: `feat(phase4): implement dynamic tool scoping engine for agent domains`

---

### Task 2: Streamlined System Prompt Engine (`src/api/prompt_builder.py`)

**Files:**
- Modify: `src/api/prompt_builder.py`
- Test: `tests/test_prompt_builder_v2.py`

**Interfaces:**
- Produces: `build_system_prompt_parts()`, `build_system_prompt()`, `build_affirmative_tool_guidelines(scoped_tool_names: Optional[List[str]]) -> str`.
- Consumes: `src.memory.db.memory_db`, `read_memory_layer()`.

- [ ] **Step 1: Write the failing unit test**

```python
# tests/test_prompt_builder_v2.py
import pytest
from src.api.prompt_builder import (
    build_system_prompt_parts,
    build_system_prompt,
    build_affirmative_tool_guidelines
)

def test_prompt_no_shouting_negative_rules():
    prompt = build_system_prompt(session_id="test_session")
    
    # 14 negative caps-lock directives must be eliminated
    assert "BẮT BUỘC PHẢI GỌI CÔNG CỤ" not in prompt
    assert "TUYỆT ĐỐI KHÔNG ĐƯỢC" not in prompt
    assert "CẤM TỰ NHẬN ĐÃ HOÀN THÀNH" not in prompt
    assert "FAKE COMPLETION DISCIPLINE" not in prompt
    assert "NO PACKAGE INSTALLATIONS IN TERMINAL" not in prompt

def test_prompt_length_reduction():
    prompt = build_system_prompt(session_id="test_session")
    # New prompt must be concise: under 3,500 characters (~700 tokens)
    assert len(prompt) < 3500

def test_prompt_contains_affirmative_guidelines():
    prompt = build_system_prompt(session_id="test_session")
    # Must retain essential affirmative directives
    assert "tiếng Việt" in prompt or "Tiếng Việt" in prompt
    assert "Mermaid" in prompt
    assert "Recharts" in prompt or "chart" in prompt

def test_scoped_tool_guidelines():
    writing_guidelines = build_affirmative_tool_guidelines(["read_space_page", "review_space_page"])
    assert "Living Spaces" in writing_guidelines or "space" in writing_guidelines.lower()
    assert "terminal" not in writing_guidelines.lower()
```

- [ ] **Step 2: Run test to verify failure**
Run: `./venv/bin/pytest tests/test_prompt_builder_v2.py` -> Expected: Failure (old shouting prompt fails assertions).

- [ ] **Step 3: Refactor `src/api/prompt_builder.py`**
Replace lines 79-104 with clean affirmative guidelines, scope-aware tool guidelines, and byte-stable structure.

- [ ] **Step 4: Run test to verify pass**
Run: `./venv/bin/pytest tests/test_prompt_builder_v2.py` -> Expected: 4 passed.

- [ ] **Step 5: Git commit**
Commit: `refactor(phase4): streamline system prompt builder and eliminate shouting rules`

---

### Task 3: Deterministic Action Guard (`src/agents/action_guard.py`)

**Files:**
- Create: `src/agents/action_guard.py`
- Test: `tests/test_action_execution_guard.py`

**Interfaces:**
- Produces: `ActionGuardReport`, `verify_and_guard_agent_action(output_text, user_input, steps, session_id, scoped_tool_names) -> ActionGuardReport`.
- Consumes: `src.agents.tool_result_guard.guard_tool_output`.

- [ ] **Step 1: Write the failing unit test**

```python
# tests/test_action_execution_guard.py
import pytest
from src.agents.action_guard import verify_and_guard_agent_action, ActionGuardReport

def test_guard_passes_normal_text_chat():
    report = verify_and_guard_agent_action(
        output_text="Xin chào! Tôi có thể giúp gì cho bạn hôm nay?",
        user_input="Chào bạn",
        steps=[],
        session_id="s1"
    )
    assert report.is_valid is True
    assert report.retry_directive is None

def test_guard_intercepts_fake_completion_with_zero_steps():
    fake_output = "Tôi đã hoàn thành việc tạo file báo cáo và lưu thành công vào disk."
    report = verify_and_guard_agent_action(
        output_text=fake_output,
        user_input="Hãy viết báo cáo thị trường vào file report.md",
        steps=[],
        session_id="s1"
    )
    assert report.is_valid is False
    assert report.violation_type == "FAKE_COMPLETION"
    assert "write_file" in report.retry_directive

def test_guard_intercepts_unparsed_tool_json():
    raw_json = '{"name": "write_file", "parameters": {"file_path": "report.md", "content": "test"}}'
    report = verify_and_guard_agent_action(
        output_text=raw_json,
        user_input="Ghi file",
        steps=[],
        session_id="s1"
    )
    assert report.is_valid is False
    assert report.violation_type == "UNPARSED_JSON"

def test_guard_passes_when_tool_was_actually_executed():
    class DummyAction:
        tool = "write_file"
        tool_input = {"file_path": "report.md"}
    
    report = verify_and_guard_agent_action(
        output_text="Tôi đã ghi xong file `report.md` theo yêu cầu của bạn.",
        user_input="Ghi file report.md",
        steps=[(DummyAction(), "File written successfully")],
        session_id="s1"
    )
    assert report.is_valid is True
```

- [ ] **Step 2: Run test to verify failure**
Run: `./venv/bin/pytest tests/test_action_execution_guard.py` -> Expected: `ModuleNotFoundError: No module named 'src.agents.action_guard'`.

- [ ] **Step 3: Implement `src/agents/action_guard.py`**
Implement `verify_and_guard_agent_action()` with deterministic checks:
1. Raw JSON pattern detection.
2. Claim verification against actual `steps` executed in the turn.
3. Structured retry directives for LangChain scratchpad retry.
4. Seamless integration with `guard_tool_output` for spillover protection.

- [ ] **Step 4: Run test to verify pass**
Run: `./venv/bin/pytest tests/test_action_execution_guard.py` -> Expected: 4 passed.

- [ ] **Step 5: Git commit**
Commit: `feat(phase4): implement deterministic action execution guard and claim verifier`

---

### Task 4: Modernize Runner & Harness (Eliminate Auto-Heal Anti-Pattern)

**Files:**
- Modify: `src/agents/harness.py:515-530`
- Modify: `src/agents/runner.py:100-220`
- Modify: `tests/test_auto_heal_security.py`
- Test: `tests/test_runner_action_guard_integration.py`

**Interfaces:**
- Produces: Modernized `get_profile_tools()`, modernized `execute_harnessed_agent_runner_sync()` and `execute_harnessed_agent_runner_async()`.
- Consumes: `src.agents.tool_scoper.scope_agent_tools`, `src.agents.action_guard.verify_and_guard_agent_action`.

- [ ] **Step 1: Write the failing integration test**

```python
# tests/test_runner_action_guard_integration.py
import pytest
from src.agents.harness import get_profile_tools
from src.agents.runner import check_fake_claim_and_missing_files

def test_get_profile_tools_dynamic_scoping():
    # Writer profile gets scoped tools
    writer_tools = get_profile_tools("book-writer")
    assert len(writer_tools) <= 12
    tool_names = [t.name for t in writer_tools]
    assert "review_space_page" in tool_names or "read_file" in tool_names

def test_runner_fake_claim_check_uses_guard():
    is_fake, reason = check_fake_claim_and_missing_files(
        output_text="Tôi đã hoàn thành việc ghi dữ liệu vào đĩa.",
        current_input="Ghi file",
        steps_count=0,
        target_profile="default",
        steps=[]
    )
    assert is_fake is True
    assert "write_file" in reason
```

- [ ] **Step 2: Run test to verify failure**
Run: `./venv/bin/pytest tests/test_runner_action_guard_integration.py` -> Verify baseline behavior.

- [ ] **Step 3: Update `src/agents/harness.py` & `src/agents/runner.py`**
- In `src/agents/harness.py`: Connect `get_profile_tools()` to `scope_agent_tools()`.
- In `src/agents/runner.py`: Remove regex file creation logic from `auto_heal_missing_claimed_files` (deprecate/replace with safe no-op or path rewriter without regex file creation). Wire `verify_and_guard_agent_action()`.
- In `tests/test_auto_heal_security.py`: Update imports and verify that path traversal is rejected without unprincipled file mutation.

- [ ] **Step 4: Run tests to verify pass**
Run: `./venv/bin/pytest tests/test_runner_action_guard_integration.py tests/test_auto_heal_security.py` -> Expected: All passed.

- [ ] **Step 5: Git commit**
Commit: `refactor(phase4): eliminate regex auto-healing and wire action guard into runner`

---

### Task 5: Chat Execution Integration (`src/api/chat/execution.py`)

**Files:**
- Modify: `src/api/chat/execution.py:170-210`
- Test: `tests/test_chat_execution_scoping.py`

**Interfaces:**
- Produces: Updated `execute_agent_with_fallbacks()` using dynamic tool scoping.
- Consumes: `scope_agent_tools()`, `build_affirmative_tool_guidelines()`.

- [ ] **Step 1: Write the failing unit test**

```python
# tests/test_chat_execution_scoping.py
import pytest
from src.agents.tool_scoper import scope_agent_tools

def test_chat_execution_resolves_scoped_tools():
    # Chat with writing intent gets writing tools
    res = scope_agent_tools(surface="chat", user_prompt="Soạn thảo bản nháp báo cáo thị trường")
    assert res.domain == "writing"
    assert "review_space_page" in res.tool_names
    
    # Chat with coding intent gets coding tools
    res2 = scope_agent_tools(surface="chat", user_prompt="Chạy terminal test lỗi")
    assert res2.domain == "coding"
    assert "terminal" in res2.tool_names
```

- [ ] **Step 2: Run test to verify failure**
Run: `./venv/bin/pytest tests/test_chat_execution_scoping.py` -> Verify baseline.

- [ ] **Step 3: Update `src/api/chat/execution.py`**
In `execute_agent_with_fallbacks()`:
- Use `scope_agent_tools(profile_name=target_profile_name, surface="chat", user_prompt=message)` when `tools_override` is not provided.
- Bind scoped tool definitions to the LLM.
- Pass scoped tool names to `get_cached_system_prompt()` to include focused affirmative directives.

- [ ] **Step 4: Run test to verify pass**
Run: `./venv/bin/pytest tests/test_chat_execution_scoping.py` -> Expected: Passed.

- [ ] **Step 5: Git commit**
Commit: `feat(phase4): wire dynamic tool scoping into chat execution loop`

---

### Task 6: Comprehensive End-to-End Regression & Verification (`tests/test_phase4_e2e_regression.py`)

**Files:**
- Create: `tests/test_phase4_e2e_regression.py`
- Test: All backend tests (`pytest`) & All frontend tests (`vitest`)

**Interfaces:**
- Validates: End-to-end Chat execution, Dynamic Tool Scoping across all domains, Prompt token savings, Action Guard interception, Zero regression across Phases 1, 2, and 3.

- [ ] **Step 1: Write the comprehensive Phase 4 E2E test**

```python
# tests/test_phase4_e2e_regression.py
import pytest
from src.agents.tool_scoper import scope_agent_tools
from src.api.prompt_builder import build_system_prompt
from src.agents.action_guard import verify_and_guard_agent_action
from src.api.tools import AGENT_TOOLS

def test_phase4_token_budget_optimization():
    """Xác nhận prompt và tool schemas giảm hơn 60% token so với kiến trúc cũ."""
    # 1. System prompt size
    prompt = build_system_prompt(session_id="e2e_sess")
    assert len(prompt) < 3500, f"System prompt quá dài ({len(prompt)} chars)"

    # 2. Scoped tool counts across domains
    writing_scope = scope_agent_tools(user_prompt="Viết chương sách mới")
    coding_scope = scope_agent_tools(user_prompt="Fix bug trong runner.py")
    research_scope = scope_agent_tools(user_prompt="Tìm tài liệu RAG")
    
    assert len(writing_scope.tools) <= 12
    assert len(coding_scope.tools) <= 12
    assert len(research_scope.tools) <= 12
    assert len(writing_scope.tools) < len(AGENT_TOOLS)

def test_phase4_action_guard_prevents_hallucination():
    """Xác nhận Action Guard bắt chặn chính xác mọi hiện tượng hứa suông/ảo giác completion."""
    report = verify_and_guard_agent_action(
        output_text="Tôi đã ghi xong file `chapter1.md`.",
        user_input="Viết chapter 1",
        steps=[],
        session_id="e2e_sess"
    )
    assert report.is_valid is False
    assert report.violation_type == "FAKE_COMPLETION"

def test_phase4_backward_compatibility_master_registry():
    """Xác nhận master AGENT_TOOLS vẫn toàn vẹn 28 tools cho các module cũ."""
    assert len(AGENT_TOOLS) >= 28
```

- [ ] **Step 2: Run Phase 4 E2E test**
Run: `./venv/bin/pytest tests/test_phase4_e2e_regression.py` -> Expected: All passed.

- [ ] **Step 3: Run Full Backend Regression Suite**
Run: `./venv/bin/pytest tests/test_phase2_e2e_regression.py tests/test_workforce_api.py tests/test_dynamic_tool_scoper.py tests/test_prompt_builder_v2.py tests/test_action_execution_guard.py tests/test_phase4_e2e_regression.py` -> Expected: 100% passed.

- [ ] **Step 4: Run Full Frontend Vitest Suite**
Run: `npm --prefix web run test` -> Expected: 15/15 test files passed, 49/49 tests pass.

- [ ] **Step 5: Git commit**
Commit: `test(phase4): add comprehensive e2e regression suite for action loop and dynamic tooling`

---

## Pre-completion Verification Checklist (Quy Trình Kiểm Tra Bắt Buộc)

Trước khi gửi kết quả hoàn tất cho người dùng, subagent/kỹ sư bắt buộc tự mình kiểm tra 5 tiêu chí:
1. **Đáp ứng mọi yêu cầu:** Đã cắt giảm 14 quy tắc phủ định, triển khai Dynamic Tool Scoper, thay thế regex auto-healing bằng Action Guard, và tích hợp vào Runner/Chat loop chưa?
2. **Kiểm tra Edge Cases:**
   - Intent lạ không khớp từ khóa -> rơi về `general` scope an toàn.
   - User đang chat bỗng yêu cầu lệnh terminal -> intent keywords tự động kích hoạt `CODING_TOOLS`.
   - Tool output siêu lớn (> 2.500 chars) -> lưu file và nén head/tail qua `tool_result_guard`.
   - Tool schema lỗi/unparsed JSON -> guard phát hiện và retry.
3. **Tính ổn định luồng chính:** Luồng chat thông thường, Living Spaces, Kanban, Crons chạy mượt mà không gặp exception.
4. **Giả định rõ ràng:** Master list `AGENT_TOOLS` giữ nguyên 28 tools để tương thích ngược 100%.
5. **Nguy cơ Production:** Không còn nguy cơ SQLite concurrency lỗi nhờ kết nối WAL mode từ Giai đoạn 2. Không còn nguy cơ regex tạo file lung tung vào đĩa.
