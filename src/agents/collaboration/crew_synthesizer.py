"""
Crew and Bots Prompt Synthesizer Engine.
=========================================
Extracts structured collaboration crew metadata and specialist bot configurations
from natural language, structured markdown, or freeform prompts.
Enforces immutable House Rules safety boundaries and mandatory human approval.
"""

from __future__ import annotations
import re
import uuid
from typing import Dict, Any, List, Optional
from src.agents.collaboration.house_rules import HOUSE_RULES
from src.agents.collaboration.domain_registry import DomainRegistry

VALID_CORE_TOOLS = ["read_file", "write_file", "web_search", "terminal", "memory"]

DOMAIN_KEYWORDS: Dict[str, List[str]] = {
    "FINANCE_ACCOUNTING": [
        "kế toán", "tài chính", "hóa đơn", "vat", "doanh thu", "chi phí", "thuế",
        "đối soát", "công nợ", "p&l", "cashflow", "finance", "accounting", "invoice",
        "stripe", "payment", "thanh toán", "tiền tệ", "chuyển khoản", "ngân hàng"
    ],
    "SALES_OUTBOUND": [
        "sales", "b2b", "leads", "lead", "khách hàng tiềm năng", "chào hàng",
        "outbound", "prospector", "prospect", "cold email", "tiếp cận",
        "tăng trưởng b2b", "hợp tác", "đề xuất hợp tác", "email drafter", "bán hàng"
    ],
    "HR_RECRUITMENT": [
        "nhân sự", "tuyển dụng", "recruitment", "recruiting", "talent", "headhunt",
        "ứng viên", "candidate", "cv", "resume", "phỏng vấn", "hiring", "onboarding"
    ],
    "WRITING_STUDIO": [
        "viết lách", "nội dung", "content", "copywriter", "copywriting", "seo",
        "bài viết", "blog", "writing", "soạn thảo", "kịch bản", "biên tập", "báo chí"
    ],
    "SOFTWARE_ENGINEERING": [
        "phần mềm", "lập trình", "software", "engineering", "code", "coder",
        "developer", "devops", "bug", "github", "git", "backend", "frontend",
        "fullstack", "qa", "kiểm thử", "test code", "vulnerabilities", "security guard",
        "audit source code"
    ]
}


def classify_domain(text: str) -> str:
    """Classifies domain into one of 5 supported domains or GENERAL fallback."""
    t = text.lower()
    scores = {d: 0 for d in DOMAIN_KEYWORDS}
    for domain, keywords in DOMAIN_KEYWORDS.items():
        for kw in keywords:
            if kw in t:
                scores[domain] += (2 if len(kw) > 4 else 1)

    best_domain = max(scores, key=scores.get)
    if scores[best_domain] == 0:
        return "GENERAL"
    return best_domain


def map_access_tools(access_str: str) -> List[str]:
    """
    Maps text keywords ('read', 'write', 'search', 'terminal', 'code', 'memory')
    to standard platform tools ('read_file', 'write_file', 'web_search', 'terminal', 'memory'),
    preserving explicit custom API references (e.g. stripe_api).
    """
    valid_tools: List[str] = []
    text = access_str.lower()

    if any(k in text for k in ("read", "đọc", "xem")):
        valid_tools.append("read_file")
    if any(k in text for k in ("write", "ghi", "soạn", "tạo", "lập", "xuất")):
        valid_tools.append("write_file")
    if any(k in text for k in ("search", "tìm", "cào", "crawl", "tra cứu")):
        valid_tools.append("web_search")
    if any(k in text for k in ("terminal", "shell", "bash", "cmd", "lệnh", "code")):
        valid_tools.append("terminal")
    if any(k in text for k in ("memory", "nhớ", "lưu trữ")):
        valid_tools.append("memory")

    # Extract explicit custom tokens / APIs (e.g. stripe_api)
    parts = re.split(r'[,;\n]\s*', access_str)
    for p in parts:
        cleaned = re.sub(r'[^a-zA-Z0-9_-]', '', p.strip())
        if not cleaned:
            continue
        cleaned_lower = cleaned.lower()
        if any(kw in cleaned_lower for kw in ["don't", "dont", "give", "anything", "else", "access", "only"]):
            continue
        if cleaned in VALID_CORE_TOOLS:
            if cleaned not in valid_tools:
                valid_tools.append(cleaned)
        elif "_" in cleaned or "api" in cleaned_lower:
            if cleaned not in valid_tools:
                valid_tools.append(cleaned)

    if not valid_tools:
        valid_tools = ["read_file", "write_file"]

    return valid_tools


