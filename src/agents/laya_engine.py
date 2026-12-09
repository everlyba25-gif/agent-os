"""
Laya System 1 Decision Engine Singleton Runtime for Agent-OS.
Provides fast, non-autoregressive predictions for routing, triage, and condition gating.
"""

from __future__ import annotations
import gc
import re
import threading
import logging
from typing import Dict, Any, Optional

from src.agents.laya_config import laya_config

logger = logging.getLogger(__name__)

_BILINGUAL_SYNONYMS = {
    "ngân": {"bank", "banking", "finance", "money"},
    "hàng": {"bank", "banking", "finance"},
    "lãi": {"interest", "finance", "loan", "loans", "money"},
    "suất": {"rate", "interest", "finance"},
    "tài": {"finance", "accounting", "money"},
    "chính": {"finance", "accounting"},
    "tiền": {"money", "finance"},
    "lập": {"programming", "coding", "code", "planning"},
    "trình": {"programming", "coding", "code"},
    "mã": {"code", "programming", "coding"},
    "lỗi": {"bug", "bugs", "error", "fix", "fixes"},
    "sửa": {"fix", "fixes", "refactor"},
    "triển": {"deploy", "hotfix"},
    "khai": {"deploy", "hotfix"},
    "nghiên": {"research", "researching", "literature"},
    "cứu": {"research", "researching", "literature"},
    "tài_liệu": {"documentation", "docs", "paper", "papers"},
    "kế": {"planning", "roadmap", "sprint", "accounting"},
    "hoạch": {"planning", "roadmap", "milestone"},
    "tiểu": {"novel", "fiction", "story", "writing"},
    "thuyết": {"novel", "fiction", "story", "writing"},
    "chương": {"chapter", "chapters", "novel", "writing", "book"},
    "truyện": {"story", "novel", "writing", "fiction"},
    "viết": {"write", "writing", "author", "draft", "novel"},
    "sáng": {"creative", "writing", "novel"},
    "tác": {"write", "writing", "novel", "author"},
    "hotfix": {"code", "bug", "fixes", "programming", "deploy"},
    "refactor": {"code", "programming", "bug", "models"},
    "auth": {"code", "backend", "programming", "server"},
    "memory": {"code", "bug", "fixes", "programming"},
    "leak": {"bug", "fixes", "code", "programming"},
    "payment": {"code", "backend", "gateway"},
    "literature": {"research", "researching", "papers", "academic"},
    "benchmarking": {"research", "analysis", "documentation"},
    "competitor": {"research", "analysis"},
    "attention": {"research", "papers", "academic"},
    "sprint": {"planning", "roadmap", "milestone", "tasks"},
    "milestone": {"planning", "roadmap", "sprint"},
    "breakdown": {"planning", "decomposing", "tasks"},
    "bảo": {"security", "safety", "shield"},
    "mật": {"security", "safety", "shield"},
    "toàn": {"safety", "security"},
    "prompt": {"prompt", "shield", "injection"},
    "kiểm": {"audit", "check", "security", "scan"},
    "failed": {"fail", "failed", "errors", "bugs", "rework"},
    "đạt": {"pass", "passed", "satisfied"},
}


def _expand_tokens(text: str) -> set[str]:
    words = set(re.findall(r"[^\W_]+", text.lower()))
    expanded = set(words)
    for w in words:
        if w in _BILINGUAL_SYNONYMS:
            expanded.update(_BILINGUAL_SYNONYMS[w])
    return expanded


def _heuristic_classify_intent(
    text: str,
    candidates: Dict[str, str],
    threshold: float,
) -> Dict[str, Any]:
    first_choice = next(iter(candidates.keys())) if candidates else laya_config.default_fallback_agent
    text_tokens = _expand_tokens(text)
    if not text_tokens or not candidates:
        return {"choice": first_choice, "confidence": 0.0, "low_confidence": True}

    best_key = first_choice
    best_score = 0.0
    raw_words = set(re.findall(r"[^\W_]+", text.lower()))
    text_lower = text.lower()
    if set(candidates.keys()) == {"PASS", "FAIL"}:
        cleaned_neg = re.sub(r"\b(?:zero|no|0)\s+errors?\b", "", text_lower)
        has_neg = any(k in cleaned_neg for k in ("fail", "failed", "error", "not pass", "không đạt", "lỗi", "bug"))
        if has_neg:
            return {"choice": "FAIL", "confidence": 0.85, "low_confidence": 0.85 < threshold}
        return {"choice": "PASS", "confidence": 0.85, "low_confidence": 0.85 < threshold}
    for key, desc in candidates.items():
        if key == "_no_skill_needed":
            continue
        key_tokens = _expand_tokens(key.replace("_", " "))
        cand_tokens = _expand_tokens(f"{key.replace('_', ' ')} {desc}")
        overlap = len(text_tokens & cand_tokens)
        key_bonus = 0.5 * len(raw_words & key_tokens)
        score = (overlap / max(1, len(cand_tokens) ** 0.5)) + key_bonus
        if score > best_score:
            best_score = score
            best_key = key

    if best_score <= 0.0:
        return {"choice": first_choice, "confidence": 0.0, "low_confidence": True}
    conf = min(0.92, round(0.55 + 0.25 * best_score, 4))
    return {"choice": best_key, "confidence": conf, "low_confidence": conf < threshold}


