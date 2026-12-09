import time
import hmac
import hashlib
import pytest
from src.gateway.slack.security import (
    verify_slack_signature,
    verify_slack_identity,
    safe_failure
)

def compute_slack_signature(secret: str, timestamp: str, body: bytes) -> str:
    basestring = b"v0:" + timestamp.encode() + b":" + body
    sig = hmac.new(secret.encode("utf-8"), basestring, hashlib.sha256).hexdigest()
    return f"v0={sig}"

def test_slack_signature_valid():
    secret = "test_signing_secret_123"
    timestamp = str(int(time.time()))
    body = b'{"type":"event_callback","event":{"text":"hello"}}'
    sig = compute_slack_signature(secret, timestamp, body)

    assert verify_slack_signature(secret, timestamp, body, sig) is True

def test_slack_signature_invalid():
    secret = "test_signing_secret_123"
    timestamp = str(int(time.time()))
    body = b'{"text":"hello"}'
    fake_sig = "v0=0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"

    assert verify_slack_signature(secret, timestamp, body, fake_sig) is False

def test_slack_signature_replay_attack_expired():
    secret = "test_signing_secret_123"
    # Timestamp older than 300s (e.g. 400 seconds ago)
    old_timestamp = str(int(time.time()) - 400)
    body = b'{"text":"hello"}'
    sig = compute_slack_signature(secret, old_timestamp, body)

    assert verify_slack_signature(secret, old_timestamp, body, sig, tolerance=300) is False

def test_slack_identity_verification():
    # Allowed team and user
    assert verify_slack_identity("T12345", "U99999", allowed_team_id="T12345", allowed_users=["U99999", "U88888"]) is True

    # Unauthorized team
    assert verify_slack_identity("T_UNKNOWN", "U99999", allowed_team_id="T12345", allowed_users=["U99999"]) is False

    # Unauthorized user
    assert verify_slack_identity("T12345", "U_STRANGER", allowed_team_id="T12345", allowed_users=["U99999"]) is False

    # Open whitelist when allowed_team_id / allowed_users are None
    assert verify_slack_identity("T_ANY", "U_ANY", allowed_team_id=None, allowed_users=None) is True

def test_safe_failure_sanitization():
    # Regular Error
    err1 = TimeoutError("Connection timed out to https://secret-token@api.slack.com")
    safe1 = safe_failure(err1)
    assert "secret-token" not in safe1
    assert "TimeoutError" in safe1

    # Custom exception with credentials in message
    err2 = ValueError("Failed with key sk-proj-123456789 secret password")
    safe2 = safe_failure(err2)
    assert "sk-proj" not in safe2
    assert "password" not in safe2
