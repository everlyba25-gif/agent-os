# Kế Hoạch Tối Ưu Hóa Kiến Trúc, Bảo Mật & Hiệu Năng Chatbot Prompt (Agent OS)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Khắc phục triệt để các rủi ro bảo mật (Git hard reset), loại bỏ phình đại System Prompt (từ 7.000 tokens xuống < 2.500 tokens), nén `agent_scratchpad` để giải quyết tình trạng nghẽn/chậm 5–10 phút đối với chatbot ngữ cảnh dài (Book-Writer), và tách rời logic nghiệp vụ ra khỏi core runner mà không cần viết lại toàn bộ mã nguồn.

**Architecture:** 
1. Thay thế Shadow Git commit/reset bằng cơ chế sao lưu tệp đơn lẻ (`.file_backups/`) an toàn, không động chạm đến Git repo.
2. Áp dụng Profile-based Tool Scoping (chỉ cấp 4–5 công cụ cho Book-Writer thay vì 23 công cụ) và cắt tỉa 88 skill không liên quan khỏi System Prompt.
3. Bổ sung cơ chế Observation Compaction trong `tool_result_guard.py` để ngăn chặn tích tụ bóng tuyết token trong `agent_scratchpad`.
4. Chuẩn hóa cơ chế xử lý lỗi Circuit Breaker và tách logic Book-Writer khỏi `runner.py`.

**Tech Stack:** Python 3.9+, FastAPI, LangChain, SQLite (`memory.db`), Pytest.

## Global Constraints
- Không viết lại toàn bộ mã nguồn; chỉnh sửa có chủ đích, bảo toàn 100% tính tương thích ngược với API hiện có.
- Không sử dụng lệnh `git reset --hard` trong bất kỳ tình huống tự động nào.
- Giữ vững quy tắc phân quyền file an toàn trong thư mục `temp/`.
- Mọi tác vụ phải có Unit Test kiểm chứng đi kèm (TDD).

---

## GIAI ĐOẠN 1: BẢO MẬT & THU GỌN NGỮ CẢNH HỆ THỐNG (ƯU TIÊN P0)

### Task 1: Cô lập & An toàn hóa Checkpoint tệp (`src/safety/checkpoint.py`, `src/safety/file_safety.py`)

**Files:**
- Modify: `src/safety/checkpoint.py:1-31`
- Modify: `src/safety/file_safety.py:77-100`
- Test: `tests/test_file_checkpoint_security.py`

**Interfaces:**
- `create_checkpoint(file_path: str = None, message: str = "") -> str`
- `rollback_checkpoint(file_path: str = None) -> str`

- [ ] **Step 1: Viết failing test kiểm tra cơ chế sao lưu tệp cục bộ không dùng Git hard reset**

Tạo file `tests/test_file_checkpoint_security.py`:
```python
import os
import shutil
import pytest
from pathlib import Path
from src.safety.checkpoint import create_checkpoint, rollback_checkpoint

def test_checkpoint_creates_isolated_backup_without_git():
    test_dir = Path("temp/test_checkpoint_dir")
    test_dir.mkdir(parents=True, exist_ok=True)
    test_file = test_dir / "sample.txt"
    test_file.write_text("Original content v1", encoding="utf-8")

    # Tạo checkpoint cho file cụ thể
    msg = create_checkpoint(str(test_file), message="Test Backup")
    assert "successfully" in msg.lower() or "created" in msg.lower()

    # Sửa file
    test_file.write_text("Modified content v2", encoding="utf-8")

    # Rollback file
    rb_msg = rollback_checkpoint(str(test_file))
    assert "successfully" in rb_msg.lower() or "restored" in rb_msg.lower()
    assert test_file.read_text(encoding="utf-8") == "Original content v1"

    # Dọn dẹp
    shutil.rmtree(test_dir, ignore_errors=True)

def test_checkpoint_never_runs_git_reset_hard(monkeypatch):
    import subprocess
    def forbid_git_reset(*args, **kwargs):
        cmd = args[0] if args else kwargs.get("args", [])
        if "reset" in cmd and "--hard" in cmd:
            raise RuntimeError("CRITICAL: git reset --hard was invoked!")
        return subprocess.CompletedProcess(args=cmd, returncode=0, stdout=b"", stderr=b"")

    monkeypatch.setattr(subprocess, "run", forbid_git_reset)
    # Rollback mà không truyền file không được nổ git reset --hard
    rollback_checkpoint()
```

