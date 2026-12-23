"""Centralized Domain Router Registry shared between root (legacy) and /api/v1."""

from fastapi import APIRouter, Depends
from src.safety.auth import require_auth_context

from src.api.chat import chat_router
from src.api.skills_router import skills_router
from src.api.safety_router import safety_router
from src.api.workflow_router import workflow_router
from src.api.cron_router import cron_router
from src.api.settings_router import settings_router
from src.api.mcp_router import mcp_router
from src.api.channels_router import channels_router
from src.api.metrics_router import metrics_router
from src.api.documents_router import documents_router
from src.api.smartnotes_router import smartnotes_router
from src.api.kanban_router import kanban_router
from src.api.employees_router import employees_router
from src.api.patterns_router import patterns_router
from src.api.crews_router import crews_router
from src.api.auth_router import auth_router
from src.safety.telemetry import telemetry_router
from src.api.workspace_router import router as workspace_router
from src.api.spaces_router import spaces_router
from src.api.voice_router import voice_router
from src.api.compute_router import compute_router
from src.api.sandbox_router import sandbox_router
from src.api.learning_router import learning_router
from src.api.workforce_router import workforce_router
from src.api.audit_router import audit_router
from src.api.approvals_router import approvals_router
from src.api.needs_you_router import needs_you_router

# (router, tag_v1, require_auth)
DOMAIN_ROUTER_SPECS = [
    (workforce_router, "Workforce V1", True),
    (chat_router, "Chat V1", True),
    (spaces_router, "Spaces V1", True),
    (kanban_router, "Kanban V1", True),
    (cron_router, "Cron V1", True),
    (workflow_router, "Workflows V1", True),
    (smartnotes_router, "Knowledge V1", True),
    (settings_router, "Settings V1", True),
    (metrics_router, "Metrics V1", True),
    (auth_router, "Auth V1", False),
    (voice_router, "Voice V1", True),
    (compute_router, "Compute V1", True),
    (sandbox_router, "Sandbox V1", True),
    (learning_router, "Learning V1", True),
    (telemetry_router, "Telemetry V1", True),
    (workspace_router, "Workspace V1", True),
    (skills_router, "Skills V1", True),
    (safety_router, "Safety V1", True),
    (documents_router, "Documents V1", True),
    (employees_router, "Employees V1", True),
    (patterns_router, "Patterns V1", True),
    (audit_router, "Audit V1", True),
    (approvals_router, "Approvals Policy V1", True),
    (needs_you_router, "Needs You V1", True),
    (crews_router, "Crews V1", False),
]


def mount_v1_domain_routers(v1_router: APIRouter) -> None:
    """Mount all standardized domain routers under /api/v1 using a single registry."""
    auth_deps = [Depends(require_auth_context)]
    for router, tag, needs_auth in DOMAIN_ROUTER_SPECS:
        if needs_auth:
            v1_router.include_router(router, tags=[tag], dependencies=auth_deps)
        else:
            v1_router.include_router(router, tags=[tag])
