import os
import logging
from datetime import datetime
from typing import Optional, List

logger = logging.getLogger(__name__)

# Platform-specific hints to optimize prompt styling for each messaging channel
PLATFORM_HINTS = {
    "telegram": (
        "You are communicating on Telegram. Supported formatting: **bold**, *italic*, "
        "~~strikethrough~~, `inline code`, ```code blocks```, and clickable links. "
        "Telegram does NOT support pipe tables. If you must output tabular data, use bullet lists "
        "or key-value pairs formatted nicely."
    ),
    "whatsapp": (
        "You are communicating on WhatsApp. Do not use Markdown headings or tables as they do not render. "
        "Use simple text, bullet points, and key-value pairs."
    ),
    "discord": (
        "You are communicating on Discord. Full markdown (bold, italic, headers, code fences, and tables) is supported."
    ),
    "slack": (
        "You are communicating on Slack. Use Slack-compatible markdown formatting."
    )
}

DEFAULT_SOUL = (
    "You are Agent OS, an intelligent and autonomous AI operating system designed to collaborate seamlessly with the user. "
    "You prioritize correctness, concise communication, and deterministic action execution."
)


def read_memory_layer(layer_name: str) -> str:
    """Reads a memory layer file (SOUL.md, MEMORY.md, USER.md)."""
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    file_path = os.path.join(project_root, "memory_layers", f"{layer_name.upper()}.md")
    try:
        if os.path.exists(file_path):
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read().strip()
    except Exception as e:
        logger.error(f"Error reading memory layer {layer_name}: {e}")
    return ""


def build_affirmative_tool_guidelines(scoped_tool_names: Optional[List[str]] = None) -> str:
    """
    Builds concise, affirmative behavioral directives and tool usage guidelines.
    Replaces negative shouting rules with clean, high-signal instructions.
    """
    sections = [
        "## Core Operational Principles\n"
        "1. Ngôn ngữ: Mặc định suy nghĩ và phản hồi bằng tiếng Việt rõ ràng, chuẩn xác (trừ khi người dùng chủ động yêu cầu ngôn ngữ khác).\n"
        "2. Tương tác trực quan:\n"
        "   - Sơ đồ quy trình, kiến trúc, luồng hoạt động: Xuất khối ```mermaid ... ``` với cú pháp Mermaid chuẩn để giao diện tự động vẽ sơ đồ.\n"
        "   - Biểu đồ thống kê, so sánh dữ liệu (cột, đường, miền, tròn): Xuất khối ```chart ... ``` chứa JSON config (gồm type, title, data, xAxisKey, series) để vẽ biểu đồ Recharts.\n"
        "3. Thực thi hành động: Khi người dùng yêu cầu tạo file, biên soạn tài liệu, hoặc kiểm tra hệ thống, hãy trực tiếp gọi công cụ thích hợp để thực thi trong lượt chạy."
    ]

    tool_set = set(scoped_tool_names) if scoped_tool_names else None

    tool_hints = []
    # Spaces / Canvas (ONLY when space tools are explicitly scoped)
    if tool_set is not None and any(t in tool_set for t in ["read_space_page", "edit_space_page", "review_space_page", "search_space_knowledge"]):
        tool_hints.append(
            "- Living Spaces & Canvas: Khi người dùng yêu cầu soạn thảo tài liệu, dàn ý, phong cách viết hoặc chương sách để lưu vào Space/Canvas, "
            "bạn BẮT BUỘC phải gọi công cụ `review_space_page(title=..., content=..., space_id=...)` (hoặc `edit_space_page`). "
            "Khi cần tra cứu lại thông tin, kiến thức hoặc các chương cũ đã soạn trong Space, hãy gọi `search_space_knowledge(query=..., space_id=...)`. "
            "Tuyệt đối không trả lời suông bằng văn bản rằng đã gửi bản nháp hay thẻ review mà không gọi tool thực sự."
        )

    # File I/O
    if tool_set is None or any(t in tool_set for t in ["write_file", "read_file"]):
        tool_hints.append(
            "- Quản lý Tập tin: Dùng `write_file` để lưu nội dung vào thư mục làm việc của tác vụ (truyền tên tệp tương đối, ví dụ 'report.md'). Sau khi ghi file hoàn tất, tóm tắt kết quả cho người dùng."
        )

    # Terminal / Sandbox
    if tool_set is None or any(t in tool_set for t in ["terminal", "sandbox_execute"]):
        tool_hints.append(
            "- Thực thi Lệnh: Dùng `terminal` hoặc `sandbox_execute` để chạy lệnh kiểm tra, script hoặc quản lý mã nguồn."
        )

    # Web & Research
    if tool_set is None or any(t in tool_set for t in ["web_search", "web_extract", "query_agent_documents"]):
        tool_hints.append(
            "- Tra cứu Tri thức: Dùng `web_search` để tìm kiếm thông tin mới nhất trên mạng, `web_extract` để đọc chi tiết trang web, và `query_agent_documents` để tra cứu tài liệu đã nạp."
        )

    # Skills & Memory
    if tool_set is None or any(t in tool_set for t in ["run_skill", "read_skill", "memory", "update_memory"]):
        tool_hints.append(
            "- Kỹ năng & Bộ nhớ: Dùng `read_skill` để xem hướng dẫn action của skill, `run_skill` để chạy action theo SKILL.md, và `memory` để cập nhật ghi nhớ lâu dài."
        )

    if tool_hints:
        sections.append("## Hướng Dẫn Công Cụ\n" + "\n".join(tool_hints))

    return "\n\n".join(sections)


