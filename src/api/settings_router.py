from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
import os
import re
from typing import Dict, Optional

from src.safety.auth import require_roles

settings_router = APIRouter()

SENSITIVE_KEY_SUBSTRINGS = ("KEY", "SECRET", "PASS", "TOKEN", "CREDENTIAL", "AUTH")


def get_env_path():
    # Path to the .env file at the root of the project
    return os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".env")


def mask_sensitive_value(key: str, val: str) -> str:
    """Masks secrets and sensitive values to prevent credential leakage."""
    if not val:
        return val
    upper_key = key.upper()
    if any(s in upper_key for s in SENSITIVE_KEY_SUBSTRINGS):
        if len(val) <= 8:
            return "********"
        return f"{val[:4]}...{val[-4:]} (masked)"
    return val


def _read_raw_env() -> Dict[str, str]:
    """Internal helper to read raw .env key-value pairs without masking."""
    env_path = get_env_path()
    if not os.path.exists(env_path):
        return {}
    
    env_data = {}
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, value = line.split("=", 1)
                env_data[key.strip()] = value.strip().strip("'\"")
    return env_data


class EnvUpdateRequest(BaseModel):
    env_vars: Dict[str, str]


@settings_router.get("/settings/env")
async def get_env_vars(current_user: dict = Depends(require_roles(["admin"]))):
    """Retrieve all variables from .env file with sensitive credentials masked (Admin only)."""
    raw_env = _read_raw_env()
    masked_data = {k: mask_sensitive_value(k, v) for k, v in raw_env.items()}
    return {"env": masked_data}


@settings_router.post("/settings/env")
async def update_env_vars(request: EnvUpdateRequest, current_user: dict = Depends(require_roles(["admin"]))):
    """Update or add variables in .env file with CRLF sanitization and masking guard (Admin only)."""
    # 1. Validate against CRLF injection and invalid key names
    for key, value in request.env_vars.items():
        if not re.match(r"^[A-Za-z0-9_]+$", key):
            raise HTTPException(status_code=400, detail=f"Invalid environment variable name: '{key}'")
        if "\n" in value or "\r" in value:
            raise HTTPException(status_code=400, detail=f"CRLF characters are prohibited in values for key '{key}'")

    env_path = get_env_path()
    lines = []
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            
    new_lines = []
    updated_keys = set()
    
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            new_lines.append(line)
            continue
            
        if "=" in stripped:
            key = stripped.split("=", 1)[0].strip()
            if key in request.env_vars:
                new_val = request.env_vars[key]
                # If the value submitted is masked placeholder, keep original line
                if "(masked)" in new_val or new_val == "********":
                    new_lines.append(line)
                else:
                    new_lines.append(f'{key}="{new_val}"\n')
                updated_keys.add(key)
            else:
                new_lines.append(line)
        else:
            new_lines.append(line)
            
    # Add new keys
    for key, value in request.env_vars.items():
        if key not in updated_keys:
            if not ("(masked)" in value or value == "********"):
                new_lines.append(f'{key}="{value}"\n')
            
    with open(env_path, "w", encoding="utf-8") as f:
        f.writelines(new_lines)
        
    return {"status": "ok", "message": "Environment variables updated successfully."}


@settings_router.get("/settings/models")
async def get_models_config():
    """Extract LLM fallback configurations from .env"""
    env_path = get_env_path()
    
    models = []
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, val = line.split("=", 1)
                    key = key.strip()
                    val = val.strip().strip("'\"")
                    # If this is LLM_PROVIDER_NAME
                    if key == "LLM_PROVIDER_NAME":
                        models.append({"key": "primary", "provider": val})
    
    return {"models": models}


class UserProfileRequest(BaseModel):
    user_id: str
    key: str
    value: str


@settings_router.get("/settings/profile")
async def get_user_profile(user_id: str = "default"):
    from src.memory.db import memory_db
    try:
        profile = memory_db.get_user_profile(user_id)
        return {"status": "ok", "profile": profile}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@settings_router.post("/settings/profile")