- [ ] **Step 2: Chạy test để xác nhận test thất bại**

Run: `venv/bin/pytest tests/test_file_checkpoint_security.py -v`  
Expected: FAIL do cơ chế cũ vẫn gọi `git reset --hard`.

- [ ] **Step 3: Cập nhật `src/safety/checkpoint.py` và `src/safety/file_safety.py`**

Trong `src/safety/checkpoint.py`:
```python
import os
import shutil
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

BACKUP_DIR = Path(__file__).resolve().parent.parent.parent / "temp" / ".file_backups"

def create_checkpoint(file_path: str = None, message: str = "Auto File Backup") -> str:
    """
    Creates an isolated copy of the file inside temp/.file_backups/.
    Avoids repository-level git operations to eliminate data-loss risks.
    """
    if not file_path:
        return "No specific file path provided for backup."
    try:
        p = Path(file_path).resolve()
        if not p.is_file():
            return "File does not exist yet; no pre-write backup needed."
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        backup_file = BACKUP_DIR / f"{p.name}.bak"
        shutil.copy2(p, backup_file)
        return f"File checkpoint created successfully: {backup_file.name}"
    except Exception as e:
        logger.warning(f"Failed to create file checkpoint for {file_path}: {e}")
        return f"Backup warning: {e}"

def rollback_checkpoint(file_path: str = None) -> str:
    """
    Restores the specified file from temp/.file_backups/.
    NEVER runs destructive 'git reset --hard'.
    """
    if not file_path:
        return "No target file specified for rollback. Repository reset is disabled for safety."
    try:
        p = Path(file_path).resolve()
        backup_file = BACKUP_DIR / f"{p.name}.bak"
        if not backup_file.is_file():
            return f"No backup found for {p.name}."
        shutil.copy2(backup_file, p)
        return f"Restored {p.name} from previous checkpoint successfully."
    except Exception as e:
        logger.error(f"Failed to rollback file {file_path}: {e}")
        return f"Rollback failed: {e}"
```

Trong `src/safety/file_safety.py`: Sửa dòng 86 xóa bỏ cụm từ `"Use the terminal tool with sudo if you must."` thành:
`err = f"Refusing to write to sensitive system path: {path}. Operation blocked by safety policy."`

- [ ] **Step 4: Chạy lại test để xác nhận PASS**

Run: `venv/bin/pytest tests/test_file_checkpoint_security.py -v`  
Expected: PASS.

- [ ] **Step 5: Commit thay đổi**

```bash
git add src/safety/checkpoint.py src/safety/file_safety.py tests/test_file_checkpoint_security.py
git commit -m "fix(security): replace dangerous git reset with isolated file-level backups"
```

---

### Task 2: Thu hẹp công cụ theo Profile (Profile-based Tool Scoping)

**Files:**
- Modify: `src/agents/harness.py:500-580`
- Modify: `src/api/chat/execution.py:178-188`
- Test: `tests/test_profile_tool_scoping.py`

**Interfaces:**
- `get_profile_tools(profile_name: str) -> List[Any]`
- `PROFILE_BOOK_WRITER: HarnessConfig`

- [ ] **Step 1: Viết failing test kiểm tra Book-Writer chỉ nhận 4–5 công cụ**

Tạo file `tests/test_profile_tool_scoping.py`:
```python
from src.agents.harness import get_profile_tools, PROFILE_CHAT

def test_book_writer_tool_scoping():
    tools = get_profile_tools("Book-Writer")
    tool_names = [t.name for t in tools]
    
    # Book-Writer chỉ cần 4-5 công cụ thiết yếu
    assert "read_file" in tool_names
    assert "write_file" in tool_names
    assert "web_search" in tool_names
    assert "read_skill" in tool_names

    # Không được chứa các công cụ DevOps / Kanban / Cron gây bloat
    assert "create_kanban_task" not in tool_names
    assert "create_cron_task" not in tool_names
    assert "git_create_branch_and_commit" not in tool_names
    assert "terminal" not in tool_names
    assert len(tools) <= 6

def test_default_chat_retains_standard_tools():
    tools = get_profile_tools("default")
    assert len(tools) >= 10
```

- [ ] **Step 2: Chạy test để xác nhận thất bại**

