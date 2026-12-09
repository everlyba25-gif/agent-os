"""
Shared Text & Reasoning Utilities for Agent-OS Subsystems
=========================================================
Centralizes:
- Reasoning (<think>, <REASONING_SCRATCHPAD>) tag repair, extraction, and cleaning
- Robust JSON extraction and parsing from LLM outputs
"""

import re
import json
import ast
import logging
from typing import Any, Optional, Dict, List, Union

logger = logging.getLogger(__name__)


def auto_close_reasoning_tags(text: str) -> str:
    """
    Detect if reasoning tags (<think>, <REASONING_SCRATCHPAD>) were opened but not closed,
    and automatically append the closing tags to ensure valid markdown / XML structure.
    """
    if not text or not isinstance(text, str):
        return text

    open_think = text.count("<think>") > text.count("</think>")
    open_scratchpad = text.count("<REASONING_SCRATCHPAD>") > text.count("</REASONING_SCRATCHPAD>")

    repaired = text
    if open_scratchpad:
        repaired = repaired + "\n</REASONING_SCRATCHPAD>"
    if open_think:
        repaired = repaired + "\n</think>"
    return repaired


def has_incomplete_scratchpad(text: str) -> bool:
    """
    Detect if reasoning tags (<think>, <REASONING_SCRATCHPAD>) were opened but not closed,
    indicating model output truncation mid-reasoning.
    """
    if not text or not isinstance(text, str):
        return False
    open_think = text.count("<think>") > text.count("</think>")
    open_scratch = text.count("<REASONING_SCRATCHPAD>") > text.count("</REASONING_SCRATCHPAD>")
    return open_think or open_scratch



def clean_thinking(text: str) -> str:
    """Removes raw code blocks and isolates natural reasoning thoughts."""
    if not text or not isinstance(text, str):
        return ""

    tools = re.findall(r'(?:Thực thi công cụ|Sử dụng công cụ|Dùng công cụ)\s+`([^`]+)`', text)
    lines = []
    if tools:
        lines.append("🛠️ **Các công cụ đã chạy:**")
        seen = set()
        deduped_tools = [x for x in tools if not (x in seen or seen.add(x))]
        for t in deduped_tools:
            lines.append(f"- `{t}`")
        lines.append("")

    text_no_code = re.sub(r'```[\s\S]*?```', '', text)
    for line in text_no_code.split('\n'):
        line = line.strip()
        if not line:
            continue
        if any(x in line for x in ["Thực thi công cụ", "Kết quả:", "Các bước thực thi công cụ", "Tham số:", "Đã dùng công cụ:"]):
            continue
        lines.append(line)

    return "\n".join(lines).strip()


def format_thinking_content(result: dict) -> str:
    """Extracts thinking tags and builds human-readable thought prefix."""
    output = result.get("output", "")
    if not isinstance(output, str):
        return ""

    native_thinking = ""
    if "<think>" in output:
        try:
            start_idx = output.find("<think>") + 7
            end_idx = output.find("</think>")
            if end_idx != -1:
                native_thinking = output[start_idx:end_idx].strip()
                result["output"] = (output[:start_idx - 7] + output[end_idx + 8:]).strip()
            else:
                native_thinking = output[start_idx:].strip()
                result["output"] = output[:start_idx - 7].strip()
        except Exception as _exc:
            logger.debug(f"Suppressed exception in text_utils.py: {_exc}")

    thinking_parts = []
    if native_thinking:
        cleaned = clean_thinking(native_thinking)
        if cleaned:
            thinking_parts.append(f"💭 Suy nghĩ của Model:\n{cleaned}")

    if thinking_parts:
        return "<think>\n" + "\n\n".join(thinking_parts) + "\n</think>\n"
    return ""


def parse_llm_json(raw_text: str, default: Any = None) -> Any:
    """
    Robustly parses JSON data from LLM responses.
    Handles:
    - Code fences: ```json ... ``` or ``` ... ```
    - Leading/trailing conversational commentary
    - Single quotes / python dict representation fallback
    - Nested balanced JSON blocks
    """
    if not raw_text or not isinstance(raw_text, str):
        return default

    clean_text = raw_text.strip()

    # 1. Strip markdown code fences if wrapped in ```json ... ``` or ``` ... ```
    if clean_text.startswith("```json"):
        clean_text = clean_text[7:]
    elif clean_text.startswith("```"):
        clean_text = clean_text[3:]
    if clean_text.endswith("```"):
        clean_text = clean_text[:-3]
    clean_text = clean_text.strip()

    # 2. Try direct json.loads
    try:
        return json.loads(clean_text)
    except Exception as _exc:
        logger.debug(f"Suppressed exception in text_utils.py: {_exc}")

    # 3. Try to extract balanced json object or array
    try:
        # Match outermost {...} or [...]
        obj_match = re.search(r'(\{[\s\S]*\}|\[[\s\S]*\])', clean_text)
        if obj_match:
            candidate = obj_match.group(1).strip()
            try:
                return json.loads(candidate)
            except Exception:
                try:
                    return ast.literal_eval(candidate)
                except Exception as _exc:
                    logger.debug(f"Suppressed exception in text_utils.py: {_exc}")
    except Exception as _exc:
        logger.debug(f"Suppressed exception in text_utils.py: {_exc}")

    # 4. Fallback to advanced extract_json_from_text if available
    try:
        from src.api.llm import extract_json_from_text
        extracted = extract_json_from_text(raw_text)
        if extracted:
            return extracted[0] if isinstance(extracted, list) and len(extracted) == 1 else extracted
    except Exception as _exc:
        logger.debug(f"Suppressed exception in text_utils.py: {_exc}")

    return default
