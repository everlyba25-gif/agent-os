"""
Canonical Enterprise Archetypes & Squad Composition Engine.
Defines turnkey workforce squads tailored for 5 core business models:
1. tech_startup: Tech SaaS / Software Startup
2. ecommerce: E-Commerce / Retail / Wholesale Ops
3. agency: Service Agency / Client Delivery
4. sme: Traditional Small & Medium Enterprise
5. solo: Solopreneur / One-Person Company
"""
from typing import Dict, Any, List, Optional
from src.agents.bot_templates.registry import bot_template_registry

ARCHETYPE_DEFINITIONS: Dict[str, Dict[str, Any]] = {
    "tech_startup": {
        "id": "tech_startup",
        "name": "Tech SaaS Startup Squad",
        "icon": "🚀",
        "color": "#3b82f6",
        "tagline": "Khép kín từ ý tưởng PRD, UI/UX đến Code, QA & GTM",
        "description": "Dành cho các nhóm khởi nghiệp công nghệ, sản phẩm phần mềm B2B/B2C, ứng dụng AI.",
        "squad_bot_ids": [
            "product_manager_prd",
            "senior_developer",
            "qa_security_reviewer",
            "uiux_spec_designer",
            "gtm_loop_closer",
        ],
    },
    "ecommerce": {
        "id": "ecommerce",
        "name": "E-Commerce & Retail Ops Squad",
        "icon": "🛒",
        "color": "#10b981",
        "tagline": "Tự động hóa CSKH 24/7, quản lý kho vận, mạng xã hội & dòng tiền",
        "description": "Dành cho shop online, sàn TMĐT, thương hiệu D2C, bán buôn và xuất nhập khẩu.",
        "squad_bot_ids": [
            "customer_support_desk",
            "ecommerce_inventory_ops",
            "social_media_manager",
            "finance_cashflow_controller",
        ],
    },
    "agency": {
        "id": "agency",
        "name": "Service Agency & Client Delivery Squad",
        "icon": "⚡",
        "color": "#8b5cf6",
        "tagline": "Tiếp nhận dự án đối tác, cam kết SLA, biên tập nội dung & thiết kế",
        "description": "Dành cho các Agency truyền thông, Content, Design, Web/App outsourcing.",
        "squad_bot_ids": [
            "client_delivery_coordinator",
            "writing_bot",
            "uiux_spec_designer",
            "qa_security_reviewer",
        ],
    },
    "sme": {
        "id": "sme",
        "name": "Traditional SME Operations Squad",
        "icon": "🏢",
        "color": "#6366f1",
        "tagline": "Bộ máy tham mưu điều hành: Trợ lý điều hành, Nhân sự, Pháp chế, Tài chính & Vận hành",
        "description": "Dành cho các công ty vừa và nhỏ truyền thống, sản xuất, dịch vụ, phân phối.",
        "squad_bot_ids": [
            "chief_of_staff_orchestrator",
            "hr_people_partner",
            "finance_cashflow_controller",
            "legal_contract_reviewer",
            "internal_ops_coordinator",
        ],
    },
    "solo": {
        "id": "solo",
        "name": "Solopreneur Powerhouse Squad",
        "icon": "🎯",
        "color": "#f59e0b",
        "tagline": "Đòn bẩy nhân đôi năng suất: Trợ lý cá nhân, Viết lách, Thu chi & CSKH",
        "description": "Dành cho nhà sáng lập đơn lẻ, creator, freelancer, cố vấn độc lập.",
        "squad_bot_ids": [
            "personal_copilot",
            "writing_bot",
            "finance_cashflow_controller",
            "customer_support_desk",
        ],
    },
}


def get_archetype(archetype_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve raw archetype definition by ID."""
    return ARCHETYPE_DEFINITIONS.get(archetype_id)


def get_all_archetypes() -> List[Dict[str, Any]]:
    """
    Returns all 5 archetypes populated with rich bot template details
    from bot_template_registry.
    """
    result = []
    for arch_id, arch in ARCHETYPE_DEFINITIONS.items():
        squad_templates = []
        for bot_id in arch["squad_bot_ids"]:
            tpl = bot_template_registry.get_template(bot_id)
            if tpl:
                squad_templates.append({
                    "id": tpl["id"],
                    "name": tpl["name"],
                    "avatar": tpl["avatar"],
                    "role_title": tpl["role_title"],
                    "department": tpl["department"],
                    "tagline": tpl.get("tagline", ""),
                })

        result.append({
            "id": arch["id"],
            "name": arch["name"],
            "icon": arch["icon"],
            "color": arch["color"],
            "tagline": arch["tagline"],
            "description": arch["description"],
            "squad_bot_ids": arch["squad_bot_ids"],
            "squad_templates": squad_templates,
        })
    return result