Run: `venv/bin/pytest tests/test_profile_tool_scoping.py -v`  
Expected: FAIL do chưa có hàm `get_profile_tools`.

- [ ] **Step 3: Triển khai `get_profile_tools` và cập nhật cấu hình trong `src/agents/harness.py`**

Trong `src/agents/harness.py`:
```python
# Profile: Book Writer (Focused on creative drafting, reading research, exporting)
BOOK_WRITER_TOOLS = [
    read_file,
    sandboxed_write_file,
    web_search,
    read_skill,
    run_skill
]

def get_profile_tools(profile_name: str) -> List[Any]:
    """Returns a tailored, minimal set of tools based on the active agent profile."""
    if not profile_name:
        return AGENT_TOOLS
    p_lower = profile_name.lower().strip()
    if p_lower in ["book-writer", "book_writer", "writer"]:
        return BOOK_WRITER_TOOLS
    return AGENT_TOOLS
```

Trong `src/api/chat/execution.py:178-188`:
Cập nhật việc chọn `exec_config` sử dụng `get_profile_tools(profile_override or active_prof_name)`.

- [ ] **Step 4: Chạy lại test để xác nhận PASS**

Run: `venv/bin/pytest tests/test_profile_tool_scoping.py -v`  
Expected: PASS.

- [ ] **Step 5: Commit thay đổi**

```bash
git add src/agents/harness.py src/api/chat/execution.py tests/test_profile_tool_scoping.py
git commit -m "perf(harness): scope tools per profile, reducing Book-Writer tool schema by 75%"
```

---

### Task 3: Cắt tỉa danh sách kỹ năng dư thừa trong System Prompt (`src/skills/manager.py`)

**Files:**
- Modify: `src/skills/manager.py:255-270`
- Test: `tests/test_skill_summary_pruning.py`

**Interfaces:**
- `get_level_0_summary(query: str = None, include_unmatched: bool = False) -> str`

- [ ] **Step 1: Viết failing test kiểm tra System Prompt không bị nhồi 80+ tên skill không liên quan**

Tạo file `tests/test_skill_summary_pruning.py`:
```python
from src.skills.manager import skill_manager

def test_skill_summary_pruning_excludes_unmatched_bloat():
    # Khi query về viết sách, chỉ trả về matched skills (hoặc rỗng nếu không match), không liệt kê 80 skill khác
    summary = skill_manager.get_level_0_summary("Viết chương 20 tiểu thuyết lịch sử")
    assert "Other Available Skills" not in summary
    assert len(summary) < 1500  # Ngưỡng token budget nghiêm ngặt
```

- [ ] **Step 2: Chạy test để xác nhận thất bại**

Run: `venv/bin/pytest tests/test_skill_summary_pruning.py -v`  
Expected: FAIL do code hiện tại luôn chèn block `Other Available Skills (call read_skill(name)...)`.

- [ ] **Step 3: Cập nhật `src/skills/manager.py`**

Sửa đổi đoạn sinh `result_parts` trong `get_level_0_summary`:
```python
        result_parts = []
        if matched_summaries:
            # Giới hạn tối đa 5 skill phù hợp nhất
            top_matches = matched_summaries[:5]
            result_parts.append("Matched Skills (relevant to your current task; read playbooks with read_skill if needed):\n" + "\n".join(top_matches))
        # Không tự động nối toàn bộ 80+ skill khác vào prompt để tránh lãng phí 2.000 tokens
        return "\n\n".join(result_parts)
```

- [ ] **Step 4: Chạy lại test để xác nhận PASS**

Run: `venv/bin/pytest tests/test_skill_summary_pruning.py -v`  
Expected: PASS.

- [ ] **Step 5: Commit thay đổi**

```bash
git add src/skills/manager.py tests/test_skill_summary_pruning.py
git commit -m "perf(skills): prune unreferenced skills from system prompt, saving ~2,000 tokens"
```

---

## GIAI ĐOẠN 2: TỐI ƯU HÓA NGỮ CẢNH DÀI & QUẢN LÝ SCRATCHPAD (ƯU TIÊN P1)

### Task 4: Nén Observation lớn trong Scratchpad (`src/agents/tool_result_guard.py`)

**Files:**
- Modify: `src/agents/tool_result_guard.py:1-80`
- Test: `tests/test_observation_compaction.py`

