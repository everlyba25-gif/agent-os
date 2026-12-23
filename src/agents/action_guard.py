"""
Deterministic Action Execution Guard
======================================
Validates the integrity and truthfulness of LLM responses against actual
execution traces (steps), preventing unparsed JSON leaks, hallucinated
completion claims, and unexecuted file actions.
"""

import os
import re
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple, Set

from src.agents.tool_result_guard import guard_tool_output
from src.agents.grounding_check import (
    LoopDetector,
    check_pre_send_grounding,
    check_unattended_continuation,
)

logger = logging.getLogger(__name__)

FAKE_COMPLETION_KEYWORDS = [
    "tôi đã hoàn thành", "tôi đã thực hiện xong", "tôi đã lưu file", "tôi đã tạo file",
    "đã được viết và lưu", "đã lưu file thành công", "đã tạo file thành công",
    "đã ghi ra file", "đã ghi file vào", "đã được lưu tại",
    "i have completed the task", "i have saved the file", "i have created the file",
    "has been saved to disk", "file has been written", "successfully saved to",
    "✅ hoàn thành", "✅ đã lưu file", "✅ đã tạo file", "✅ hoàn tất việc ghi",
    "tôi đã hoàn tất", "hoàn tất việc soạn thảo", "gửi bản nháp", "gửi hai bản nháp",
    "thẻ thẩm định", "thẻ review", "review card", "phê duyệt & lưu vào space",
    "phê duyệt và lưu", "bản nháp thẩm định"
]


@dataclass
class ActionGuardReport:
    is_valid: bool
    violation_type: Optional[str] = None
    retry_directive: Optional[str] = None
    sanitized_output: str = ""


def extract_files_from_steps(steps: List[Any]) -> Set[str]:
    """Extracts filenames that were actually written during this turn's steps."""
    written_files = set()
    if not steps:
        return written_files

    for item in steps:
        action = item[0] if isinstance(item, (tuple, list)) and len(item) > 0 else item
        tool_name = getattr(action, "tool", "") or ""
        if tool_name in ["write_file", "save_file", "kanban_write_file", "cron_write_file"]:
            tool_inp = getattr(action, "tool_input", {})
            if isinstance(tool_inp, dict) and "file_path" in tool_inp:
                written_files.add(Path(tool_inp["file_path"]).name.lower())
            elif isinstance(tool_inp, str):
                written_files.add(Path(tool_inp).name.lower())
        elif tool_name in ["review_space_page", "edit_space_page"]:
            tool_inp = getattr(action, "tool_input", {})
            if isinstance(tool_inp, dict):
                if "title" in tool_inp:
                    written_files.add(str(tool_inp["title"]).lower())
                if "page_id" in tool_inp:
                    written_files.add(str(tool_inp["page_id"]).lower())
                if "slug" in tool_inp:
                    written_files.add(str(tool_inp["slug"]).lower())

    return written_files


