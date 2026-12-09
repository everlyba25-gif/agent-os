"""Prompt builders, persona resolution, artifact context loaders, and routing helpers for CrewOrchestratorService."""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

DOMAIN_DEFAULT_ARTIFACTS: Dict[str, str] = {
    "SOFTWARE_ENGINEERING": "diff.patch",
    "FINANCE_ACCOUNTING": "reconciliation.csv",
    "HR_RECRUITMENT": "scorecard.json",
    "SALES_OUTBOUND": "quotation_proposal.md",
    "WRITING_STUDIO": "draft.md",
}

DOMAIN_REVIEWERS: Dict[str, Tuple[str, str]] = {
    "FINANCE_ACCOUNTING": ("tax_auditor", "Chuyên Viên Kiểm Toán & Thuế"),
    "HR_RECRUITMENT": ("talent_evaluator", "Cán Bộ Giám Sát Tuyển Dụng"),
    "SALES_OUTBOUND": ("sales_director", "Giám Đốc Kinh Doanh B2B"),
    "WRITING_STUDIO": ("editor_reviewer", "Biên Tập Viên Trưởng Sát Hạch"),
    "SOFTWARE_ENGINEERING": ("qa_security_reviewer", "QA & Security Reviewer"),
}

REVIEWER_BOT_IDS = frozenset({
    "qa_security_reviewer",
    "sparring_partner",
    "tax_auditor",
    "talent_evaluator",
    "sales_director",
    "editor_reviewer",
})

REVIEW_ARTIFACT_NAMES = frozenset({
    "qa_audit.md",
    "security_review_report.md",
    "review_report.md",
})

MASTER_DELIVERABLE_FILENAMES = frozenset({
    "final_report.md",
    "master_solution.md",
    "master_operations_runbook.md",
    "final_deliverable.md",
})

SPECIALIST_ALIAS_MAP: Dict[str, str] = {
    "technical_writer": "writing_bot",
    "author_bot": "writing_bot",
    "book_writer": "book_writer",
    "accountant": "finance_cashflow_controller",
    "recruiter": "recruiting_coordinator",
    "sales_specialist": "outbound_prospecting",
    "figma_bro": "uiux_spec_designer",
}

_CODE_EXTENSIONS = frozenset({
    ".py", ".js", ".ts", ".jsx", ".tsx", ".sql",
    ".sh", ".bash", ".yaml", ".yml", ".html", ".css",
})

_BLOCKED_MARKERS = (
    "STATUS: BLOCKED",
    "BLOCKED - ARTIFACT MISSING",
    "CHƯA CÓ NỘI DUNG TÀI LIỆU",
    "N/A - CHỜ ARTIFACT",
)


def resolve_default_output_artifact(domain_type: str) -> str:
    return DOMAIN_DEFAULT_ARTIFACTS.get(domain_type, "deliverable.md")


def resolve_domain_reviewer(domain_type: str) -> Tuple[str, str]:
    return DOMAIN_REVIEWERS.get(domain_type, ("qa_security_reviewer", "QA & Security Reviewer"))


def resolve_master_deliverable_filename(domain_type: str) -> str:
    if domain_type in ("SOFTWARE_ENGINEERING", "DEV"):
        return "master_solution.md"
    if domain_type in ("OPERATIONS", "OPERATIONS_INFRASTRUCTURE"):
        return "master_operations_runbook.md"
    return "final_report.md"


