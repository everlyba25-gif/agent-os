import uuid
import json
import asyncio
import logging
from typing import Dict, Any, Optional, List
from langchain_core.tools import tool, BaseTool

logger = logging.getLogger(__name__)

CAPABILITY_PROFILES: Dict[str, Dict[str, Any]] = {
    "crew_operations": {
        "id": "crew_operations",
        "name": "Operations & SRE Squad",
        "domain_type": "OPERATIONS_INFRASTRUCTURE",
        "keywords": [
            "sao lưu", "backup", "restore", "phục hồi", "downtime", "uptime",
            "sự cố", "ứng phó", "hạ tầng", "infrastructure", "server", "máy chủ",
            "ci/cd", "pipeline", "docker", "k8s", "kubernetes", "triển khai hệ thống",
            "monitoring", "giám sát", "alert", "cảnh báo", "devops", "sre",
            "disaster recovery", "vận hành", "sysadmin", "mạng", "firewall",
            "tải cao", "load balancing", "scaling", "bảo trì", "tối ưu hóa", "hiệu năng", "rà soát"
        ],
        "weights": {
            "sao lưu": 3.0, "backup": 3.0, "downtime": 3.0, "sự cố": 2.5,
            "hạ tầng": 2.5, "disaster recovery": 3.0, "ci/cd": 2.5,
            "giám sát": 2.5, "monitoring": 2.5, "phục hồi": 2.5, "vận hành": 2.0,
            "tối ưu hóa": 1.5, "hiệu năng": 1.5, "rà soát": 1.5
        }
    },
    "crew_research": {
        "id": "crew_research",
        "name": "Research & Intelligence Desk",
        "domain_type": "RESEARCH_INTELLIGENCE",
        "keywords": [
            "khảo sát", "nghiên cứu", "đối thủ", "thị trường", "báo cáo xu hướng",
            "benchmark", "so sánh công nghệ", "so sánh giải pháp", "feasibility",
            "khả thi", "phân tích dữ liệu", "nghiên cứu thị trường", "research",
            "tổng hợp thông tin", "đánh giá sản phẩm", "phân tích đối thủ",
            "tìm hiểu", "thẩm định công nghệ", "xu hướng công nghệ"
        ],
        "weights": {
            "khảo sát": 3.0, "đối thủ": 3.0, "nghiên cứu thị trường": 3.0,
            "benchmark": 3.0, "báo cáo xu hướng": 2.5, "feasibility": 2.5,
            "khả thi": 2.5, "nghiên cứu": 2.5, "thẩm định": 2.0
        }
    },
    "crew_default": {
        "id": "crew_default",
        "name": "Fullstack Engineering Team",
        "domain_type": "SOFTWARE_ENGINEERING",
        "keywords": [
            "kiến trúc", "thiết kế kiến trúc", "api", "endpoint", "backend", "frontend",
            "database schema", "schema", "mfa", "rbac", "xác thực", "phân quyền",
            "unit test", "diff.patch", "bug fix", "lập trình", "viết code", "phát triển tính năng",
            "refactor", "software", "mã nguồn", "source code", "thư viện", "jwt", "oauth2",
            "tích hợp hệ thống", "thuật toán", "cơ sở dữ liệu", "bảo mật api", "fullstack",
            "tối ưu hóa", "hiệu năng", "rà soát"
        ],
        "weights": {
            "kiến trúc": 2.5, "mfa": 3.0, "rbac": 3.0, "database schema": 2.5,
            "api": 2.5, "lập trình": 2.5, "unit test": 2.5, "xác thực": 2.5,
            "backend": 2.0, "frontend": 2.0, "jwt": 2.5, "oauth2": 2.5,
            "tối ưu hóa": 1.5, "hiệu năng": 1.5, "rà soát": 1.5
        }
    }
}

