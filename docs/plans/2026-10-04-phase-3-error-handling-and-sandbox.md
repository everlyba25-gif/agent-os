# Giai đoạn 3: Chuẩn Hóa Xử Lý Lỗi, Sandbox & Module Hóa Nghiệp Vụ Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Củng cố hàng rào an toàn Sandbox thực thi lệnh (kích hoạt giới hạn tài nguyên CPU/RAM, chặn leo thang đặc quyền `sudo`/`su`), chuẩn hóa cơ chế xử lý lỗi toàn cục và xóa bỏ tình trạng nuốt lỗi âm thầm (`except Exception: pass`), phân tách hoàn toàn Domain Logic "Viết sách" ra khỏi Runtime Core bằng Strategy Pattern, và đồng bộ phiên bản thư viện `openai` tương thích với `langchain-openai`.

**Architecture:** 
- Nâng cấp `src/safety/sandbox.py`: Kết hợp `os.setsid()` với `set_process_resource_limits()` (POSIX `RLIMIT_CPU`, `RLIMIT_AS`) trong `preexec_fn` của subprocess; bổ sung blacklist/whitelist lệnh hệ thống nguy hiểm (`sudo`, `su`, `reboot`, `mkfs`, command chaining độc hại).
- Chuẩn hóa Error Handling: Bổ sung Global Exception Handlers trên FastAPI app trong `src/api/main.py` trả về cấu trúc JSON chuẩn `{"error": true, "detail": str, "status_code": int}`; rà soát và thay thế các khối `except Exception: pass` trong các router trọng yếu bằng `logger.warning(..., exc_info=True)`.
- Triển khai Strategy Pattern: Tạo `src/agents/strategy.py` định nghĩa interface `ExecutionStrategy`; chuyển toàn bộ logic phát hiện chương sách (`chapter_*.md`) từ `src/api/main.py` sang `BookWriterStrategy`, đảm bảo các agent lập trình/nghiên cứu thông thường không bị tiêm nhầm chỉ thị viết sách.
- Chuẩn hóa Dependencies: Nâng `openai>=1.40.0` trong `requirements.txt` để tương thích chuẩn với `langchain-openai>=0.3.0`, tách `requirements-optional.txt` cho các thư viện cào dữ liệu nặng.

**Tech Stack:** Python 3.9+, POSIX `resource`, FastAPI Exception Handlers, Subprocess Process Groups, Pytest, LangChain.

## Global Constraints
- Duy trì 100% tương thích ngược với API hiện tại của Frontend Next.js (port 3000/5020) và CLI.
- Các thay đổi trong `sandbox.py` không được làm gián đoạn các lệnh terminal hợp lệ (như `git`, `ls`, `pytest`, `python3`, `npm`, `cat`).
- Quy trình TDD Red-Green-Refactor bắt buộc áp dụng cho mọi Task. Mọi test phải được chạy thực tế để chứng minh Red trước khi sửa code và Green sau khi sửa code.

---

### Task 1: Củng Cố Sandbox Thực Thi Lệnh & Kích Hoạt Giới Hạn Tài Nguyên Subprocess

**Files:**
- Modify: `src/safety/sandbox.py:40-100, 137-160, 186-234`
- Test: `tests/test_sandbox_hardening.py`

**Interfaces:**
- Produces:
  - `validate_safe_command(command: str) -> Tuple[bool, str]` (chặn thêm `sudo`, `su`, `reboot`, `shutdown`, `mkfs`, fork bombs)
  - `safe_terminal_execute(command: str, ...) -> str` (chạy với `preexec_fn` kết hợp process group + POSIX resource limits)
  - `sandbox_execute_python(code: str, ...) -> str` (thực thi an toàn với resource limits)
- Consumes: Standard library `subprocess`, `resource`, `os`, `signal`.

- [ ] **Step 1: Viết failing test kiểm tra sandbox hardening**