def _heuristic_evaluate_condition(
    context: str,
    condition: str,
    threshold: float,
    fallback_decision: str,
) -> Dict[str, Any]:
    ctx_lower = context.lower()
    cond_lower = condition.lower()
    neg_terms = ("fail", "failed", "error", "exception", "thất bại", "lỗi", "rejected", "chưa đạt", "timeout")
    pos_terms = ("pass", "passed", "success", "thành công", "100%", "approved", "hoàn thành", "đạt", "xong")
    ctx_has_neg = any(t in ctx_lower for t in neg_terms)
    ctx_has_pos = any(t in ctx_lower for t in pos_terms)
    cond_asks_fail = any(t in cond_lower for t in ("fail", "error", "thất bại", "lỗi"))

    if cond_asks_fail:
        decision = "YES" if ctx_has_neg else "NO"
        conf = 0.85 if ctx_has_neg else 0.75
    elif ctx_has_neg and not ctx_has_pos:
        decision = "NO"
        conf = 0.85
    elif ctx_has_pos:
        decision = "YES"
        conf = 0.85
    else:
        overlap = len(_expand_tokens(context) & _expand_tokens(condition))
        decision = "YES" if overlap >= 2 else fallback_decision
        conf = 0.72 if overlap >= 2 else 0.3

    return {"decision": decision, "confidence": conf, "low_confidence": conf < threshold}