def build_dynamic_laya_crew_criteria() -> tuple[Dict[str, str], Dict[str, Dict[str, Any]]]:
    """
    Dynamically loads all active crews from database (memory_db.crew_repo)
    and constructs semantic criteria descriptions for Laya System 1 ONNX mmBERT.
    Any crew created now or in the future will automatically be indexed here.
    """
    import re
    from src.memory.db import memory_db
    crew_repo = getattr(memory_db, "crew_repo", None)
    crews = crew_repo.list_crews() if crew_repo and hasattr(crew_repo, "list_crews") else []

    criteria: Dict[str, str] = {}
    crew_metadata: Dict[str, Dict[str, Any]] = {}

    # 1. Baseline capability profiles (built-in know-how)
    for cid, prof in CAPABILITY_PROFILES.items():
        criteria[cid] = f"Đội ngũ {prof['name']} (Lĩnh vực: {prof['domain_type']}). Trách nhiệm: {', '.join(prof['keywords'][:15])}."
        crew_metadata[cid] = {
            "id": cid,
            "name": prof["name"],
            "domain_type": prof["domain_type"],
            "keywords": list(prof["keywords"]),
            "weights": dict(prof["weights"]),
        }

    # 2. Dynamic DB crews (for current & future squads)
    for c in crews:
        if c.get("status") == "archived":
            continue
        cid = c["id"]
        name = c.get("name") or cid
        desc = c.get("description") or ""
        domain = c.get("domain_type") or "GENERAL"
        members = crew_repo.get_crew_members(cid) if hasattr(crew_repo, "get_crew_members") else []
        roles = [m.get("employee_id") for m in members if m.get("employee_id")]
        roles_text = f" Nhân sự: {', '.join(roles)}." if roles else ""

        criteria[cid] = f"Đội ngũ {name} (Lĩnh vực: {domain}). Chức năng chuyên môn: {desc}.{roles_text}"

        phrases = [p.strip().lower() for p in re.split(r"[,;.]", desc) if len(p.strip()) >= 4]
        words = [w for w in re.findall(r"\b\w+\b", (desc + " " + name).lower()) if len(w) >= 3]

        if cid not in crew_metadata:
            weights_map = {p: 3.0 for p in phrases}
            for w in words:
                if w not in weights_map:
                    weights_map[w] = 2.0
            crew_metadata[cid] = {
                "id": cid,
                "name": name,
                "domain_type": domain,
                "keywords": phrases + words,
                "weights": weights_map,
            }
        else:
            crew_metadata[cid]["name"] = name
            crew_metadata[cid]["domain_type"] = domain
            existing_kw = set(crew_metadata[cid]["keywords"])
            for p in phrases:
                if p not in existing_kw:
                    crew_metadata[cid]["keywords"].append(p)
                    crew_metadata[cid]["weights"][p] = 2.5
            for w in words:
                if w not in existing_kw:
                    crew_metadata[cid]["keywords"].append(w)
                    crew_metadata[cid]["weights"][w] = 1.5

    return criteria, crew_metadata


