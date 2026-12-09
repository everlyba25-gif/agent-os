"""
Tool Result Guard - Context Overflow Defense & Large Output Persistence
========================================================================
Inspired by hermes-agent tool result persistence architecture:
1. Prevents context window explosion and upstream LLM idle timeouts.
2. If tool output exceeds MAX_TOOL_INLINE_CHARS (e.g. 8,000 chars), the full raw
   output is spilled to a persistent file in temp/tool_results/.
3. In-context message is replaced with a clean preview (PREVIEW_CHARS) + file path reference.
"""

import os
import uuid
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# Configurable thresholds
MAX_TOOL_INLINE_CHARS = int(os.getenv("MAX_TOOL_INLINE_CHARS", "2500"))
PREVIEW_CHARS = int(os.getenv("TOOL_PREVIEW_CHARS", "1500"))


def guard_tool_output(
    tool_name: str,
    output: str,
    session_id: Optional[str] = None,
    custom_max_chars: Optional[int] = None
) -> str:
    """
    Guards tool output against context overflow.
    If output length <= max_chars, returns output unchanged.
    If output length > max_chars, saves full output to disk and returns a compact head/tail preview with file link.
    """
    if not isinstance(output, str):
        try:
            output = str(output)
        except Exception:
            return output

    max_chars = custom_max_chars or MAX_TOOL_INLINE_CHARS
    if len(output) <= max_chars:
        return output

    try:
        # Determine workspace root
        workspace_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        
        # Subfolder naming
        safe_session = "".join(c if c.isalnum() or c in '-_' else '_' for c in str(session_id or "general"))
        safe_tool = "".join(c if c.isalnum() or c in '-_' else '_' for c in str(tool_name or "tool"))
        
        target_dir = os.path.join(workspace_root, "temp", "tool_results", safe_session)
        os.makedirs(target_dir, exist_ok=True)
        
        unique_id = uuid.uuid4().hex[:8]
        filename = f"{safe_tool}_{unique_id}.txt"
        file_path = os.path.join(target_dir, filename)
        
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(output)
            
        rel_path = os.path.relpath(file_path, workspace_root)
        
        target_body = max(100, max_chars - 250)
        head_len = int(target_body * 0.7)
        tail_len = int(target_body * 0.3)
        omitted = len(output) - head_len - tail_len
        
        guarded_result = (
            f"[⚠️ DỮ LIỆU ĐẦU RA LỚN: {len(output):,} ký tự - Đã lưu toàn bộ vào file: `{rel_path}`]\n\n"
            f"{output[:head_len]}\n\n"
            f"... [Nội dung dài đã được nén lược bớt ({omitted:,} ký tự)] ...\n\n"
            f"{output[-tail_len:]}"
        )
        
        logger.info(f"Tool '{tool_name}' output guarded: {len(output)} chars spilled to {rel_path}")
        return guarded_result

    except Exception as e:
        logger.error(f"Error while guarding tool output for '{tool_name}': {e}")
        return output[:max_chars] + f"\n... [Truncated {len(output) - max_chars} chars due to size limit]"

