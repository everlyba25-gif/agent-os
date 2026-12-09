---
name: telegram
description: "Send messages, reports, or files to Telegram using the bot credentials configured in .env."
version: 1.0.0
author: Agent OS
license: MIT
platforms: [linux, macos]
metadata:
  agent_os:
    tags: [telegram, notification, send, message, report]
---

# Telegram Notification Skill

Use this skill when you need to send messages, notifications, status updates, or generated reports directly to the user's Telegram account.

## Workflow

1. Formulate the text or report to send to the user.
2. Run the helper script using the `terminal` tool:
   ```bash
   python skills/telegram/scripts/send_message.py --message "Your message or report here"
   ```
3. The script will automatically load `TELEGRAM_BOT_TOKEN` and `TELEGRAM_BOT_ID` from the `.env` file at the root of the project.
4. If successful, the script will print a success status. If it fails, it will print the HTTP/API error.
