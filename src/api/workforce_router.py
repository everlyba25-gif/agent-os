import re
import uuid
import logging
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from src.memory.db import memory_db
from src.api.chat import clear_prompt_cache

logger = logging.getLogger("workforce_router")

workforce_router = APIRouter(prefix="/workforce", tags=["Workforce"])


class AgentEntitySchema(BaseModel):
    id: str
    name: str
    avatar: str = "🤖"
    color: str = "#388bfd"
    role_title: str = "Specialist"
    department: str = "Engineering"
    reports_to: Optional[str] = None
    is_human: bool = False
    llm_provider: str = "Default"
    model: str = "default"
    fallback_model: Optional[str] = None
    fallback_provider: Optional[str] = ""
    fallback_base_url: Optional[str] = ""
    fallback_api_key: Optional[str] = ""
    temperature: float = 0.7
    soul_markdown: str = ""
    max_iterations: int = 15
    llm_timeout: int = 15
    auto_resume: bool = False
    max_auto_resumes: int = 3
    is_chat_enabled: bool = True
    api_key: Optional[str] = ""
    base_url: Optional[str] = ""
    allowed_tools: List[str] = Field(default_factory=list)
    allowed_skills: List[str] = Field(default_factory=list)
    require_human_approval: bool = False
    is_active: bool = False


class AgentCreatePayload(BaseModel):
    name: str
    avatar: Optional[str] = "🤖"
    color: Optional[str] = "#388bfd"
    role_title: Optional[str] = "Specialist"
    department: Optional[str] = "Engineering"
    reports_to: Optional[str] = None
    llm_provider: Optional[str] = "Default"
    model: Optional[str] = "default"
    fallback_model: Optional[str] = None
    fallback_provider: Optional[str] = ""
    fallback_base_url: Optional[str] = ""
    fallback_api_key: Optional[str] = ""
    temperature: Optional[float] = 0.7
    soul_markdown: Optional[str] = ""
    llm_timeout: Optional[int] = 15
    max_iterations: Optional[int] = 15
    auto_resume: Optional[bool] = False
    max_auto_resumes: Optional[int] = 3
    is_chat_enabled: Optional[bool] = True
    api_key: Optional[str] = ""
    base_url: Optional[str] = ""
    allowed_tools: Optional[List[str]] = Field(default_factory=list)
    allowed_skills: Optional[List[str]] = Field(default_factory=list)
    require_human_approval: Optional[bool] = False


class AgentUpdatePayload(BaseModel):
    name: Optional[str] = None
    avatar: Optional[str] = None
    color: Optional[str] = None
    role_title: Optional[str] = None
    department: Optional[str] = None
    reports_to: Optional[str] = None
    llm_provider: Optional[str] = None
    model: Optional[str] = None
    fallback_model: Optional[str] = None
    fallback_provider: Optional[str] = None
    fallback_base_url: Optional[str] = None
    fallback_api_key: Optional[str] = None
    temperature: Optional[float] = None
    soul_markdown: Optional[str] = None
    llm_timeout: Optional[int] = None
    max_iterations: Optional[int] = None
    auto_resume: Optional[bool] = None
    max_auto_resumes: Optional[int] = None
    is_chat_enabled: Optional[bool] = None
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    allowed_tools: Optional[List[str]] = None
    allowed_skills: Optional[List[str]] = None
    require_human_approval: Optional[bool] = None


class ToggleChatPayload(BaseModel):
    enabled: bool


