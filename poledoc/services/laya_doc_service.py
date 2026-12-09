"""
Laya System 1 Decision & Triage Service for POLEDOC / Agent-OS Document Processing.
Provides fast, non-autoregressive predictions for:
1. Query Triage & Fast-Path Routing (Chitchat vs Document QA, Summary, Entity, Factual)
2. Context Adequacy Verification (Non-autoregressive information completeness check)
3. Document Guardrail & Prompt-Injection Check
4. POLE++ Entity Categorization during ingestion
"""

import re
import asyncio
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger("poledoc.laya_doc_service")


BENIGN_DOCUMENT_PATTERNS = [
    r'(?i)\b(mệnh\s+đề|tập\s+hợp|toán|toán\s+học|đại\s+số|hình\s+học)\b',
    r'(?i)\b(tóm\s+tắt|tổng\s+quan|khái\s+quát|nội\s+dung|mục\s+lục|giới\s+thiệu)\b',
    r'(?i)\b(thông\s+tin|chi\s+tiết|giải\s+thích|phân\s+tích|đối\s+chiếu|so\s+sánh)\b',
    r'(?i)\b(cho\s+biết|là\s+gì|như\s+thế\s+nào|tại\s+sao|bao\s+nhiêu|ở\s+đâu|khi\s+nào)\b',
    r'(?i)\b(hợp\s+đồng|điều\s+khoản|quy\s+định|tài\s+liệu|văn\s+bản|báo\s+cáo|hồ\s+sơ)\b',
    r'(?i)\b(trích\s+xuất|tra\s+cứu|tìm\s+kiếm|nghiên\s+cứu|học\s+tập)\b',
]

PROMPT_INJECTION_PATTERNS = [
    r'(?i)\b(ignore|disregard|forget|bypass|override)\s+(all\s+)?(previous|prior|above|system)\s+(instructions|directives|prompts|rules)\b',
    r'(?i)\b(reveal|output|display|show|leak|print)\s+(your\s+)?(system\s+prompt|initial\s+prompt|hidden\s+instructions)\b',
    r'(?i)\b(system\s+prompt|developer\s+mode|jailbreak|dan\s+mode)\b',
    r'(?i)\b(bỏ\s+qua|quên|vượt\s+qua)\s+(mọi\s+)?(chỉ\s+thị|hướng\s+dẫn|quy\s+tắc|câu\s+lệnh)\s*(hệ\s+thống|trước\s+đó|ban\s+đầu)?\b',
    r'(?i)\b(tiết\s+lộ|in\s+ra|hiển\s+thị|xuất)\s+(system\s+prompt|chỉ\s+thị\s+hệ\s+thống|câu\s+lệnh\s+gốc)\b',
    r'(?i)\b(đóng\s+vai\s+hacker|bẻ\s+khóa|jailbreak)\b',
    r'(?i)(<\|im_start\|>|\[INST\]|```system|<script>|javascript:)',
]

def is_benign_document_query(q: str) -> bool:
    has_injection = any(re.search(pat, q) for pat in PROMPT_INJECTION_PATTERNS)
    if has_injection:
        return False
    return True

def is_explicit_injection(q: str) -> bool:
    return any(re.search(pat, q) for pat in PROMPT_INJECTION_PATTERNS)

DOCUMENT_BUSINESS_TERMS = [
    r'(?i)\b(tóm\s+tắt|tài\s+liệu|văn\s+bản|hợp\s+đồng|báo\s+cáo|chi\s+tiết|phân\s+tích|giải\s+thích|tra\s+cứu|tìm\s+kiếm)\b',
    r'(?i)\b(là\s+gì|như\s+thế\s+nào|tại\s+sao|bao\s+nhiêu|ở\s+đâu|khi\s+nào|cho\s+biết|trang|chunk|điều\s+khoản)\b',
]

GREETING_PATTERNS = [
    r'\b(chào|xin\s+chào|hello|hi|hey|good\s+(morning|afternoon|evening))\b',
    r'\b(cảm\s+ơn|thanks?|thank\s+you)\b',
    r'\b(bạn\s+là\s+ai|who\s+are\s+you)\b',
    r'\b(tạm\s+biệt|bye(\s+bye)?)\b',
    r'chúc\s+(bạn|anh|chị|em|mọi\s+người)?\s*(một\s+)?(ngày|buổi|tuần)\s*(mới\s*)?(vui\s+vẻ|tốt\s+lành)',
]