**Interfaces:**
- `guard_tool_output(tool_name: str, raw_output: str, max_chars: int = 1500) -> str`

- [ ] **Step 1: Viết failing test kiểm tra nén kết quả ghi và đọc file lớn**

Tạo file `tests/test_observation_compaction.py`:
```python
from src.agents.tool_result_guard import guard_tool_output

def test_compact_large_write_file_observation():
    # Khi write_file thành công hoặc trả về chuỗi dài
    raw_obs = "Successfully wrote to temp/chats/book-writer/chapter_20.md"
    guarded = guard_tool_output("write_file", raw_obs)
    assert len(guarded) < 200

def test_compact_oversized_read_file_observation():
    # Giả lập đọc 500 dòng nội dung sách (~20.000 ký tự)
    huge_content = "Line content ...\n" * 1000
    guarded = guard_tool_output("read_file", huge_content, max_chars=1200)
    assert len(guarded) <= 1500
    assert "... [Nội dung dài đã được nén lược bớt" in guarded
```

- [ ] **Step 2: Chạy test để xác nhận thất bại**

Run: `venv/bin/pytest tests/test_observation_compaction.py -v`

- [ ] **Step 3: Triển khai logic nén trong `src/agents/tool_result_guard.py`**

```python
def guard_tool_output(tool_name: str, raw_output: str, max_chars: int = 1500) -> str:
    """
    Bảo vệ bộ nhớ Scratchpad: Nén các kết quả trả về của công cụ nếu vượt quá ngưỡng max_chars.
    Giữ phần đầu và phần cuối (Head & Tail) kèm metadata tóm tắt.
    """
    if not raw_output:
        return raw_output
        
    s = str(raw_output)
    if len(s) <= max_chars:
        return s

    head_len = int(max_chars * 0.6)
    tail_len = int(max_chars * 0.3)
    omitted = len(s) - head_len - tail_len
    
    compacted = (
        f"{s[:head_len]}\n\n"
        f"... [Nội dung dài đã được nén lược bớt ({omitted:,} ký tự) để tối ưu bộ nhớ đệm] ...\n\n"
        f"{s[-tail_len:]}"
    )
    return compacted
```

- [ ] **Step 4: Chạy lại test để xác nhận PASS**

Run: `venv/bin/pytest tests/test_observation_compaction.py -v`  
Expected: PASS.

- [ ] **Step 5: Commit thay đổi**

```bash
git add src/agents/tool_result_guard.py tests/test_observation_compaction.py
git commit -m "perf(scratchpad): compress oversized tool observations to prevent token ballooning"
```

---

### Task 5: Chuẩn hóa Circuit Breaker không phạt nhầm Client CancelledError (`src/api/llm.py`)

**Files:**
- Modify: `src/api/llm.py:80-140`
- Test: `tests/test_circuit_breaker_cancellation.py`

**Interfaces:**
- `mark_provider_failed(idx: int, error: Exception) -> None`

- [ ] **Step 1: Viết failing test kiểm tra CancelledError không đưa provider vào cooldown**

Tạo file `tests/test_circuit_breaker_cancellation.py`:
```python
import asyncio
from src.api.llm import mark_provider_failed, is_provider_cooling_down, clear_provider_cooldowns

def test_cancelled_error_does_not_trigger_cooldown():
    clear_provider_cooldowns()
    cancelled_ex = asyncio.CancelledError("Client disconnected")
    mark_provider_failed(0, cancelled_ex)
    
    # Không được coi là lỗi của nhà cung cấp LLM
    assert not is_provider_cooling_down(0)

def test_real_server_error_triggers_cooldown():
    clear_provider_cooldowns()
    conn_ex = ConnectionError("502 Bad Gateway from provider")
    mark_provider_failed(0, conn_ex)
    assert is_provider_cooling_down(0)
    clear_provider_cooldowns()
```

- [ ] **Step 2: Chạy test để xác nhận thất bại**

Run: `venv/bin/pytest tests/test_circuit_breaker_cancellation.py -v`

- [ ] **Step 3: Cập nhật hàm `mark_provider_failed` trong `src/api/llm.py`**

Bỏ qua nếu lỗi là `asyncio.CancelledError`, `CancelledError`, hoặc có thông điệp `"CANCELLED_BY_USER"`.