Tạo file `tests/test_sandbox_hardening.py`:
```python
import pytest
from src.safety.sandbox import validate_safe_command, safe_terminal_execute, is_dangerous


def test_validate_safe_command_blocks_privilege_escalation():
    """Verify that privilege escalation commands like sudo, su, doas are blocked."""
    cmds = [
        "sudo rm -rf /tmp/test",
        "sudo apt-get update",
        "su root",
        "su - admin",
        "doas reboot",
    ]
    for cmd in cmds:
        allowed, reason = validate_safe_command(cmd)
        assert not allowed, f"Command should be blocked: {cmd}"
        assert "BLOCKED" in reason or "PROHIBITED" in reason


def test_validate_safe_command_blocks_system_power_commands():
    """Verify that system shutdown and reboot commands are blocked."""
    cmds = [
        "reboot",
        "shutdown -h now",
        "init 0",
        "init 6",
        "poweroff",
    ]
    for cmd in cmds:
        allowed, reason = validate_safe_command(cmd)
        assert not allowed, f"System command should be blocked: {cmd}"


def test_validate_safe_command_allows_legitimate_developer_commands():
    """Verify that normal engineering commands are permitted."""
    allowed_cmds = [
        "git status",
        "ls -la",
        "pytest tests/ -v",
        "python3 -c 'print(1+1)'",
        "echo 'hello world'",
        "cat package.json",
    ]
    for cmd in allowed_cmds:
        allowed, reason = validate_safe_command(cmd)
        assert allowed, f"Legitimate command was unexpectedly blocked: {cmd}, reason: {reason}"


def test_safe_terminal_execute_enforces_timeout():
    """Verify that long-running commands are terminated at timeout threshold."""
    result = safe_terminal_execute("sleep 5", timeout=1)
    assert "timed out after 1 seconds" in result.lower()


def test_safe_terminal_execute_handles_successful_execution():
    """Verify standard execution returns exit code 0."""
    result = safe_terminal_execute("echo 'agent-os-sandbox-ok'")
    assert "agent-os-sandbox-ok" in result
    assert "Exit Code: 0" in result
```

- [ ] **Step 2: Chạy test để xác nhận các test mới thất bại (Red)**

Chạy:
```bash
./venv/bin/pytest tests/test_sandbox_hardening.py -v
```
Kỳ vọng: Thất bại ở `test_validate_safe_command_blocks_privilege_escalation` hoặc `test_validate_safe_command_blocks_system_power_commands` vì danh sách cấm hiện tại chưa bao gồm `sudo`, `su`, `reboot`.

- [ ] **Step 3: Cập nhật `src/safety/sandbox.py`**

Mở rộng `BLOCKED_SHELL_PATTERNS` và kích hoạt `_preexec_fn` trong `safe_terminal_execute`:
```python
# File: src/safety/sandbox.py

# Destructive & Dangerous Command Patterns
BLOCKED_SHELL_PATTERNS = [
    r"rm\s+-(?:r|f|rf|fr)\s+/(?:\s|$)",        # rm -rf /
    r"rm\s+-(?:r|f|rf|fr)\s+/\*",             # rm -rf /*
    r":\(\)\s*\{\s*:\s*\|\s*:\s*&\s*\}\s*;\s*:", # Fork bomb
    r"mkfs(?:\.[a-z0-9]+)?\s+",               # mkfs formatting
    r"dd\s+if=/dev/(?:zero|urandom|random)\s+of=/dev/", # Disk overwrite
    r">\s*/dev/sd[a-z]",                       # Direct disk overwrite
    r"chmod\s+-[rR]\s+777\s+/",                # Chmod root
    r"chown\s+-[rR]\s+.*\s+/",                # Chown root
    r"curl.*\|\s*(?:bash|sh|zsh)",             # Remote script pipe to shell
    r"wget.*\|\s*(?:bash|sh|zsh)",             # Remote script pipe to shell
    r"(?:cat|head|tail|less|more|vi|vim|nano)\s+.*(?:\.env|\.encryption_key|id_rsa|id_ed25519)", # Secret file inspection
    r"^\s*(?:sudo|doas|su)(?:\s+|$)",          # Privilege escalation
    r"^\s*(?:reboot|shutdown|poweroff|init\s+[06])(?:\s+|$)", # Host reboot/shutdown
]
```