class LayaEngine:
    _instance: Optional["LayaEngine"] = None
    _lock = threading.Lock()

    def __init__(self):
        self._router = None
        self._initialized = False
        self._init_lock = threading.Lock()

    @classmethod
    def get_instance(cls) -> "LayaEngine":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def _ensure_loaded(self) -> bool:
        if self._initialized:
            return self._router is not None
        with self._init_lock:
            if self._initialized:
                return self._router is not None
            try:
                from laya import Router
                logger.info(f"[LayaEngine] Initializing decision model '{laya_config.model_name}'...")
                self._router = Router(default=laya_config.model_name)
                self._initialized = True
                gc.collect()
                logger.info(f"[LayaEngine] Decision model '{laya_config.model_name}' ready.")
                return True
            except Exception as e:
                logger.warning(f"[LayaEngine] Failed to initialize Laya: {e}. System 2 fallback will be used.")
                self._initialized = True
                self._router = None
                return False

    def is_available(self) -> bool:
        return self._ensure_loaded()

    def warmup(self) -> bool:
        """
        Pre-loads and exercises the Laya decision model with a dry-run
        to eliminate cold-start latency on user requests.
        """
        if not self._ensure_loaded():
            return False
        try:
            logger.info("[LayaEngine] Warming up decision model pipeline...")
            self.classify_intent("warmup query", {"test": "testing criteria"})
            gc.collect()
            logger.info("[LayaEngine] Model warm-up completed successfully.")
            return True
        except Exception as e:
            logger.warning(f"[LayaEngine] Model warm-up encountered an issue: {e}")
            return False

    def classify_intent(
        self,
        text: str,
        candidates: Dict[str, str],
        question_instruction: str = "Which candidate best matches the input?",
        min_confidence: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Classifies input text into one of the candidate classes using a single forward pass.
        Returns: {"choice": str, "confidence": float, "low_confidence": bool}
        """
        threshold = min_confidence if min_confidence is not None else laya_config.confidence_default_min
        first_choice = next(iter(candidates.keys())) if candidates else laya_config.default_fallback_agent

        if not text or not str(text).strip() or not candidates:
            return {"choice": first_choice, "confidence": 0.0, "low_confidence": True}

        if not self._ensure_loaded():
            return {"choice": first_choice, "confidence": 0.0, "low_confidence": True}

        questions = {
            "intent": {
                "type": "choice",
                "instructions": question_instruction,
                "criteria": candidates,
            }
        }
        try:
            res = self._router.predict(
                str(text)[:laya_config.max_input_chars],
                questions,
                model=laya_config.model_name,
                min_confidence=threshold
            )
            ans = res["answers"]["intent"]
            choice = ans.get("choice", first_choice)
            conf = float(ans.get("answer_confidence", ans.get("confidence", 0.0)))
            low_conf = bool(ans.get("low_confidence", False) or conf < threshold)
            return {"choice": choice, "confidence": conf, "low_confidence": low_conf}
        except Exception as e:
            if isinstance(e, (ImportError, ModuleNotFoundError)) or "No module named 'torch'" in str(e):
                return _heuristic_classify_intent(str(text), candidates, threshold)
            logger.error(f"[LayaEngine] classify_intent failed: {e}", exc_info=False)
            return {"choice": first_choice, "confidence": 0.0, "low_confidence": True}

    def evaluate_condition(
        self,
        context: str,
        condition: str,
        min_confidence: Optional[float] = None,
        fail_default: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Evaluates a boolean condition against upstream context using non-autoregressive criteria.
        Returns: {"decision": "YES" | "NO", "confidence": float, "low_confidence": bool}
        Security: Follows Fail-Closed security default ("NO" on error or empty input).
        """
        threshold = min_confidence if min_confidence is not None else laya_config.confidence_router_min
        fallback_decision = fail_default if fail_default is not None else laya_config.fail_closed_decision

        if not context or not str(context).strip() or not condition or not str(condition).strip():
            return {"decision": fallback_decision, "confidence": 0.0, "low_confidence": True}

        if not self._ensure_loaded():
            return {"decision": fallback_decision, "confidence": 0.0, "low_confidence": True}

        clean_condition = str(condition).strip().replace("\n", " ")
        questions = {
            "condition_gate": {
                "type": "choice",
                "instructions": f"Does the context satisfy this condition: {clean_condition}?",
                "criteria": {
                    "YES": f"The context clearly satisfies or matches: {clean_condition}",
                    "NO": f"The context fails, errors, or does not satisfy: {clean_condition}"
                }
            }
        }
        try:
            res = self._router.predict(
                str(context)[:laya_config.max_input_chars],
                questions,
                model=laya_config.model_name,
                min_confidence=threshold
            )
            ans = res["answers"]["condition_gate"]
            decision = ans.get("choice", fallback_decision)
            conf = float(ans.get("answer_confidence", ans.get("confidence", 0.0)))
            low_conf = bool(ans.get("low_confidence", False) or conf < threshold)
            return {"decision": decision, "confidence": conf, "low_confidence": low_conf}
        except Exception as e:
            if isinstance(e, (ImportError, ModuleNotFoundError)) or "No module named 'torch'" in str(e):
                return _heuristic_evaluate_condition(str(context), clean_condition, threshold, fallback_decision)
            logger.error(f"[LayaEngine] evaluate_condition failed: {e}", exc_info=False)
            return {"decision": fallback_decision, "confidence": 0.0, "low_confidence": True}

    def score_urgency(self, text: str) -> Dict[str, Any]:
        """
        Scores urgency on scale: low, medium, urgent, critical.
        """
        if not text or not str(text).strip() or not self._ensure_loaded():
            return {"urgency": laya_config.default_fallback_urgency, "score": 1}
        questions = {
            "urgency": {
                "type": "score",
                "instructions": "How urgent or critical is this request?",
                "criteria": ["low", "medium", "urgent", "critical"]
            }
        }
        try:
            res = self._router.predict(
                str(text)[:laya_config.max_urgency_chars],
                questions,
                model=laya_config.model_name
            )
            score_val = res["answers"]["urgency"]["score"]
            levels = ["low", "medium", "urgent", "critical"]
            idx = int(round(float(score_val))) if isinstance(score_val, (int, float)) else 1
            idx = max(0, min(idx, len(levels) - 1))
            level_name = levels[idx]
            return {"urgency": level_name, "score": score_val}
        except Exception as e:
            logger.error(f"[LayaEngine] score_urgency failed: {e}", exc_info=False)
            return {"urgency": laya_config.default_fallback_urgency, "score": 1}


def get_laya_engine() -> LayaEngine:
    return LayaEngine.get_instance()
