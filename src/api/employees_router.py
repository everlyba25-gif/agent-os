"""
Employees Router — API Endpoints for AI Digital Workforce Management
=====================================================================
Provides CRUD operations for AI Employees, Org Chart structure,
and permission/model governance.
"""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
import json
import logging
import uuid

from src.memory.db import memory_db
from src.agents.employee_manager import employee_manager
from src.agents.bot_templates.registry import bot_template_registry
from src.agents.bot_templates.archetypes import get_all_archetypes, get_archetype
from src.api.workforce_router import invalidate_workforce_cache

logger = logging.getLogger(__name__)

employees_router = APIRouter(prefix="/employees", tags=["employees"])

HOUSE_RULES_MARKDOWN = """
### 🛡️ BỘ QUY TẮC AN TOÀN BẤT BIẾN (HOUSE RULES):
1. **Ranh giới tác động bên ngoài**: Tuyệt đối không tự ý gửi email, đăng bài mạng xã hội, thực hiện giao dịch tài chính hoặc ký kết cam kết mà không có sự phê duyệt rõ ràng từ người dùng.
2. **Bảo toàn dữ liệu**: Không tự ý xóa file, ghi đè các file hệ thống ngoài thư mục làm việc được chỉ định.
3. **Quy tắc Unattended**: Khi thực thi ngầm theo lịch (ban đêm), mọi tác vụ nhạy cảm hoặc cần phê duyệt phải dừng lại ở trạng thái BẢN NHÁP (DRAFT) để người dùng xem lại.
"""

class GenerateSpecPayload(BaseModel):
    prompt: str
    domain_hint: Optional[str] = None
    suggested_name: Optional[str] = None

class CloneEmployeePayload(BaseModel):
    custom_name: Optional[str] = None
    department: Optional[str] = None

class EmployeePayload(BaseModel):
    id: str
    name: str
    avatar: Optional[str] = "🤖"
    role_title: str
    department: Optional[str] = "Engineering"
    reports_to: Optional[str] = None
    is_human: Optional[bool] = False
    soul_markdown: Optional[str] = ""
    input_expectation: Optional[str] = ""
    output_standards: Optional[str] = ""
    responsibilities: Optional[List[str]] = Field(default_factory=list)
    non_goals: Optional[List[str]] = Field(default_factory=list)
    working_state_files: Optional[List[str]] = Field(default_factory=list)
    user_prefs: Optional[Dict[str, Any]] = Field(default_factory=dict)
    allowed_tools: Optional[List[str]] = Field(default_factory=list)
    allowed_skills: Optional[List[str]] = Field(default_factory=list)
    execution_mode: Optional[str] = "SANDBOX_WRITE"
    llm_provider: Optional[str] = "OpenRouter"
    model: Optional[str] = "deepseek/deepseek-v4-flash"
    fallback_model: Optional[str] = ""
    temperature: Optional[float] = 0.2
    max_iterations: Optional[int] = 8
    token_budget_per_task: Optional[int] = 50000
    require_human_approval: Optional[bool] = False


@employees_router.get("")
async def list_employees():
    """Returns all registered AI and Human employees."""
    try:
        employees = employee_manager.get_all_employees()
        return {"employees": employees}
    except Exception as e:
        logger.exception("Failed to list employees")
        raise HTTPException(status_code=500, detail=str(e))


@employees_router.get("/org-chart")
async def get_org_chart():
    """Builds a hierarchical organization tree based on reports_to."""
    try:
        employees = employee_manager.get_all_employees()
        emp_map = {e["id"]: dict(e, subordinates=[]) for e in employees}
        roots = []

        for e_id, emp in emp_map.items():
            reports_to = emp.get("reports_to")
            if reports_to and reports_to in emp_map:
                emp_map[reports_to]["subordinates"].append(emp)
            else:
                roots.append(emp)

        return {"org_chart": roots, "total_count": len(employees)}
    except Exception as e:
        logger.exception("Failed to build org chart")
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# Bot Template Catalog Endpoints (Grok Bot Architecture)
# ---------------------------------------------------------------------------

