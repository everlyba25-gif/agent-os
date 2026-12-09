from __future__ import annotations
"""
Kanban Router Facade
====================
Maintains 100% backward compatibility for all imports from `src.api.kanban_router`.
All modular endpoints and helpers have been reorganized into `src.api.kanban`.
"""

from src.api.kanban import (
    kanban_router,
    get_task_checklist,
    save_task_checklist,
    slugify_name,
    unblock_downstream_tasks,
    instantiate_pattern_tasks,
    hand_off_task_api,
    stream_kanban_events,
)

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
