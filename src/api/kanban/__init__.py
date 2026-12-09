from __future__ import annotations
from fastapi import APIRouter

from .helpers import (
    get_task_checklist,
    save_task_checklist,
    slugify_name,
    unblock_downstream_tasks,
    instantiate_pattern_tasks,
)
from .events import events_router, stream_kanban_events
from .projects import projects_router
from .tasks import tasks_router
from .artifacts import artifacts_router
from .ai_ops import ai_ops_router, hand_off_task_api

kanban_router = APIRouter(prefix="/kanban", tags=["kanban"])

# Mount modular sub-routers
kanban_router.include_router(events_router)
kanban_router.include_router(projects_router)
kanban_router.include_router(tasks_router)
kanban_router.include_router(artifacts_router)
kanban_router.include_router(ai_ops_router)

__all__ = [
    "kanban_router",
    "get_task_checklist",
    "save_task_checklist",
    "slugify_name",
    "unblock_downstream_tasks",
    "instantiate_pattern_tasks",
    "hand_off_task_api",
    "stream_kanban_events",
]