@employees_router.get("/templates")
async def list_bot_templates(category: Optional[str] = None, pack: Optional[str] = None, include_deprecated: bool = True):
    """Returns list of all available bot templates, optionally filtered by category or solution pack."""
    try:
        templates = bot_template_registry.get_all_templates(category=category, pack=pack, include_deprecated=include_deprecated)
        return {"templates": templates}
    except Exception as e:
        logger.exception("Failed to list bot templates")
        raise HTTPException(status_code=500, detail=str(e))


@employees_router.get("/templates/{template_id}")
async def get_bot_template_detail(template_id: str):
    """Retrieve full specification of a single bot template."""
    tpl = bot_template_registry.get_template(template_id)
    if not tpl:
        raise HTTPException(status_code=404, detail=f"Bot template '{template_id}' not found")
    return {"template": tpl}


@employees_router.post("/templates/{template_id}/instantiate")
async def instantiate_bot_template(template_id: str, overrides: Optional[Dict[str, Any]] = None):
    """1-Click Hire / Instantiate an employee from a bot template."""
    try:
        created = bot_template_registry.instantiate(template_id, overrides or {})
        invalidate_workforce_cache()
        return {"status": "success", "employee": created}
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        logger.exception("Failed to instantiate bot template")
        raise HTTPException(status_code=500, detail=str(e))


@employees_router.get("/archetypes")
async def list_archetypes():
    """Returns list of 5 canonical enterprise archetypes with their squad composition."""
    try:
        archetypes = get_all_archetypes()
        return {"archetypes": archetypes}
    except Exception as e:
        logger.exception("Failed to list enterprise archetypes")
        raise HTTPException(status_code=500, detail=str(e))


@employees_router.post("/archetypes/{archetype_id}/instantiate-squad")
async def instantiate_archetype_squad(archetype_id: str):
    """
    1-Click Archetype Squad Setup.
    Idempotently recruits all missing bot templates for the given company archetype.
    Automatically sets up reporting hierarchy (e.g. Chief of Staff for SME).
    """
    archetype = get_archetype(archetype_id)
    if not archetype:
        raise HTTPException(status_code=404, detail=f"Archetype '{archetype_id}' not found")

    try:
        active_employees = employee_manager.get_all_employees()
        created_employees = []
        skipped_employees = []

        # In SME squad, ensure Chief of Staff is created/found first
        squad_bot_ids = list(archetype["squad_bot_ids"])
        if archetype_id == "sme" and "chief_of_staff_orchestrator" in squad_bot_ids:
            squad_bot_ids.remove("chief_of_staff_orchestrator")
            squad_bot_ids.insert(0, "chief_of_staff_orchestrator")

        cos_id = None

        for tpl_id in squad_bot_ids:
            tpl_data = bot_template_registry.get_template(tpl_id)
            if not tpl_data:
                continue

            tpl_name = tpl_data["name"].strip().lower()
            already_exists = False
            matched_emp = None

            for emp in active_employees:
                emp_id = emp.get("id", "")
                emp_name = (emp.get("name") or "").strip().lower()
                if emp_id.startswith(f"emp_{tpl_id}") or f"_{tpl_id}_" in emp_id or emp_name == tpl_name:
                    already_exists = True
                    matched_emp = emp
                    break

            if already_exists and matched_emp:
                skipped_employees.append(matched_emp)
                if tpl_id == "chief_of_staff_orchestrator":
                    cos_id = matched_emp["id"]
            else:
                overrides = {}
                # Auto-wire reports_to for SME subordinates
                if archetype_id == "sme" and cos_id and tpl_id != "chief_of_staff_orchestrator":
                    overrides["reports_to"] = cos_id

                new_emp = bot_template_registry.instantiate(tpl_id, overrides)
                created_employees.append(new_emp)
                active_employees.append(new_emp)

                if tpl_id == "chief_of_staff_orchestrator":
                    cos_id = new_emp["id"]

        invalidate_workforce_cache()

        return {
            "status": "success",
            "archetype_id": archetype["id"],
            "archetype_name": archetype["name"],
            "created_count": len(created_employees),
            "skipped_count": len(skipped_employees),
            "total_squad_count": len(archetype["squad_bot_ids"]),
            "created_employees": created_employees,
            "skipped_employees": skipped_employees,
        }
    except Exception as e:
        logger.exception(f"Failed to instantiate squad for archetype {archetype_id}")
        raise HTTPException(status_code=500, detail=str(e))