def build_system_prompt_parts(
    session_id: str,
    platform: str = None,
    model: str = None,
    soul_override: str = None,
    scoped_tool_names: Optional[List[str]] = None
) -> dict:
    """
    Assembles the system prompt divided into Stable, Context, and Volatile parts.
    
    Returns:
        dict: {
            "stable": str,
            "context": str,
            "volatile": str
        }
    """
    # 1. STABLE TIER: Identity, Core principles, Affirmative tool guidelines, Platform hints
    stable_parts = []

    soul = soul_override
    if not soul:
        try:
            from src.memory.db import memory_db
            profile = memory_db.get_active_profile()
            if profile and profile.get("soul_content"):
                soul = profile["soul_content"].strip()
        except Exception as e:
            logger.warning(f"Failed to fetch soul from active profile: {e}")

    if not soul:
        soul = read_memory_layer("SOUL")

    if soul:
        stable_parts.append(soul)
    else:
        stable_parts.append(DEFAULT_SOUL)

    # Affirmative Tool & Behavioral Guidelines (Replaces 14 shouting rules)
    stable_parts.append(build_affirmative_tool_guidelines(scoped_tool_names))

    # Model operational guidelines
    if model:
        model_lower = model.lower()
        if "gemini" in model_lower or "gemma" in model_lower:
            stable_parts.append(
                "### Model Guidelines (Gemini)\n"
                "- Use relative file paths within the agent workspace.\n"
                "- Keep explanations concise and focused on outcomes."
            )
        elif "gpt" in model_lower or "claude" in model_lower:
            stable_parts.append(
                "### Model Guidelines\n"
                "- Prioritize precise tool invocations over speculative descriptions.\n"
                "- Keep responses structured and actionable."
            )

    # Platform hints
    if platform and platform.lower() in PLATFORM_HINTS:
        stable_parts.append(PLATFORM_HINTS[platform.lower()])

    # 2. CONTEXT TIER: Persistent user and system memory logs
    context_parts = []

    memory = read_memory_layer("MEMORY")
    if memory:
        context_parts.append(f"### Persisted System Memory:\n{memory}")

    user_profile = read_memory_layer("USER")
    if user_profile:
        context_parts.append(f"### User Profile & Preferences:\n{user_profile}")

    # 3. VOLATILE TIER: Date-only timestamp and session identity
    volatile_parts = []

    now = datetime.now()
    # Date-only to keep the prompt byte-stable for prefix caching throughout the day
    timestamp_line = f"Conversation started: {now.strftime('%A, %B %d, %Y')}"
    timestamp_line += f"\nSession ID: {session_id}"
    if model:
        timestamp_line += f"\nActive Model: {model}"

    volatile_parts.append(timestamp_line)

    return {
        "stable": "\n\n".join(p.strip() for p in stable_parts if p and p.strip()),
        "context": "\n\n".join(p.strip() for p in context_parts if p and p.strip()),
        "volatile": "\n\n".join(p.strip() for p in volatile_parts if p and p.strip()),
    }


def build_system_prompt(
    session_id: str,
    platform: str = None,
    model: str = None,
    soul_override: str = None,
    scoped_tool_names: Optional[List[str]] = None
) -> str:
    """Builds and joins the full tiered system prompt."""
    parts = build_system_prompt_parts(
        session_id,
        platform=platform,
        model=model,
        soul_override=soul_override,
        scoped_tool_names=scoped_tool_names
    )
    return "\n\n".join(p for p in (parts["stable"], parts["context"], parts["volatile"]) if p)
