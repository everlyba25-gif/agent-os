"""Formatting, display names, token extraction, and review verdict schemas for collaboration."""

from __future__ import annotations
import re
from typing import Any, Literal
from pydantic import BaseModel, Field


class ReviewVerdict(BaseModel):
    verdict: Literal["PASSED", "REJECTED"] = Field(description="Kết luận thẩm định: PASSED hoặc REJECTED")
    score: float = Field(default=8.5, ge=0.0, le=10.0, description="Điểm đánh giá trên thang điểm 10 (từ 0.0 đến 10.0)")
    reasoning: str = Field(description="Lý do chi tiết và tóm tắt đánh giá chất lượng")


BOT_DISPLAY_NAMES = {
    "lead_pm": "Product Lead",
    "emp_lead_pm": "Product Lead",
    "alex": "Product Lead",
    "chief_of_staff": "Product Lead",
    "projects_manager_01": "Product Lead",
    "emp_projects_manager_01": "Product Lead",
    "senior_developer": "Senior Fullstack Developer",
    "developer": "Senior Fullstack Developer",
    "emp_developer": "Senior Fullstack Developer",
    "david": "Senior Fullstack Developer",
    "tech_lead": "Tech Lead / System Architect",
    "emp_tech_lead": "Tech Lead / System Architect",
    "system_architect": "Tech Lead / System Architect",
    "qa_security_reviewer": "QA & Security Reviewer",
    "qa": "QA & Security Reviewer",
    "emp_qa": "QA & Security Reviewer",
    "sam": "QA & Security Reviewer",
    "researcher": "Senior Researcher",
    "emp_researcher": "Senior Researcher",
    "elena": "Senior Researcher",
    "sparring_partner": "Sparring Partner (Devil's Advocate)",
    "emp_sparring_partner": "Sparring Partner (Devil's Advocate)",
    "executive_assistant": "Executive Assistant",
    "emp_executive_assistant": "Executive Assistant",
    "funnel_auditor": "Product & Funnel Auditor",
    "emp_funnel_auditor": "Product & Funnel Auditor",
    "product_auditor": "Product & Funnel Auditor",
    "sales_specialist": "Sales Strategist",
    "emp_sales_specialist": "Sales Strategist",
    "accountant_bot": "Accountant AI",
    "accountant": "Accountant AI",
    "emp_accountant": "Accountant AI",
    "emp_accountant_reviewer": "Accountant AI",
    "content_writer": "Creative Copywriter & Author",
    "writing_bot": "Creative Copywriter & Author",
    "technical_writer": "Creative Copywriter & Author",
    "emp_content_writer": "Creative Copywriter & Author",
    "author_bot": "Creative Copywriter & Author",
    "book_writer": "Book-Writer",
    "emp_book_writer": "Book-Writer",
    "Book-Writer": "Book-Writer",
    "seo_analyst": "SEO & Growth Analyst",
    "emp_seo_analyst": "SEO & Growth Analyst",
}


def _safe_extract_tokens(resp_obj: Any, text: str) -> int:
    """Safely extracts token usage count from LLM responses without crashing on NoneType."""
    usage = getattr(resp_obj, "usage_metadata", None)
    if isinstance(usage, dict):
        val = usage.get("total_tokens")
        if isinstance(val, (int, float)) and val > 0:
            return int(val)
    return max(1, int(len(text.split()) * 1.4))


def get_bot_display_name(bot_id: str) -> str:
    clean_id = bot_id.replace("emp_", "").strip().lower()
    return BOT_DISPLAY_NAMES.get(clean_id, clean_id.replace("_", " ").title())


def sanitize_artifact_filename(name: str, default: str = "deliverable.md") -> str:
    if not name or not isinstance(name, str):
        return default
    cleaned = name.strip()
    cleaned = re.sub(r"\s*\((?:hoặc|or)[^\)]*\)", "", cleaned, flags=re.IGNORECASE)
    if "hoặc" in cleaned.lower() or " or " in cleaned.lower():
        parts = re.split(r"[\s\(]+(?:hoặc|or)[\s\)]+", cleaned, flags=re.IGNORECASE)
        cleaned = parts[0]
    cleaned = re.sub(r"[\(\)\[\]\`\'\"]", "", cleaned)
    cleaned = re.sub(r"[^\w\.\-]", "_", cleaned.strip())
    cleaned = re.sub(r"_+", "_", cleaned).strip("._")
    if not re.search(r"\.[a-zA-Z0-9]+$", cleaned):
        cleaned += ".md"
    return cleaned or default