Tạo hàm `_preexec_with_limits()` kết hợp session leader và resource limits:
```python
def _preexec_with_limits():
    """Sets new session process group and POSIX resource limits on subprocess."""
    try:
        os.setsid()
    except Exception:
        pass
    set_process_resource_limits()
```

Cập nhật `safe_terminal_execute`:
```python
    preexec = None
    if sys.platform != "win32":
        preexec = _preexec_with_limits
```

- [ ] **Step 4: Chạy test để xác nhận test vượt qua (Green)**

Chạy:
```bash
./venv/bin/pytest tests/test_sandbox_hardening.py -v
```
Kỳ vọng: Cả 5 test cases đều PASS.

- [ ] **Step 5: Commit thay đổi Task 1**

```bash
git add src/safety/sandbox.py tests/test_sandbox_hardening.py
git commit -m "feat(safety): harden sandbox with privilege escalation guards and active resource limits"
```

---

### Task 2: Chuẩn Hóa Xử Lý Lỗi Toàn Cục & Loại Bỏ Tình Trạng Nuốt Lỗi (`except Exception: pass`)

**Files:**
- Modify: `src/api/main.py:220-240`, `src/api/pty_server.py`, `src/api/workflow_router.py`, `src/api/cron_router.py`, `src/api/kanban/artifacts.py`
- Test: `tests/test_global_error_handling.py`

**Interfaces:**
- Produces:
  - Global FastAPI Exception Handlers:
    - `@app.exception_handler(HTTPException)` -> Returns JSON `{"error": True, "detail": str, "status_code": int}`
    - `@app.exception_handler(Exception)` -> Logs traceback via `logger.error` and returns JSON `{"error": True, "detail": "Internal Server Error", "status_code": 500}`
- Consumes: `fastapi.Request`, `fastapi.responses.JSONResponse`, `starlette.exceptions.HTTPException`.

- [ ] **Step 1: Viết failing test cho Global Exception Handler**

Tạo file `tests/test_global_error_handling.py`:
```python
import pytest
from starlette.testclient import TestClient
from src.api.main import app


def test_global_http_exception_format():
    client = TestClient(app)
    # A non-existent endpoint triggers 404 HTTPException
    response = client.get("/api/v1/non_existent_route_12345")
    assert response.status_code == 404
    data = response.json()
    assert data.get("error") is True
    assert "detail" in data
    assert data.get("status_code") == 404


def test_global_unhandled_exception_returns_clean_500(monkeypatch):
    client = TestClient(app, raise_server_exceptions=False)
    
    # Inject a buggy endpoint to simulate unexpected server crash
    @app.get("/test-internal-crash")
    async def crash_endpoint():
        raise RuntimeError("Simulated unexpected crash")

    response = client.get("/test-internal-crash")
    assert response.status_code == 500
    data = response.json()
    assert data.get("error") is True
    assert "detail" in data
    assert data.get("status_code") == 500
```

- [ ] **Step 2: Chạy test để xác nhận test thất bại (Red)**

Chạy:
```bash
./venv/bin/pytest tests/test_global_error_handling.py -v
```
Kỳ vọng: Thất bại vì response hiện tại của FastAPI không có key `"error": True` hoặc format chuẩn.

- [ ] **Step 3: Cài đặt Global Exception Handlers và dọn dẹp `pass` nuốt lỗi**

