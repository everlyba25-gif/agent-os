"""
Tests for Pillar 1: Security, Stability & Core Infrastructure
Validates:
  1. SQLite WAL mode & Multi-threaded concurrency
  2. Secrets Encryption at Rest (Fernet)
  3. Authentication & RBAC (JWT, bcrypt, FastAPI endpoints)
  4. Safe Terminal Sandbox & Command Filtering
  5. Task Execution Idempotency & Atomic Locking
"""

import os
import time
import uuid
import threading
import pytest
from fastapi.testclient import TestClient

from src.memory.db import memory_db
from src.safety.crypto import encrypt_secret, decrypt_secret, is_encrypted
from src.safety.auth import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)
from src.safety.sandbox import (
    is_dangerous,
    validate_safe_command,
    safe_terminal_execute,
    sandbox_execute_python,
)
from src.api.main import app


# ─── 1. SQLite WAL Mode & Concurrency Test ───────────────────────────────────

def test_sqlite_wal_mode_and_concurrency(isolate_db):
    """Verifies that WAL mode is enabled and concurrent threads can write without locking errors."""
    conn = memory_db.get_connection()
    cursor = conn.cursor()
    cursor.execute("PRAGMA journal_mode;")
    mode = cursor.fetchone()[0]
    conn.close()
    assert mode.upper() == "WAL", f"Expected WAL mode, got {mode}"

    errors = []

    def concurrent_writer(thread_id: int):
        try:
            for i in range(15):
                t_conn = memory_db.get_connection()
                t_cursor = t_conn.cursor()
                t_cursor.execute(
                    "INSERT INTO system_metrics (token_count, request_count, api_latency) VALUES (?, ?, ?)",
                    (thread_id * 100 + i, i, 0.05)
                )
                t_conn.commit()
                t_conn.close()
                time.sleep(0.005)
        except Exception as e:
            errors.append(f"Thread {thread_id} failed: {e}")

    threads = [threading.Thread(target=concurrent_writer, args=(i,)) for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(errors) == 0, f"Concurrent database writes failed: {errors}"


# ─── 2. Secrets Encryption at Rest Tests ─────────────────────────────────────

def test_fernet_crypto_roundtrip():
    """Tests symmetric encryption and decryption of secrets."""
    original_key = "sk-live-super-secret-api-key-123456"
    encrypted = encrypt_secret(original_key)
    
    assert is_encrypted(encrypted)
    assert encrypted != original_key
    assert encrypted.startswith("enc:v1:")

    decrypted = decrypt_secret(encrypted)
    assert decrypted == original_key

    # Test empty or None
    assert encrypt_secret("") == ""
    assert decrypt_secret("") == ""
    assert encrypt_secret(None) == ""

    # Test backward compatibility (unencrypted string returned as-is)
    plain = "legacy_unencrypted_key"
    assert decrypt_secret(plain) == plain


def test_transparent_db_secret_encryption(isolate_db):
    """Verifies that agent_profiles.api_key and channels.bot_token are stored encrypted and read decrypted."""
    # 1. Agent Profile API Key
    profile_name = f"test_agent_{uuid.uuid4().hex[:6]}"
    secret_key = "sk-deepseek-very-confidential-token"
    
    memory_db.create_profile(
        name=profile_name,
        provider="DeepSeek",
        model="deepseek-chat",
        api_key=secret_key
    )

    # Inspect raw DB to ensure it is encrypted on disk
    raw_conn = memory_db.get_connection()
    raw_cursor = raw_conn.cursor()
    raw_cursor.execute("SELECT api_key FROM agent_profiles WHERE name = ?", (profile_name,))
    raw_stored = raw_cursor.fetchone()[0]
    raw_conn.close()

    assert raw_stored.startswith("enc:v1:"), f"Expected encrypted prefix, got: {raw_stored}"
    assert secret_key not in raw_stored

    # Read via MemoryDB API -> should be transparently decrypted
    loaded_prof = memory_db.get_profile_by_name(profile_name)
    assert loaded_prof is not None
    assert loaded_prof["api_key"] == secret_key

    # 2. Channel Bot Token
    raw_bot_token = "123456789:ABCdefGHIjklMNOpqrSTUvwxYZ"
    chan_id = memory_db.add_channel(platform="telegram", bot_token=raw_bot_token)

    raw_conn = memory_db.get_connection()
    raw_cursor = raw_conn.cursor()
    raw_cursor.execute("SELECT bot_token FROM channels WHERE id = ?", (chan_id,))
    stored_token = raw_cursor.fetchone()[0]
    raw_conn.close()

    assert stored_token.startswith("enc:v1:")
    
    channels = memory_db.get_all_channels()
    matched = next((c for c in channels if c["id"] == chan_id), None)
    assert matched is not None
    assert matched["bot_token"] == raw_bot_token


# ─── 3. Authentication & RBAC Tests ──────────────────────────────────────────

def test_password_hashing_and_jwt():
    """Tests bcrypt password hashing and JWT token issuance/verification."""
    raw_pw = "SuperSecurePassword#2026"
    hashed = hash_password(raw_pw)
    
    assert hashed != raw_pw
    assert verify_password(raw_pw, hashed) is True
    assert verify_password("WrongPassword", hashed) is False

    # JWT Token
    token = create_access_token({"sub": "alex_pm", "role": "pm"})
    payload = decode_access_token(token)
    
    assert payload is not None
    assert payload["sub"] == "alex_pm"
    assert payload["role"] == "pm"


def test_auth_api_endpoints(client, isolate_db):
    """Tests /api/auth/login, /api/auth/register, /api/auth/me, /api/auth/users with RBAC."""
    # 1. Login with seeded admin
    login_res = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    assert login_res.status_code == 200, f"Admin login failed: {login_res.text}"
    admin_token = login_res.json()["access_token"]
    assert admin_token is not None

    # 2. Check /api/auth/me
    me_res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {admin_token}"})
    assert me_res.status_code == 200
    me_data = me_res.json()
    assert me_data["username"] == "admin"
    assert me_data["role"] == "admin"

    # 3. Register a new developer account using admin token
    dev_username = f"dev_{uuid.uuid4().hex[:6]}"
    reg_res = client.post(
        "/api/auth/register",
        json={"username": dev_username, "password": "devpassword123", "full_name": "Test Dev", "role": "developer"},
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert reg_res.status_code == 200
    assert reg_res.json()["username"] == dev_username

    # 4. Login as the newly created developer
    dev_login = client.post("/api/auth/login", json={"username": dev_username, "password": "devpassword123"})
    assert dev_login.status_code == 200
    dev_token = dev_login.json()["access_token"]

    # 5. Developer tries to register another user -> should be forbidden (403)
    unauthorized_reg = client.post(
        "/api/auth/register",
        json={"username": "hacker", "password": "hacker123", "role": "admin"},
        headers={"Authorization": f"Bearer {dev_token}"}
    )
    assert unauthorized_reg.status_code == 403

    # 6. Admin lists users -> 200 OK
    users_res = client.get("/api/auth/users", headers={"Authorization": f"Bearer {admin_token}"})
    assert users_res.status_code == 200
    user_list = users_res.json()
    assert any(u["username"] == dev_username for u in user_list)


# ─── 4. Safe Terminal Sandbox & Command Filtering Tests ───────────────────────

def test_sandbox_destructive_command_blocking():
    """Tests that destructive commands are intercepted and blocked."""
    dangerous_commands = [
        "rm -rf /",
        "rm -rf /*",
        ":(){ :|:& };:",
        "mkfs.ext4 /dev/sda1",
        "cat .env",
        "cat ~/.ssh/id_rsa",
        "cat .encryption_key",
        "pip install malicious-pkg",
    ]
    for cmd in dangerous_commands:
        allowed, reason = validate_safe_command(cmd)
        assert allowed is False, f"Command should have been blocked: {cmd}"

    # Safe commands should be allowed
    safe_commands = [
        "echo 'hello world'",
        "python3 -c \"print(1+1)\"",
        "ls -la temp",
    ]
    for cmd in safe_commands:
        allowed, _ = validate_safe_command(cmd)
        assert allowed is True, f"Command should have been allowed: {cmd}"


def test_safe_terminal_execution_and_timeout():
    """Tests executing a benign command and timeout handling in the sandbox."""
    res = safe_terminal_execute("echo 'Pillar 1 Security Verified'", timeout=5)
    assert "Pillar 1 Security Verified" in res
    assert "Exit Code: 0" in res

    # Test timeout protection
    timeout_res = safe_terminal_execute("python3 -c \"import time; time.sleep(4)\"", timeout=1)
    assert "timed out" in timeout_res.lower()


# ─── 5. Task Idempotency & Atomic Lock Test ──────────────────────────────────

def test_task_idempotency_atomic_lock(isolate_db):
    """Tests that atomic lock with execution_id prevents duplicate runs on the same task."""
    conn = memory_db.get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO kanban_tasks (title, status) VALUES ('Test Idempotency Task', 'ready')")
    task_id = cursor.lastrowid
    conn.commit()
    conn.close()

    execution_ids_claimed = []
    
    def try_claim_task(worker_id: str):
        token = str(uuid.uuid4())
        c_conn = memory_db.get_connection()
        c_cursor = c_conn.cursor()
        c_cursor.execute(
            "UPDATE kanban_tasks SET status = 'running', execution_id = ?, locked_at = CURRENT_TIMESTAMP WHERE id = ? AND status = 'ready'",
            (token, task_id)
        )
        c_conn.commit()
        if c_cursor.rowcount > 0:
            execution_ids_claimed.append((worker_id, token))
        c_conn.close()

    # 10 workers simultaneously attempt to claim the exact same ready task
    threads = [threading.Thread(target=try_claim_task, args=(f"worker_{i}",)) for i in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    # Exactly ONE worker should win the lock
    assert len(execution_ids_claimed) == 1, f"Expected exactly 1 winner, got: {execution_ids_claimed}"

    # Verify task state in database
    conn = memory_db.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT status, execution_id FROM kanban_tasks WHERE id = ?", (task_id,))
    final_status, final_exec_id = cursor.fetchone()
    conn.close()

    assert final_status == "running"
    assert final_exec_id == execution_ids_claimed[0][1]
