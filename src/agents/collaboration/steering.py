from __future__ import annotations
import re
import logging
from typing import Dict, Any, Optional
from src.agents.collaboration.team_graph import TeamExecutionState

logger = logging.getLogger(__name__)

class ConversationalSteeringEngine:
    """Engine parsing human conversational interventions and steering running agent workflows."""

    def parse_steering_intent(self, user_prompt: str) -> Dict[str, Any]:
        """Parses mid-execution conversational interventions from human operators."""
        prompt = user_prompt.strip()
        low = prompt.lower()

        # 1. Remove Task
        if any(k in low for k in ["bỏ task", "xóa task", "remove task", "delete task"]):
            return {
                "action": "REMOVE_TASK",
                "intent": "REMOVE_TASK",
                "details": prompt
            }

        # 2. Reassign Task to Bot
        if any(k in low for k in ["giao cho", "reassign", "assign to", "chuyển cho"]):
            target_bot = "senior_developer"
            if "senior" in low or "developer" in low:
                target_bot = "senior_developer"
            elif "qa" in low or "reviewer" in low:
                target_bot = "qa_security_reviewer"
            elif "figma" in low or "ui" in low:
                target_bot = "figma_bro"
            elif "writing" in low or "doc" in low:
                target_bot = "writing_bot"
            return {
                "action": "REASSIGN_BOT",
                "intent": "REASSIGN_BOT",
                "target_bot": target_bot,
                "details": prompt
            }

        # 3. Approval Resolution (e.g. approve #appr_123)
        appr_match = re.search(r"(?:approve|chấp thuận|đồng ý)\s+#?([a-zA-Z0-9_-]+)", low)
        if appr_match:
            return {
                "action": "APPROVE_ACTION",
                "intent": "APPROVE_ACTION",
                "target_id": appr_match.group(1),
                "details": prompt
            }

        rej_match = re.search(r"(?:reject|từ chối)\s+#?([a-zA-Z0-9_-]+)", low)
        if rej_match:
            return {
                "action": "REJECT_ACTION",
                "intent": "REJECT_ACTION",
                "target_id": rej_match.group(1),
                "details": prompt
            }

        # 4. Pause
        if any(k in low for k in ["pause", "hold on", "dừng lại", "tạm dừng", "khoan đã", "wait"]):
            return {
                "action": "PAUSE",
                "intent": "PAUSE",
                "details": prompt
            }

        # 5. Resume
        if any(k in low for k in ["resume", "continue", "tiếp tục", "chạy tiếp", "all good"]):
            return {
                "action": "RESUME",
                "intent": "RESUME",
                "details": prompt
            }

        # 6. Pivot Goal / Architecture
        if any(k in low for k in ["switch", "pivot", "instead of", "chuyển sang", "thay vì", "thay đổi sang"]):
            return {
                "action": "PIVOT",
                "intent": "PIVOT",
                "details": prompt
            }

        # 7. Injected Instruction / Constraint
        if any(k in low for k in ["make sure to", "also add", "remember to", "nhớ thêm", "nhớ là", "hãy thêm", "bổ sung"]):
            return {
                "action": "INJECT_INSTRUCTION",
                "intent": "INJECT_INSTRUCTION",
                "details": prompt
            }

        return {
            "action": "CHAT",
            "intent": "CHAT",
            "details": prompt
        }


_engine = ConversationalSteeringEngine()

def parse_steering_intent(user_prompt: str) -> Dict[str, Any]:
    return _engine.parse_steering_intent(user_prompt)


def apply_steering_to_graph(
    graph_state: Any,
    steering_event: Dict[str, Any]
) -> Any:
    """Applies a conversational steering directive directly into the running graph state."""
    intent = steering_event.get("intent") or steering_event.get("action")
    details = steering_event.get("details", "")

    # Handle both dict and pydantic TeamExecutionState
    if isinstance(graph_state, dict):
        if "collaboration_context" not in graph_state or not isinstance(graph_state["collaboration_context"], dict):
            graph_state["collaboration_context"] = {}
        ctx = graph_state["collaboration_context"]
        ctx.setdefault("steering_notes", [])
        ctx.setdefault("injected_instructions", [])

        if intent == "PAUSE":
            graph_state["is_paused"] = True
            ctx["steering_notes"].append("Execution paused by human operator.")
        elif intent == "RESUME":
            graph_state["is_paused"] = False
            ctx["steering_notes"].append("Execution resumed by human operator.")
        elif intent == "INJECT_INSTRUCTION":
            ctx["injected_instructions"].append(details)
            ctx["steering_notes"].append(f"Injected human instruction: {details}")
        elif intent == "PIVOT":
            ctx["steering_notes"].append(f"Goal Pivot Directive: {details}")
            graph_state["active_goal"] = f"{graph_state.get('active_goal', '')} [PIVOT: {details}]"
        elif intent in ["APPROVE_ACTION", "REJECT_ACTION"]:
            ctx["steering_notes"].append(f"Action approval resolution: {intent} for {steering_event.get('target_id')}")
    else:
        # Pydantic model
        if hasattr(graph_state, "shared_state"):
            graph_state.shared_state.setdefault("steering_notes", [])
            graph_state.shared_state.setdefault("injected_instructions", [])
            if intent == "PAUSE":
                graph_state.is_gated = True
            elif intent == "RESUME":
                graph_state.is_gated = False
            elif intent == "INJECT_INSTRUCTION":
                graph_state.shared_state["injected_instructions"].append(details)
            elif intent == "PIVOT":
                graph_state.goal = f"{graph_state.goal} [PIVOT: {details}]"

    return graph_state
