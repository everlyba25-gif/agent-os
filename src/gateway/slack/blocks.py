"""
src/gateway/slack/blocks.py - Slack Block Kit builders for Agent-OS.
Constructs rich, professional UI cards for Living Space reviews and Kanban approvals.
"""

from typing import Dict, Any, List


def build_space_review_block(review_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Constructs an interactive Slack Block Kit Card for a Living Spaces page review request.
    Includes title, metadata fields, markdown snippet preview, and approve/decline buttons.
    """
    review_id = review_data.get("review_id") or review_data.get("id", "")
    space_id = review_data.get("space_id", "space_default")
    title = review_data.get("title", "Untitled Document")
    content = review_data.get("content", "")
    notes = review_data.get("notes", "")
    created_by = review_data.get("created_by") or review_data.get("author", "ai_agent")

    # Truncate content preview to prevent Slack block payload overflow
    preview_content = content[:1200] + ("..." if len(content) > 1200 else "")

    blocks = [
        {
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": f"📋 Yêu cầu phê duyệt: {title[:80]}",
                "emoji": True
            }
        },
        {
            "type": "section",
            "fields": [
                {
                    "type": "mrkdwn",
                    "text": f"*📂 Space:* `{space_id}`"
                },
                {
                    "type": "mrkdwn",
                    "text": f"*👤 Tác giả:* `{created_by}`"
                },
                {
                    "type": "mrkdwn",
                    "text": f"*🔖 Review ID:* `{review_id}`"
                },
                {
                    "type": "mrkdwn",
                    "text": f"*📝 Ghi chú:* {notes if notes else '_Không có_'}"
                }
            ]
        },
        {
            "type": "divider"
        },
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*Nội dung bản thảo:*\n```{preview_content}```"
            }
        },
        {
            "type": "actions",
            "elements": [
                {
                    "type": "button",
                    "text": {
                        "type": "plain_text",
                        "text": "✅ Phê duyệt & Lưu vào Space",
                        "emoji": True
                    },
                    "style": "primary",
                    "action_id": "approve_space_review",
                    "value": str(review_id)
                },
                {
                    "type": "button",
                    "text": {
                        "type": "plain_text",
                        "text": "❌ Từ chối",
                        "emoji": True
                    },
                    "style": "danger",
                    "action_id": "decline_space_review",
                    "value": str(review_id)
                }
            ]
        }
    ]

    return blocks


def build_review_status_block(
    title: str,
    space_id: str,
    status: str,
    reviewer: str = "User",
    reason: str = ""
) -> List[Dict[str, Any]]:
    """
    Constructs the updated Block Kit payload replacing interactive buttons after approval/declining.
    Used for Slack chat.update.
    """
    if status == "approved":
        status_text = f"✅ *ĐÃ PHÊ DUYỆT* bởi *@{reviewer}*\n_Tài liệu đã được lưu chính thức vào Space `{space_id}`._"
    else:
        status_text = f"❌ *ĐÃ TỪ CHỐI* bởi *@{reviewer}*\n_{f'Lý do: {reason}' if reason else 'Không phê duyệt bản nháp này.'}_"

    return [
        {
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": f"📋 {title[:80]}",
                "emoji": True
            }
        },
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": status_text
            }
        }
    ]


def build_kanban_approval_block(task_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Constructs an interactive Slack Block Kit Card for Kanban task approval.
    """
    task_id = task_data.get("id", "")
    title = task_data.get("title", "")
    description = task_data.get("description", "")
    assignee = task_data.get("assigned_agent", "unassigned")

    return [
        {
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": f"⚡ Phê duyệt Task #{task_id}: {title[:80]}",
                "emoji": True
            }
        },
        {
            "type": "section",
            "fields": [
                {
                    "type": "mrkdwn",
                    "text": f"*Người thực hiện:* `{assignee}`"
                },
                {
                    "type": "mrkdwn",
                    "text": f"*Trạng thái:* `Cần phê duyệt`"
                }
            ]
        },
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*Mô tả công việc:*\n{description[:500]}"
            }
        },
        {
            "type": "actions",
            "elements": [
                {
                    "type": "button",
                    "text": {
                        "type": "plain_text",
                        "text": f"✅ Phê duyệt Task #{task_id}",
                        "emoji": True
                    },
                    "style": "primary",
                    "action_id": "approve_kanban_task",
                    "value": str(task_id)
                }
            ]
        }
    ]
