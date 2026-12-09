from __future__ import annotations
import logging
import time
from typing import Optional

from src.memory.db import memory_db
from src.utils.notifications import send_message_to_channel

logger = logging.getLogger(__name__)


def _deliver_cron_result(task_id: int, title: str, run_id: str, delivery_content: str, filename: str, deliver_to: str):
    """Unified delivery router for Local, Telegram, Discord, Slack, and Zalo channels with timeouts."""
    if deliver_to == "Local":
        memory_db.append_cron_run_log(run_id, f"[INFO] Result delivered to local file: {filename}")
        return

    memory_db.append_cron_run_log(run_id, f"[INFO] Delivering {len(delivery_content)} chars to {deliver_to}...")
    channel_cfg = memory_db.get_channel_config(deliver_to)

    if not channel_cfg:
        memory_db.append_cron_run_log(run_id, f"[WARNING] Channel {deliver_to} is not configured or active in database. Mocking delivery.")
        time.sleep(1.0)
        memory_db.append_cron_run_log(run_id, f"[SUCCESS] Mock delivery to {deliver_to} completed.")
        return

    memory_db.append_cron_run_log(run_id, f"[INFO] Sending result to channel: {deliver_to}...")

    try:
        message_text = f"**Cron Job Execution: {title}**\n\n{delivery_content}"
        cfg_copy = dict(channel_cfg)
        if not cfg_copy.get("platform"):
            cfg_copy["platform"] = deliver_to

        success = send_message_to_channel(cfg_copy, message_text)
        if success:
            memory_db.append_cron_run_log(run_id, f"[SUCCESS] Successfully delivered to {deliver_to}")
        else:
            memory_db.append_cron_run_log(run_id, f"[WARNING] Delivery to {deliver_to} returned non-success status.")
    except Exception as ex:
        memory_db.append_cron_run_log(run_id, f"[ERROR] Failed to send to {deliver_to}: {str(ex)}")
