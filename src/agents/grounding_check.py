"""
Pre-Send Grounding Check, Loop Detector, and Unattended Continuation Check
==========================================================================
OpenBot-inspired runtime guardrails for Team Workspace:
  1. LoopDetector: hashes (tool_name, args, result) per turn to warn once
     and halt runaway repeating calls safely.
  2. check_pre_send_grounding: verifies URLs, emails, and monetary amounts
     in outbound drafts/reports against sources actually read in the session.
  3. check_unattended_continuation: catches unattended turns that end with
     a promise ("tôi sẽ làm tiếp...") and no tool call (max 2 nudges).
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

_URL_RE = re.compile(r"https?://[^\s\)\]>\"'`]+")
_EMAIL_RE = re.compile(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b")
_MONEY_RE = re.compile(
    r"(?:\$\s*\d[\d,]*(?:\.\d{1,2})?|\b\d[\d.,]*\s*(?:USD|VND|EUR|đ|vnđ)\b)",
    re.IGNORECASE,
)

_PROMISE_PATTERNS = (
    "tôi sẽ kiểm tra tiếp",
    "tôi sẽ thực hiện bước tiếp",
    "tôi sẽ tiến hành",
    "bây giờ tôi sẽ",
    "tiếp theo tôi sẽ",
    "i will now",
    "i'll proceed to",
    "next, i will",
    "let me check that next",
)


@dataclass
class LoopCheckResult:
    status: str  # ok | warning | stop
    signature: str
    repeat_count: int
    message: str = ""


class LoopDetector:
    """Tracks repeated tool calls with identical outcomes inside one run."""

    def __init__(self, warn_at: int = 2, stop_at: int = 3):
        self.warn_at = warn_at
        self.stop_at = stop_at
        self._counts: Dict[str, int] = {}

    @staticmethod
    def _fingerprint(tool_name: str, args: Any, result: Any) -> str:
        try:
            args_str = json.dumps(args, sort_keys=True, ensure_ascii=False, default=str)
        except Exception:
            args_str = str(args)
        try:
            res_str = json.dumps(result, sort_keys=True, ensure_ascii=False, default=str)
        except Exception:
            res_str = str(result)
        raw = f"{tool_name.strip().lower()}||{args_str}||{res_str[:2000]}"
        return hashlib.sha256(raw.encode("utf-8", errors="ignore")).hexdigest()[:16]

    def record(self, tool_name: str, args: Any, result: Any) -> LoopCheckResult:
        sig = self._fingerprint(tool_name, args, result)
        count = self._counts.get(sig, 0) + 1
        self._counts[sig] = count

        if count >= self.stop_at:
            return LoopCheckResult(
                status="stop",
                signature=sig,
                repeat_count=count,
                message=(
                    f"Tool `{tool_name}` returned the same result {count} times in a row. "
                    "Stopping this turn to prevent looping; summarize what you have so far."
                ),
            )
        if count >= self.warn_at:
            return LoopCheckResult(
                status="warning",
                signature=sig,
                repeat_count=count,
                message=(
                    f"You already called `{tool_name}` with the same arguments and received "
                    "no new information. Try a different approach or finish with what you found."
                ),
            )
        return LoopCheckResult(status="ok", signature=sig, repeat_count=count)


@dataclass
class GroundingReport:
    passed: bool
    status: str  # ok | held_for_check
    ungrounded_urls: List[str] = field(default_factory=list)
    ungrounded_emails: List[str] = field(default_factory=list)
    ungrounded_amounts: List[str] = field(default_factory=list)
    message: str = ""

    @property
    def all_ungrounded(self) -> List[str]:
        return self.ungrounded_urls + self.ungrounded_emails + self.ungrounded_amounts


def _normalize_money(text: str) -> str:
    return re.sub(r"[\s,$]", "", text).lower()


def _normalize_url(url: str) -> str:
    return url.rstrip(".,;:").lower()


def check_pre_send_grounding(
    draft_text: str,
    sources: List[str],
) -> GroundingReport:
    """
    Verifies URLs, email addresses, and explicit monetary amounts in outbound
    content against text actually read from tools/user messages in the session.
    """
    if not draft_text or not draft_text.strip():
        return GroundingReport(passed=True, status="ok")

    corpus = "\n".join(str(s) for s in sources if s)
    corpus_lower = corpus.lower()

    source_urls: Set[str] = {_normalize_url(u) for u in _URL_RE.findall(corpus)}
    source_emails: Set[str] = {e.lower() for e in _EMAIL_RE.findall(corpus)}
    source_amounts: Set[str] = {_normalize_money(m) for m in _MONEY_RE.findall(corpus)}

    missing_urls = sorted({
        _normalize_url(u) for u in _URL_RE.findall(draft_text)
        if _normalize_url(u) not in source_urls and _normalize_url(u) not in corpus_lower
    })
    missing_emails = sorted({
        e.lower() for e in _EMAIL_RE.findall(draft_text)
        if e.lower() not in source_emails
    })
    missing_amounts = sorted({
        m.strip() for m in _MONEY_RE.findall(draft_text)
        if _normalize_money(m) not in source_amounts
    })

    if missing_urls or missing_emails or missing_amounts:
        parts = []
        if missing_urls:
            parts.append(f"URLs: {', '.join(missing_urls[:3])}")
        if missing_emails:
            parts.append(f"emails: {', '.join(missing_emails[:3])}")
        if missing_amounts:
            parts.append(f"amounts: {', '.join(missing_amounts[:3])}")
        return GroundingReport(
            passed=False,
            status="held_for_check",
            ungrounded_urls=missing_urls,
            ungrounded_emails=missing_emails,
            ungrounded_amounts=missing_amounts,
            message=(
                "Held for grounding check — items not found in sources read during this session ("
                + "; ".join(parts)
                + "). Verify from source or remove before sending."
            ),
        )
    return GroundingReport(passed=True, status="ok")


def check_unattended_continuation(
    output_text: str,
    steps_count: int,
    initiator_kind: str = "routine",
    nudges_sent: int = 0,
    max_nudges: int = 2,
) -> Tuple[bool, str]:
    """
    Checks whether an unattended turn ended with a promise to act without
    calling any tool. Returns (should_nudge, directive).
    """
    if initiator_kind == "person" or steps_count > 0 or nudges_sent >= max_nudges:
        return False, ""
    if not output_text or not output_text.strip():
        return False, ""

    low = output_text.lower()
    if any(p in low for p in _PROMISE_PATTERNS):
        return (
            True,
            "You stated you would take the next step, but invoked no tool. "
            "Execute the required tool call now or state plainly what blocks you.",
        )
    return False, ""