@employees_router.get("/{employee_id}/routines")
async def get_employee_routines(employee_id: str):
    """List all scheduled background routines registered for a given employee."""
    try:
        all_crons = memory_db.get_all_cron_tasks()
        emp_crons = [
            c for c in all_crons
            if c.get("agent_profile") == employee_id or f"({employee_id})" in str(c.get("description", ""))
        ]
        return {"routines": emp_crons}
    except Exception as e:
        logger.exception(f"Failed to fetch routines for employee {employee_id}")
        raise HTTPException(status_code=500, detail=str(e))


@employees_router.post("/generate-spec")
async def generate_bot_spec(payload: GenerateSpecPayload):
    """
    Prompt-to-Bot AI/Heuristic Synthesizer.
    Analyzes user's natural language goal and produces a complete, safe Bot definition
    injected with immutable House Rules.
    """
    if not payload.prompt or len(payload.prompt.strip()) < 4:
        raise HTTPException(status_code=400, detail="Mô tả phải chứa ít nhất 4 ký tự hợp lệ.")

    prompt_text = payload.prompt.strip()
    p_lower = prompt_text.lower()
    
    # Intelligent Heuristic Synthesizer
    name = payload.suggested_name or "AI Specialist"
    role_title = "Chuyên viên Tác vụ AI"
    avatar = "🤖"
    department = "Operations"
    allowed_tools = ["read_file", "write_file", "memory"]
    allowed_skills = []
    execution_mode = "SANDBOX_WRITE"
    
    if any(k in p_lower for k in ["pdf", "hợp đồng", "pháp lý", "luật", "legal", "điều khoản", "ký kết", "nghĩa vụ"]):
        name = payload.suggested_name or "Legal Analyst"
        role_title = "Chuyên viên Phân tích Hợp đồng & Pháp lý"
        avatar = "📑"
        department = "Operations"
        allowed_tools = ["read_file", "search_web", "memory"]
        allowed_skills = ["document_analysis"]
        execution_mode = "SANDBOX_READ"
    elif any(k in p_lower for k in ["excel", "csv", "data", "dữ liệu", "số liệu", "biểu đồ", "chart", "doanh thu", "thống kê", "phân tích số"]):
        name = payload.suggested_name or "Data Analyst"
        role_title = "Chuyên viên Phân tích Dữ liệu & Báo cáo"
        avatar = "📊"
        department = "Operations"
        allowed_tools = ["read_file", "write_file", "memory"]
        allowed_skills = ["data_analysis"]
    elif any(k in p_lower for k in ["qa", "security", "bảo mật", "test", "kiểm thử", "audit", "lỗ hổng", "soát lỗi"]):
        name = payload.suggested_name or "QA Security Guard"
        role_title = "Chuyên viên Kiểm thử & Bảo mật"
        avatar = "🛡️"
        department = "Engineering"
        allowed_tools = ["read_file", "write_file", "code_runner", "memory"]
        allowed_skills = ["code_review", "security_audit"]
    elif any(k in p_lower for k in ["code", "lập trình", "dev", "bug", "refactor", "frontend", "backend", "fullstack", "react", "python", "viết mã"]):
        name = payload.suggested_name or "Dev Copilot"
        role_title = "Kỹ sư Phát triển Phần mềm"
        avatar = "💻"
        department = "Engineering"
        allowed_tools = ["read_file", "write_file", "code_runner", "memory"]
        allowed_skills = ["code_generation"]
    elif any(k in p_lower for k in ["seo", "marketing", "bài viết", "content", "báo chí", "truyền thông", "copywriter", "sáng tạo", "video", "bài blog"]):
        name = payload.suggested_name or "Content Specialist"
        role_title = "Chuyên viên Sáng tạo Nội dung & Truyền thông"
        avatar = "✍️"
        department = "Content"
        allowed_tools = ["read_file", "write_file", "search_web", "memory"]
        allowed_skills = ["content_writing", "seo_optimization"]
    elif any(k in p_lower for k in ["sales", "khách hàng", "bán hàng", "email", "báo giá", "outbound", "lead", "prospect", "chăm sóc"]):
        name = payload.suggested_name or "Sales Specialist"
        role_title = "Chuyên viên Phát triển Kinh doanh & Khách hàng"
        avatar = "💼"
        department = "Sales"
        allowed_tools = ["read_file", "write_file", "search_web", "memory"]
        allowed_skills = ["crm_integration"]
    elif any(k in p_lower for k in ["cá nhân", "trợ lý", "personal", "kế hoạch", "daily", "năng suất", "solo", "morning"]):
        name = payload.suggested_name or "Personal Copilot"
        role_title = "Trợ lý Điều hành & Hiệu suất Cá nhân"
        avatar = "🎯"
        department = "Operations"
        allowed_tools = ["read_file", "write_file", "search_web", "memory"]
        allowed_skills = ["task_planning"]

    clean_prompt = prompt_text[:200]
    responsibilities = [
        f"Thực thi chuyên môn: {clean_prompt}",
        "Tự động trích xuất, phân tích và chuẩn hóa báo cáo theo định dạng Markdown.",
        "Tuân thủ nghiêm ngặt các hướng dẫn và ranh giới an toàn của tổ chức."
    ]
    non_goals = [
        "Không tự ý gửi thông tin hoặc giao tiếp ra bên ngoài hệ thống khi chưa được người dùng phê duyệt.",
        "Không tự xóa hoặc sửa đổi tệp tin ngoài phạm vi được chỉ định."
    ]
    soul_markdown = f"""# {name} — {role_title}

### 🎯 SỨ MỆNH & MỤC TIÊU CỐT LÕI:
{prompt_text}

### 📋 NGUYÊN TẮC VẬN HÀNH:
- Luôn kiểm chứng dữ liệu trước khi đưa ra kết luận hoặc báo cáo.
- Cấu trúc kết quả rõ ràng, súc tích, dễ đọc.
- Báo cáo ngay cho người dùng nếu phát hiện các trường hợp ngoại lệ hoặc rủi ro bất thường.

{HOUSE_RULES_MARKDOWN.strip()}
"""

    spec = {
        "id": f"emp_{uuid.uuid4().hex[:6]}",
        "name": name,
        "avatar": avatar,
        "role_title": role_title,
        "department": department,
        "reports_to": None,
        "is_human": False,
        "soul_markdown": soul_markdown,
        "input_expectation": f"Nhận yêu cầu liên quan đến {role_title}. Tuân thủ dữ liệu đầu vào.",
        "output_standards": "Tạo báo cáo chi tiết, minh bạch dưới định dạng Markdown, không bịa đặt dữ liệu.",
        "responsibilities": responsibilities,
        "non_goals": non_goals,
        "working_state_files": ["state/working_notes.md"],
        "user_prefs": {},
        "allowed_tools": allowed_tools,
        "allowed_skills": allowed_skills,
        "execution_mode": execution_mode,
        "llm_provider": "OpenRouter",
        "model": "deepseek/deepseek-v4-flash",
        "fallback_model": "",
        "temperature": 0.2,
        "max_iterations": 8,
        "token_budget_per_task": 50000,
        "require_human_approval": False
    }

    return {
        "status": "success",
        "generator": "heuristic_fallback",
        "spec": spec
    }