def verify_and_guard_agent_action(
    output_text: str,
    user_input: str,
    steps: List[Any],
    session_id: str,
    scoped_tool_names: Optional[List[str]] = None
) -> ActionGuardReport:
    """
    Deterministically evaluates if the model's output is truthful and executes tools properly.
    
    Checks:
    1. Unparsed raw tool JSON strings returned as conversational text.
    2. False completion claims when 0 tools were executed.
    3. Claimed output files that were never written by tools in this turn and do not exist on disk.
    """
    if not output_text:
        return ActionGuardReport(is_valid=True, sanitized_output="")

    out_lower = output_text.lower().strip()
    steps_count = len(steps) if steps else 0

    # 1. Check for unparsed raw tool JSON output
    is_raw_tool_json = bool(re.search(r'\{\s*"(?:name|tool|function)"\s*:\s*"[a-zA-Z0-9_-]+"', output_text))
    if is_raw_tool_json and steps_count == 0:
        return ActionGuardReport(
            is_valid=False,
            violation_type="UNPARSED_JSON",
            retry_directive=(
                "You replied with raw unparsed tool JSON. Please invoke the tool directly using the standard tool call format."
            ),
            sanitized_output=output_text
        )

    # 2. Check false completion keywords
    has_fake_completion = any(kw in out_lower for kw in FAKE_COMPLETION_KEYWORDS)

    # 3. Check claimed files
    claimed_file_matches = re.findall(r'`?([a-zA-Z0-9_\-\./]+\.(?:md|txt|html|json|pdf|docx))`?', output_text)
    written_files = extract_files_from_steps(steps)

    project_root = Path(__file__).resolve().parent.parent.parent

    missing_claimed_files = []
    for raw_f in set(claimed_file_matches):
        fname = Path(raw_f).name.lower()
        # If it was written by a tool in this turn, it's valid
        if fname in written_files:
            continue

        # Check if physically exists on disk
        abs_path = project_root / raw_f
        if abs_path.exists():
            continue

        # Check in temp directory
        temp_abs = project_root / "temp" / raw_f
        if temp_abs.exists():
            continue

        # If it looks like a substantive output file (chapter, report, summary, draft...)
        if fname.startswith(("chapter", "part-", "report", "summary", "draft", "book-", "outline", "research")) or "temp/" in raw_f:
            missing_claimed_files.append(raw_f)

    # 4. Enforce verification logic
    if missing_claimed_files and (has_fake_completion or steps_count == 0):
        missing_target = missing_claimed_files[0]
        return ActionGuardReport(
            is_valid=False,
            violation_type="MISSING_CLAIMED_FILE",
            retry_directive=(
                f"The file '{missing_target}' referenced in your response does not exist on disk because you did not call `write_file`. "
                f"Please execute `write_file(file_path='{missing_target}', content=...)` now to persist the content."
            ),
            sanitized_output=output_text
        )

    # 4. Check for fake review card / Living Spaces claims without tool calls
    has_review_claim = any(kw in out_lower for kw in [
        "thẻ thẩm định", "review card", "thẻ review", "phê duyệt & lưu vào space",
        "phê duyệt và lưu", "bản nháp thẩm định"
    ])
    executed_review_tools = False
    if steps:
        for item in steps:
            action = item[0] if isinstance(item, (tuple, list)) and len(item) > 0 else item
            t_name = getattr(action, "tool", "") or ""
            if t_name in ["review_space_page", "edit_space_page"]:
                executed_review_tools = True
                break

    if has_review_claim and not executed_review_tools:
        has_review_tool = (scoped_tool_names is None) or ("review_space_page" in scoped_tool_names)
        if has_review_tool:
            return ActionGuardReport(
                is_valid=False,
                violation_type="FAKE_REVIEW_CARD_CLAIM",
                retry_directive=(
                    "You claimed to have sent drafts to 'Thẻ Thẩm Định (Review Card)' or Canvas, but you did not execute the tool `review_space_page`. "
                    "You MUST invoke `review_space_page(title=..., content=..., space_id=...)` directly in this turn to produce the actual interactive review card!"
                ),
                sanitized_output=output_text
            )
        else:
            return ActionGuardReport(
                is_valid=False,
                violation_type="SPACE_TOOL_UNAVAILABLE",
                retry_directive=(
                    "This chat session is not connected to a Living Space and you do not have the `review_space_page` tool. "
                    "Do NOT mention or claim Review Cards or Living Canvas. Please use `write_file` to write your document directly to disk."
                ),
                sanitized_output=output_text
            )

    if steps_count == 0 and has_fake_completion:
        has_review_tool = (scoped_tool_names is not None) and ("review_space_page" in scoped_tool_names)
        tools_hint = "`write_file`, `review_space_page`, or `terminal`" if has_review_tool else "`write_file` or `terminal`"
        return ActionGuardReport(
            is_valid=False,
            violation_type="FAKE_COMPLETION",
            retry_directive=(
                "You stated that files were written or the task was completed, but 0 tools were executed in this turn. "
                f"Please call the required tool ({tools_hint}) directly to perform the action."
            ),
            sanitized_output=output_text
        )

    # 5. Unattended continuation check (optional kwargs)
    return ActionGuardReport(
        is_valid=True,
        sanitized_output=output_text
    )


def verify_runtime_guardrails(
    output_text: str,
    steps: List[Any],
    *,
    initiator_kind: str = "person",
    nudges_sent: int = 0,
    sources: Optional[List[str]] = None,
    check_outbound: bool = False,
) -> ActionGuardReport:
    """
    Extended OpenBot-style guardrails wrapping verify_and_guard_agent_action:
      - Pre-send grounding check when check_outbound=True
      - Unattended continuation nudge when initiator_kind != 'person'
    """
    if check_outbound and sources is not None:
        g_report = check_pre_send_grounding(output_text, sources)
        if not g_report.passed:
            return ActionGuardReport(
                is_valid=False,
                violation_type="HELD_FOR_CHECK",
                retry_directive=g_report.message,
                sanitized_output=output_text,
            )

    should_nudge, directive = check_unattended_continuation(
        output_text=output_text,
        steps_count=len(steps) if steps else 0,
        initiator_kind=initiator_kind,
        nudges_sent=nudges_sent,
    )
    if should_nudge:
        return ActionGuardReport(
            is_valid=False,
            violation_type="UNATTENDED_CONTINUATION",
            retry_directive=directive,
            sanitized_output=output_text,
        )

    return ActionGuardReport(is_valid=True, sanitized_output=output_text)