async def set_user_profile(request: UserProfileRequest):
    from src.memory.db import memory_db
    try:
        memory_db.set_user_profile(request.user_id, request.key, request.value)
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@settings_router.get("/settings/default-llm")
async def get_default_llm():
    """Retrieve the resolved primary and fallback active LLM configurations parsed directly from the .env file"""
    env_data = _read_raw_env()
    
    # 1. Primary config
    provider = env_data.get("LLM_PROVIDER_NAME") or env_data.get("LLM_PROVIDER") or "OpenRouter"
    model = env_data.get("LLM_MODEL", "openrouter/owl-alpha")
    base_url = env_data.get("LLM_BASE_URL", "")
    api_key = env_data.get("LLM_API_KEY", "")
    
    prov_lower = provider.lower()
    if not base_url:
        if "openrouter" in prov_lower:
            base_url = "https://openrouter.ai/api/v1"
        elif "nvidia" in prov_lower:
            base_url = "https://integrate.api.nvidia.com/v1"
        elif "anthropic" in prov_lower:
            base_url = "https://api.anthropic.com/v1"
        elif "groq" in prov_lower:
            base_url = "https://api.groq.com/openai/v1"
        elif "gemini" in prov_lower or "gemm" in prov_lower:
            base_url = "https://generativelanguage.googleapis.com/v1beta/openai/"
            
    has_api_key = bool(
        api_key or 
        os.getenv("OPENROUTER_API_KEY") or 
        os.getenv("NVIDIA_API_KEY") or 
        os.getenv("ANTHROPIC_API_KEY") or 
        os.getenv("GROQ_API_KEY") or 
        os.getenv("GEMINI_API_KEY")
    )
    masked_key = (api_key[:6] + "..." + api_key[-4:]) if len(api_key) > 10 else ("***" if api_key else "")

    # 2. Fallback config
    fallback_provider = env_data.get("FALLBACK_1_PROVIDER") or env_data.get("FALLBACK_PROVIDER") or provider
    fallback_model = env_data.get("FALLBACK_1_MODEL") or env_data.get("FALLBACK_MODEL") or ""
    fallback_base_url = env_data.get("FALLBACK_1_BASE_URL") or env_data.get("FALLBACK_BASE_URL") or ""
    fallback_api_key = env_data.get("FALLBACK_1_API_KEY") or env_data.get("FALLBACK_API_KEY") or ""

    if not fallback_base_url and fallback_provider:
        fb_prov_lower = fallback_provider.lower()
        if "openrouter" in fb_prov_lower:
            fallback_base_url = "https://openrouter.ai/api/v1"
        elif "nvidia" in fb_prov_lower:
            fallback_base_url = "https://integrate.api.nvidia.com/v1"
        elif "anthropic" in fb_prov_lower:
            fallback_base_url = "https://api.anthropic.com/v1"
        elif "groq" in fb_prov_lower:
            fallback_base_url = "https://api.groq.com/openai/v1"
        elif "gemini" in fb_prov_lower or "gemm" in fb_prov_lower:
            fallback_base_url = "https://generativelanguage.googleapis.com/v1beta/openai/"

    has_fallback_api_key = bool(fallback_api_key or has_api_key)
    masked_fallback_key = (fallback_api_key[:6] + "..." + fallback_api_key[-4:]) if len(fallback_api_key) > 10 else ("***" if fallback_api_key else masked_key)

    primary_dict = {
        "provider": provider,
        "model": model,
        "base_url": base_url,
        "api_key": api_key,
        "masked_api_key": masked_key,
        "has_api_key": has_api_key
    }

    fallback_dict = {
        "provider": fallback_provider,
        "model": fallback_model,
        "base_url": fallback_base_url,
        "api_key": fallback_api_key,
        "masked_api_key": masked_fallback_key,
        "has_api_key": has_fallback_api_key
    }

    return {
        **primary_dict,
        "primary": primary_dict,
        "fallback": fallback_dict
    }


class EmailSettingsRequest(BaseModel):
    imap_host: str = ""
    imap_port: str = ""
    imap_user: str = ""
    imap_pass: str = ""
    imap_tls: str = "true"
    imap_reject_unauthorized: str = "false"
    imap_mailbox: str = "INBOX"
    smtp_host: str = ""
    smtp_port: str = ""
    smtp_secure: str = "false"
    smtp_user: str = ""
    smtp_pass: str = ""
    smtp_from: str = ""
    smtp_reject_unauthorized: str = "true"