def _convert_row_to_agent_entity(profile: Dict[str, Any], employee: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    emp = employee or {}
    agent_id = str(emp.get("id") or profile.get("name") or uuid.uuid4())
    name = profile.get("name") or emp.get("name") or "Agent"

    tools = emp.get("allowed_tools")
    if isinstance(tools, str):
        try:
            import json
            tools = json.loads(tools)
        except Exception:
            tools = []
    elif not isinstance(tools, list):
        tools = ["web_search", "read_file", "write_file", "memory"]

    skills = emp.get("allowed_skills")
    if isinstance(skills, str):
        try:
            import json
            skills = json.loads(skills)
        except Exception:
            skills = []
    elif not isinstance(skills, list):
        skills = []

    # Parse auto_resume: sqlite may store 1/0 or boolean
    auto_res = profile.get("auto_resume")
    if auto_res is None:
        auto_res = emp.get("auto_resume", False)
    auto_resume_bool = bool(auto_res) if auto_res is not None else False

    # Parse is_chat_enabled
    chat_en = profile.get("is_chat_enabled")
    if chat_en is None and emp:
        chat_en = emp.get("is_chat_enabled")
    if chat_en is None:
        chat_en = 1 if name.lower() in ("default", "book-writer", "coder", "researcher") else 0
    is_chat_bool = bool(chat_en != 0 and chat_en is not False)

    return {
        "id": agent_id,
        "name": name,
        "avatar": emp.get("avatar") or "🤖",
        "color": profile.get("color") or "#388bfd",
        "role_title": emp.get("role_title") or "Specialist",
        "department": emp.get("department") or "Engineering",
        "reports_to": emp.get("reports_to"),
        "is_human": bool(emp.get("is_human", False)),
        "llm_provider": profile.get("provider") or emp.get("llm_provider") or "Default",
        "model": profile.get("model") or emp.get("model") or "default",
        "fallback_model": emp.get("fallback_model") or profile.get("fallback_model") or "",
        "fallback_provider": emp.get("fallback_provider") or profile.get("fallback_provider") or "",
        "fallback_base_url": emp.get("fallback_base_url") or profile.get("fallback_base_url") or "",
        "fallback_api_key": emp.get("fallback_api_key") or profile.get("fallback_api_key") or "",
        "temperature": float(emp.get("temperature", 0.7)),
        "soul_markdown": profile.get("soul_content") or emp.get("soul_markdown") or "",
        "llm_timeout": int(profile.get("llm_timeout") or 15),
        "max_iterations": int(profile.get("max_iterations") or emp.get("max_iterations") or 15),
        "auto_resume": auto_resume_bool,
        "max_auto_resumes": int(profile.get("max_auto_resumes") if profile.get("max_auto_resumes") is not None else (emp.get("max_auto_resumes") or 3)),
        "is_chat_enabled": is_chat_bool,
        "api_key": profile.get("api_key") or emp.get("api_key") or "",
        "base_url": profile.get("base_url") or emp.get("base_url") or "",
        "allowed_tools": tools,
        "allowed_skills": skills,
        "require_human_approval": bool(emp.get("require_human_approval", False)),
        "is_active": bool(profile.get("is_active", 0) == 1),
    }


def _find_agent_and_profile(agent_id: str):
    emp = None
    try:
        emp = memory_db.get_employee(agent_id)
        if not emp:
            all_emps = memory_db.get_employees()
            for e in all_emps:
                if e.get("name", "").lower() == agent_id.lower() or str(e.get("id")) == str(agent_id):
                    emp = e
                    break
    except Exception as _exc:
        logger.debug(f"Suppressed exception in workforce_router.py: {_exc}")

    target_name = emp.get("name") if emp else agent_id
    profiles = memory_db.get_profiles(include_tests=True)
    target_profile = None
    for p in profiles:
        if p["name"].lower() == target_name.lower() or str(p.get("id")) == str(agent_id):
            target_profile = p
            break

    return emp, target_profile, target_name


import time

_cached_agents_payload = None
_cached_agents_timestamp = 0.0

def invalidate_workforce_cache():
    global _cached_agents_payload, _cached_agents_timestamp
    _cached_agents_payload = None
    _cached_agents_timestamp = 0.0


@workforce_router.get("/agents")
async def list_workforce_agents():
    global _cached_agents_payload, _cached_agents_timestamp
    now = time.time()
    if _cached_agents_payload is not None and (now - _cached_agents_timestamp) < 5.0:
        return _cached_agents_payload

    profiles = memory_db.get_profiles(include_tests=True)
    employees = []
    try:
        employees = memory_db.get_employees()
    except Exception as e:
        logger.warning(f"Error fetching employees: {e}")
        employees = []

    emp_map = {e.get("name"): e for e in employees if isinstance(e, dict) and e.get("name")}

    agents = []
    seen_names = set()
    for p in profiles:
        p_name = p.get("name")
        seen_names.add(p_name)
        emp_match = emp_map.get(p_name)
        agents.append(_convert_row_to_agent_entity(p, emp_match))

    for e in employees:
        e_name = e.get("name")
        if e_name and e_name not in seen_names:
            fake_profile = {
                "name": e_name,
                "provider": e.get("llm_provider", "Default"),
                "model": e.get("model", "default"),
                "soul_content": e.get("soul_markdown", ""),
                "color": "#388bfd",
                "is_active": 0,
                "is_chat_enabled": e.get("is_chat_enabled", 0),
                "fallback_model": e.get("fallback_model", ""),
                "fallback_provider": e.get("fallback_provider", ""),
                "fallback_base_url": e.get("fallback_base_url", ""),
                "fallback_api_key": e.get("fallback_api_key", ""),
            }
            agents.append(_convert_row_to_agent_entity(fake_profile, e))
            seen_names.add(e_name)

    res = {"agents": agents}
    _cached_agents_payload = res
    _cached_agents_timestamp = now
    return res


@workforce_router.get("/system-llm-config")
async def get_system_llm_config():
    from src.api.settings_router import get_default_llm
    return await get_default_llm()


@workforce_router.get("/agents/{agent_id}")
async def get_workforce_agent(agent_id: str):
    res = await list_workforce_agents()
    for ag in res.get("agents", []):
        if ag.get("id") == agent_id or ag.get("name") == agent_id:
            return ag
    raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found.")


@workforce_router.post("/agents")
async def create_workforce_agent(payload: AgentCreatePayload):
    slug_name = payload.name.strip()
    if not re.match(r"^[a-zA-Z0-9_\-\s]+$", slug_name):
        raise HTTPException(status_code=400, detail="Tên Agent không hợp lệ.")

    # 1. Create in agent_profiles
    existing_profiles = memory_db.get_profiles(include_tests=True)
    if any(p["name"].lower() == slug_name.lower() for p in existing_profiles):
        raise HTTPException(status_code=400, detail=f"Agent '{slug_name}' đã tồn tại.")

    memory_db.create_profile(
        name=slug_name,
        provider=payload.llm_provider or "Default",
        model=payload.model or "default",
        soul_content=payload.soul_markdown or "",
        color=payload.color or "#388bfd",
        api_key=payload.api_key or "",
        base_url=payload.base_url or "",
        llm_timeout=payload.llm_timeout or 15,
        max_iterations=payload.max_iterations or 15,
        auto_resume=payload.auto_resume if payload.auto_resume is not None else False,
        max_auto_resumes=payload.max_auto_resumes or 3,
        is_chat_enabled=payload.is_chat_enabled if payload.is_chat_enabled is not None else True,
    )

    # 2. Create in employees
    emp_id = f"emp-{uuid.uuid4().hex[:8]}"
    emp_record = {
        "id": emp_id,
        "name": slug_name,
        "avatar": payload.avatar or "🤖",
        "role_title": payload.role_title or "Specialist",
        "department": payload.department or "Engineering",
        "reports_to": payload.reports_to,
        "soul_markdown": payload.soul_markdown or "",
        "llm_provider": payload.llm_provider or "Default",
        "model": payload.model or "default",
        "fallback_model": payload.fallback_model or "",
        "fallback_provider": payload.fallback_provider or "",
        "fallback_base_url": payload.fallback_base_url or "",
        "fallback_api_key": payload.fallback_api_key or "",
        "temperature": payload.temperature or 0.7,
        "max_iterations": payload.max_iterations or 15,
        "llm_timeout": payload.llm_timeout or 15,
        "require_human_approval": 1 if payload.require_human_approval else 0,
    }
    try:
        import json
        emp_record["allowed_tools"] = json.dumps(payload.allowed_tools or [])
        emp_record["allowed_skills"] = json.dumps(payload.allowed_skills or [])
        memory_db.save_employee(emp_record)
    except Exception as e:
        logger.warning(f"Could not create employee record: {e}")

    # Reload created profile to guarantee full entity mapping
    created_profiles = memory_db.get_profiles(include_tests=True)
    prof = next((p for p in created_profiles if p["name"] == slug_name), {})
    agent_entity = _convert_row_to_agent_entity(prof, emp_record)
    invalidate_workforce_cache()
    return {"agent": agent_entity, "ok": True}


@workforce_router.put("/agents/{agent_id}")
async def update_workforce_agent(agent_id: str, payload: AgentUpdatePayload):
    emp, profile, target_name = _find_agent_and_profile(agent_id)
    if not profile and not emp:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' không tìm thấy.")

    effective_name = target_name
    old_name = target_name
    if payload.name and payload.name.strip():
        effective_name = payload.name.strip()

    # Determine updated values, falling back to existing profile/employee values
    provider = payload.llm_provider if payload.llm_provider is not None else (profile.get("provider") if profile else "Default")
    model = payload.model if payload.model is not None else (profile.get("model") if profile else "default")
    soul_content = payload.soul_markdown if payload.soul_markdown is not None else (profile.get("soul_content") if profile else "")
    color = payload.color if payload.color is not None else (profile.get("color") if profile else "#388bfd")
    api_key = payload.api_key if payload.api_key is not None else (profile.get("api_key") if profile else "")
    base_url = payload.base_url if payload.base_url is not None else (profile.get("base_url") if profile else "")
    llm_timeout = payload.llm_timeout if payload.llm_timeout is not None else (profile.get("llm_timeout") if profile else 15)
    max_iterations = payload.max_iterations if payload.max_iterations is not None else (profile.get("max_iterations") if profile else 15)
    auto_resume = payload.auto_resume if payload.auto_resume is not None else (profile.get("auto_resume") if profile else False)
    max_auto_resumes = payload.max_auto_resumes if payload.max_auto_resumes is not None else (profile.get("max_auto_resumes") if profile else 3)
    is_chat_enabled = payload.is_chat_enabled if payload.is_chat_enabled is not None else (profile.get("is_chat_enabled") if profile else True)
    gateway_status = profile.get("gateway_status", "off") if profile else "off"

    # 1. Update or create agent_profiles
    if profile:
        memory_db.update_profile(
            name=old_name,
            provider=provider,
            model=model,
            soul_content=soul_content,
            gateway_status=gateway_status,
            color=color,
            api_key=api_key,
            base_url=base_url,
            llm_timeout=llm_timeout,
            max_iterations=max_iterations,
            auto_resume=auto_resume,
            max_auto_resumes=max_auto_resumes,
            is_chat_enabled=is_chat_enabled
        )
    else:
        memory_db.create_profile(
            name=effective_name,
            provider=provider,
            model=model,
            soul_content=soul_content,
            color=color,
            api_key=api_key,
            base_url=base_url,
            llm_timeout=llm_timeout,
            max_iterations=max_iterations,
            auto_resume=auto_resume,
            max_auto_resumes=max_auto_resumes,
            is_chat_enabled=is_chat_enabled
        )

    # 2. Update employee record if exists or save new
    emp_id = emp.get("id") if emp else f"emp-{uuid.uuid4().hex[:8]}"
    import json
    emp_record = {
        "id": emp_id,
        "name": effective_name,
        "avatar": payload.avatar if payload.avatar is not None else (emp.get("avatar") if emp else "🤖"),
        "role_title": payload.role_title if payload.role_title is not None else (emp.get("role_title") if emp else "Specialist"),
        "department": payload.department if payload.department is not None else (emp.get("department") if emp else "Engineering"),
        "reports_to": payload.reports_to if payload.reports_to is not None else (emp.get("reports_to") if emp else None),
        "soul_markdown": soul_content,
        "llm_provider": provider,
        "model": model,
        "fallback_model": payload.fallback_model if payload.fallback_model is not None else (emp.get("fallback_model") if emp else ""),
        "fallback_provider": payload.fallback_provider if payload.fallback_provider is not None else (emp.get("fallback_provider") if emp else ""),
        "fallback_base_url": payload.fallback_base_url if payload.fallback_base_url is not None else (emp.get("fallback_base_url") if emp else ""),
        "fallback_api_key": payload.fallback_api_key if payload.fallback_api_key is not None else (emp.get("fallback_api_key") if emp else ""),
        "temperature": payload.temperature if payload.temperature is not None else (emp.get("temperature", 0.7) if emp else 0.7),
        "max_iterations": max_iterations,
        "llm_timeout": llm_timeout,
        "allowed_tools": json.dumps(payload.allowed_tools) if payload.allowed_tools is not None else (emp.get("allowed_tools") if emp else json.dumps([])),
        "allowed_skills": json.dumps(payload.allowed_skills) if payload.allowed_skills is not None else (emp.get("allowed_skills") if emp else json.dumps([])),
        "require_human_approval": (1 if payload.require_human_approval else 0) if payload.require_human_approval is not None else (emp.get("require_human_approval", 0) if emp else 0),
    }
    try:
        memory_db.save_employee(emp_record)
    except Exception as e:
        logger.warning(f"Could not save employee update: {e}")

    # Clear prompt cache if active profile was modified
    active = memory_db.get_active_profile()
    if active and (active["name"] == old_name or active["name"] == effective_name):
        clear_prompt_cache()

    # Retrieve fresh row
    fresh_profiles = memory_db.get_profiles(include_tests=True)
    fresh_p = next((p for p in fresh_profiles if p["name"] == effective_name or p["name"] == old_name), {})
    agent_entity = _convert_row_to_agent_entity(fresh_p, emp_record)
    invalidate_workforce_cache()
    return {"agent": agent_entity, "ok": True}


@workforce_router.post("/agents/{agent_id}/toggle-chat")
async def toggle_workforce_agent_chat(agent_id: str, payload: ToggleChatPayload):
    emp, profile, target_name = _find_agent_and_profile(agent_id)
    if not profile and not emp:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' không tìm thấy.")

    target = target_name
    # If no profile exists yet, create it
    if not profile and emp:
        memory_db.create_profile(
            name=target,
            provider=emp.get("llm_provider") or "Default",
            model=emp.get("model") or "default",
            soul_content=emp.get("soul_markdown") or "",
            color="#388bfd",
            is_chat_enabled=payload.enabled
        )
    else:
        memory_db.toggle_profile_chat(target, payload.enabled)

    if emp:
        try:
            conn = memory_db.get_connection()
            conn.execute("UPDATE ai_employees SET is_chat_enabled = ? WHERE id = ? OR name = ?", (1 if payload.enabled else 0, emp.get("id"), target))
            conn.commit()
            conn.close()
        except Exception as _exc:
            logger.debug(f"Suppressed exception in workforce_router.py: {_exc}")

    invalidate_workforce_cache()
    return {"is_chat_enabled": payload.enabled, "agent_id": agent_id, "ok": True}


@workforce_router.post("/agents/{agent_id}/activate")
async def activate_workforce_agent(agent_id: str):
    emp, profile, target_name = _find_agent_and_profile(agent_id)
    target = target_name

    # If employee exists but no profile exists, create a profile on the fly
    if not profile and emp:
        try:
            memory_db.create_profile(
                name=target,
                provider=emp.get("llm_provider") or "Default",
                model=emp.get("model") or "default",
                soul_content=emp.get("soul_markdown") or "",
                color="#388bfd",
            )
        except Exception as _exc:
            logger.debug(f"Suppressed exception in workforce_router.py: {_exc}")

    memory_db.set_active_profile(target)
    clear_prompt_cache()
    invalidate_workforce_cache()
    return {"active_profile": target, "ok": True}


@workforce_router.delete("/agents/{agent_id}")
async def delete_workforce_agent(agent_id: str):
    emp, profile, target_name = _find_agent_and_profile(agent_id)
    emp_id = emp.get("id") if emp else None

    if target_name.lower() == "default":
        raise HTTPException(status_code=400, detail="Không thể xóa Agent mặc định.")

    try:
        memory_db.delete_profile(target_name)
    except Exception as _exc:
        logger.debug(f"Suppressed exception in workforce_router.py: {_exc}")

    if emp_id:
        try:
            memory_db.delete_employee(emp_id)
        except Exception as _exc:
            logger.debug(f"Suppressed exception in workforce_router.py: {_exc}")

    clear_prompt_cache()
    invalidate_workforce_cache()
    return {"ok": True}