def resolve_direct_specialist_mention(
    envelope: Any,
    members: List[Dict[str, Any]],
    cos_id: str,
    domain_type: str,
    default_out: str,
) -> Optional[Tuple[str, str]]:
    """Returns `(specialist_target, specialist_out)` if the message directly @mentions a specialist, else None."""
    raw_mentions = list(envelope.mentions) if getattr(envelope, "mentions", None) else []
    if not raw_mentions:
        raw_mentions = re.findall(r"@([a-zA-Z0-9_-]+)", envelope.content)

    cos_clean = cos_id.lower().replace("emp_", "")
    specialist_target: Optional[str] = None
    for mention in raw_mentions:
        clean_m = mention.lower().replace("emp_", "").replace("-", "_")
        for mem in members:
            emp_id = mem.get("employee_id", "").lower().replace("emp_", "").replace("-", "_")
            role = mem.get("role_in_crew", "").lower()
            if (clean_m in emp_id or emp_id in clean_m) and role != "chief_of_staff" and emp_id != cos_clean:
                specialist_target = mem.get("employee_id", "").replace("emp_", "")
                break
        if specialist_target:
            break

    if not specialist_target:
        return None

    lower_content = envelope.content.lower()
    is_review_request = any(
        k in lower_content for k in ("review", "kiểm tra", "thẩm định", "đánh giá", "audit", "bảo mật", "security")
    )
    if is_review_request or specialist_target in ("qa_security_reviewer", "sparring_partner"):
        if "bảo mật" in lower_content or "security" in lower_content:
            specialist_out = "security_review_report.md"
        elif domain_type == "SOFTWARE_ENGINEERING":
            specialist_out = "qa_audit.md"
        else:
            specialist_out = "review_report.md"
    else:
        specialist_out = default_out

    return specialist_target, specialist_out


def load_input_artifacts_context(
    mgr: Any,
    crew_id: str,
    goal_id: Optional[str],
    input_artifacts: List[str],
) -> str:
    """Loads and truncates input artifacts from GoalWorkspaceManager or shared workspace disk."""
    from src.agents.harness import get_workspace_path

    context_blocks: List[str] = []
    for art in input_artifacts:
        art_name = art.replace(".md", "").replace(".patch", "").replace(".csv", "").replace(".json", "")
        art_content = mgr.read_artifact(crew_id, goal_id, art_name)
        if not art_content:
            art_path = get_workspace_path(crew_id, zone="shared", filename=art)
            if art_path.exists():
                try:
                    art_content = art_path.read_text(encoding="utf-8")
                except Exception as e:
                    logger.error(f"[Orchestrator] Error reading shared context file {art_path}: {e}")
        if art_content and isinstance(art_content, str):
            snippet = art_content[:25000] if len(art_content) > 25000 else art_content
            context_blocks.append(f"=== Ngữ cảnh từ {art} ===\n{snippet}")
    return "\n\n".join(context_blocks)


def _parse_json_list(raw_val: Any) -> Optional[List[Any]]:
    if not raw_val:
        return None
    parsed = json.loads(raw_val) if isinstance(raw_val, str) else raw_val
    return parsed if isinstance(parsed, list) and parsed else None


def resolve_specialist_persona(assigned_bot_id: str, default_display_name: str) -> Dict[str, Any]:
    """Resolves specialist persona fields from bot_template_registry enriched by memory_db employee record."""
    from src.agents.bot_templates.registry import bot_template_registry

    clean_bot_id = assigned_bot_id.replace("emp_", "").strip().lower()
    lookup_id = SPECIALIST_ALIAS_MAP.get(clean_bot_id, clean_bot_id)
    tpl = bot_template_registry.get_template(lookup_id) or bot_template_registry.get_template(clean_bot_id)

    bot_name = (tpl.get("name") if tpl else None) or default_display_name
    role_title = (tpl.get("role_title") if tpl else None) or "Chuyên gia Kỹ thuật Cấp cao"
    role_summary = (tpl.get("role_summary") if tpl else "") or ""
    soul_md = (tpl.get("soul_markdown") if tpl else "") or ""
    resp_items = tpl.get("responsibilities", []) if tpl else []
    non_goals_items = tpl.get("non_goals", []) if tpl else []

    try:
        from src.memory.db import memory_db

        emp_rec = memory_db.get_employee(assigned_bot_id) or memory_db.get_employee(f"emp_{clean_bot_id}")
        if emp_rec:
            bot_name = emp_rec.get("name") or bot_name
            role_title = emp_rec.get("role_title") or role_title
            if emp_rec.get("soul_markdown"):
                soul_md = emp_rec.get("soul_markdown")
            resp_items = _parse_json_list(emp_rec.get("responsibilities")) or resp_items
            non_goals_items = _parse_json_list(emp_rec.get("non_goals")) or non_goals_items
    except Exception as e:
        logger.warning(f"Failed to query employee db persona for {assigned_bot_id}: {e}")

    return {
        "bot_name": bot_name,
        "role_title": role_title,
        "role_summary": role_summary,
        "soul_md": soul_md,
        "resp_text": "\n- ".join(resp_items) if resp_items else "Thực thi tác vụ kỹ thuật chuyên sâu theo tiêu chuẩn production cao nhất.",
        "non_goals_text": "\n- ".join(non_goals_items) if non_goals_items else "Tuyệt đối không viết báo cáo chung chung, không nói suông hay tạo dữ liệu giả lập.",
    }