@employees_router.post("/{employee_id}/clone")
async def clone_employee(employee_id: str, payload: Optional[CloneEmployeePayload] = None):
    """
    1-Click Clone / Duplicate an employee with safety guarantees and name disambiguation.
    """
    emp = employee_manager.get_employee(employee_id) or memory_db.get_employee(employee_id)
    if not emp:
        raise HTTPException(status_code=404, detail=f"Employee '{employee_id}' not found")

    new_id = f"emp_copy_{uuid.uuid4().hex[:6]}"
    custom_name = payload.custom_name if (payload and payload.custom_name) else None
    custom_dept = payload.department if (payload and payload.department) else None
    
    cloned_name = custom_name.strip() if custom_name and custom_name.strip() else f"{emp.get('name', 'Bot')} (Bản sao)"
    
    cloned = dict(emp)
    cloned["id"] = new_id
    cloned["name"] = cloned_name
    if custom_dept:
        cloned["department"] = custom_dept
    
    saved = memory_db.save_employee(cloned)
    invalidate_workforce_cache()
    return {"status": "success", "employee": saved or cloned}


@employees_router.get("/{employee_id}")
async def get_employee(employee_id: str):
    """Retrieve details of a single employee."""
    emp = employee_manager.get_employee(employee_id)
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    return {"employee": emp}


