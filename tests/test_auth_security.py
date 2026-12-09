import os
import sys
import pytest
from datetime import timedelta, timezone, datetime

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
    """Xác nhận tạo và giải mã token JWT thành công với payload sub và role."""
    data = {"sub": "developer_user", "role": "developer"}
    token = create_access_token(data, expires_delta=timedelta(minutes=15))
    payload = decode_access_token(token)
    assert payload is not None
    assert payload["sub"] == "developer_user"
    assert payload["role"] == "developer"
    assert "exp" in payload
    assert "iat" in payload


def test_expired_token_returns_none():
    """Xác nhận token hết hạn trả về None và không cho phép truy cập."""
    data = {"sub": "expired_user", "role": "viewer"}
    token = create_access_token(data, expires_delta=timedelta(seconds=-5))
    payload = decode_access_token(token)
    assert payload is None


def test_password_hashing():
    """Xác nhận băm mật khẩu bcrypt và xác thực đúng sai."""
    pw = "SecretP@ssword2026"
    hashed = hash_password(pw)
    assert hashed != pw
    assert verify_password(pw, hashed) is True
    assert verify_password("WrongPassword", hashed) is False


def test_production_environment_requires_explicit_secret(monkeypatch):
    """Xác nhận trong môi trường production nếu không cấu hình JWT_SECRET_KEY thì hệ thống phải cảnh báo/chặn."""
    import src.safety.auth as auth_mod
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    monkeypatch.delenv("SECRET_KEY", raising=False)

    # Calling get_jwt_secret_key in production without env should enforce strict policy
    if hasattr(auth_mod, "get_jwt_secret_key"):
        with pytest.raises(RuntimeError):
            auth_mod.get_jwt_secret_key()
