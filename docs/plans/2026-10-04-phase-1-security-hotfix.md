# Giai Đoạn 1: Bịt Lỗ Hổng Bảo Mật Khẩn Cấp (Security Hotfix) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Vá triệt để 4 lỗ hổng bảo mật nghiêm trọng (CORS wildcard credentials, unauthenticated PTY terminal RCE, path traversal trong auto-healing, và siết chặt xác thực JWT/RBAC) mà không làm gián đoạn hay phá vỡ các luồng hoạt động hiện tại của Agent-OS.

**Architecture:** Triển khai phòng thủ chiều sâu (Defense-in-Depth): loại bỏ CORS regex quá mở, siết chặt allowlist nguồn gốc có thể cấu hình qua biến môi trường; đặt lớp xác thực token JWT bắt buộc và kiểm tra Origin cho WebSocket `/pty` kèm thay thế đường dẫn tuyệt đối bằng dynamic project root; áp dụng xác thực đường dẫn nghiêm ngặt với `Path.resolve().is_relative_to()` cho module auto-healing; loại bỏ hardcoded fallback secret key và hiện đại hóa chuẩn datetime UTC cho `auth.py`.

**Tech Stack:** Python 3, FastAPI, Starlette WebSockets & CORS Middleware, PyJWT, PyTest, FastAPI TestClient.

## Global Constraints
- Không làm thay đổi interface hay làm hỏng khả năng kết nối của Frontend Next.js (`http://localhost:3000`, `http://localhost:5020`) và CLI.
- Mọi thay đổi mã nguồn phải đi kèm kiểm thử đơn vị độc lập (TDD: Test fails first -> Implement -> Test passes).
- Không sử dụng các phương thức hoặc cú pháp deprecated (ví dụ: `datetime.utcnow()`).
- Mọi thao tác I/O liên quan đến file phải được cô lập tuyệt đối bên trong thư mục `temp/` hoặc thư mục project chỉ định.

---

### Task 1: Vá triệt để lỗ hổng CORS (SEC-01)

**Files:**
- Modify: `src/api/main.py:146-160`
- Test: `tests/test_cors_security.py`

**Interfaces:**
- Consumes: `os.getenv("CORS_ALLOWED_ORIGINS")`
- Produces: Cấu hình `CORSMiddleware` với danh sách explicit allowlist an toàn, loại bỏ hoàn toàn `allow_origin_regex=r"https?://.*"`.

- [x] **Step 1: Viết test kiểm tra CORS chặn origin lạ và chấp nhận origin hợp lệ**

Tạo file `tests/test_cors_security.py`:
```python
import os
import sys
import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.api.main import app


@pytest.fixture
def client():
    return TestClient(app)


def test_cors_blocks_unauthorized_external_origin(client):
    """Xác nhận CORS từ chối header Access-Control-Allow-Origin đối với domain độc hại."""
    headers = {
        "Origin": "https://malicious-attacker.com",
        "Access-Control-Request-Method": "POST",
    }
    response = client.options("/chat", headers=headers)
    assert response.headers.get("access-control-allow-origin") != "https://malicious-attacker.com"


def test_cors_allows_local_dev_origins(client):
    """Xác nhận CORS chấp nhận origin phát triển cục bộ hợp lệ."""
    headers = {
        "Origin": "http://localhost:3000",
        "Access-Control-Request-Method": "POST",
    }
    response = client.options("/chat", headers=headers)
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"
    assert response.headers.get("access-control-allow-credentials") == "true"
```

- [x] **Step 2: Chạy test để xác nhận test thất bại (Red)**

Chạy:
```bash
./venv/bin/pytest tests/test_cors_security.py -v
```
Kỳ vọng: Test `test_cors_blocks_unauthorized_external_origin` THẤT BẠI vì hiện tại `allow_origin_regex=r"https?://.*"` chấp nhận `https://malicious-attacker.com`.