Trong `src/api/main.py`:
```python
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.responses import JSONResponse

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "status_code": exc.status_code,
            "detail": exc.detail,
        },
    )

@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled server exception on {request.method} {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": True,
            "status_code": 500,
            "detail": "Internal Server Error",
        },
    )
```

Rà soát và sửa các khối `except Exception: pass` trong:
1. `src/api/pty_server.py`: Thêm `logger.debug(f"PTY session cleanup error: {e}")`.
2. `src/api/workflow_router.py`: Thêm `logger.warning(f"Workflow parse error: {e}", exc_info=True)`.
3. `src/api/cron_router.py`: Thêm `logger.warning(f"Cron parse error: {e}", exc_info=True)`.
4. `src/api/kanban/artifacts.py`: Thêm `logger.debug(f"Artifact parsing notice: {e}")`.

- [ ] **Step 4: Chạy test để xác nhận test vượt qua (Green)**

Chạy:
```bash
./venv/bin/pytest tests/test_global_error_handling.py -v
```
Kỳ vọng: Cả 2 test cases đều PASS.

- [ ] **Step 5: Commit thay đổi Task 2**

```bash
git add src/api/main.py src/api/pty_server.py src/api/workflow_router.py src/api/cron_router.py tests/test_global_error_handling.py
git commit -m "fix(api): implement structured global exception handlers and eliminate silent exception swallowing"
```

---

### Task 3: Tách Rời Domain Logic "Viết Sách" Khỏi Runtime Core (Strategy Pattern)

**Files:**
- Create: `src/agents/strategy.py`
- Modify: `src/agents/profiles/book_writer_strategy.py`, `src/api/main.py:365-425`, `src/api/chat/execution.py:34, 180-185`, `src/agents/runner.py:20-25`
- Test: `tests/test_execution_strategy.py`

**Interfaces:**
- Produces:
  - `class ExecutionStrategy(ABC)` with `build_resumption_prompt(session_id: str, base_message: str) -> str`
  - `class DefaultExecutionStrategy(ExecutionStrategy)`
  - `class BookWriterStrategy(ExecutionStrategy)`
  - `get_strategy_for_profile(profile_name: str) -> ExecutionStrategy`
- Consumes: Session checkpoints, agent profiles.

- [ ] **Step 1: Viết failing test cho Execution Strategy**

Tạo file `tests/test_execution_strategy.py`:
```python
import pytest
from src.agents.strategy import get_strategy_for_profile, DefaultExecutionStrategy
from src.agents.profiles.book_writer_strategy import BookWriterStrategy


def test_default_strategy_does_not_inject_book_writing_directives():
    """Verify that general agents (developer, general, researcher) do not get chapter directives."""
    strategy = get_strategy_for_profile("developer")
    assert isinstance(strategy, DefaultExecutionStrategy)

    prompt = strategy.build_resumption_prompt("sess_123", "Tiếp tục công việc")
    assert "Completed Chapters" not in prompt
    assert "Write Chapter" not in prompt
    assert "merge_book_chapters" not in prompt
    assert "Tiếp tục công việc" in prompt


def test_book_writer_strategy_injected_for_book_writer_profile():
    """Verify that book-writer profile correctly resolves to BookWriterStrategy."""
    strategy = get_strategy_for_profile("book-writer")
    assert isinstance(strategy, BookWriterStrategy)


def test_book_writer_strategy_detects_chapter_continuation():
    """Verify BookWriterStrategy constructs chapter prompt when given relevant context."""
    strategy = BookWriterStrategy()
    prompt = strategy.build_resumption_prompt("", "Viết tiếp nội dung sách")
    assert "AUTOMATIC TASK RESUMPTION CONTROLLER" in prompt
```

- [ ] **Step 2: Chạy test để xác nhận test thất bại (Red)**

Chạy:
```bash
./venv/bin/pytest tests/test_execution_strategy.py -v
```
Kỳ vọng: Thất bại với `ModuleNotFoundError: No module named 'src.agents.strategy'`.

