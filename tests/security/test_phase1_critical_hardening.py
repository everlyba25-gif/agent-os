import os
import pytest
from pathlib import Path
from fastapi.testclient import TestClient

from src.api.main import app, _TEMP_DIR
from src.safety.auth import create_access_token
import src.safety.crypto as crypto_mod


def test_register_first_admin_without_token_and_enforce_admin_afterwards(client, isolate_db):
    # Clear baseline seeded admin to test true 0-user bootstrap
    with isolate_db.connection_scope() as conn:
        conn.execute("DELETE FROM users")

    # 1. Weak password rejected
    res_weak = client.post(
        "/api/auth/register",
        json={"username": "admin1", "password": "onlyletters", "role": "viewer"},
    )
    assert res_weak.status_code == 400

    # 2. First user registration succeeds without token and becomes admin
    res_first = client.post(
        "/api/auth/register",
        json={"username": "admin1", "password": "StrongPass123", "role": "viewer"},
    )
    assert res_first.status_code == 200
    assert res_first.json()["role"] == "admin"

    # 3. Subsequent registration without token is blocked with 403
    res_second_unauth = client.post(
        "/api/auth/register",
        json={"username": "dev1", "password": "StrongPass123", "role": "developer"},
    )
    assert res_second_unauth.status_code == 403

    # 4. Login as admin1 and test invalid role + valid role registration
    login_res = client.post(
        "/api/auth/login",
        json={"username": "admin1", "password": "StrongPass123"},
    )
    assert login_res.status_code == 200
    admin_token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {admin_token}"}

    res_bad_role = client.post(
        "/api/auth/register",
        json={"username": "dev1", "password": "StrongPass123", "role": "superroot"},
        headers=headers,
    )
    assert res_bad_role.status_code == 400

    res_dev = client.post(
        "/api/auth/register",
        json={"username": "dev1", "password": "StrongPass123", "role": "developer"},
        headers=headers,
    )
    assert res_dev.status_code == 200
    assert res_dev.json()["role"] == "developer"


def test_crews_respects_agent_os_require_auth_in_development(client, monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("AGENT_OS_REQUIRE_AUTH", "true")

    assert client.get("/crews").status_code == 401
    assert client.get("/api/v1/crews").status_code == 401

    token = create_access_token({"sub": "dev_user", "role": "developer"})
    res = client.get("/crews", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200


def test_temp_and_infographic_require_auth_and_block_traversal(client, monkeypatch, tmp_path):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-production-jwt-secret-key-at-least-32-bytes")

    test_file = _TEMP_DIR / "phase1_sec_test.txt"
    _TEMP_DIR.mkdir(parents=True, exist_ok=True)
    test_file.write_text("safe-content", encoding="utf-8")
    try:
        # Unauthenticated blocked
        assert client.get("/temp/phase1_sec_test.txt").status_code == 401
        assert client.get("/infographic/missing.png").status_code == 401

        token = create_access_token({"sub": "dev_user", "role": "developer"})
        headers = {"Authorization": f"Bearer {token}"}

        # Authenticated valid file succeeds
        res_ok = client.get("/temp/phase1_sec_test.txt", headers=headers)
        assert res_ok.status_code == 200
        assert res_ok.text == "safe-content"

        # Path traversal blocked
        res_trav = client.get("/temp/..%2F.env", headers=headers)
        assert res_trav.status_code in (403, 404)
    finally:
        if test_file.exists():
            test_file.unlink()


def test_crypto_fails_closed_on_missing_prod_key_and_encryption_error(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.delenv("AGENT_OS_ENCRYPTION_KEY", raising=False)
    monkeypatch.delenv("FERNET_KEY", raising=False)

    orig_exists = os.path.exists
    monkeypatch.setattr(
        os.path,
        "exists",
        lambda p: False if str(p).endswith(".encryption_key") else orig_exists(p),
    )

    with pytest.raises(RuntimeError):
        crypto_mod.get_encryption_key()

    class BrokenFernet:
        def encrypt(self, data):
            raise ValueError("broken cipher")

    monkeypatch.setattr(crypto_mod, "_get_fernet", lambda: BrokenFernet())
    with pytest.raises(RuntimeError):
        crypto_mod.encrypt_secret("my-super-secret-api-key")
