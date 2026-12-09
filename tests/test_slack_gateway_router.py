import json
import time
import pytest
from fastapi.testclient import TestClient
from src.api.main import app

def make_slack_headers(secret: str, body: bytes) -> dict:
    import hmac, hashlib
    ts = str(int(time.time()))
    basestring = b"v0:" + ts.encode() + b":" + body
    sig = "v0=" + hmac.new(secret.encode("utf-8"), basestring, hashlib.sha256).hexdigest()
    return {
        "X-Slack-Request-Timestamp": ts,
        "X-Slack-Signature": sig,
        "Content-Type": "application/json"
    }

def test_slack_url_verification(monkeypatch):
    monkeypatch.delenv("SLACK_SIGNING_SECRET", raising=False)
    monkeypatch.delenv("SLACK_TEAM_ID", raising=False)
    client = TestClient(app)
    challenge_payload = {
        "type": "url_verification",
        "token": "Jhj5dZrVaK7ZwHHjRyZWjbDl",
        "challenge": "3eZbrw1aWjvWqzA2"
    }
    raw_body = json.dumps(challenge_payload).encode()
    headers = {"Content-Type": "application/json"}

    response = client.post("/webhook/slack", content=raw_body, headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["challenge"] == "3eZbrw1aWjvWqzA2"

def test_slack_app_mention_event(monkeypatch):
    monkeypatch.setenv("SLACK_SIGNING_SECRET", "test_secret_abc")
    monkeypatch.delenv("SLACK_TEAM_ID", raising=False)
    monkeypatch.delenv("SLACK_ALLOWED_USERS", raising=False)
    client = TestClient(app)

    event_payload = {
        "type": "event_callback",
        "team_id": "T012345",
        "event": {
            "type": "app_mention",
            "user": "U12345",
            "text": "<@U_BOT_123> hãy tóm tắt tài liệu này",
            "ts": "1728000001.000100",
            "channel": "C012345"
        }
    }
    raw_body = json.dumps(event_payload).encode()
    headers = make_slack_headers("test_secret_abc", raw_body)

    response = client.post("/webhook/slack", content=raw_body, headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data.get("subscribed") is True

def test_slack_thread_continuity_message(monkeypatch):
    monkeypatch.setenv("SLACK_SIGNING_SECRET", "test_secret_abc")
    monkeypatch.delenv("SLACK_TEAM_ID", raising=False)
    monkeypatch.delenv("SLACK_ALLOWED_USERS", raising=False)
    client = TestClient(app)

    from src.gateway.slack.thread_manager import slack_thread_manager
    channel_id = "C_THREAD_001"
    thread_ts = "1728000002.000200"
    session_id = f"slack_{channel_id}_{thread_ts}"

    # Pre-subscribe thread
    slack_thread_manager.subscribe(channel_id, thread_ts, session_id, "emp_developer")

    # Now user replies in thread WITHOUT @mention
    message_payload = {
        "type": "event_callback",
        "team_id": "T012345",
        "event": {
            "type": "message",
            "user": "U12345",
            "text": "Kiểm tra thêm trường hợp edge case nữa",
            "ts": "1728000003.000300",
            "thread_ts": thread_ts,
            "channel": channel_id
        }
    }
    raw_body = json.dumps(message_payload).encode()
    headers = make_slack_headers("test_secret_abc", raw_body)

    response = client.post("/webhook/slack", content=raw_body, headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data.get("thread_continuity") is True

def test_slack_interactive_approval_endpoint(monkeypatch):
    monkeypatch.delenv("SLACK_SIGNING_SECRET", raising=False)
    monkeypatch.delenv("SLACK_TEAM_ID", raising=False)
    client = TestClient(app)
    from src.spaces.service import spaces_service

    # Create a draft
    rev = spaces_service.create_review_draft(
        space_id="space_default",
        title="Duyệt qua Webhook",
        content="Nội dung kiểm thử...",
        author="emp_developer"
    )
    rev_id = rev["id"]

    slack_payload = {
        "type": "block_actions",
        "user": {"id": "U999", "name": "manager_bob"},
        "actions": [{"action_id": "approve_space_review", "value": rev_id}]
    }

    # Slack sends interactive payloads as form-encoded: payload=<urlencoded_json>
    form_data = {"payload": json.dumps(slack_payload)}
    response = client.post("/webhook/slack/interactive", data=form_data)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "approved"
    assert data["review_id"] == rev_id

def test_slack_retry_header_deduplication(monkeypatch):
    monkeypatch.setenv("SLACK_SIGNING_SECRET", "test_secret_abc")
    monkeypatch.delenv("SLACK_TEAM_ID", raising=False)
    client = TestClient(app)

    event_payload = {
        "type": "event_callback",
        "team_id": "T012345",
        "event": {
            "type": "app_mention",
            "user": "U12345",
            "text": "Hello again",
            "ts": "1728000001.000100",
            "channel": "C012345"
        }
    }
    raw_body = json.dumps(event_payload).encode()
    headers = make_slack_headers("test_secret_abc", raw_body)
    headers["X-Slack-Retry-Num"] = "1"
    headers["X-Slack-Retry-Reason"] = "http_timeout"

    response = client.post("/webhook/slack", content=raw_body, headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "Ignored retry 1" in data.get("reason", "")
