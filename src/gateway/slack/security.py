"""
src/gateway/slack/security.py - Security, Signature Verification, Identity Control, and Safe Failure.
Adapted from OpenDots Slack Channel pattern.
"""

import time
import hmac
import hashlib
import logging
from typing import Optional, List

logger = logging.getLogger("agentos.gateway.slack.security")


def verify_slack_signature(
    signing_secret: str,
    timestamp: str,
    raw_body: bytes,
    signature: str,
    tolerance: int = 300
) -> bool:
    """
    Verifies the Slack request signature using HMAC-SHA256 according to Slack API standards.
    Prevents Replay Attacks by enforcing a timestamp tolerance window (default 300s).
    """
    if not signing_secret or not timestamp or not signature:
        return False

    # Check timestamp against replay attacks
    try:
        req_time = int(timestamp)
    except (ValueError, TypeError):
        logger.warning(f"Invalid timestamp in Slack request: {timestamp}")
        return False

    current_time = int(time.time())
    if abs(current_time - req_time) > tolerance:
        logger.warning(f"Slack request expired or clock drift: diff={abs(current_time - req_time)}s > {tolerance}s")
        return False

    # Format base string: v0:timestamp:raw_body
    basestring = b"v0:" + str(req_time).encode("utf-8") + b":" + raw_body
    computed_sig = "v0=" + hmac.new(
        signing_secret.encode("utf-8"),
        basestring,
        hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(computed_sig, signature)


def verify_slack_identity(
    team_id: str,
    user_id: str,
    allowed_team_id: Optional[str] = None,
    allowed_users: Optional[List[str]] = None
) -> bool:
    """
    Verifies that the incoming event originated from the authorized Slack Team/Workspace
    and human user (if a whitelist is configured).
    """
    if allowed_team_id and team_id != allowed_team_id:
        logger.warning(f"Unauthorized Slack team_id: '{team_id}', expected '{allowed_team_id}'")
        return False

    if allowed_users and len(allowed_users) > 0:
        if user_id not in allowed_users:
            logger.warning(f"Slack user '{user_id}' is not in the allowed users list.")
            return False

    return True


def safe_failure(error: Exception) -> str:
    """
    Sanitizes errors to prevent credential leakage or internal stack traces to Slack channels.
    Based on OpenDots safeFailure design.
    """
    err_cls = error.__class__.__name__
    status = getattr(error, "status_code", getattr(error, "status", None))
    if isinstance(status, int) and 100 <= status <= 599:
        return f"{err_cls} (HTTP {status})"

    known_safe_names = [
        "TimeoutError",
        "ConnectionError",
        "ValueError",
        "KeyError",
        "RuntimeError",
        "PermissionError"
    ]
    if err_cls in known_safe_names:
        return f"Operation failed: {err_cls}"

    return "An internal agent processing error occurred. Please try again later."