@settings_router.get("/settings/email")
async def get_email_settings(current_user: dict = Depends(require_roles(["admin"]))):
    """Retrieve IMAP and SMTP variables from .env file with passwords masked (Admin only)."""
    env_data = _read_raw_env()
    return {
        "imap_host": env_data.get("IMAP_HOST", "imap.gmail.com"),
        "imap_port": env_data.get("IMAP_PORT", "993"),
        "imap_user": env_data.get("IMAP_USER", ""),
        "imap_pass": mask_sensitive_value("IMAP_PASS", env_data.get("IMAP_PASS", "")),
        "imap_tls": env_data.get("IMAP_TLS", "true"),
        "imap_reject_unauthorized": env_data.get("IMAP_REJECT_UNAUTHORIZED", "false"),
        "imap_mailbox": env_data.get("IMAP_MAILBOX", "INBOX"),
        "smtp_host": env_data.get("SMTP_HOST", "smtp.gmail.com"),
        "smtp_port": env_data.get("SMTP_PORT", "587"),
        "smtp_secure": env_data.get("SMTP_SECURE", "false"),
        "smtp_user": env_data.get("SMTP_USER", ""),
        "smtp_pass": mask_sensitive_value("SMTP_PASS", env_data.get("SMTP_PASS", "")),
        "smtp_from": env_data.get("SMTP_FROM", ""),
        "smtp_reject_unauthorized": env_data.get("SMTP_REJECT_UNAUTHORIZED", "true")
    }


@settings_router.post("/settings/email")
async def save_email_settings(request: EmailSettingsRequest, current_user: dict = Depends(require_roles(["admin"]))):
    """Save/update IMAP and SMTP variables in .env file (Admin only)."""
    env_vars = {
        "IMAP_HOST": request.imap_host,
        "IMAP_PORT": request.imap_port,
        "IMAP_USER": request.imap_user,
        "IMAP_PASS": request.imap_pass,
        "IMAP_TLS": request.imap_tls,
        "IMAP_REJECT_UNAUTHORIZED": request.imap_reject_unauthorized,
        "IMAP_MAILBOX": request.imap_mailbox,
        "SMTP_HOST": request.smtp_host,
        "SMTP_PORT": request.smtp_port,
        "SMTP_SECURE": request.smtp_secure,
        "SMTP_USER": request.smtp_user,
        "SMTP_PASS": request.smtp_pass,
        "SMTP_FROM": request.smtp_from,
        "SMTP_REJECT_UNAUTHORIZED": request.smtp_reject_unauthorized
    }
    
    await update_env_vars(EnvUpdateRequest(env_vars=env_vars), current_user=current_user)
    return {"status": "ok", "message": "Email settings saved successfully in .env."}


class ExecutionSettingsRequest(BaseModel):
    max_iterations: int = 25
    auto_resume: bool = False
    max_auto_resumes: int = 3


@settings_router.get("/settings/execution")
async def get_execution_settings(current_user: dict = Depends(require_roles(["admin"]))):
    """Retrieve execution limits and auto-resume settings from .env file (Admin only)."""
    env_data = _read_raw_env()
    
    max_iter = int(env_data.get("AGENT_MAX_ITERATIONS", 25))
    auto_res = env_data.get("AGENT_AUTO_RESUME", "false").lower() in ["true", "1", "yes"]
    max_auto_res = int(env_data.get("AGENT_MAX_AUTO_RESUMES", 3))
    
    return {
        "max_iterations": max_iter,
        "auto_resume": auto_res,
        "max_auto_resumes": max_auto_res
    }


@settings_router.post("/settings/execution")
async def save_execution_settings(request: ExecutionSettingsRequest, current_user: dict = Depends(require_roles(["admin"]))):
    """Save/update execution settings in .env file (Admin only)."""
    env_vars = {
        "AGENT_MAX_ITERATIONS": str(request.max_iterations),
        "AGENT_AUTO_RESUME": "true" if request.auto_resume else "false",
        "AGENT_MAX_AUTO_RESUMES": str(request.max_auto_resumes)
    }
    await update_env_vars(EnvUpdateRequest(env_vars=env_vars), current_user=current_user)
    
    # Update current os.environ in-memory as well
    os.environ["AGENT_MAX_ITERATIONS"] = str(request.max_iterations)
    os.environ["AGENT_AUTO_RESUME"] = "true" if request.auto_resume else "false"
    os.environ["AGENT_MAX_AUTO_RESUMES"] = str(request.max_auto_resumes)
    
    return {"status": "ok", "message": "Execution settings updated successfully."}