def _choose_avatar(name: str, domain: str) -> str:
    n = name.lower()
    if any(k in n for k in ("lead", "prospect", "sales", "outbound")):
        return "🎯"
    if any(k in n for k in ("email", "drafter", "mail", "thư")):
        return "✉️"
    if any(k in n for k in ("payment", "stripe", "hunter", "kế toán", "invoice", "hóa đơn", "vat")):
        return "💳"
    if any(k in n for k in ("security", "guard", "audit", "bảo mật")):
        return "🛡️"
    if any(k in n for k in ("dev", "coder", "software", "terminal", "code")):
        return "💻"
    if any(k in n for k in ("writer", "content", "copy", "bài viết")):
        return "✍️"
    if any(k in n for k in ("hr", "recruiter", "talent", "tuyển dụng")):
        return "👥"

    domain_avatars = {
        "FINANCE_ACCOUNTING": "📊",
        "SALES_OUTBOUND": "🚀",
        "HR_RECRUITMENT": "👥",
        "WRITING_STUDIO": "✍️",
        "SOFTWARE_ENGINEERING": "💻",
        "GENERAL": "🤖"
    }
    return domain_avatars.get(domain, "🤖")


def build_soul_markdown(
    name: str,
    one_job: str,
    description: str,
    approval_rule: str,
    remember: str,
    skill: Optional[str] = None
) -> str:
    """Builds the comprehensive system prompt for the bot including immutable HOUSE_RULES."""
    sections = [
        f"# Character & System Prompt: {name}",
        f"**Mục tiêu duy nhất (One Job):** {one_job}",
        "",
        "### Mô Tả & Trách Nhiệm:",
        description or one_job,
        "",
        "### Quy Tắc Phê Duyệt (Approval Rule):",
        approval_rule or "Luôn hỏi và xin phê duyệt từ Human Operator trước khi thực hiện hành động nhạy cảm, gửi dữ liệu ra ngoài hoặc xóa/sửa file.",
    ]
    if remember:
        sections.extend([
            "",
            "### Ghi Nhớ & Ràng Buộc Nghiệp Vụ (Remember):",
            remember
        ])
    if skill:
        sections.extend([
            "",
            f"### Kỹ Năng Kèm Theo (Skill):\n{skill}"
        ])
    sections.extend([
        "",
        HOUSE_RULES.strip()
    ])
    return "\n".join(sections)


def _extract_field(body: str, patterns: List[str]) -> str:
    for pat in patterns:
        m = re.search(pat, body, re.IGNORECASE | re.DOTALL)
        if m:
            return m.group(1).strip()
    return ""