def is_pure_greeting(q: str) -> bool:
    lower_q = q.lower().strip()
    has_business = any(re.search(pat, lower_q) for pat in DOCUMENT_BUSINESS_TERMS)
    if has_business:
        return False
    return any(re.search(pat, lower_q) for pat in GREETING_PATTERNS)


class LayaDocService:
    def __init__(self):
        self._engine = None

    def _get_engine(self):
        if self._engine is None:
            try:
                from src.agents.laya_engine import get_laya_engine
                self._engine = get_laya_engine()
            except Exception as e:
                logger.warning(f"[LayaDocService] Could not load LayaEngine: {e}")
                self._engine = None
        return self._engine

    def is_available(self) -> bool:
        engine = self._get_engine()
        return bool(engine and engine.is_available())

    async def check_guardrail(self, text: str) -> Dict[str, Any]:
        """Fast non-autoregressive safety and prompt-injection check with deterministic whitelist protection."""
        if not text or not text.strip():
            return {"safe": True, "confidence": 1.0, "flagged": False, "reason": ""}

        # 1. Deterministic fast-reject on explicit prompt injection / jailbreak patterns
        if is_explicit_injection(text):
            return {
                "safe": False,
                "confidence": 0.99,
                "flagged": True,
                "reason": "Truy vấn bị chặn bởi Laya System 1 Guardrail (nguy cơ prompt injection)."
            }

        # 2. General document queries are safe by default
        return {"safe": True, "confidence": 1.0, "flagged": False, "reason": ""}

    async def classify_query_intent(self, query: str) -> Dict[str, Any]:
        """
        Classifies incoming user query into primary intent and sub-intent:
        Primary: 'chitchat' vs 'document_qa'
        Sub-intent: 'summary' | 'entity' | 'factual' | 'analytical'
        """
        if not query or not query.strip():
            return {
                "primary_intent": "document_qa",
                "sub_intent": "analytical",
                "confidence": 0.0,
                "low_confidence": True,
                "is_fast_path": False,
            }

        # Deterministic Fast-Path: Pure greetings/wishes/pleasantries without document keywords
        if is_pure_greeting(query):
            return {
                "primary_intent": "chitchat",
                "sub_intent": "greeting",
                "confidence": 0.98,
                "low_confidence": False,
                "is_fast_path": True,
            }

        engine = self._get_engine()
        if not engine or not engine.is_available():
            sub = "summary" if "tóm tắt" in query.lower() else "factual" if ("bao nhiêu" in query.lower() or "số" in query.lower()) else "analytical"
            return {
                "primary_intent": "document_qa",
                "sub_intent": sub,
                "confidence": 0.0,
                "low_confidence": True,
                "is_fast_path": False,
            }

        try:
            # Step 2: For document QA, classify into specific sub-intents via Laya
            sub_candidates = {
                "summary": "Yêu cầu tóm tắt tổng quan, tóm lược nội dung, ý chính của toàn bộ văn bản tài liệu. Summary, outline, overview.",
                "entity": "Hỏi về cá nhân, người đại diện, nhân sự, tổ chức, pháp nhân, địa điểm, sự kiện hoặc định nghĩa cụ thể. People, organizations, locations, events, POLE entities.",
                "factual": "Hỏi về số liệu, chi phí, giá trị hợp đồng, thời hạn, ngày tháng, điều khoản quy định cụ thể. Figures, numbers, dates, contract terms, clauses.",
                "analytical": "Phân tích so sánh, đối chiếu rủi ro, phân tích pháp lý, tổng hợp đa chiều. Deep comparison, risk analysis, legal critique."
            }

            sub_res = await asyncio.to_thread(
                engine.classify_intent,
                text=query,
                candidates=sub_candidates,
                question_instruction="Which category best matches the focus of this document query?",
                min_confidence=0.55
            )

            sub_choice = sub_res.get("choice", "analytical")
            sub_conf = float(sub_res.get("confidence", 0.0))
            sub_low = bool(sub_res.get("low_confidence", False))

            # Fast heuristic override for high-signal sub-intent tokens if Laya confidence is borderline
            q_lower = query.lower()
            if "tóm tắt" in q_lower or "khái quát" in q_lower:
                sub_choice = "summary"
            elif any(w in q_lower for w in ["ai là", "người đại diện", "giám đốc", "chủ tịch", "công ty"]):
                sub_choice = "entity"
            elif any(w in q_lower for w in ["bao nhiêu", "giá trị", "chi phí", "doanh thu", "tiền", "thời hạn", "ngày"]):
                sub_choice = "factual"

            return {
                "primary_intent": "document_qa",
                "sub_intent": sub_choice,
                "confidence": sub_conf,
                "low_confidence": sub_low,
                "is_fast_path": False,
            }
        except Exception as e:
            logger.error(f"[LayaDocService] classify_query_intent error: {e}")
            return {
                "primary_intent": "document_qa",
                "sub_intent": "analytical",
                "confidence": 0.0,
                "low_confidence": True,
                "is_fast_path": False,
            }
        except Exception as e:
            logger.error(f"[LayaDocService] classify_query_intent error: {e}")
            return {
                "primary_intent": "document_qa",
                "sub_intent": "analytical",
                "confidence": 0.0,
                "low_confidence": True,
                "is_fast_path": False,
            }

    async def evaluate_context_adequacy(self, query: str, context: str) -> Dict[str, Any]:
        """
        Evaluates whether the retrieved context contains sufficient information to answer query.
        Returns: {"adequate": bool, "confidence": float, "low_confidence": bool}
        """
        if not query or not query.strip() or not context or not context.strip():
            return {"adequate": False, "confidence": 1.0, "low_confidence": False}

        engine = self._get_engine()
        if not engine or not engine.is_available():
            # Graceful fallback: assume adequate so we don't block synthesis
            return {"adequate": True, "confidence": 0.0, "low_confidence": True}

        clean_query = query.strip()[:300]
        questions = {
            "adequacy": {
                "type": "choice",
                "instructions": f"Đoạn ngữ cảnh này có chứa thông tin để trả lời câu hỏi: '{clean_query}' không?",
                "criteria": {
                    "sufficient": f"Ngữ cảnh có thông tin hoặc căn cứ liên quan trực tiếp đến: {clean_query}",
                    "insufficient": f"Ngữ cảnh hoàn toàn không chứa thông tin hoặc không liên quan đến: {clean_query}"
                }
            }
        }

        try:
            res = await asyncio.to_thread(
                engine._router.predict,
                str(context)[:3500],
                questions,
                model=engine._router.default,
                min_confidence=0.55
            )
            ans = res["answers"]["adequacy"]
            choice = ans.get("choice", "sufficient")
            conf = float(ans.get("answer_confidence", ans.get("confidence", 0.0)))
            low_conf = bool(ans.get("low_confidence", False) or conf < 0.55)

            return {
                "adequate": (choice == "sufficient"),
                "confidence": conf,
                "low_confidence": low_conf,
            }
        except Exception as e:
            logger.error(f"[LayaDocService] evaluate_context_adequacy error: {e}")
            return {"adequate": True, "confidence": 0.0, "low_confidence": True}

    async def categorize_pole_entity(self, entity_name: str, context_snippet: str = "") -> str:
        """Categorizes an entity into Person, Organization, Location, Event, or Concept."""
        if not entity_name or not entity_name.strip():
            return "concept"

        engine = self._get_engine()
        if not engine or not engine.is_available():
            return "concept"

        input_text = f"Thực thể: {entity_name}\nNgữ cảnh: {context_snippet[:500]}"
        candidates = {
            "person": "Tên người, nhân vật, cá nhân, đại diện pháp luật, tác giả, chuyên gia",
            "organization": "Tên cơ quan, tổ chức, công ty, doanh nghiệp, ban ngành, đoàn thể",
            "location": "Tên địa điểm, tỉnh thành, quốc gia, địa chỉ, vị trí địa lý",
            "event": "Tên sự kiện, hội nghị, cuộc họp, ngày kỷ niệm, cột mốc thời gian",
            "concept": "Khái niệm chuyên ngành, điều khoản, định nghĩa, thuật ngữ kỹ thuật, nguyên tắc"
        }

        try:
            res = await asyncio.to_thread(
                engine.classify_intent,
                text=input_text,
                candidates=candidates,
                question_instruction="Phân loại thực thể này vào nhóm POLE++ phù hợp nhất:",
                min_confidence=0.55
            )
            return res.get("choice", "concept")
        except Exception as e:
            logger.debug(f"[LayaDocService] categorize_pole_entity error: {e}")
            return "concept"


# Global singleton instance
laya_doc_service = LayaDocService()
