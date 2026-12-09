from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import os
from src.memory.db import memory_db

channels_router = APIRouter()

def sync_channels_to_env():
    try:
        import json
        channels = memory_db.get_all_channels()
        tg_token = ""
        tg_id = ""
        slack_token = ""
        slack_secret = ""
        slack_team_id = ""
        slack_allowed_users = ""

        for c in channels:
            p = c.get("platform", "").lower()
            if c.get("status") == "active":
                if p == "telegram" and not tg_token:
                    tg_token = c.get("bot_token") or ""
                    tg_id = c.get("webhook_url") or ""
                elif p == "slack" and not slack_token:
                    slack_token = c.get("bot_token") or ""
                    raw_extra = c.get("webhook_url") or ""
                    if raw_extra.strip().startswith("{"):
                        try:
                            cfg = json.loads(raw_extra)
                            slack_secret = cfg.get("signing_secret", "")
                            slack_team_id = cfg.get("team_id", "")
                            slack_allowed_users = cfg.get("allowed_users", "")
                        except Exception:
                            slack_secret = raw_extra.strip()
                    else:
                        slack_secret = raw_extra.strip()

        # Update environment variables
        os.environ["TELEGRAM_BOT_TOKEN"] = tg_token
        os.environ["TELEGRAM_BOT_ID"] = tg_id
        os.environ["SLACK_BOT_TOKEN"] = slack_token
        os.environ["SLACK_SIGNING_SECRET"] = slack_secret
        if slack_team_id:
            os.environ["SLACK_TEAM_ID"] = slack_team_id
        if slack_allowed_users:
            os.environ["SLACK_ALLOWED_USERS"] = slack_allowed_users

        # Path to .env file
        env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".env")
        if not os.path.exists(env_path):
            return

        with open(env_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        new_lines = []
        handled_keys = set()
        env_updates = {
            "TELEGRAM_BOT_TOKEN": tg_token,
            "TELEGRAM_BOT_ID": tg_id,
            "SLACK_BOT_TOKEN": slack_token,
            "SLACK_SIGNING_SECRET": slack_secret,
            "SLACK_TEAM_ID": slack_team_id,
            "SLACK_ALLOWED_USERS": slack_allowed_users,
        }

        for line in lines:
            stripped = line.strip()
            matched = False
            for k, val in env_updates.items():
                if stripped.startswith(f"{k}="):
                    new_lines.append(f'{k}="{val}"\n')
                    handled_keys.add(k)
                    matched = True
                    break
            if not matched:
                new_lines.append(line)

        for k, val in env_updates.items():
            if k not in handled_keys:
                new_lines.append(f'{k}="{val}"\n')

        with open(env_path, "w", encoding="utf-8") as f:
            f.writelines(new_lines)
    except Exception as e:
        print(f"Error syncing channels to .env: {e}")

class ChannelCreate(BaseModel):
    platform: str
    bot_token: Optional[str] = ""
    webhook_url: Optional[str] = ""

class ChannelStatusUpdate(BaseModel):
    status: str

@channels_router.get("/channels")
async def get_channels():
    try:
        channels = memory_db.get_all_channels()
        return {"channels": channels}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@channels_router.post("/channels")
async def add_channel(channel: ChannelCreate):
    try:
        chan_id = memory_db.add_channel(
            platform=channel.platform,
            bot_token=channel.bot_token,
            webhook_url=channel.webhook_url
        )
        sync_channels_to_env()
        return {"status": "ok", "id": chan_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@channels_router.put("/channels/{chan_id}/status")
async def update_channel_status(chan_id: int, req: ChannelStatusUpdate):
    try:
        memory_db.update_channel_status(chan_id, req.status)
        sync_channels_to_env()
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@channels_router.delete("/channels/{chan_id}")
async def delete_channel(chan_id: int):
    try:
        memory_db.delete_channel(chan_id)
        sync_channels_to_env()
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