def _parse_structured_bot_block(bot_name: str, body: str, domain_type: str) -> Dict[str, Any]:
    """Extracts structured bot attributes from a parsed bot markdown block."""
    job = _extract_field(body, [
        r'(?:Its\s+one\s+job|One\s+job|Nhiệm vụ chính|Mục tiêu duy nhất|Một việc chính)\s*:\s*([^\n\r]+(?:(?:\n(?!\s*(?:Description|Access|Approval|Remember|When|Skill|###|[A-Z][a-z]+:)))[^\n\r]+)*)'
    ])
    if not job:
        job = f"Thực thi chuyên môn phụ trách cho {bot_name}"

    desc = _extract_field(body, [
        r'(?:Description|Mô tả)\s*:\s*([^\n\r]+(?:(?:\n(?!\s*(?:Its one job|Access|Approval|Remember|When|Skill|###|[A-Z][a-z]+:)))[^\n\r]+)*)'
    ])
    if not desc:
        desc = job

    access_raw = _extract_field(body, [
        r'(?:Access|Tools|Công cụ|Quyền)\s*:\s*([^\n\r]+(?:(?:\n(?!\s*(?:Its one job|Description|Approval|Remember|When|Skill|###|[A-Z][a-z]+:)))[^\n\r]+)*)'
    ])
    access = map_access_tools(access_raw) if access_raw else ["read_file", "write_file"]

    approval = _extract_field(body, [
        r'(?:Approval\s+rule|Approval|Phê duyệt|Quy tắc duyệt)\s*:\s*([^\n\r]+(?:(?:\n(?!\s*(?:Its one job|Description|Access|Remember|When|Skill|###|[A-Z][a-z]+:)))[^\n\r]+)*)'
    ])
    if not approval:
        approval = "Always ask human operator before performing significant mutations or external dissemination."

    remember = _extract_field(body, [
        r'(?:Remember|Lưu ý|Ghi nhớ)\s*:\s*([^\n\r]+(?:(?:\n(?!\s*(?:Its one job|Description|Access|Approval|When|Skill|###|[A-Z][a-z]+:)))[^\n\r]+)*)'
    ])

    skill_m = re.search(r'skill\s+(?:called|named)\s+["\'\s]*([^"\'\s\n\r\.]+)', body, re.IGNORECASE)
    if not skill_m:
        skill_m = re.search(r'(?:Skill|Kỹ năng)\s*:\s*["\'\s]*([^"\'\s\n\r\.]+)', body, re.IGNORECASE)
    skill = skill_m.group(1).strip() if skill_m else None

    soul_markdown = build_soul_markdown(
        name=bot_name,
        one_job=job,
        description=desc,
        approval_rule=approval,
        remember=remember,
        skill=skill
    )

    slug = re.sub(r'[^a-zA-Z0-9]+', '_', bot_name.lower()).strip('_')
    bot_id = f"emp_{slug}_{uuid.uuid4().hex[:6]}"

    return {
        "id": bot_id,
        "name": bot_name,
        "role_title": job if len(job) <= 60 else f"Chuyên viên {bot_name}",
        "one_job": job,
        "description": desc,
        "access": access,
        "allowed_tools": access,
        "approval_rule": approval,
        "require_human_approval": True,
        "remember": remember,
        "skill": skill,
        "avatar": _choose_avatar(bot_name, domain_type),
        "soul_markdown": soul_markdown,
    }