def _format_completion_summary(
    bot_name: str,
    output_artifact: str,
    content: str,
    task_instruction: str = "",
) -> str:
    """Creates a rich, professional engineering summary for team chat,
    highlighting key deliverables, code excerpts, or architectural decisions."""
    clean_title = task_instruction.split("\n")[0].strip() if task_instruction else output_artifact
    lines = [l for l in content.splitlines() if l.strip()]

    if output_artifact.endswith((".patch", ".diff", ".py", ".ts", ".js", ".sql")):
        code_blocks = re.findall(r"```(?:python|diff|ts|js|sql)?\n(.*?)```", content, re.DOTALL)
        if code_blocks:
            sample = code_blocks[0].strip().splitlines()
            code_snippet = "\n".join(sample[:20])
            if len(sample) > 20:
                code_snippet += f"\n... (+ {len(sample) - 20} dòng mã nguồn khác)"
        elif "--- a/" in content:
            sample = [l for l in content.splitlines() if not l.startswith("#")][:20]
            code_snippet = "\n".join(sample)
        else:
            code_snippet = "\n".join(lines[:20])

        return (
            f"✅ **Đã hoàn thành lập trình module cho `{clean_title}`**\n\n"
            f"Mã nguồn chi tiết và bộ kiểm thử đã được xuất bản vào `{output_artifact}` trong Sandbox của Đội ngũ.\n\n"
            f"**Trích đoạn mã nguồn thực thi:**\n"
            f"```python\n{code_snippet}\n```\n\n"
            f"👉 Nhấp vào **Xem {output_artifact}** bên dưới để kiểm tra toàn bộ mã nguồn và bộ unit tests."
        )

    if output_artifact.endswith(".md") and ("spec" in output_artifact.lower() or "kiến trúc" in clean_title.lower()):
        headings = [l.strip("# ").strip() for l in lines if l.startswith("## ") or l.startswith("### ")][:5]
        heading_bullets = (
            "\n".join([f"- **{h}**" for h in headings])
            if headings
            else "- Sơ đồ luồng & Kiến trúc hệ thống\n- Data Models & Schema chi tiết (Pydantic / SQL DDL)\n- Đặc tả REST API & Xử lý ngoại lệ"
        )
        preview_text = "\n".join(lines[:10])
        return (
            f"📘 **Đã hoàn tất đặc tả kiến trúc kỹ thuật: `{clean_title}`**\n\n"
            f"Tài liệu đặc tả chi tiết đã được biên soạn và lưu vào `{output_artifact}`.\n\n"
            f"**Cấu trúc đặc tả chính:**\n{heading_bullets}\n\n"
            f"**Trích đoạn nội dung đặc tả:**\n{preview_text}\n\n"
            f"👉 Nhấp vào **Xem {output_artifact}** để xem toàn bộ sơ đồ kiến trúc, Pydantic schemas và bảng DDL."
        )

    if "audit" in output_artifact.lower() or "review" in output_artifact.lower():
        preview_text = "\n".join(lines[:12])
        return (
            f"🛡️ **Báo cáo kiểm thử & Audit an ninh: `{clean_title}`**\n\n"
            f"Kết quả kiểm thử chuyên sâu đã được ghi nhận vào file `{output_artifact}`.\n\n"
            f"{preview_text}\n\n"
            f"👉 Nhấp vào **Xem {output_artifact}** để xem toàn bộ danh mục kiểm tra an ninh và ca kiểm thử biên."
        )

    if output_artifact.lower() == "readme.md" or "guide" in output_artifact.lower():
        preview_text = "\n".join(lines[:12])
        return (
            f"📖 **Đã biên soạn tài liệu hướng dẫn vận hành & API Guide: `{clean_title}`**\n\n"
            f"Tài liệu hướng dẫn đã được cập nhật vào `{output_artifact}`.\n\n"
            f"{preview_text}\n\n"
            f"👉 Nhấp vào **Xem {output_artifact}** để xem chi tiết hướng dẫn thiết lập và mẫu request/response."
        )

    preview_text = "\n".join(lines[:12])
    return (
        f"✅ **Đã hoàn thành tác vụ: `{clean_title}`**\n\n"
        f"Sản phẩm bàn giao đã được cập nhật vào `{output_artifact}`.\n\n"
        f"{preview_text}\n\n"
        f"👉 Nhấp vào **Xem {output_artifact}** để kiểm tra nội dung chi tiết."
    )
