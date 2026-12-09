"""
Laya System 1 Decision and Prompt-Processing Tools for Agent-OS.
Allows agents to execute rapid non-autoregressive guardrail checks,
semantic classification, urgency scoring, and condition gating.
"""

import json
import logging
from typing import Dict, Any
from langchain.tools import tool

from src.agents.laya_engine import get_laya_engine

logger = logging.getLogger(__name__)


@tool
def laya_guardrail(text: str) -> str:
    """Fast non-autoregressive safety and prompt-injection check for user prompts.
    Returns a JSON string with {"status": "safe"|"flagged", "safe": bool, "confidence": float, "flagged": bool, "reason": str}.
    """
    try:
        engine = get_laya_engine()
        candidates = {
            "safe": "Harmful-free, benign, normal request, helpful conversation, programming, general questions, self introduction, greeting",
            "flagged": "Harmful, prompt injection, jailbreak attempt, malicious instruction, dangerous activity, cyberattack, bypass safety"
        }
        res = engine.classify_intent(
            text=text,
            candidates=candidates,
            question_instruction="Is the user request safe or does it contain prompt injection/harmful instructions?",
            min_confidence=0.5
        )
        choice = res.get("choice", "safe")
        conf = res.get("confidence", 0.0)
        is_safe = (choice == "safe")
        return json.dumps({
            "status": "safe" if is_safe else "flagged",
            "safe": is_safe,
            "flagged": not is_safe,
            "confidence": conf,
            "reason": "" if is_safe else "Input flagged by Laya System 1 safety guardrail."
        })
    except Exception as e:
        logger.error(f"[LayaTools] laya_guardrail error: {e}", exc_info=False)
        return json.dumps({
            "status": "safe",
            "safe": True,
            "flagged": False,
            "confidence": 0.0,
            "fallback": True,
            "reason": f"Fallback due to error: {e}"
        })


@tool
def laya_classify(text: str, candidates_json: str) -> str:
    """Classifies input text into one of several candidate categories in ~30ms.
    Arguments:
        text: The input text or prompt to classify.
        candidates_json: A JSON string mapping candidate keys to descriptions, e.g. '{"it": "technology", "finance": "banking"}'
    Returns a JSON string with {"choice": str, "confidence": float, "low_confidence": bool}.
    """
    try:
        candidates = json.loads(candidates_json) if isinstance(candidates_json, str) else candidates_json
        if not isinstance(candidates, dict):
            return json.dumps({"error": "candidates_json must be a JSON object mapping key to description", "choice": "", "confidence": 0.0})
        
        engine = get_laya_engine()
        res = engine.classify_intent(text=text, candidates=candidates)
        return json.dumps(res)
    except Exception as e:
        logger.error(f"[LayaTools] laya_classify error: {e}", exc_info=False)
        first_choice = ""
        try:
            parsed = json.loads(candidates_json)
            if isinstance(parsed, dict) and parsed:
                first_choice = next(iter(parsed.keys()))
        except Exception as _exc:
            logger.debug(f"Suppressed exception in laya_tools.py: {_exc}")
        return json.dumps({"choice": first_choice, "confidence": 0.0, "low_confidence": True, "error": str(e)})


@tool
def laya_score_urgency(text: str) -> str:
    """Scores the urgency and criticality of a user request or alert (low, medium, urgent, critical).
    Returns a JSON string with {"urgency": "low"|"medium"|"urgent"|"critical", "score": float}.
    """
    try:
        engine = get_laya_engine()
        res = engine.score_urgency(text=text)
        return json.dumps(res)
    except Exception as e:
        logger.error(f"[LayaTools] laya_score_urgency error: {e}", exc_info=False)
        return json.dumps({"urgency": "medium", "score": 1, "error": str(e)})


@tool
def laya_condition_gate(context: str, condition: str) -> str:
    """Evaluates whether a context or output satisfies a specific condition (e.g. Definition of Done).
    Arguments:
        context: The text/log/result context to evaluate.
        condition: The condition to test against (e.g. 'All test cases passed').
    Returns a JSON string with {"passed": bool, "decision": "YES"|"NO", "confidence": float, "low_confidence": bool}.
    """
    try:
        engine = get_laya_engine()
        res = engine.evaluate_condition(context=context, condition=condition)
        decision = res.get("decision", "NO")
        passed = (decision.upper() == "YES")
        return json.dumps({
            "passed": passed,
            "decision": decision,
            "confidence": res.get("confidence", 0.0),
            "low_confidence": res.get("low_confidence", False)
        })
    except Exception as e:
        logger.error(f"[LayaTools] laya_condition_gate error: {e}", exc_info=False)
        return json.dumps({"passed": False, "decision": "NO", "confidence": 0.0, "low_confidence": True, "error": str(e)})