def synthesize_crew_and_bots(prompt: str) -> Dict[str, Any]:
    """
    Main entry point: Synthesizes a collaboration Crew and its constituent Bots
    from natural language, Markdown, or freeform text.
    """
    raw_prompt = prompt.strip()
    domain_type = classify_domain(raw_prompt)

    # 1. Check for structured bot headers:
    # e.g.: Create a new Bot called "Payment Hunter".
    #       ### Bot: Lead Prospector
    #       Bot: Email Drafter
    header_pattern = re.compile(
        r'(?:^|\n)\s*(?:#{1,6}\s+)?(?:Create\s+a\s+new\s+[Bb]ot\s+called|Bot\s*(?:\d+)?\s*:|###\s+Bot:)\s*(?:["\']([^"\'\n\r]+)["\']|([^"\'\n\r:\.]+?))\s*(?:\.|\:)?(?=\s*(?:\n|$|(?:Its\s+one\s+job|One\s+job|Description|Access|Approval|Remember|When|Skill)))',
        re.IGNORECASE
    )

    matches = list(header_pattern.finditer(raw_prompt))
    bots: List[Dict[str, Any]] = []

    crew_preamble = ""
    if matches:
        first_header_pos = matches[0].start()
        crew_preamble = raw_prompt[:first_header_pos].strip()

        for i, m in enumerate(matches):
            start = m.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(raw_prompt)
            bot_name = (m.group(1) or m.group(2)).strip()
            bot_body = raw_prompt[start:end].strip()
            bot = _parse_structured_bot_block(bot_name, bot_body, domain_type)
            bots.append(bot)

    # 2. If no structured bot headers matched, parse freeform text
    if not bots:
        # Match clauses like "1 bot chuyên đọc hóa đơn PDF và 1 bot lập báo cáo..."
        freeform_pattern = re.compile(
            r'(?:(?:1|một|\d+|a|an)\s+)?(?:bot|agent|chuyên viên|trợ lý)\s+(?:chuyên|phụ trách|đảm nhận|để|sẽ|nhiệm vụ|to)?\s*([^,;\.\n]+?)(?=(?:\s+(?:và|va|and)\s+(?:(?:1|một|\d+|a|an)\s+)?(?:bot|agent|chuyên viên|trợ lý)|;|,|\.|$))',
            re.IGNORECASE
        )
        ff_matches = freeform_pattern.findall(raw_prompt)

        # Fallback: check bullet points
        if not ff_matches:
            bullet_pattern = re.compile(r'(?:^|\n)\s*[-*•]\s*(?:(?:1\s+)?bot\s*:?\s*)?([^\n]+)', re.IGNORECASE)
            ff_matches = bullet_pattern.findall(raw_prompt)

        for match_text in ff_matches:
            job_text = match_text.strip()
            if not job_text:
                continue
            
            # Format clean name
            # e.g. "đọc hóa đơn PDF" -> "Bot Đọc Hóa Đơn PDF"
            words = job_text.split()
            title_job = " ".join(w.capitalize() for w in words[:5])
            bot_name = f"Bot {title_job}"

            bot = _parse_structured_bot_block(
                bot_name=bot_name,
                body=f"Its one job: {job_text}\nDescription: Phụ trách chuyên môn {job_text}.\nAccess: read_file, write_file.",
                domain_type=domain_type
            )
            # Refine one_job to match extracted job_text exactly
            bot["one_job"] = job_text
            bots.append(bot)

    # 3. If still no bots (e.g. general paragraph), provision defaults from domain blueprint
    if not bots:
        blueprint = DomainRegistry.get_blueprint(domain_type)
        if blueprint and blueprint.recommended_bots:
            for rec_id in blueprint.recommended_bots[:2]:
                rec_name = rec_id.replace("emp_", "").replace("_", " ").title()
                bots.append(_parse_structured_bot_block(
                    bot_name=rec_name,
                    body=f"Its one job: Phụ trách chuyên môn cho {rec_name}.\nDescription: Chuyên gia được đề xuất cho nghiệp vụ {blueprint.display_name}.\nAccess: read_file, write_file.",
                    domain_type=domain_type
                ))
        else:
            bots.append(_parse_structured_bot_block(
                bot_name="Specialist Bot",
                body=f"Its one job: Thực thi yêu cầu người dùng.\nDescription: {raw_prompt}\nAccess: read_file, write_file.",
                domain_type=domain_type
            ))

    # 4. Determine Crew title and description
    crew_title = ""
    crew_desc = ""

    if crew_preamble:
        lines = [line.strip() for line in crew_preamble.splitlines() if line.strip()]
        for line in lines:
            cleaned_line = line.lstrip("#").strip()
            if not crew_title and len(cleaned_line) > 3:
                crew_title = cleaned_line
            elif not crew_desc:
                crew_desc = cleaned_line
        if not crew_desc:
            crew_desc = crew_preamble

    if not crew_title:
        # Heuristic title from raw prompt
        first_line = raw_prompt.splitlines()[0].strip().lstrip("#").strip()
        if len(first_line) > 4 and len(first_line) < 80 and not first_line.lower().startswith("create a new"):
            crew_title = first_line
        else:
            blueprint = DomainRegistry.get_blueprint(domain_type)
            crew_title = blueprint.display_name if blueprint else "Autonomous Crew"

    if not crew_desc:
        crew_desc = raw_prompt[:200]

    # Clean crew title from trailing punctuation
    crew_title = crew_title.rstrip(".:;")

    blueprint = DomainRegistry.get_blueprint(domain_type)
    crew: Dict[str, Any] = {
        "id": f"crew_{domain_type.lower()}_{uuid.uuid4().hex[:6]}",
        "name": crew_title,
        "description": crew_desc,
        "domain_type": domain_type,
        "display_name": blueprint.display_name if blueprint else "Đội Ngũ Đa Năng",
        "category": blueprint.category if blueprint else "BUSINESS",
        "chief_of_staff_id": blueprint.default_chief_of_staff_id if blueprint else "emp_projects_manager_01",
        "tabs": [t.model_dump() if hasattr(t, "model_dump") else t.dict() for t in blueprint.tabs] if blueprint else [],
        "prompt_chips": [c.model_dump() if hasattr(c, "model_dump") else c.dict() for c in blueprint.prompt_chips] if blueprint else []
    }

    return {
        "status": "success",
        "crew": crew,
        "bots": bots
    }