def build_artifact_format_guidance(output_artifact: str) -> str:
    """Builds format-specific generation instructions based on target artifact filename/extension."""
    ext = Path(output_artifact).suffix.lower()
    lower_name = output_artifact.lower()

    if output_artifact == "specs.md" or "spec" in lower_name:
        return (
            "YÊU CẦU ĐẶC TẢ KỸ THUẬT (specs.md):\n"
            "1. Tổng quan kiến trúc & Sơ đồ luồng xử lý (Architecture & Sequence Flows chi tiết).\n"
            "2. Thiết kế Cơ sở Dữ liệu & Data Models chi tiết (viết đầy đủ mã nguồn Pydantic models, SQL DDL schema với types, constraints, indexes).\n"
            "3. Đặc tả API Endpoints chi tiết (phương thức HTTP, đường dẫn, request body schema, response body schema, HTTP status codes, mã lỗi).\n"
            "4. Thuật toán lõi & Logic nghiệp vụ (Mã giả / Pseudo-code hoặc Python implementation cho các hàm mã hóa, hashing, xử lý bảo mật).\n"
            "5. Biện pháp an toàn & Xử lý ngoại lệ (Rate limiting, timing attack, edge cases, checklist kiểm thử).\n"
            "TUYỆT ĐỐI KHÔNG viết chung chung. Phải cung cấp đầy đủ các khối mã nguồn (code blocks) cụ thể, chi tiết."
        )
    if ext in (".patch", ".diff"):
        return (
            "YÊU CẦU MÃ NGUỒN THỰC THI (diff.patch):\n"
            "1. Viết toàn văn mã nguồn hoàn chỉnh, có thể chạy được ngay (Production-ready).\n"
            "2. Import đầy đủ các thư viện chuẩn cần thiết (ví dụ: pyotp, qrcode, hashlib, hmac, fastapi, pydantic, sqlalchemy,...).\n"
            "3. Xây dựng đầy đủ các lớp (Classes), phương thức (Functions) với type hints, docstrings và xử lý ngoại lệ (try/except, HTTPExceptions).\n"
            "4. Kèm theo bộ Unit Tests hoàn chỉnh với `pytest` kiểm thử cả happy path và edge cases.\n"
            "5. Xuất nội dung dưới dạng unified diff (git patch) chuẩn xác (bắt đầu bằng --- a/... +++ b/...) hoặc khối mã nguồn module hoàn chỉnh.\n"
            "TUYỆT ĐỐI KHÔNG dùng placeholder như 'pass', '# TODO: implement later', '...'."
        )
    if ext in (".csv", ".tsv"):
        return (
            "Yêu cầu định dạng: Xuất nội dung dưới dạng bảng tính CSV/TSV chuẩn, dòng đầu tiên là Header các cột, "
            "phân cách bởi dấu phẩy, các dòng sau là dữ liệu chi tiết, số liệu đối soát chính xác."
        )
    if ext == ".json":
        return "Yêu cầu định dạng: Xuất nội dung dưới dạng JSON hợp lệ (Valid JSON), cấu trúc rõ ràng, có thể parse trực tiếp."
    if ext in _CODE_EXTENSIONS:
        return (
            f"Yêu cầu định dạng: Viết toàn văn mã nguồn {ext[1:].upper()} hoàn chỉnh, sạch, có comment chú thích rõ ràng, "
            "sẵn sàng lưu và thực thi được ngay."
        )
    if output_artifact == "README.md" or "guide" in lower_name:
        return (
            "YÊU CẦU TÀI LIỆU HƯỚNG DẪN KỸ THUẬT (README.md):\n"
            "1. Giới thiệu tính năng và cấu trúc thư mục.\n"
            "2. Hướng dẫn cài đặt phụ thuộc và cấu hình biến môi trường (.env).\n"
            "3. Hướng dẫn sử dụng API kèm ví dụ lệnh `curl`, Python SDK và payload mẫu.\n"
            "4. Hướng dẫn chạy kiểm thử tự động (`pytest`)."
        )
    return (
        "Yêu cầu định dạng: Trình bày văn bản/tài liệu hoàn chỉnh, chuyên nghiệp theo định dạng Markdown, "
        "có tiêu đề, bảng biểu và cấu trúc rõ ràng, phân tích sâu sắc."
    )