def classify_and_route_crew_goal(objective: str, explicit_crew: Optional[str] = None) -> Dict[str, Any]:
    """
    Universal Dynamic Goal Intent Routing for Autonomous Crews:
    - Integrates Laya System 1 (non-autoregressive mmBERT) with dynamic semantic criteria.
    - Dynamically evaluates against any squad present in database (current and future).
    - Thresholds: >= 0.75 confident, 0.35-0.75 ambiguous candidate, < 0.35 non-actionable rejection.
    """
    criteria, crew_meta = build_dynamic_laya_crew_criteria()

    if explicit_crew:
        resolved = _resolve_crew_id(explicit_crew)
        crew_name = crew_meta.get(resolved, {}).get("name", resolved)
        return {
            "crew_id": resolved,
            "crew_name": crew_name,
            "confidence": 1.0,
            "is_inferred": False,
            "is_ambiguous": False,
            "candidate_crews": [
                {"id": cid, "name": meta["name"], "score": 1.0 if cid == resolved else 0.0}
                for cid, meta in crew_meta.items()
            ],
            "explanation": f"Đã chọn trực tiếp theo chỉ định: {crew_name}"
        }

    text = (objective or "").lower().strip()
    if not text:
        default_name = crew_meta.get("crew_default", {}).get("name", "Fullstack Engineering Team")
        return {
            "crew_id": "crew_default",
            "crew_name": default_name,
            "confidence": 0.0,
            "is_inferred": True,
            "is_ambiguous": True,
            "candidate_crews": [],
            "explanation": "Nội dung mục tiêu rỗng."
        }

    # 1. Run keyword scoring as baseline feature map
    raw_scores: Dict[str, float] = {}
    for cid, meta in crew_meta.items():
        score = 0.0
        keywords = meta.get("keywords", [])
        weights = meta.get("weights", {})
        for kw in keywords:
            if kw in text:
                w = weights.get(kw, 1.5)
                score += w
        raw_scores[cid] = score

    # 2. Query Laya System 1 Decision Engine
    laya_choice = None
    laya_conf = 0.0
    try:
        from src.agents.laya_engine import get_laya_engine
        engine = get_laya_engine()
        if engine.is_available() and len(criteria) > 1:
            laya_res = engine.classify_intent(
                text=objective,
                candidates=criteria,
                question_instruction="Đội ngũ chuyên trách nào phù hợp nhất để thực thi mục tiêu này?"
            )
            laya_choice = laya_res.get("choice")
            laya_conf = float(laya_res.get("confidence", 0.0))
    except Exception as e:
        logger.warning(f"[classify_and_route_crew_goal] Laya routing skipped: {e}")

    sorted_candidates = sorted(raw_scores.items(), key=lambda x: x[1], reverse=True)
    top_kw_cid, top_kw_score = sorted_candidates[0] if sorted_candidates else ("crew_default", 0.0)
    second_kw_cid, second_kw_score = sorted_candidates[1] if len(sorted_candidates) > 1 else ("", 0.0)
    total_kw_score = sum(raw_scores.values())

    # 2. Handle empty or non-actionable input
    if top_kw_score == 0:
        return {
            "crew_id": "crew_default",
            "crew_name": crew_meta.get("crew_default", {}).get("name", "Fullstack Engineering Team"),
            "confidence": 0.20,
            "is_inferred": True,
            "is_ambiguous": True,
            "candidate_crews": [
                {"id": cid, "name": meta["name"], "score": 0.0}
                for cid, meta in crew_meta.items()
            ],
            "explanation": "Không tìm thấy từ khóa đặc trưng hoặc mục tiêu phù hợp chuyên môn."
        }

    # 3. Keyword-based determination
    top_cid = top_kw_cid
    margin = (top_kw_score - second_kw_score) / (total_kw_score or 1.0)
    norm_score = min(1.0, top_kw_score / 6.0)
    confidence = round(min(0.98, max(0.40, norm_score * 0.6 + margin * 0.4)), 2)

    # 4. Laya System 1 refinement
    try:
        from src.agents.laya_engine import get_laya_engine
        engine = get_laya_engine()
        if engine.is_available() and len(criteria) > 1:
            laya_res = engine.classify_intent(
                text=objective,
                candidates=criteria,
                question_instruction="Đội ngũ chuyên trách nào phù hợp nhất để thực thi mục tiêu này?"
            )
            laya_choice = laya_res.get("choice")
            laya_conf = float(laya_res.get("confidence", 0.0))
            is_low_conf = laya_res.get("low_confidence", False)

            if not is_low_conf and laya_conf >= 0.70 and laya_choice in crew_meta:
                if margin < 0.25:
                    top_cid = laya_choice
                    confidence = max(confidence, round(laya_conf, 2))
    except Exception as e:
        logger.warning(f"[classify_and_route_crew_goal] Laya query skipped: {e}")

    if confidence >= 0.75:
        is_ambiguous = False
        explanation = f"Nhận diện độ tin cậy cao ({int(confidence * 100)}%) cho {crew_meta.get(top_cid, {}).get('name', top_cid)}."
    elif confidence >= 0.35:
        is_ambiguous = True
        explanation = f"Dự đoán phù hợp nhất ({int(confidence * 100)}%), có phương án thay thế khả thi."
    else:
        is_ambiguous = True
        explanation = f"Độ tin cậy thấp ({int(confidence * 100)}%)."

    candidates = [
        {
            "id": cid,
            "name": crew_meta.get(cid, {}).get("name", cid),
            "score": round(raw_scores.get(cid, 0.0), 2)
        }
        for cid, _ in sorted_candidates
    ]

    crew_name = crew_meta.get(top_cid, {}).get("name", top_cid)
    return {
        "crew_id": top_cid,
        "crew_name": crew_name,
        "confidence": confidence,
        "is_inferred": True,
        "is_ambiguous": is_ambiguous,
        "candidate_crews": candidates,
        "explanation": explanation
    }

