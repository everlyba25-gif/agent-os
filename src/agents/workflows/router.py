from __future__ import annotations
import json
import re
from typing import Dict, Any

from src.utils.logging import get_logger

logger = get_logger(__name__)


def _evaluate_deterministic_condition(eval_condition: str) -> Dict[str, str] | None:
    """
    Fast deterministic evaluation for explicit variable-comparison router rules
    (e.g. "User selected image_source = 'temp/images'. Output YES if image_source is 'ai' ...").
    Prevents System 1 classifier from misrouting explicit equality/branch checks.
    """
    m_val = re.search(r"User selected\s+([a-zA-Z0-9_]+)\s*=\s*'([^']*)'", eval_condition, re.IGNORECASE)
    if not m_val:
        return None

    var_name = m_val.group(1).strip().lower()
    actual = m_val.group(2).strip().lower()

    # Check if condition specifies: Output YES if <var> is '<expected>' (optionally "or empty")
    m_yes = re.search(
        rf"Output\s+YES\s+if\s+{re.escape(var_name)}\s+is\s+'([^']*)'(?:\s*\([^)]*\))?(?:\s+or\s+empty)?",
        eval_condition,
        re.IGNORECASE,
    )
    if m_yes:
        expected_yes = m_yes.group(1).strip().lower()
        allows_empty = "or empty" in m_yes.group(0).lower()
        is_yes = (actual == expected_yes) or (allows_empty and actual == "")
        decision = "YES" if is_yes else "NO"
        return {
            "decision": decision,
            "reason": f"Deterministic variable match: {var_name}='{actual}' (expected YES='{expected_yes}')",
        }
    return None


def call_fast_router_llm(llm: Any, condition: str, upstream_ctx: str, task_label: str = "") -> Dict[str, str]:
    """
    Fast-path evaluation for Router nodes. Directly queries the LLM with structured JSON,
    eliminating the heavy latency and tool-calling overhead of an AgentExecutor.
    Returns: {"decision": "YES" | "NO", "reason": "..."}
    """
    eval_condition = condition.strip() if condition else f"Check if the upstream results for '{task_label}' are successful and complete."

    # 0. Deterministic Rule Gate for explicit variable comparisons
    det_res = _evaluate_deterministic_condition(eval_condition)
    if det_res is not None:
        logger.info(f"[WorkflowRouter] Deterministic rule resolved gate '{task_label}' -> {det_res['decision']}")
        return det_res

    # 1. System 1 Fast Gate: Evaluate condition via Laya
    try:
        from src.agents.laya_engine import get_laya_engine
        from src.agents.laya_config import laya_config
        engine = get_laya_engine()
        laya_eval = engine.evaluate_condition(upstream_ctx, eval_condition, min_confidence=laya_config.confidence_router_min)
        if not laya_eval.get("low_confidence", True):
            logger.info(f"[WorkflowRouter] System 1 (Laya) resolved gate '{task_label}' in <80ms with conf {laya_eval.get('confidence', 0.0):.2f}")
            return {
                "decision": laya_eval["decision"],
                "reason": f"Laya System 1 non-autoregressive decision (confidence: {laya_eval.get('confidence', 0.0):.2f})"
            }
    except Exception as e:
        logger.warning(f"[WorkflowRouter] Laya evaluation bypass: {e}")

    # 2. System 2 Fallback: Full LLM Prompt Execution
    from langchain_core.messages import SystemMessage, HumanMessage

    sys_prompt = (
        "You are an objective, ultra-fast decision gate for an automated workflow.\n"
        "Your task is to evaluate the provided upstream context against the condition and output a strict JSON decision.\n"
        "Return ONLY a JSON object with this exact structure:\n"
        '{"decision": "YES", "reason": "<short explanation>"}\n'
        "OR\n"
        '{"decision": "NO", "reason": "<short explanation>"}\n'
        "Do not wrap in markdown or output any conversational text. Output pure JSON only."
    )

    user_prompt = (
        f"CONDITION TO EVALUATE:\n{eval_condition}\n\n"
        f"UPSTREAM CONTEXT:\n{upstream_ctx[:4000]}"
    )

    try:
        resp = llm.invoke([
            SystemMessage(content=sys_prompt),
            HumanMessage(content=user_prompt)
        ])
        content = resp.content.strip()
        if content.startswith("```"):
            content = re.sub(r"^```(?:json)?\n?", "", content)
            content = re.sub(r"\n?```$", "", content).strip()
        data = json.loads(content)
        if "selected_branch" in data:
            decision = str(data["selected_branch"]).strip()
            reason = str(data.get("rationale", "") or data.get("reason", "")).strip()
            return {"decision": decision, "reason": reason, "selected_branch": decision, "rationale": reason}
        raw_dec = str(data.get("decision", "")).strip().upper()
        if "YES" in raw_dec:
            decision = "YES"
        elif "NO" in raw_dec:
            decision = "NO"
        elif raw_dec:
            decision = raw_dec
        else:
            decision = "YES" if "yes" in content.lower() else "NO"
        return {"decision": decision, "reason": data.get("reason", "")}
    except Exception as e:
        logger.warning(f"[Harness] Fast router JSON parsing fallback: {e}")
        text_lower = str(content if 'content' in locals() else '').lower()
        decision = "YES" if ("yes" in text_lower and "no" not in text_lower) else "NO"
        return {"decision": decision, "reason": f"Fallback parse: {text_lower[:100]}"}
