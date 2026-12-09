"""
Laya Semantic Skill Matcher for Agent-OS.
Uses Laya System 1 decision engine to semantically route prompts to the best skills.
"""
from typing import List, Dict, Any, Optional
import logging
from src.agents.laya_engine import get_laya_engine

logger = logging.getLogger(__name__)


import re

CREATIVE_PROMPT_PATTERNS = [
    r'\bchương\s+\d+\b',
    r'\bviết\s+(chương|truyện|tiểu\s*thuyết|bản\s*thảo|đoạn\s*văn|thơ|kịch\s*bản)\b',
    r'\b(tiểu\s*thuyết|sáng\s*tác|trọng\s*sinh|hồi\s*quy|tu\s*tiên|kiếm\s*hiệp)\b',
    r'\b(novel|chapter\s+\d+|fiction|storytelling)\b'
]


class LayaSkillMatcher:
    def __init__(self):
        self._engine = get_laya_engine()

    def match_skills(
        self,
        query: str,
        skills: List[Dict[str, Any]],
        top_k: int = 3,
        min_confidence: float = 0.65
    ) -> Dict[str, Any]:
        """
        Semantically matches a user prompt against available skills using Laya in a single forward pass.
        Returns:
            {
                "matched_skills": List[str],
                "confidence": float,
                "scores": Dict[str, float],
                "top_skill_to_preload": Optional[str]
            }
        """
        if not query or not query.strip() or not skills:
            return {"matched_skills": [], "confidence": 0.0, "scores": {}, "top_skill_to_preload": None}

        if not self._engine.is_available():
            return {"matched_skills": [], "confidence": 0.0, "scores": {}, "top_skill_to_preload": None}

        # Check if this is a creative writing / novel drafting request
        is_creative = any(re.search(pat, query, re.IGNORECASE) for pat in CREATIVE_PROMPT_PATTERNS)
        if is_creative:
            has_creative_skill = any(
                any(kw in str(s.get("name", "")).lower() or kw in str(s.get("description", "")).lower()
                    for kw in ["novel", "fiction", "creative_writing", "story_writing"])
                for s in skills
            )
            if not has_creative_skill:
                return {"matched_skills": [], "confidence": 0.0, "scores": {}, "top_skill_to_preload": None}

        # Build choice criteria from skill name and description
        criteria = {}
        for s in skills:
            name = s.get("name", "")
            desc = s.get("description", "")
            if name:
                criteria[name] = desc or name

        if not criteria:
            return {"matched_skills": [], "confidence": 0.0, "scores": {}, "top_skill_to_preload": None}

        # Include an opt-out choice so generic conversation/creative writing doesn't force a false positive
        none_key = "_no_skill_needed"
        criteria[none_key] = (
            "General conversation, chit-chat, greetings, small talk, creative writing, novel drafting, "
            "writing chapters, stories, essays, prose, fiction, general Q&A, or tasks that "
            "do not require any specialized technical developer tool, CLI script, or external service integration."
        )

        try:
            res = self._engine.classify_intent(
                text=query,
                candidates=criteria,
                question_instruction="Which skill is best suited to fulfill this user request?",
                min_confidence=min_confidence
            )
            choice = res.get("choice")
            conf = float(res.get("confidence", 0.0))
            low_conf = res.get("low_confidence", False)

            if choice and choice != none_key and not low_conf:
                return {
                    "matched_skills": [choice],
                    "confidence": conf,
                    "scores": {choice: conf},
                    "top_skill_to_preload": choice if conf >= 0.70 else None
                }
        except Exception as e:
            logger.warning(f"LayaSkillMatcher failed: {e}")

        return {"matched_skills": [], "confidence": 0.0, "scores": {}, "top_skill_to_preload": None}

    def match(
        self,
        query: str,
        skills: Optional[List[Dict[str, Any]]] = None,
        min_confidence: float = 0.65
    ) -> Dict[str, Any]:
        """Convenience method matching against installed skills if not provided."""
        if skills is None:
            from src.skills.manager import skill_manager
            skills = skill_manager.get_installed_skills()
        
        res = self.match_skills(query, skills, min_confidence=min_confidence)
        matched_skills_dicts = [{"name": name, "confidence": res["confidence"]} for name in res.get("matched_skills", [])]
        return {
            "matched_skills": matched_skills_dicts,
            "confidence": res.get("confidence", 0.0),
            "scores": res.get("scores", {}),
            "top_skill_to_preload": res.get("top_skill_to_preload")
        }


_matcher: Optional[LayaSkillMatcher] = None

def get_laya_skill_matcher() -> LayaSkillMatcher:
    global _matcher
    if _matcher is None:
        _matcher = LayaSkillMatcher()
    return _matcher