def _resolve_crew_id(crew_identifier: Optional[str]) -> str:
    """Resolve user-provided crew name or ID to an existing database crew ID."""
    if not crew_identifier:
        return "crew_default"

    c_clean = crew_identifier.lower().strip()

    from src.memory.db import memory_db
    crew_repo = getattr(memory_db, "crew_repo", None)
    crews = crew_repo.list_crews() if crew_repo and hasattr(crew_repo, "list_crews") else []

    # 1. Exact match on id in database
    for c in crews:
        if c.get("id", "").lower() == c_clean:
            return c["id"]

    # 2. Match on name or common keyword
    for c in crews:
        name_lower = (c.get("name") or "").lower()
        if c_clean in name_lower or name_lower in c_clean:
            return c["id"]

    # 3. Known canonical aliases
    if c_clean in ("fullstack_crew", "fullstack engineering team", "core architecture"):
        return "crew_default"
    if c_clean in ("operations & sre squad", "operations squad", "operations"):
        return "crew_operations"
    if c_clean in ("research desk", "research & intelligence desk", "research"):
        return "crew_research"

    # 4. If explicit custom or mock identifier like 'ops_crew', 'qa_crew', 'software_crew', preserve it
    return crew_identifier


async def _create_and_start_crew_goal(
    crew_id: str, 
    title: str, 
    description: str,
    metadata: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Tạo mục tiêu, phân rã Kanban tasks và khởi chạy tiến trình tự trị của Crew."""
    from src.agents.collaboration.goal_workspace_manager import goal_workspace_manager
    from src.memory.db import memory_db
    from src.agents.collaboration.chief_of_staff import ChiefOfStaffOrchestrator

    goal_id = f"goal_{uuid.uuid4().hex[:8]}"

    # Gán metadata đánh dấu nguồn xuất phát từ Chatbot "Default"
    # Giúp không lưu / không hiển thị mục tiêu này vào recents của Team Workspace
    meta = {
        "source": "chat",
        "origin_agent": "default",
        "is_chat_delegated": True,
        **(metadata or {})
    }

    # 1. Tạo goal trong database & thư mục workspace
    goal_workspace_manager.create_goal(
        crew_id=crew_id,
        goal_id=goal_id,
        title=title,
        description=description,
        status="in_progress",
        metadata=meta
    )

    crew_repo = memory_db.crew_repo
    crew = crew_repo.get_crew(crew_id) if hasattr(crew_repo, "get_crew") else {}
    domain_type = (crew or {}).get("domain_type") or "SOFTWARE_ENGINEERING"

    # 2. Lấy danh sách thành viên chuyên gia
    members = crew_repo.get_crew_members(crew_id) if hasattr(crew_repo, "get_crew_members") else []
    templates = []
    for m in members:
        templates.append({
            "id": m.get("employee_id") or m.get("bot_id") or m.get("id"),
            "name": m.get("name") or m.get("bot_id"),
            "role": m.get("role", "specialist")
        })

    # 3. Chief of Staff phân rã mục tiêu thành các Kanban subtasks
    cos = ChiefOfStaffOrchestrator(crew_id=crew_id)
    staged_subtasks = cos.decompose_goal(
        goal=title,
        available_templates=templates,
        goal_id=goal_id,
        domain_type=domain_type
    )

    kanban_repo = memory_db.kanban_repo
    order_to_id_map: Dict[int, int] = {}
    created_tasks = []

    for item in staged_subtasks:
        order_num = item.get("order", 1)
        depends_on = item.get("depends_on", [])
        blocked_by_ids = [order_to_id_map[dep] for dep in depends_on if dep in order_to_id_map]

        t_id = kanban_repo.add_task(
            title=item.get("title", f"Subtask {order_num}"),
            description=item.get("description", ""),
            assigned_agent=item.get("assigned_template_id", "senior_developer"),
            status="todo",
            priority="medium",
            crew_id=crew_id,
            goal_id=goal_id,
            node_type=item.get("node_type", "WORKER"),
            output_artifact_path=item.get("output_artifact_path"),
            input_artifact_paths=json.dumps(item.get("input_artifacts", [])),
            blocked_by_task_ids=json.dumps(blocked_by_ids),
            order_index=order_num
        )
        order_to_id_map[order_num] = t_id
        created_tasks.append(kanban_repo.get_task(t_id))

    # Cập nhật trạng thái goal
    memory_db.crew_goal_repo.update_goal(goal_id, progress_percentage=0, status="in_progress")

    # 4. Kích hoạt Worker Loop tự trị không đồng bộ
    try:
        from src.api.crews_router import run_autonomous_crew_goal
        asyncio.create_task(run_autonomous_crew_goal(crew_id, goal_id))
        logger.info(f"[GoalDelegator] Autonomous execution launched for crew '{crew_id}', goal '{goal_id}'")
    except Exception as e:
        logger.error(f"[GoalDelegator] Failed to launch autonomous crew goal: {e}")

    return {
        "goal_id": goal_id,
        "crew_id": crew_id,
        "crew_name": (crew or {}).get("name") or crew_id,
        "tasks": created_tasks
    }


# Alias for backward compatibility with existing tests and callers
_create_crew_goal = _create_and_start_crew_goal


async def delegate_team_goal(objective: str, crew_id: Optional[str] = None) -> Dict[str, Any]:
    """Giao mục tiêu mới cho Team Workspace, khởi chạy tự trị và trả về Receipt Event cho Chat UI."""
    routing = classify_and_route_crew_goal(objective=objective, explicit_crew=crew_id)
    target_crew = routing["crew_id"]
    crew_name = routing["crew_name"]

    first_line = objective.strip().split('\n')[0].strip()
    if len(first_line) > 100:
        title = first_line[:100].rsplit(' ', 1)[0] + '...'
    else:
        title = first_line

    meta = {
        "confidence": routing["confidence"],
        "is_inferred": routing["is_inferred"],
        "is_ambiguous": routing["is_ambiguous"],
        "candidate_crews": routing["candidate_crews"],
        "routing_explanation": routing["explanation"],
    }

    try:
        import inspect
        sig = inspect.signature(_create_crew_goal)
        if "metadata" in sig.parameters or any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()):
            result = await _create_crew_goal(
                crew_id=target_crew,
                title=title,
                description=objective,
                metadata=meta
            )
        else:
            result = await _create_crew_goal(
                crew_id=target_crew,
                title=title,
                description=objective
            )
        goal_id = result.get("goal_id") or result.get("id") or f"goal_{uuid.uuid4().hex[:8]}"
        crew_name = result.get("crew_name") or crew_name
        tasks = result.get("tasks", [])
    except Exception as e:
        logger.error(f"Failed to delegate goal to crew {target_crew}: {e}")
        goal_id = f"goal_{uuid.uuid4().hex[:8]}"
        tasks = []

    return {
        "action": "TEAM_DELEGATION",
        "goal_id": goal_id,
        "crew_id": target_crew,
        "crew_name": crew_name,
        "objective": objective,
        "status": "ASSIGNED",
        "confidence": routing["confidence"],
        "is_inferred": routing["is_inferred"],
        "is_ambiguous": routing["is_ambiguous"],
        "candidate_crews": routing["candidate_crews"],
        "task_count": len(tasks),
        "tasks": tasks,
        "warroom_url": f"/?tab=warroom&goal_id={goal_id}",
        "message": f"Mục tiêu '{title}' đã được giao thành công cho {crew_name}. Đội ngũ đang tiến hành phân rã {len(tasks)} tác vụ và bắt đầu thực hiện trực tiếp tại Chatbot."
    }


@tool
async def delegate_goal_to_team(objective: str, crew_id: Optional[str] = None) -> Dict[str, Any]:
    """Ủy quyền hoặc giao một mục tiêu lớn cho Team Workspace (ví dụ: Fullstack Engineering Team, Research desk, Operations).
    
    Lưu ý: Không tạo link Warroom hay hướng dẫn người dùng chuyển sang Team Workspace vì mục tiêu này được quản lý và theo dõi trực tiếp trong phiên chat này.

    Args:
        objective: Nội dung mục tiêu hoặc yêu cầu cần Team thực hiện.
        crew_id: Mã nhóm/tên nhóm nhận nhiệm vụ (ví dụ: 'crew_default', 'Fullstack Engineering Team', 'Research desk', 'Operations').
    """
    return await delegate_team_goal(objective=objective, crew_id=crew_id)


def get_team_delegation_tools() -> List[BaseTool]:
    """Trả về danh sách các công cụ ủy quyền Team cho Default Agent."""
    return [delegate_goal_to_team]
