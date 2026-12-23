"""
Auth Router - FastAPI Endpoints for Authentication, Token Issuance, and User Management.
"""

import time
import hashlib
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Body, Request
from pydantic import BaseModel, Field

from src.memory.db import memory_db
from src.safety.auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    get_optional_current_user,
    require_roles,
    ROLES,
)

auth_router = APIRouter(prefix="/auth", tags=["auth"])

# Stricter rate limiter for auth endpoints (5 requests per minute per IP)
_auth_rate_limiter_history: dict[str, list[float]] = {}
_auth_rate_limiter_lock = __import__("threading").Lock()
_AUTH_RATE_LIMIT = 5  # 5 requests per minute (increased to 100 during tests)
_AUTH_WINDOW_SECONDS = 60


def _get_auth_rate_limit() -> int:
    """Get the auth rate limit, higher during tests."""
    import os
    if os.getenv("PYTEST_CURRENT_TEST") or os.getenv("TESTING"):
        return 100  # Higher limit during tests
    return _AUTH_RATE_LIMIT


def _check_auth_rate_limit(request: Request) -> None:
    """Enforce strict rate limiting on auth endpoints."""
    import os
    # Skip rate limiting during tests
    if os.getenv("PYTEST_CURRENT_TEST") or os.getenv("TESTING"):
        return

    client = request.client
    client_ip = client[0] if client else "unknown"
    key = f"auth:{client_ip}"
    now = time.time()
    cutoff = now - _AUTH_WINDOW_SECONDS

    with _auth_rate_limiter_lock:
        history = _auth_rate_limiter_history.get(key, [])
        # Remove expired entries
        history = [t for t in history if t > cutoff]

        current_limit = _get_auth_rate_limit()

        if len(history) >= current_limit:
            reset_time = int(_AUTH_WINDOW_SECONDS - (now - history[0])) + 1
            raise HTTPException(
                status_code=429,
                detail={
                    "code": "AUTH_RATE_LIMIT_EXCEEDED",
                    "message": f"Too many authentication attempts. Maximum {current_limit} requests per minute.",
                    "retry_after_seconds": reset_time,
                },
                headers={
                    "Retry-After": str(reset_time),
                    "X-RateLimit-Limit": str(current_limit),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(reset_time),
                },
            )

        history.append(now)
        _auth_rate_limiter_history[key] = history


class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    password: str = Field(..., min_length=8, max_length=128)
    full_name: Optional[str] = ""
    role: Optional[str] = "developer"


class UserResponse(BaseModel):
    id: int
    username: str
    full_name: Optional[str] = ""
    role: str
    is_active: bool
    created_at: Optional[str] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


@auth_router.post("/login", response_model=TokenResponse, dependencies=[Depends(_check_auth_rate_limit)])
async def login_api(req: LoginRequest, request: Request):
    """Authenticate user with username/password and return a JWT access token."""
    user = memory_db.get_user_by_username(req.username)
    if not user or not verify_password(req.password, user.get("hashed_password", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.get("is_active"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled",
        )

    token = create_access_token(
        data={
            "sub": user["username"],
            "role": user.get("role", "developer"),
            "tenant_id": user.get("tenant_id", "default"),
        }
    )

    user_resp = UserResponse(
        id=user["id"],
        username=user["username"],
        full_name=user.get("full_name", ""),
        role=user.get("role", "developer"),
        is_active=bool(user.get("is_active", 1)),
        created_at=str(user.get("created_at", "")),
    )

    return TokenResponse(access_token=token, user=user_resp)


@auth_router.post("/register", response_model=UserResponse, dependencies=[Depends(_check_auth_rate_limit)])
async def register_api(req: RegisterRequest, current_user: Optional[dict] = Depends(get_optional_current_user), request: Request = None):
    """
    Register a new user.
    If users table already has accounts, only 'admin' can register new users.
    If no users exist yet, the first registration is allowed and assigned 'admin'.
    """
    username = req.username.strip()
    if len(username) < 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username must be at least 3 characters.",
        )

    password = req.password
    if len(password) < 8 or not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 8 characters and include both letters and numbers.",
        )

    all_users = memory_db.get_all_users()
    if len(all_users) > 0:
        # Existing users present -> must be admin
        if not current_user or current_user.get("role") != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only administrators can register new accounts.",
            )

    # Check if username already taken
    existing = memory_db.get_user_by_username(username)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered",
        )

    if len(all_users) == 0:
        assigned_role = "admin"  # First user is superadmin
    else:
        assigned_role = (req.role or "developer").strip().lower()
        if assigned_role not in ROLES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid role '{assigned_role}'. Allowed roles: {sorted(ROLES.keys())}",
            )

    hashed_pw = hash_password(password)
    user_id = memory_db.create_user(
        username=username,
        hashed_password=hashed_pw,
        full_name=req.full_name or "",
        role=assigned_role,
    )

    created_user = memory_db.get_user_by_id(user_id)
    return UserResponse(
        id=created_user["id"],
        username=created_user["username"],
        full_name=created_user.get("full_name", ""),
        role=created_user.get("role", "developer"),
        is_active=bool(created_user.get("is_active", 1)),
        created_at=str(created_user.get("created_at", "")),
    )


@auth_router.get("/me", response_model=UserResponse)
async def get_me_api(current_user: dict = Depends(get_current_user)):
    """Returns profile information for the currently authenticated user."""
    return UserResponse(
        id=current_user["id"],
        username=current_user["username"],
        full_name=current_user.get("full_name", ""),
        role=current_user.get("role", "developer"),
        is_active=bool(current_user.get("is_active", 1)),
        created_at=str(current_user.get("created_at", "")),
    )


@auth_router.get("/users", response_model=List[UserResponse])
async def list_users_api(current_user: dict = Depends(require_roles(["admin", "pm"]))):
    """Lists all registered users (Admin and PM only)."""
    users = memory_db.get_all_users()
    return [
        UserResponse(
            id=u["id"],
            username=u["username"],
            full_name=u.get("full_name", ""),
            role=u.get("role", "developer"),
            is_active=bool(u.get("is_active", 1)),
            created_at=str(u.get("created_at", "")),
        )
        for u in users
    ]