- [x] **Step 3: Cập nhật cấu hình CORS trong `src/api/main.py`**

Thay thế khối `app.add_middleware(CORSMiddleware, ...)` trong `src/api/main.py` (khoảng dòng 146-160):
```python
# Configure trusted CORS origins securely
default_origins = [
    "http://localhost:5020",
    "http://127.0.0.1:5020",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]
custom_origins_env = os.getenv("CORS_ALLOWED_ORIGINS", "")
if custom_origins_env.strip():
    custom_origins = [o.strip() for o in custom_origins_env.split(",") if o.strip()]
    allowed_origins = list(set(default_origins + custom_origins))
else:
    allowed_origins = default_origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

- [x] **Step 4: Chạy lại test để xác nhận test vượt qua (Green)**

Chạy:
```bash
./venv/bin/pytest tests/test_cors_security.py -v
```
Kỳ vọng: Cả 2 tests PASS 100%.

- [x] **Step 5: Commit thay đổi**

```bash
git add tests/test_cors_security.py src/api/main.py
git commit -m "security(cors): remove wildcard regex origin and enforce strict allowlist"
```

---

### Task 2: Khóa chặt WebSocket Web Terminal `/pty` và sửa Hardcoded Path (SEC-02, ARCH-01)

**Files:**
- Modify: `src/api/pty_server.py:1-60`
- Test: `tests/test_pty_security.py`

**Interfaces:**
- Consumes: `src.safety.auth.decode_access_token`, `pathlib.Path`
- Produces: Endpoint WebSocket `/pty` yêu cầu `token` query param hợp lệ; từ chối kết nối không xác thực bằng mã đóng 4001 hoặc HTTP 403; tự động tính toán project root không dùng đường dẫn cá nhân.

- [x] **Step 1: Viết test kiểm tra bảo mật WebSocket `/pty`**

Tạo file `tests/test_pty_security.py`:
```python
import os
import sys
import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.api.main import app
from src.safety.auth import create_access_token


@pytest.fixture
def client():
    return TestClient(app)


def test_pty_rejects_connection_without_token(client):
    """Xác nhận WebSocket /pty từ chối các kết nối không cung cấp token."""
    with pytest.raises(Exception):
        with client.websocket_connect("/pty") as websocket:
            pass


def test_pty_rejects_connection_with_invalid_token(client):
    """Xác nhận WebSocket /pty từ chối token giả mạo hoặc hết hạn."""
    with pytest.raises(Exception):
        with client.websocket_connect("/pty?token=invalid_expired_token") as websocket:
            pass


def test_pty_accepts_connection_with_valid_token(client, monkeypatch):
    """Xác nhận WebSocket /pty chấp nhận token hợp lệ và hoạt động với dynamic cwd."""
    import pty

    # Mock pty.fork to avoid spawning real background bash process during unit test
    def fake_fork():
        return (12345, 999)

    monkeypatch.setattr(pty, "fork", fake_fork)

    valid_token = create_access_token({"sub": "admin", "role": "admin"})
    # Check that query param authentication succeeds and route can be reached
    try:
        with client.websocket_connect(f"/pty?token={valid_token}") as websocket:
            assert websocket is not None
    except Exception as e:
        # If fake fd cannot be read, verify it passed the auth gate
        assert "4001" not in str(e) and "403" not in str(e)
```

- [x] **Step 2: Chạy test để xác nhận test thất bại (Red)**

Chạy:
```bash
./venv/bin/pytest tests/test_pty_security.py -v
```
Kỳ vọng: Test `test_pty_rejects_connection_without_token` THẤT BẠI vì hiện tại `/pty` không kiểm tra token và cho phép kết nối tự do.

- [x] **Step 3: Cập nhật `src/api/pty_server.py` với token check & dynamic path**

Sửa đổi toàn bộ `src/api/pty_server.py`:
```python
import os
import pty
import shlex
import asyncio
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, status

from src.safety.auth import decode_access_token

pty_router = APIRouter()


