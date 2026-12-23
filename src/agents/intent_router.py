import re
from enum import Enum
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field

class IntentCategory(str, Enum):
    CONVERSATIONAL = "CONVERSATIONAL"
    KNOWLEDGE_QUERY = "KNOWLEDGE_QUERY"
    EXECUTE_WORKFLOW = "EXECUTE_WORKFLOW"
    DELEGATE_TEAM = "DELEGATE_TEAM"
    LIVING_SPACE_MUTATION = "LIVING_SPACE_MUTATION"

class IntentClassification(BaseModel):
    category: IntentCategory
    confidence: float = 1.0
    target_entity: Optional[str] = None
    extracted_parameters: Dict[str, Any] = Field(default_factory=dict)
    missing_required_params: List[str] = Field(default_factory=list)

async def classify_intent(message: str) -> IntentClassification:
    """
    Phân loại nhanh ý định người dùng (Fast Intent Router) bằng Pattern Heuristics
    kết hợp Entity Extraction, bảo đảm độ trễ < 5ms.
    """
    if not message or not message.strip():
        return IntentClassification(
            category=IntentCategory.CONVERSATIONAL,
            confidence=0.5
        )

    msg = message.lower().strip()
    
    # 1. Workflow Execution Intent
    if any(k in msg for k in ["chạy workflow", "run workflow", "kích hoạt quy trình", "thực thi workflow", "chạy quy trình"]):
        wf_match = re.search(r"(?:workflow|quy trình)\s+([a-zA-Z0-9_\-]+)", message, re.IGNORECASE)
        target = wf_match.group(1) if wf_match else None
        
        extracted_params: Dict[str, Any] = {}
        dir_match = re.search(r"(?:thư mục|folder|directory|dir)\s+([^\s]+)", message, re.IGNORECASE)
        if dir_match:
            extracted_params["target_dir"] = dir_match.group(1).strip()
            
        return IntentClassification(
            category=IntentCategory.EXECUTE_WORKFLOW,
            target_entity=target,
            extracted_parameters=extracted_params,
            confidence=0.95
        )
        
    # 2. Team Delegation Intent (Explicit)
    if any(k in msg for k in ["giao cho team", "assign team", "ủy quyền team", "giao mục tiêu", "team workspace", "giao cho nhóm"]):
        team_match = re.search(
            r"(?:team|nhóm)\s+([^,.\n]+?)(?:\s+(?:thiết kế|phát triển|xây dựng|triển khai|làm|thực hiện|để|về|hãy)|$)",
            message,
            re.IGNORECASE
        )
        if not team_match or not team_match.group(1).strip():
            team_match = re.search(r"(?:team|nhóm)\s+([^\s,]+)", message, re.IGNORECASE)
            
        team_name = team_match.group(1).strip() if team_match else None
        extracted_params = {}
        if team_name:
            extracted_params["team_name"] = team_name

        from src.agents.collaboration.goal_delegator import classify_and_route_crew_goal
        routing = classify_and_route_crew_goal(message, explicit_crew=team_name)
        extracted_params["routing"] = routing

        return IntentClassification(
            category=IntentCategory.DELEGATE_TEAM,
            target_entity=routing["crew_id"],
            extracted_parameters=extracted_params,
            confidence=0.95
        )
        
    # 3. Living Space Mutation Intent
    if any(k in msg for k in ["living space", "tạo trang", "lưu vào space", "đề xuất review", "tạo tài liệu", "vào space"]):
        space_match = re.search(r"space\s*['\"]([^'\"]+)['\"]", message, re.IGNORECASE) or re.search(r"space\s+([a-zA-Z0-9_\-]+)", message, re.IGNORECASE)
        space_name = space_match.group(1).strip() if space_match else None
        
        extracted_params = {}
        if space_name:
            extracted_params["space_name"] = space_name
            
        title_match = re.search(r"(?:trang|tài liệu)\s*['\"]([^'\"]+)['\"]", message, re.IGNORECASE)
        if title_match:
            extracted_params["title"] = title_match.group(1).strip()

        return IntentClassification(
            category=IntentCategory.LIVING_SPACE_MUTATION,
            target_entity=space_name,
            extracted_parameters=extracted_params,
            confidence=0.9
        )

    # 4. Knowledge Retrieval Intent (must precede generic len >= 8 team delegation)
    if any(k in msg for k in ["tra cứu", "tìm trong tài liệu", "kho tri thức", "hồ sơ tri thức", "knowledge base", "tìm kiếm tài liệu"]):
        extracted_params = {}
        query_match = re.search(r"(?:về|về việc|cho|liên quan đến)\s+(.+)", message, re.IGNORECASE)
        target = query_match.group(1).strip() if query_match else None
        if target:
            extracted_params["query"] = target

        return IntentClassification(
            category=IntentCategory.KNOWLEDGE_QUERY,
            target_entity=target,
            extracted_parameters=extracted_params,
            confidence=0.85
        )

    # 5. Natural Action-Oriented Objective Intent (Tầng 1 & Tầng 4)
    # Dynamically avoid hijacking any installed skill invocation (e.g. "tutor mode",
    # "architecture diagram", "dùng excalidraw") or explanatory query into Team Workspace.
    is_explicit_skill_request = bool(re.search(r"\b(?:skill|kỹ năng)\b", msg))
    if not is_explicit_skill_request:
        try:
            from src.skills.manager import skill_manager

            is_explicit_skill_request = skill_manager.matches_installed_skill_name(message) is not None
        except Exception:
            pass

    informational_patterns = [
        r"^(?:là gì|thế nào|tại sao|như thế nào|giải thích|how to|what is|why|who is)",
        r"(?:là gì\?|thế nào\?|tại sao\?)$",
        r"^(?:hôm nay|thời tiết|chào|hello|hi|xin chào)\b",
    ]
    is_informational = any(re.search(p, msg) for p in informational_patterns)

    if not is_informational and not is_explicit_skill_request:
        action_patterns = [
            "lập kế hoạch", "thiết kế kiến trúc", "triển khai hệ thống", "xây dựng hệ thống",
            "xây dựng quy trình", "khảo sát và đánh giá", "nghiên cứu và đề xuất",
            "thẩm định bảo mật", "phát triển tính năng", "phát triển module",
            "cấu hình hệ thống", "sao lưu", "backup", "disaster recovery",
            "thiết kế mfa", "thiết kế rbac", "khảo sát đối thủ", "so sánh công nghệ"
        ]
        has_action = any(k in msg for k in action_patterns)
        if has_action:
            from src.agents.collaboration.goal_delegator import classify_and_route_crew_goal
            routing = classify_and_route_crew_goal(message)
            # Require meaningful routing confidence before classifying as implicit Team Delegation.
            if routing["confidence"] >= 0.55:
                return IntentClassification(
                    category=IntentCategory.DELEGATE_TEAM,
                    target_entity=routing["crew_id"],
                    extracted_parameters={"routing": routing},
                    confidence=routing["confidence"]
                )
        
    # Default: Conversational
    return IntentClassification(
        category=IntentCategory.CONVERSATIONAL,
        confidence=0.8
    )
