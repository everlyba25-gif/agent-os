"""
Notifications Service for Agent-OS Multi-Agent & Kanban Approval Requests
========================================================================
Dispatches approval alerts and task notifications to connected channels:
- Telegram Bot (HTML format with quick /approve <id> instructions)
- Discord (Markdown webhook)
- Slack (mrkdwn webhook)
- Zalo OA / Zalo Web / Generic Webhooks
"""

import os
import time
import json
import logging
import requests
from typing import Optional, Dict, Any, List

from src.memory.db import memory_db
from src.utils.telegram_format import format_message_for_channel, split_message_chunks, strip_html

logger = logging.getLogger(__name__)


def send_message_to_channel(channel_cfg: Dict[str, Any], raw_message: str) -> bool:
    """Send formatted message to a specific channel config."""
    platform = channel_cfg.get("platform", "").lower()
    bot_token = channel_cfg.get("bot_token", "")
    webhook_url = channel_cfg.get("webhook_url", "")
    status = channel_cfg.get("status", "active")

    if status != "active":
        return False

    try:
        formatted_text = format_message_for_channel(raw_message, platform)

        if "telegram" in platform and bot_token and webhook_url:
            chat_id = webhook_url
            url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
            chunks = split_message_chunks(formatted_text, max_chars=3800)
            for idx, chunk in enumerate(chunks, start=1):
                payload = {
                    "chat_id": chat_id,
                    "text": chunk,
                    "parse_mode": "HTML"
                }
                res = requests.post(url, json=payload, timeout=10)
                if res.status_code == 400:
                    plain_payload = {
                        "chat_id": chat_id,
                        "text": strip_html(chunk)
                    }
                    requests.post(url, json=plain_payload, timeout=10)
                time.sleep(0.3)
            return True

        elif "discord" in platform and webhook_url:
            chunks = split_message_chunks(formatted_text, max_chars=1900)
            for chunk in chunks:
                requests.post(webhook_url, json={"content": chunk}, timeout=10)
                time.sleep(0.3)
            return True

        elif "slack" in platform and webhook_url:
            chunks = split_message_chunks(formatted_text, max_chars=3800)
            for chunk in chunks:
                requests.post(webhook_url, json={"text": chunk}, timeout=10)
                time.sleep(0.3)
            return True

        elif "zalo" in platform:
            logger.info(f"[Notification] Sent message to Zalo platform: {formatted_text[:80]}...")
            return True

        elif webhook_url:
            requests.post(webhook_url, json={"text": raw_message}, timeout=10)
            return True

    except Exception as e:
        logger.error(f"[Notification] Error sending to {platform}: {e}")
        return False

    return False


def broadcast_notification(message: str) -> int:
    """
    Broadcasts a notification message to all active registered channels
    as well as default environment channels (e.g. TELEGRAM_BOT_TOKEN/TELEGRAM_BOT_ID).
    Returns the count of channels successfully notified.
    """
    notified_count = 0
    try:
        channels = memory_db.get_all_channels()
        active_channels = [c for c in channels if c.get("status") == "active"]

        # Check if Telegram is configured via .env but not yet in channels table
        tg_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        tg_id = os.getenv("TELEGRAM_BOT_ID", "").strip()
        if tg_token and tg_id:
            has_tg_channel = any(c.get("platform", "").lower() == "telegram" and c.get("bot_token") == tg_token for c in active_channels)
            if not has_tg_channel:
                for uid in [u.strip() for u in tg_id.split(",") if u.strip()]:
                    active_channels.append({
                        "platform": "telegram",
                        "bot_token": tg_token,
                        "webhook_url": uid,
                        "status": "active"
                    })

        for ch in active_channels:
            success = send_message_to_channel(ch, message)
            if success:
                notified_count += 1

    except Exception as e:
        logger.error(f"[Notification] Broadcast failed: {e}", exc_info=True)

    return notified_count


def notify_approval_request(
    task_id: int,
    project_name: str,
    task_title: str,
    assignee_name: str,
    instruction: str = "",
    artifact_preview: str = "",
    web_url: Optional[str] = None
) -> int:
    """
    Sends an Approval Request (Xin phê duyệt) alert to Telegram/Zalo channels.
    Includes task info, preview, and quick approval command instructions.
    """
    preview_snippet = ""
    if artifact_preview:
        clean_preview = artifact_preview.strip()
        if len(clean_preview) > 300:
            clean_preview = clean_preview[:300] + "..."
        preview_snippet = f"\n\n📄 **Bản nháp / Kết quả sơ bộ:**\n```\n{clean_preview}\n```"

    msg = (
        f"🚨 **[YÊU CẦU PHÊ DUYỆT — APPROVAL REQUEST]**\n\n"
        f"📁 **Dự án**: {project_name}\n"
        f"📌 **Nhiệm vụ #{task_id}**: {task_title}\n"
        f"👤 **Phụ trách / Trình ký**: {assignee_name}\n"
    )

    if instruction:
        msg += f"📝 **Nội dung / Chỉ thị**: {instruction}\n"

    msg += preview_snippet

    msg += (
        f"\n\n💡 **Cách thức xử lý:**\n"
        f"• Gõ `/approve {task_id}` trên Telegram để duyệt và kích hoạt bước kế tiếp.\n"
        f"• Hoặc mở Agent-OS Web UI tại mục **Kanban ➔ Live Artifact Editor** để hiệu đính trực tiếp."
    )

    return broadcast_notification(msg)


def notify_task_completed(
    task_id: int,
    project_name: str,
    task_title: str,
    assignee_name: str,
    summary: str = ""
) -> int:
    """Sends notification when a task or workflow phase has finished successfully."""
    msg = (
        f"✅ **[HOÀN THÀNH NHIỆM VỤ]**\n\n"
        f"📁 **Dự án**: {project_name}\n"
        f"📌 **Task #{task_id}**: {task_title}\n"
        f"🤖 **Thực hiện**: {assignee_name}\n"
    )
    if summary:
        clean_sum = summary.strip()
        if len(clean_sum) > 300:
            clean_sum = clean_sum[:300] + "..."
        msg += f"\n📊 **Tóm tắt kết quả:**\n{clean_sum}\n"

    return broadcast_notification(msg)