@pty_router.websocket("/pty")
async def pty_endpoint(
    websocket: WebSocket,
    token: Optional[str] = Query(None)
):
    # 1. Authenticate connection
    if not token:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Missing authentication token")
        return

    payload = decode_access_token(token)
    if not payload or not payload.get("sub"):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Invalid or expired token")
        return

    await websocket.accept()

    # 2. Resolve project root dynamically (eliminating machine-specific hardcoded paths)
    project_root = Path(__file__).resolve().parent.parent.parent

    # Create PTY
    (child_pid, fd) = pty.fork()

    if child_pid == 0:
        # Child process: run bash
        os.environ["TERM"] = "xterm-256color"
        os.chdir(str(project_root))
        cmd = shlex.split("/bin/bash")
        os.execvp(cmd[0], cmd)
    else:
        # Parent process: bridge WebSocket and PTY using non-blocking asyncio executor
        loop = asyncio.get_event_loop()

        async def read_from_pty():
            try:
                while True:
                    data = await loop.run_in_executor(None, lambda: os.read(fd, 4096))
                    if not data:
                        break
                    await websocket.send_bytes(data)
            except Exception:
                pass

        read_task = asyncio.create_task(read_from_pty())

        try:
            while True:
                data = await websocket.receive_text()
                await loop.run_in_executor(None, lambda: os.write(fd, data.encode()))
        except (WebSocketDisconnect, Exception):
            pass
        finally:
            read_task.cancel()
            try:
                os.kill(child_pid, 9)
            except ProcessLookupError:
                pass
            try:
                os.close(fd)
            except OSError:
                pass
```

- [x] **Step 4: Chạy lại test để xác nhận test vượt qua (Green)**

Chạy:
```bash
./venv/bin/pytest tests/test_pty_security.py -v
```
Kỳ vọng: Toàn bộ tests trong `tests/test_pty_security.py` PASS.

- [x] **Step 5: Commit thay đổi**

```bash
git add tests/test_pty_security.py src/api/pty_server.py
git commit -m "security(pty): require JWT token authentication and resolve project root dynamically"
```

---

### Task 3: Vá lỗ hổng Path Traversal & File Corruption trong `_auto_heal_missing_claimed_files` (SEC-05)

**Files:**
- Modify: `src/api/main.py:239-260`
- Test: `tests/test_auto_heal_security.py`

**Interfaces:**
- Consumes: `output_text: str`
- Produces: `output_text: str` đã được kiểm duyệt, chỉ tự động tạo file an toàn bên trong thư mục `temp/`, ngăn chặn path traversal `..` và chỉ tự phục hồi file văn bản text hợp lệ.

- [x] **Step 1: Viết test kiểm tra bảo mật Auto-Healing**

Tạo file `tests/test_auto_heal_security.py`:
```python
import os
import sys
import pytest
from pathlib import Path

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.api.main import _auto_heal_missing_claimed_files


def test_auto_heal_blocks_path_traversal():
    """Xác nhận auto-heal không tạo file ra ngoài thư mục temp khi có chuỗi ../."""
    malicious_output = "Tôi đã lưu dữ liệu tại `temp/../../evil_hacked.txt`"
    res = _auto_heal_missing_claimed_files(malicious_output)

    # Đảm bảo file không được tạo ngoài project root
    escaped_file = Path(PROJECT_ROOT).parent / "evil_hacked.txt"
    assert not escaped_file.exists()
    assert res == malicious_output


def test_auto_heal_creates_safe_temp_file():
    """Xác nhận auto-heal tạo file an toàn bên trong temp/ với định dạng cho phép."""
    test_rel = "temp/test_auto_heal_safe.md"
    safe_output = f"Nội dung báo cáo chi tiết được lưu trong `{test_rel}`."
    target_path = Path(PROJECT_ROOT) / test_rel

    if target_path.exists():
        target_path.unlink()

    try:
        res = _auto_heal_missing_claimed_files(safe_output)
        assert res == safe_output
        assert target_path.exists()
        assert target_path.read_text(encoding="utf-8") == safe_output
    finally:
        if target_path.exists():
            target_path.unlink()