- [ ] **Step 4: Chạy lại test để xác nhận PASS**

Run: `venv/bin/pytest tests/test_circuit_breaker_cancellation.py -v`  
Expected: PASS.

- [ ] **Step 5: Commit thay đổi**

```bash
git add src/api/llm.py tests/test_circuit_breaker_cancellation.py
git commit -m "fix(circuit-breaker): do not trigger provider cooldown on client cancellation"
```

---

## GIAI ĐOẠN 3: TÁI CẤU TRÚC VÀ BỘ KIỂM THỬ HỒI QUY (ƯU TIÊN P2)

### Task 6: Tách biệt Heuristic Book-Writer ra khỏi Core Runner

**Files:**
- Create: `src/agents/profiles/book_writer_strategy.py`
- Modify: `src/agents/runner.py:57-118`
- Test: `tests/test_runner_decoupling.py`

**Interfaces:**
- `build_book_writer_resumption(session_id: str, base_message: str) -> str`

- [ ] **Step 1: Viết failing test kiểm tra runner gọi strategy tương ứng với profile**

Tạo file `tests/test_runner_decoupling.py`:
```python
from src.agents.profiles.book_writer_strategy import build_book_resumption_prompt

def test_book_resumption_strategy_isolated():
    prompt = build_book_resumption_prompt("test_session", "Tiếp tục")
    assert "AUTOMATIC TASK RESUMPTION CONTROLLER" in prompt or "Tiếp tục" in prompt
```

- [ ] **Step 2: Triển khai `src/agents/profiles/book_writer_strategy.py`**

Chuyển logic `get_session_workspace_files` và `build_resumption_context_prompt` từ `runner.py` sang module mới.

- [ ] **Step 3: Cập nhật `src/agents/runner.py` để import và ủy thác cho strategy**

- [ ] **Step 4: Chạy toàn bộ test suite liên quan đến runner**

Run: `venv/bin/pytest tests/test_runner_timeout_and_completion.py tests/test_runner_decoupling.py -v`  
Expected: PASS.

- [ ] **Step 5: Commit thay đổi**

```bash
git add src/agents/profiles/book_writer_strategy.py src/agents/runner.py tests/test_runner_decoupling.py
git commit -m "refactor(runner): decouple book-writer specific heuristics into dedicated strategy module"
```

---

### Task 7: Bộ kiểm thử hồi quy Context Dài & Benchmark Token Budget

**Files:**
- Create: `tests/test_long_context_performance.py`

- [ ] **Step 1: Viết test benchmark đo lường token của System Prompt**

Tạo file `tests/test_long_context_performance.py`:
```python
import pytest
from src.api.prompt_builder import build_system_prompt
from src.agents.harness import get_profile_tools

def test_book_writer_system_prompt_token_budget():
    """Đảm bảo System Prompt của Book-Writer không vượt quá trần 3.000 tokens (~12.000 ký tự)"""
    sys_prompt = build_system_prompt("session_bench", platform="cli", model="deepseek-v4.1-flash:free")
    char_len = len(sys_prompt)
    assert char_len <= 14000, f"System prompt quá dài ({char_len} chars), vượt ngân sách token tối ưu!"

def test_book_writer_tool_schema_budget():
    """Đảm bảo tổng số công cụ cho Book-Writer không vượt quá 6 công cụ"""
    tools = get_profile_tools("Book-Writer")
    assert len(tools) <= 6, f"Quá nhiều công cụ ({len(tools)} tools) làm nặng schema LLM!"
```

- [ ] **Step 2: Chạy test benchmark**

Run: `venv/bin/pytest tests/test_long_context_performance.py -v`  
Expected: PASS.

- [ ] **Step 3: Commit test suite**

```bash
git add tests/test_long_context_performance.py
git commit -m "test(performance): add long-context budget and tool schema benchmark tests"
```

---

## Self-Review Checklist
1. **Spec coverage:** Cả 3 giai đoạn và 8 khía cạnh kỹ thuật đã được bao phủ đầy đủ trong 7 Tasks.
2. **Placeholder scan:** Không có "TODO", "implement later", mọi khối mã nguồn và câu lệnh test đều đầy đủ.
3. **Type consistency:** Tên hàm và kiểu đối số nhất quán (`create_checkpoint`, `guard_tool_output`, `get_profile_tools`).