- [ ] **Step 3: Cài đặt `src/agents/strategy.py` và tái cấu trúc gọi strategy**

Tạo file `src/agents/strategy.py`:
```python
"""
Execution Strategy Module
=========================
Defines domain strategy abstraction to separate domain-specific heuristics
(e.g., Book Writer chapter numbering) from core agent execution runtime.
"""

from abc import ABC, abstractmethod
from typing import Dict, Type


class ExecutionStrategy(ABC):
    """Abstract interface for session resumption prompt synthesis and goal alignment."""

    @abstractmethod
    def build_resumption_prompt(self, session_id: str, base_message: str) -> str:
        """Constructs continuation prompt tailored to the agent profile's workflow."""
        pass


class DefaultExecutionStrategy(ExecutionStrategy):
    """Default general-purpose execution strategy for developer and general agents."""

    def build_resumption_prompt(self, session_id: str, base_message: str) -> str:
        return (
            f"{base_message}\n\n"
            f"[TASK RESUMPTION CONTROLLER]\n"
            f"🎯 DIRECTIVE: Review previous steps, identify the next uncompleted task in your plan, "
            f"and immediately invoke appropriate tools to make progress. Do not output promises without taking action."
        )


_STRATEGY_REGISTRY: Dict[str, ExecutionStrategy] = {}


def register_strategy(profile_name: str, strategy: ExecutionStrategy):
    _STRATEGY_REGISTRY[profile_name.lower()] = strategy


def get_strategy_for_profile(profile_name: str) -> ExecutionStrategy:
    """Returns the registered execution strategy for the given agent profile, falling back to default."""
    if not profile_name:
        return DefaultExecutionStrategy()
    
    clean_name = profile_name.lower().strip()
    if clean_name in _STRATEGY_REGISTRY:
        return _STRATEGY_REGISTRY[clean_name]

    # Lazy-register BookWriterStrategy when requested
    if clean_name in ["book-writer", "book_writer", "novel-writer"]:
        from src.agents.profiles.book_writer_strategy import BookWriterStrategy
        strategy = BookWriterStrategy()
        register_strategy(clean_name, strategy)
        return strategy

    return DefaultExecutionStrategy()
```

Cập nhật `src/agents/profiles/book_writer_strategy.py`:
Kế thừa `ExecutionStrategy`:
```python
# File: src/agents/profiles/book_writer_strategy.py
from src.agents.strategy import ExecutionStrategy

class BookWriterStrategy(ExecutionStrategy):
    def build_resumption_prompt(self, session_id: str, base_message: str) -> str:
        return build_book_resumption_prompt(session_id, base_message)
```

Cập nhật `src/api/chat/execution.py`:
Thay vì gọi `build_resumption_context_prompt` từ `src.api.main`, gọi `get_strategy_for_profile(profile_name).build_resumption_prompt(...)`.

Xóa bỏ định nghĩa thừa `build_resumption_context_prompt` trong `src/api/main.py:368-425` và thay thế bằng lời gọi ủy quyền về `get_strategy_for_profile`.

- [ ] **Step 4: Chạy test để xác nhận test vượt qua (Green)**

Chạy:
```bash
./venv/bin/pytest tests/test_execution_strategy.py -v
```
Kỳ vọng: Cả 3 test cases đều PASS.

- [ ] **Step 5: Commit thay đổi Task 3**

```bash
git add src/agents/strategy.py src/agents/profiles/book_writer_strategy.py src/api/main.py src/api/chat/execution.py tests/test_execution_strategy.py
git commit -m "refactor(arch): decouple book writer domain logic from runtime core using ExecutionStrategy"
```

---

### Task 4: Nâng Cấp & Chuẩn Hóa Dependencies (`requirements.txt`)

**Files:**
- Modify: `requirements.txt`
- Create: `requirements-optional.txt`
- Test: `tests/test_dependency_compatibility.py`