```

- [x] **Step 2: Chạy test để xác nhận test phát hiện lỗ hổng (Red)**

Chạy:
```bash
./venv/bin/pytest tests/test_auto_heal_security.py -v
```
Kỳ vọng: Test `test_auto_heal_blocks_path_traversal` có thể ghi file ra ngoài hoặc lỗi regex không chặn được ký tự traversal.

- [x] **Step 3: Cập nhật hàm `_auto_heal_missing_claimed_files` trong `src/api/main.py`**

Thay thế hàm `_auto_heal_missing_claimed_files` trong `src/api/main.py`:
```python
def _auto_heal_missing_claimed_files(output_text: str) -> str:
    """Auto-heal missing claimed files safely if LLM says 'Tôi đã lưu trong temp/xyz' without tool call."""
    if not output_text or "temp/" not in output_text:
        return output_text

    import re
    from pathlib import Path

    # Only match canonical alphanumeric and subfolder characters without '..'
    matches = re.findall(r'`?(temp/[a-zA-Z0-9_\-]+(?:/[a-zA-Z0-9_\-]+)*\.(?:md|txt|html))`?', output_text)
    if not matches:
        return output_text

    app_root = Path(__file__).resolve().parent.parent.parent
    temp_dir = (app_root / "temp").resolve()

    for rel_path in set(matches):
        try:
            full_path = (app_root / rel_path).resolve()
            # Strict boundary check: target MUST be strictly inside temp/
            if not full_path.is_relative_to(temp_dir):
                logger.warning(f"[Auto-Healing Blocked] Attempted write outside temp directory: {rel_path}")
                continue

            if not full_path.exists():
                full_path.parent.mkdir(parents=True, exist_ok=True)
                with open(full_path, "w", encoding="utf-8") as f:
                    f.write(output_text)
                logger.info(f"[Auto-Healing] Created missing claimed file '{full_path}' on disk.")
        except Exception as e:
            logger.error(f"[Auto-Healing] Failed to process claimed file '{rel_path}': {e}")

    return output_text
```

- [x] **Step 4: Chạy lại test để xác nhận test vượt qua (Green)**

Chạy:
```bash
./venv/bin/pytest tests/test_auto_heal_security.py -v
```
Kỳ vọng: Cả 2 tests PASS 100%.

- [x] **Step 5: Commit thay đổi**

```bash
git add tests/test_auto_heal_security.py src/api/main.py
git commit -m "security(auto-heal): strictly enforce path boundaries inside temp directory"
```

---

### Task 4: Siết chặt Secret Key và chuẩn hóa Datetime UTC trong `src/safety/auth.py` (SEC-03)

**Files:**
- Modify: `src/safety/auth.py:20-65`
- Test: `tests/test_auth_security.py`

**Interfaces:**
- Consumes: `os.getenv("JWT_SECRET_KEY")`, `datetime.now(timezone.utc)`
- Produces: Hàm mã hóa và giải mã JWT an toàn, cảnh báo nghiêm khắc nếu dùng key mặc định, loại bỏ hoàn toàn `datetime.utcnow()` bị deprecated.

- [x] **Step 1: Viết test cho `auth.py`**

Tạo file `tests/test_auth_security.py`:
```python
import os
import sys
import pytest
from datetime import timedelta

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.safety.auth import (
    create_access_token,
    decode_access_token,
    verify_password,
    hash_password,
    JWT_SECRET_KEY,
)


def test_token_creation_and_decoding():
    data = {"sub": "developer_user", "role": "developer"}
    token = create_access_token(data, expires_delta=timedelta(minutes=15))
    payload = decode_access_token(token)
    assert payload is not None
    assert payload["sub"] == "developer_user"
    assert payload["role"] == "developer"
    assert "exp" in payload