def build_specialist_prompts(
    assigned_bot_id: str,
    sender_display_name: str,
    task_instruction: str,
    output_artifact: str,
    context_str: str,
) -> Tuple[str, str]:
    """Builds `(system_instr, user_msg)` for a specialist worker turn."""
    persona = resolve_specialist_persona(assigned_bot_id, sender_display_name)
    format_guidance = build_artifact_format_guidance(output_artifact)

    system_instr = f"""Bạn là {persona['bot_name']} ({persona['role_title']}) trong Đội ngũ Kỹ sư Tự hành (Autonomous Multi-Agent Crew).
{persona['role_summary']}
{persona['soul_md']}

### TRÁCH NHIỆM CHUYÊN MÔN:
- {persona['resp_text']}

### NGUYÊN TẮC BẮT BUỘC (STRICT NON-GOALS & STANDARDS):
- {persona['non_goals_text']}
- Bạn KHÔNG PHẢI là chatbot chào hỏi thông thường. Bạn là một kỹ sư chuyên môn cao đang xuất bản sản phẩm kỹ thuật vào repository.
- TUYỆT ĐỐI KHÔNG viết báo cáo hời hợt, không tóm tắt chung chung.
- Toàn bộ nội dung bạn tạo ra sẽ được ghi nhận trực tiếp thành file `{output_artifact}` trong Sandbox của Đội ngũ.

{format_guidance}
"""
    user_msg = f"""DỰ ÁN / MỤC TIÊU:
Nhiệm vụ: {task_instruction}
Sản phẩm cần xuất bản: `{output_artifact}`

NGỮ CẢNH TỪ CÁC TÀI LIỆU TRƯỚC ĐÓ CỦA ĐỘI NGŨ:
{context_str if context_str else 'Chưa có tài liệu tiền đề; hãy khởi tạo chuẩn mực kỹ thuật từ đầu.'}

YÊU CẦU:
Hãy thực thi trọn vẹn nhiệm vụ trên và xuất bản toàn bộ nội dung chi tiết của file `{output_artifact}`. Cung cấp đầy đủ mã nguồn, mô hình dữ liệu và giải pháp kỹ thuật, không cắt ngắn."""

    return system_instr, user_msg


def is_blocked_worker_output(output_content: str) -> bool:
    upper = output_content.upper()
    if any(marker in upper for marker in _BLOCKED_MARKERS):
        return True
    first_lines = "\n".join(output_content.splitlines()[:5]).upper()
    return "BLOCKED" in first_lines


def is_reviewer_turn(assigned_bot_id: str, output_artifact: str) -> bool:
    lower_art = output_artifact.lower()
    return (
        assigned_bot_id in REVIEWER_BOT_IDS
        or output_artifact in REVIEW_ARTIFACT_NAMES
        or "review" in lower_art
        or "audit" in lower_art
    )


