"""
src/gateway/slack/interactive.py - Handles Slack Block Kit interactive actions.
Dispatches approvals/rejections to SpacesService and Kanban tasks.
"""

import logging
from typing import Dict, Any
from src.spaces.service import spaces_service

logger = logging.getLogger("agentos.gateway.slack.interactive")


def handle_slack_interaction(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Parses and processes an interactive payload from Slack (e.g. button click).
    """
    interaction_type = payload.get("type")
    user = payload.get("user", {})
    user_name = user.get("name") or user.get("username") or user.get("id") or "SlackUser"

    if interaction_type != "block_actions":
        logger.warning(f"Unhandled Slack interaction type: {interaction_type}")
        return {"status": "ignored", "reason": f"Unhandled type: {interaction_type}"}

    actions = payload.get("actions", [])
    if not actions:
        return {"status": "ignored", "reason": "No actions found in payload"}

    first_action = actions[0]
    action_id = first_action.get("action_id", "")
    value = first_action.get("value", "")

    logger.info(f"[SlackInteractive] Action '{action_id}' clicked by @{user_name} with value='{value}'")

    # 1. Approve Living Spaces Review
    if action_id == "approve_space_review":
        try:
            res = spaces_service.approve_review(review_id=value, reviewer=user_name)
            return {
                "status": "approved",
                "action_id": action_id,
                "review_id": value,
                "page": res.get("page"),
                "review": res.get("review")
            }
        except Exception as e:
            logger.error(f"Failed to approve review '{value}' via Slack: {e}")
            return {"status": "error", "error": str(e)}

    # 2. Decline Living Spaces Review
    if action_id == "decline_space_review":
        try:
            reason = f"Từ chối bởi @{user_name} trên Slack"
            res = spaces_service.decline_review(review_id=value, reason=reason)
            return {
                "status": "declined",
                "action_id": action_id,
                "review_id": value,
                "review": res.get("review")
            }
        except Exception as e:
            logger.error(f"Failed to decline review '{value}' via Slack: {e}")
            return {"status": "error", "error": str(e)}

    # 3. Approve Kanban Task
    if action_id == "approve_kanban_task":
        try:
            from src.api.kanban_router import hand_off_task_api
            import asyncio
            task_id = int(value)
            # hand_off_task_api is async, but we can call DB or sync helper
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)

            res = loop.run_until_complete(
                hand_off_task_api(task_id, {"notes": f"Phê duyệt qua Slack bởi @{user_name}"})
            )
            return {
                "status": "approved",
                "action_id": action_id,
                "task_id": task_id,
                "result": res
            }
        except Exception as e:
            logger.error(f"Failed to approve Kanban task #{value} via Slack: {e}")
            return {"status": "error", "error": str(e)}

    return {"status": "unhandled_action", "action_id": action_id}