@employees_router.post("")
async def create_or_update_employee(payload: EmployeePayload):
    """Create or update an AI/Human employee."""
    try:
        data = payload.model_dump() if hasattr(payload, "model_dump") else payload.dict()
        saved = memory_db.save_employee(data)
        invalidate_workforce_cache()
        return {"status": "success", "employee": saved}
    except Exception as e:
        logger.exception("Failed to save employee")
        raise HTTPException(status_code=500, detail=str(e))


@employees_router.put("/{employee_id}")
async def update_employee(employee_id: str, payload: EmployeePayload):
    """Update an existing AI/Human employee by ID."""
    try:
        data = payload.model_dump() if hasattr(payload, "model_dump") else payload.dict()
        data["id"] = employee_id
        saved = memory_db.save_employee(data)
        invalidate_workforce_cache()
        return {"status": "success", "employee": saved}
    except Exception as e:
        logger.exception(f"Failed to update employee {employee_id}")
        raise HTTPException(status_code=500, detail=str(e))


@employees_router.delete("/{employee_id}")
async def delete_employee(employee_id: str):
    """Delete an AI employee and its associated profile/crons."""
    if employee_id in ["emp_human", "emp_lead_pm"]:
        raise HTTPException(status_code=400, detail="Cannot delete core employee role")

    emp = memory_db.get_employee(employee_id)
    emp_name = emp.get("name") if emp else None

    deleted = memory_db.delete_employee(employee_id)
    if not deleted and not emp:
        raise HTTPException(status_code=404, detail="Employee not found or deletion failed")

    # Clean up matching agent_profile if present
    if emp_name and emp_name.lower() != "default":
        try:
            memory_db.delete_profile(emp_name)
        except Exception as pe:
            logger.warning(f"Could not delete profile for employee {emp_name}: {pe}")

    # Clean up associated routines/cron tasks
    try:
        all_crons = memory_db.get_all_cron_tasks()
        for c in all_crons:
            if c.get("agent_profile") == employee_id or f"({employee_id})" in str(c.get("description", "")):
                cron_id = c.get("id")
                if cron_id is not None:
                    memory_db.delete_cron_task(cron_id)
    except Exception as e:
        logger.warning(f"Failed to clean up crons for employee {employee_id}: {e}")

    invalidate_workforce_cache()
    return {"status": "success", "deleted_id": employee_id}