def build_review_prompt(
    reviewer_name: str,
    reviewed_artifact: str,
    worker_bot_id: str,
    art_content: str,
) -> str:
    if len(art_content) <= 35000:
        review_payload = art_content
    else:
        review_payload = (
            f"{art_content[:20000]}\n\n"
            f"... [Đã trích lược phần giữa của file ({len(art_content)} ký tự) để tối ưu review context] ...\n\n"
            f"{art_content[-15000:]}"
        )

    return (
        f"Bạn là {reviewer_name}. Hãy thực hiện rà soát, kiểm thử độc lập đối với sản phẩm `{reviewed_artifact}` do @{worker_bot_id} vừa tạo:\n\n"
        f"=== NỘI DUNG SẢN PHẨM ({len(art_content)} ký tự) ===\n{review_payload}\n\n"
        "Yêu cầu:\n"
        "1. Đánh giá chất lượng, tính chính xác và điểm mạnh.\n"
        "2. Chỉ ra các lỗi sai, điểm cần bổ sung hoặc rủi ro tiềm ẩn (nếu có).\n"
        "3. Thang điểm đánh giá: Bắt buộc từ 0.0 đến 10.0 (tuyệt đối không vượt quá 10.0).\n"
        "4. Đưa ra kết luận rõ ràng: [PASSED - ĐẠT CHUẨN] hoặc [REJECTED - CẦN SỬA ĐỔI]."
    )


def gather_synthesis_sections(mgr: Any, crew_id: str, goal_id: str) -> List[str]:
    """Collects non-master intermediate artifacts for master deliverable synthesis."""
    categorized = mgr.get_categorized_artifacts(crew_id, goal_id)
    sections: List[str] = []
    seen_names: set[str] = set()

    def _add_section(art_dict: Dict[str, Any], prefix: str = "TÀI LIỆU THÀNH PHẦN") -> None:
        fname = art_dict.get("name")
        if not fname or fname in seen_names or fname in MASTER_DELIVERABLE_FILENAMES:
            return
        content = mgr.read_artifact(crew_id, goal_id, fname)
        if not content:
            return
        seen_names.add(fname)
        if len(content) > 30000:
            content = content[:30000] + "\n\n... [Đã trích lược nội dung do vượt quá 30,000 ký tự] ...\n"
        label_str = f" ({art_dict.get('label', '')})" if art_dict.get("label") else ""
        sections.append(f"--- {prefix}: {fname}{label_str} ---\n{content}\n")

    primary_art = categorized.get("primary")
    if primary_art:
        _add_section(primary_art)

    for art in categorized.get("supporting", []):
        _add_section(art)

    if not sections:
        for art in categorized.get("all", []):
            _add_section(art, prefix="TÀI LIỆU")

    return sections


def build_synthesis_prompt(objective: str, combined_inputs: str, final_filename: str) -> str:
    return (
        f"Bạn là Trưởng nhóm chuyên môn (Lead Orchestrator) chịu trách nhiệm bàn giao kết quả cuối cùng cho người dùng.\n"
        f"MỤC TIÊU DỰ ÁN BAN ĐẦU: '{objective}'\n\n"
        f"Dưới đây là toàn bộ các tài liệu nghiên cứu và kết quả thành phần do các chuyên gia trong đội ngũ thực hiện:\n\n"
        f"{combined_inputs}\n\n"
        f"NHIỆM VỤ BIÊN TẬP:\n"
        f"Biên soạn một BẢN BÁO CÁO TOÀN DIỆN VÀ HOÀN CHỈNH DUY NHẤT ({final_filename}) bằng Markdown chuyên nghiệp để bàn giao trực tiếp cho người dùng.\n"
        f"Yêu cầu cấu trúc:\n"
        f"1. Tiêu đề chính xác theo mục tiêu và Tóm tắt điều hành (Executive Summary & Key Findings).\n"
        f"2. Nội dung phân tích chi tiết, tích hợp đầy đủ số liệu, bảng biểu so sánh, ma trận đánh giá từ các tài liệu thành phần mà không làm mất thông tin quan trọng.\n"
        f"3. Phân tích rủi ro, tính khả thi và khuyến nghị lộ trình triển khai cụ thể (Actionable Roadmap).\n"
        f"4. Kết luận và nghiệm thu bàn giao.\n"
        f"Không dùng lời chào thừa thãi, trả về trực tiếp nội dung Markdown hoàn chỉnh."
    )