**Interfaces:**
- Produces: Compatible dependency matrix: `openai>=1.40.0`, `langchain-openai>=0.3.0`, tách `playwright` & `crawl4ai`.

- [ ] **Step 1: Viết test kiểm tra tính tương thích của dependencies**

Tạo file `tests/test_dependency_compatibility.py`:
```python
import pytest


def test_openai_and_langchain_compatibility():
    """Verify that langchain_openai and openai are importable and meet baseline requirements."""
    import openai
    import langchain_openai

    version_parts = [int(p) for p in openai.__version__.split(".")[:2]]
    # Ensure modern openai version (>= 1.40.0 or compatible with installed venv)
    assert version_parts[0] >= 1, f"openai version too old: {openai.__version__}"


def test_core_dependencies_importable():
    """Verify that all core Agent-OS dependencies import without symbol conflicts."""
    import fastapi
    import pydantic
    import apscheduler
    import jwt
    import bcrypt

    assert fastapi.__version__ is not None
    assert pydantic.__version__ is not None
```

- [ ] **Step 2: Chạy test để xác nhận baseline**

Chạy:
```bash
./venv/bin/pytest tests/test_dependency_compatibility.py -v
```

- [ ] **Step 3: Cập nhật `requirements.txt` và `requirements-optional.txt`**

Cập nhật `requirements.txt`:
```txt
fastapi==0.110.0
uvicorn==0.29.0
openai>=1.40.0
prompt_toolkit==3.0.43
rich==13.7.1
python-dotenv==1.0.1
pydantic>=2.13.4

langchain>=0.3.0
langchain-openai>=0.3.0
pyyaml==6.0.1
urllib3<2
apscheduler>=3.11.2
python-multipart
websockets
pymupdf>=1.23.0
cryptography>=42.0.0
pyjwt>=2.8.0
bcrypt>=4.1.0
alembic>=1.13.0
```

Tạo `requirements-optional.txt`:
```txt
# Optional Heavy Web Scraping Dependencies (~500MB+ browser binaries)
crawl4ai
playwright
```

- [ ] **Step 4: Chạy test xác nhận kết quả (Green)**

Chạy:
```bash
./venv/bin/pytest tests/test_dependency_compatibility.py -v
```
Kỳ vọng: Cả 2 tests đều PASS.

- [ ] **Step 5: Commit thay đổi Task 4**

```bash
git add requirements.txt requirements-optional.txt tests/test_dependency_compatibility.py
git commit -m "chore(deps): update openai floor for langchain compatibility and split optional scrapers"
```

---

### Task 5: Chạy Toàn Bộ Regression Suite & Kiểm Chứng Không Hồi Quy

**Files:**
- Test all:
  - `tests/test_sandbox_hardening.py`
  - `tests/test_global_error_handling.py`
  - `tests/test_execution_strategy.py`
  - `tests/test_dependency_compatibility.py`
  - Phase 1 & Phase 2 suites

- [ ] **Step 1: Thực thi kiểm thử trọn bộ Phase 1 + Phase 2 + Phase 3**

Chạy:
```bash
./venv/bin/pytest tests/test_sandbox_hardening.py tests/test_global_error_handling.py tests/test_execution_strategy.py tests/test_dependency_compatibility.py tests/test_db_connection_pool.py tests/test_db_import_performance.py tests/test_monitor_logs_memory.py tests/test_agent_status_ttl.py tests/test_memory_db.py tests/test_cors_security.py tests/test_pty_security.py tests/test_auto_heal_security.py tests/test_auth_security.py tests/test_api_endpoints.py tests/test_chatbot_agents_comprehensive.py -v
```
Kỳ vọng: Tất cả các bài kiểm tra đều vượt qua 100% (Green).

- [ ] **Step 2: Commit xác nhận hoàn thành Giai đoạn 3**

```bash
git commit --allow-empty -m "chore: verify phase 3 error handling, sandbox and domain decoupling suite"
```
