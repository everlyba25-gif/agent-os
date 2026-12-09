"""
Unified V1 API Gateway Router
Standardized endpoints mounted under /api/v1
"""
from typing import Optional
from fastapi import APIRouter, Depends
from src.safety.auth import require_auth_context
from src.api.common.response import ApiResponse
from src.api.common.exceptions import ResourceNotFoundError
from src.memory.db import memory_db

# Domain sub-routers via centralized registry
from src.api.router_registry import mount_v1_domain_routers

v1_router = APIRouter(prefix="/api/v1")

# System router
system_router = APIRouter(prefix="/system", tags=["System V1"])

@system_router.get("/health")
async def health_check():
    return ApiResponse.ok(data={"status": "healthy", "version": "1.0.0"})

@system_router.get("/test-error")
async def test_error_interceptor():
    raise ResourceNotFoundError("TestResource", "mock-id")

v1_router.include_router(system_router)

_v1_auth_deps = [Depends(require_auth_context)]

# Unified Agents router returning ApiResponse
agents_v1_router = APIRouter(prefix="/agents", tags=["Agents V1"], dependencies=_v1_auth_deps)

@agents_v1_router.get("")
async def list_agents():
    profiles = memory_db.agent_repo.list_profiles()
    return ApiResponse.ok(data=profiles)

@agents_v1_router.get("/{name}")
async def get_agent(name: str):
    profile = memory_db.agent_repo.get_profile_by_name(name)
    if not profile:
        raise ResourceNotFoundError("Agent", name)
    return ApiResponse.ok(data=profile)

@agents_v1_router.post("/{name}/activate")
async def activate_agent(name: str):
    profile = memory_db.agent_repo.get_profile_by_name(name)
    if not profile:
        raise ResourceNotFoundError("Agent", name)
    memory_db.agent_repo.set_active_profile(name)
    return ApiResponse.ok(data={"active_profile": name})

v1_router.include_router(agents_v1_router)

# Mount domain modules via centralized registry
mount_v1_domain_routers(v1_router)
