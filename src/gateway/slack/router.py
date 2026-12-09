"""
src/gateway/slack/router.py - Enterprise Slack Gateway Router for Agent-OS.
Handles Slack Event API, Thread Subscription Context, and Interactive Block Kit webhooks.
"""

import os
import json
import re
import asyncio
import logging
from typing import Optional, Dict, Any, List
from fastapi import APIRouter, Request, HTTPException, Form

from src.gateway.slack.security import (
    verify_slack_signature,
    verify_slack_identity,
    safe_failure
)
from src.gateway.slack.thread_manager import slack_thread_manager
from src.gateway.slack.blocks import (
    build_space_review_block,
    build_review_status_block
)
from src.gateway.slack.interactive import handle_slack_interaction
from src.memory.db import memory_db

logger = logging.getLogger("agentos.gateway.slack.router")
slack_gateway_router = APIRouter()


async def post_to_slack_api(
    endpoint: str,
    payload: Dict[str, Any],
    bot_token: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """
    Calls Slack Web API (e.g. chat.postMessage, chat.update).
    Uses safe_failure to ensure credentials or internal errors are never leaked.
    """
    token = bot_token or os.getenv("SLACK_BOT_TOKEN")
    if not token:
        logger.debug(f"[SlackAPI] No SLACK_BOT_TOKEN configured. Skipping API call to {endpoint}.")
        return None

    import httpx
    url = f"https://slack.com/api/{endpoint}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json; charset=utf-8"
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
            data = resp.json()
            if not data.get("ok"):
                logger.warning(f"[SlackAPI] Call to {endpoint} returned error: {data.get('error')}")
            return data
    except Exception as e:
        safe_msg = safe_failure(e)
        logger.error(f"[SlackAPI] Network call to {endpoint} failed: {safe_msg}")
        return None


async def run_slack_agent(
    channel_id: str,
    thread_ts: str,
    text: str,
    session_id: str,
    assigned_employee: str
):
    """
    Executes the Agent in the background, logging to DB and routing response to the Slack thread.
    """
    try:
        # 1. Store message in Agent-OS chat history
        memory_db.add_message(session_id, "user", text)

        # 2. Add Kanban Task
        clean_text = text[:300]
        memory_db.add_kanban_task(
            title=f"Slack [{channel_id}]: {clean_text[:50]}",
            description=f"Thread: {thread_ts}\nUser message:\n{text}",
            assigned_agent=assigned_employee
        )

        # 3. Trigger orchestrator
        from src.agents.orchestrator import trigger_orchestrator
        from src.api.main import get_llm
        trigger_orchestrator(get_llm)

        # 4. Optional instant acknowledgment in Slack thread if token is present
        bot_token = os.getenv("SLACK_BOT_TOKEN")
        if bot_token:
            ack_payload = {
                "channel": channel_id,
                "thread_ts": thread_ts,
                "text": f"🤖 Đã tiếp nhận yêu cầu từ bạn! Nhân viên `{assigned_employee}` đang xử lý..."
            }
            await post_to_slack_api("chat.postMessage", ack_payload, bot_token)

    except Exception as e:
        logger.error(f"[SlackAgentRunner] Failed to process message in thread {thread_ts}: {safe_failure(e)}")


@slack_gateway_router.post("/webhook/slack")
async def slack_events_webhook(request: Request):
    """
    Unified Slack Events API Webhook.
    Handles URL Verification challenge, App Mentions, and Thread Continuity messages.
    """
    raw_body = await request.body()
    timestamp = request.headers.get("X-Slack-Request-Timestamp", "")
    signature = request.headers.get("X-Slack-Signature", "")

    # Security check: Validate signature if signing secret is configured
    signing_secret = os.getenv("SLACK_SIGNING_SECRET", "")
    if signing_secret:
        if not verify_slack_signature(signing_secret, timestamp, raw_body, signature):
            raise HTTPException(status_code=403, detail="Invalid Slack request signature")

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    # 1. Handle Slack URL Verification Challenge
    if payload.get("type") == "url_verification":
        return {"challenge": payload.get("challenge")}

    # 1b. Slack Retry Deduplication (Production Safety)
    retry_num = request.headers.get("X-Slack-Retry-Num")
    if retry_num:
        logger.info(f"[SlackWebhook] Acknowledging and ignoring retry attempt {retry_num} to avoid duplicate execution")
        return {"status": "ok", "reason": f"Ignored retry {retry_num}"}

    # 2. Handle Event Callbacks
    if payload.get("type") == "event_callback":
        team_id = payload.get("team_id", "")
        event = payload.get("event", {})
        event_type = event.get("type")
        user_id = event.get("user", "")

        # Verify Workspace Team ID and User Allowlist
        allowed_team = os.getenv("SLACK_TEAM_ID")
        allowed_users_env = os.getenv("SLACK_ALLOWED_USERS", "")
        allowed_users = [u.strip() for u in allowed_users_env.split(",") if u.strip()] if allowed_users_env else None

        if not verify_slack_identity(team_id, user_id, allowed_team_id=allowed_team, allowed_users=allowed_users):
            return {"status": "ignored", "reason": "Unauthorized team or user"}

        # Ignore bot messages to prevent reply loops
        if event.get("bot_id") or event.get("subtype") == "bot_message":
            return {"status": "ok", "reason": "Ignored bot message"}

        channel_id = event.get("channel", "")
        text = event.get("text", "")
        thread_ts = event.get("thread_ts") or event.get("ts", "")

        # Triage employee
        from src.gateway.router import triage_incoming_message
        assigned_agent, _ = triage_incoming_message(text)

        # 2a. Event: app_mention (Explicit bot mention)
        if event_type == "app_mention":
            clean_prompt = re.sub(r"<@[A-Z0-9]+>", "", text).strip()
            session_id = f"slack_{channel_id}_{thread_ts}"

            # Subscribe to thread (OpenDots Continuity pattern)
            slack_thread_manager.subscribe(channel_id, thread_ts, session_id, assigned_agent)

            # Fast 200 OK acknowledge, launch agent in background
            asyncio.create_task(
                run_slack_agent(channel_id, thread_ts, clean_prompt, session_id, assigned_agent)
            )
            return {"status": "ok", "subscribed": True}

        # 2b. Event: message (Check if part of a subscribed thread)
        elif event_type == "message":
            if thread_ts and slack_thread_manager.is_subscribed(channel_id, thread_ts):
                sub = slack_thread_manager.get_subscription(channel_id, thread_ts) or {}
                session_id = sub.get("session_id") or f"slack_{channel_id}_{thread_ts}"
                emp = sub.get("assigned_employee") or assigned_agent

                asyncio.create_task(
                    run_slack_agent(channel_id, thread_ts, text, session_id, emp)
                )
                return {"status": "ok", "thread_continuity": True}

        return {"status": "ok", "event_type": event_type}

    return {"status": "ok"}


@slack_gateway_router.post("/webhook/slack/interactive")
async def slack_interactive_webhook(request: Request):
    """
    Handles interactive actions from Slack Block Kit (e.g. Living Spaces review buttons).
    Slack sends this as application/x-www-form-urlencoded with field 'payload'.
    """
    raw_body = await request.body()
    timestamp = request.headers.get("X-Slack-Request-Timestamp", "")
    signature = request.headers.get("X-Slack-Signature", "")

    signing_secret = os.getenv("SLACK_SIGNING_SECRET", "")
    if signing_secret:
        if not verify_slack_signature(signing_secret, timestamp, raw_body, signature):
            raise HTTPException(status_code=403, detail="Invalid Slack request signature")

    # Parse form payload
    form_data = await request.form()
    payload_raw = form_data.get("payload")
    if not payload_raw:
        # Try raw body JSON if sent directly
        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except Exception:
            raise HTTPException(status_code=400, detail="Missing payload parameter")
    else:
        payload = json.loads(str(payload_raw))

    # Process action
    result = handle_slack_interaction(payload)

    # If action was Living Spaces review approve/decline, update message in Slack
    channel = payload.get("channel", {}).get("id")
    message_ts = payload.get("message", {}).get("ts")
    if channel and message_ts and result.get("status") in ["approved", "declined"]:
        review_obj = result.get("review") or {}
        title = review_obj.get("title", "Tài liệu")
        space_id = review_obj.get("space_id", "space_default")
        user_name = payload.get("user", {}).get("name", "User")
        status = result.get("status")

        update_blocks = build_review_status_block(
            title=title,
            space_id=space_id,
            status=status,
            reviewer=user_name,
            reason=review_obj.get("rejection_reason", "")
        )
        asyncio.create_task(
            post_to_slack_api("chat.update", {
                "channel": channel,
                "ts": message_ts,
                "blocks": update_blocks,
                "text": f"Trạng thái thẩm định: {status.upper()}"
            })
        )

    return result