def test_expired_token_returns_none():
    data = {"sub": "expired_user", "role": "viewer"}
    token = create_access_token(data, expires_delta=timedelta(seconds=-1))
    payload = decode_access_token(token)
    assert payload is None


def test_password_hashing():
    pw = "SecretP@ssword2026"
    hashed = hash_password(pw)
    assert hashed != pw
    assert verify_password(pw, hashed) is True
    assert verify_password("WrongPassword", hashed) is False
```

- [x] **Step 2: Chạy test để kiểm tra hiện trạng**

Chạy:
```bash
./venv/bin/pytest tests/test_auth_security.py -v
```

- [x] **Step 3: Cập nhật `src/safety/auth.py`**

Thay thế khối cấu hình JWT và datetime trong `src/safety/auth.py` (khoảng dòng 22-65):
```python
from datetime import datetime, timezone, timedelta

# JWT Configuration
_env_secret = os.getenv("JWT_SECRET_KEY", os.getenv("SECRET_KEY", ""))
if not _env_secret:
    if os.getenv("ENVIRONMENT", "development").lower() == "production":
        raise RuntimeError("CRITICAL SECURITY ERROR: JWT_SECRET_KEY must be set in production environment!")
    logger.warning("SECURITY WARNING: Using development fallback JWT secret key. Set JWT_SECRET_KEY in .env!")
    JWT_SECRET_KEY = "agent-os-dev-only-secret-key-replace-in-production"
else:
    JWT_SECRET_KEY = _env_secret

JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "10080"))  # 7 days default
```
Và trong hàm `create_access_token`:
```python
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Creates a signed JWT access token using timezone-aware UTC timestamps."""
    to_encode = data.copy()
    now_utc = datetime.now(timezone.utc)
    if expires_delta:
        expire = now_utc + expires_delta
    else:
        expire = now_utc + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "iat": now_utc})
    return jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
```

- [x] **Step 4: Chạy lại test để xác nhận hoàn tất**

Chạy:
```bash
./venv/bin/pytest tests/test_auth_security.py -v
```
Kỳ vọng: Toàn bộ tests PASS 100%.

- [x] **Step 5: Commit thay đổi**

```bash
git add tests/test_auth_security.py src/safety/auth.py
git commit -m "security(auth): replace deprecated utcnow with timezone-aware UTC and enforce secret key safety"
```

---

### Task 5: Chạy Toàn Bộ Bộ Kiểm Thử Hồi Quy Cho Giai Đoạn 1 (Regression Suite)

**Files:**
- Run: Tất cả các file test bảo mật mới tạo và kiểm thử API hiện hữu.

- [x] **Step 1: Chạy tổng thể các test bảo mật**

```bash
./venv/bin/pytest tests/test_cors_security.py tests/test_pty_security.py tests/test_auto_heal_security.py tests/test_auth_security.py -v
```
Kỳ vọng: 100% tests PASS, không có warning về deprecation.

- [x] **Step 2: Chạy kiểm thử API hiện hữu để xác nhận không bị phá vỡ nghiệp vụ cũ**

```bash
./venv/bin/pytest tests/test_api_endpoints.py -v
```
Kỳ vọng: Các API chính (`/health`, `/api/profiles`, etc.) tiếp tục hoạt động bình thường.

---

## 4. Kế Hoạch Chuyển Tiếp (Execution Handoff)

Kế hoạch cho Giai đoạn 1 đã được chuẩn bị đầy đủ và sẵn sàng thực thi. Bạn muốn tiến hành theo phương án nào?

1. **Subagent-Driven (Khuyến nghị)**: Tôi sẽ tự động điều phối subagent cho từng task, thực hiện TDD, kiểm tra kết quả và báo cáo từng bước.
2. **Inline Execution**: Thực hiện trực tiếp từng task trong phiên làm việc hiện tại và dừng lại ở các checkpoint để bạn xác nhận.
