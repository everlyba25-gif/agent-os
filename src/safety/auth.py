"""
Authentication & RBAC Module
Provides JWT authentication, password hashing with bcrypt, and Role-Based Access Control (RBAC).
Supported roles: 'admin', 'pm', 'developer', 'viewer'
"""

import os
import time
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

# JWT Configuration
def get_jwt_secret_key() -> str:
    env_secret = (os.getenv("JWT_SECRET_KEY") or os.getenv("SECRET_KEY") or "").strip()
    if not env_secret:
        if os.getenv("ENVIRONMENT", "development").lower() in ("production", "prod"):
            raise RuntimeError("CRITICAL SECURITY ERROR: JWT_SECRET_KEY must be configured in production environment!")
        logger.warning("SECURITY WARNING: Using development fallback JWT secret key. Please set JWT_SECRET_KEY in your .env file!")
        return "agent-os-dev-only-secret-key-replace-in-production-2026"
    return env_secret

JWT_SECRET_KEY = get_jwt_secret_key()
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "10080"))  # 7 days default

# Role Definitions & Hierarchy
ROLES = {
    "admin": ["admin", "pm", "developer", "viewer"],
    "pm": ["pm", "developer", "viewer"],
    "developer": ["developer", "viewer"],
    "viewer": ["viewer"],
}

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


def hash_password(password: str) -> str:
    """Hashes a plaintext password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plaintext password against a bcrypt hash."""
    if not plain_password or not hashed_password:
        return False
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception as e:
        logger.error(f"Password verification error: {e}")
        return False


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Creates a signed JWT access token using timezone-aware UTC timestamps."""
    to_encode = data.copy()
    now_utc = datetime.now(timezone.utc)
    if expires_delta:
        expire = now_utc + expires_delta
    else:
        expire = now_utc + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "iat": now_utc})
    return jwt.encode(to_encode, get_jwt_secret_key(), algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> Optional[dict]:
    """Decodes and validates a JWT access token."""
    try:
        payload = jwt.decode(token, get_jwt_secret_key(), algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        logger.debug("Token has expired.")
        return None
    except jwt.InvalidTokenError as e:
        logger.debug(f"Invalid token: {e}")
        return None


async def get_current_user(token: Optional[str] = Depends(oauth2_scheme)) -> dict:
    """
    FastAPI dependency that extracts and validates the current user from Bearer token.
    Raises 401 if missing or invalid.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token:
        raise credentials_exception

    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception

    username: str = payload.get("sub")
    if username is None:
        raise credentials_exception

    from src.memory.db import memory_db
    if hasattr(memory_db, "get_user_by_username"):
        user = memory_db.get_user_by_username(username)
    else:
        user = None

    if user is None:
        # Allow stateless signed JWT claims when user is not stored in local users table
        user = {
            "id": 1,
            "username": username,
            "role": payload.get("role", "developer"),
            "tenant_id": payload.get("tenant_id", "default"),
            "is_active": True,
        }
    elif not user.get("is_active"):
        raise credentials_exception

    return user


async def get_optional_current_user(token: Optional[str] = Depends(oauth2_scheme)) -> Optional[dict]:
    """
    FastAPI dependency for optional auth (e.g. dev mode or public inspection endpoints).
    Returns user dict if valid token provided, else None.
    """
    if not token:
        return None
    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        return None
    from src.memory.db import memory_db
    if hasattr(memory_db, "get_user_by_username"):
        user = memory_db.get_user_by_username(payload["sub"])
    else:
        user = None

    if user is None:
        return {
            "id": 1,
            "username": payload["sub"],
            "role": payload.get("role", "developer"),
            "tenant_id": payload.get("tenant_id", "default"),
            "is_active": True,
        }
    if user.get("is_active"):
        return user
    return None


def require_roles(allowed_roles: List[str]):
    """
    Dependency factory for Role-Based Access Control (RBAC).
    Usage: Depends(require_roles(["admin", "pm"]))
    """
    async def role_checker(current_user: dict = Depends(get_current_user)) -> dict:
        user_role = current_user.get("role", "viewer")
        user_permissions = ROLES.get(user_role, [user_role])
        
        # Check if user has at least one of the allowed roles
        has_permission = any(role in user_permissions for role in allowed_roles)
        if not has_permission:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Operation not permitted. Required role: {allowed_roles}, your role: {user_role}",
            )
        return current_user

    return role_checker


def is_strict_auth_enabled() -> bool:
    """Returns True when authentication must be enforced on all protected routes."""
    env = os.getenv("ENVIRONMENT", "development").strip().lower()
    req_auth = os.getenv("AGENT_OS_REQUIRE_AUTH", "false").strip().lower()
    return env in ("production", "prod") or req_auth in ("true", "1", "yes")


async def require_auth_context(token: Optional[str] = Depends(oauth2_scheme)) -> dict:
    """
    Unified auth dependency across API routers:
    - Always validates Bearer token if provided (rejecting invalid/expired tokens with 401).
    - Requires a valid token when ENVIRONMENT=production or AGENT_OS_REQUIRE_AUTH=true.
    - Falls back to a local developer context in development/test when no token is sent.
    """
    if token:
        return await get_current_user(token)

    if is_strict_auth_enabled():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return {
        "id": 0,
        "username": "developer",
        "role": "developer",
        "tenant_id": "default",
        "is_active": True,
    }
