import os
import json
import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.safety.auth import create_access_token
from src.safety.file_safety import check_read_safety
from src.safety.sandbox import safe_terminal_execute, sandbox_execute_python
from src.api.tools.web_tools import _validate_public_url, web_extract

client = TestClient(app)


def test_sandbox_terminal_does_not_leak_secrets(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "sk-super-secret-llm-key")
    monkeypatch.setenv("JWT_SECRET_KEY", "super-secret-jwt-key")
    out = safe_terminal_execute(
        "python3 -c \"import os; print('LLM=' + os.environ.get('LLM_API_KEY', 'MISSING')); print('JWT=' + os.environ.get('JWT_SECRET_KEY', 'MISSING'))\"",
        env={"CUSTOM_SECRET_TOKEN": "should-be-stripped", "SAFE_VAR": "ok"},
    )
    assert "LLM=MISSING" in out
    assert "JWT=MISSING" in out
    assert "sk-super-secret-llm-key" not in out
    assert "super-secret-jwt-key" not in out
    assert "should-be-stripped" not in out


def test_sandbox_python_does_not_leak_secrets(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "sk-python-secret")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-openai-secret")
    out = sandbox_execute_python(
        "import os\nprint('LLM=' + os.environ.get('LLM_API_KEY', 'MISSING'))\nprint('OAI=' + os.environ.get('OPENAI_API_KEY', 'MISSING'))\n"
    )
    assert "LLM=MISSING" in out
    assert "OAI=MISSING" in out
    assert "sk-python-secret" not in out
    assert "sk-openai-secret" not in out


def test_file_safety_blocks_credentials_and_databases():
    assert check_read_safety(".encryption_key") is not None
    assert check_read_safety("memory.db") is not None
    assert check_read_safety("data/agent_os.db") is not None
    assert check_read_safety("/Users/test/.ssh/id_rsa") is not None
    assert check_read_safety(".env.backup.20260830") is not None
    assert check_read_safety(".env.example") is None
    assert check_read_safety("README.md") is None


@pytest.mark.parametrize(
    "bad_url",
    [
        "file:///etc/passwd",
        "http://127.0.0.1:8000/health",
        "http://localhost:8050/api/sandbox/list",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.1/admin",
        "http://192.168.1.1/",
        "ftp://example.com/file.txt",
    ],
)
def test_ssrf_validator_blocks_unsafe_urls(bad_url):
    allowed, reason = _validate_public_url(bad_url)
    assert allowed is False
    assert reason


def test_web_extract_blocks_ssrf_urls():
    raw = web_extract.invoke({"urls": ["http://127.0.0.1:8000/health", "file:///etc/passwd"]})
    data = json.loads(raw)
    assert "Blocked by SSRF policy" in data["http://127.0.0.1:8000/health"]
    assert "Blocked by SSRF policy" in data["file:///etc/passwd"]


def test_auth_development_allows_unauthenticated_but_rejects_bad_token(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("AGENT_OS_REQUIRE_AUTH", "false")

    res = client.get("/api/sandbox/list")
    assert res.status_code == 200

    res_bad = client.get("/api/sandbox/list", headers={"Authorization": "Bearer invalid.jwt.token"})
    assert res_bad.status_code == 401


def test_auth_strict_mode_blocks_sensitive_routers_and_keeps_health_public(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-production-jwt-secret-key-at-least-32-bytes")

    # Public health endpoints stay accessible
    assert client.get("/health").status_code == 200
    assert client.get("/api/v1/system/health").status_code == 200

    # Protected endpoints require auth in production
    assert client.get("/api/sandbox/list").status_code == 401
    assert client.get("/api/workspace/fs?path=temp").status_code == 401
    assert client.get("/api/v1/workforce/agents").status_code == 401


def test_tenant_isolation_prevents_header_spoofing(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-production-jwt-secret-key-at-least-32-bytes")

    dev_token = create_access_token({"sub": "dev_user", "role": "developer", "tenant_id": "tenant_alpha"})
    # Matching tenant or omitted header succeeds
    res_ok = client.get(
        "/api/v1/system/health",
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert res_ok.status_code == 200
    assert res_ok.headers.get("X-Tenant-ID") == "tenant_alpha"

    # Spoofed X-Tenant-ID by non-admin is rejected with 403
    res_spoof = client.get(
        "/api/v1/system/health",
        headers={"Authorization": f"Bearer {dev_token}", "X-Tenant-ID": "tenant_beta"},
    )
    assert res_spoof.status_code == 403

    # Admin can switch tenant via X-Tenant-ID
    admin_token = create_access_token({"sub": "admin_user", "role": "admin", "tenant_id": "tenant_alpha"})
    res_admin = client.get(
        "/api/v1/system/health",
        headers={"Authorization": f"Bearer {admin_token}", "X-Tenant-ID": "tenant_beta"},
    )
    assert res_admin.status_code == 200
    assert res_admin.headers.get("X-Tenant-ID") == "tenant_beta"
