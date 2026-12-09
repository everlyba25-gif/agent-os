"""
File Naming Utilities - Handles profile/cron/workflow-based temp directory organization
with date-based subfolders.
"""

import os
import random
import string
from datetime import datetime
from pathlib import Path
from typing import Optional, Union

from src.utils.logging import get_logger

logger = get_logger(__name__)

# Base temp directory
TEMP_BASE = Path(__file__).resolve().parent.parent.parent / "temp"


def get_date_subfolder() -> str:
    """Get current date as subfolder name in DD-MM-YYYY format."""
    return datetime.now().strftime("%d-%m-%Y")


def get_unique_filename(file_path: Union[str, Path]) -> str:
    """
    If file exists, generate a unique filename by adding random suffix.

    Args:
        file_path: Path to check (can be file or directory)

    Returns:
        Unique file path if original exists, otherwise original path
    """
    file_path = Path(file_path)
    if not file_path.exists():
        return str(file_path)

    # Generate random suffix
    random_suffix = ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))
    stem = file_path.stem
    suffix = file_path.suffix
    new_path = file_path.with_name(f"{stem}_{random_suffix}{suffix}")

    # Recursively check until unique
    while new_path.exists():
        random_suffix = ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))
        new_path = file_path.with_name(f"{stem}_{random_suffix}{suffix}")

    return str(new_path)


def ensure_profile_temp_dir(profile_name: str) -> Path:
    """
    Ensure temp directory for a profile exists.
    Creates temp/chats/{profile_name_lowercase}/ if not exists.

    Args:
        profile_name: Name of the agent profile

    Returns:
        Path to the profile temp directory
    """
    safe_profile = str(profile_name).lower().strip()
    profile_temp = TEMP_BASE / "chats" / safe_profile
    profile_temp.mkdir(parents=True, exist_ok=True)
    return profile_temp


def ensure_cron_temp_dir(cron_id: Union[int, str]) -> Path:
    """
    Ensure temp directory for a cron job exists.
    Creates temp/crons/cron_{cron_id}/ if not exists.

    Args:
        cron_id: ID of the cron job

    Returns:
        Path to the cron temp directory
    """
    clean_id = str(cron_id).replace("cron_", "").replace("cron-", "")
    cron_temp = TEMP_BASE / "crons" / f"cron_{clean_id}"
    cron_temp.mkdir(parents=True, exist_ok=True)
    return cron_temp


def ensure_workflow_temp_dir(workflow_id: str) -> Path:
    """
    Ensure temp directory for a workflow exists.
    Creates temp/workflows/workflow_{workflow_id}/ if not exists.

    Args:
        workflow_id: ID of the workflow (crew_id)

    Returns:
        Path to the workflow temp directory
    """
    clean_id = str(workflow_id).replace("workflows_", "").replace("workflow_", "").replace("workflow-", "")
    workflow_temp = TEMP_BASE / "workflows" / f"workflow_{clean_id}"
    workflow_temp.mkdir(parents=True, exist_ok=True)
    return workflow_temp



def ensure_kanban_temp_dir(
    project_id: Union[int, str],
    task_id: int,
    feature_id: Optional[int] = None,
    is_company: bool = False
) -> Path:
    """
    Ensure temp directory for a Kanban task exists.
    - AI Company Kanban: temp/kanbancorp/{project_id}/feature_{feature_id}/
    - Personal Kanban: temp/kanban/{project_id}/task_{task_id}/
    """
    safe_proj = "".join(c if c.isalnum() or c in '-_' else '_' for c in str(project_id))
    if is_company or feature_id:
        feat_id = feature_id or 'general'
        kanban_temp = TEMP_BASE / "kanbancorp" / safe_proj / f"feature_{feat_id}"
    else:
        kanban_temp = TEMP_BASE / "kanban" / safe_proj / f"task_{task_id}"
    kanban_temp.mkdir(parents=True, exist_ok=True)
    return kanban_temp


def get_profile_temp_with_date(profile_name: str) -> Path:
    """
    Get profile temp directory (without date subfolder).
    """
    return ensure_profile_temp_dir(profile_name)


def get_cron_temp_with_date(cron_id: int) -> Path:
    """
    Get cron temp directory (without date subfolder).
    """
    return ensure_cron_temp_dir(cron_id)


def get_workflow_temp_with_date(workflow_id: str) -> Path:
    """
    Get workflow temp directory (without date subfolder).
    """
    return ensure_workflow_temp_dir(workflow_id)


def get_kanban_temp_with_date(
    project_id: Union[int, str],
    task_id: int,
    feature_id: Optional[int] = None,
    is_company: bool = False
) -> Path:
    """
    Get Kanban temp directory.
    """
    return ensure_kanban_temp_dir(project_id, task_id, feature_id, is_company)


def resolve_temp_path(
    relative_path: str,
    context: str,
    identifier: Optional[Union[int, str]] = None,
    project_id: Optional[Union[int, str]] = None,
    feature_id: Optional[int] = None,
    is_company: bool = False
) -> Path:
    """
    Resolve a relative path to the appropriate temp directory based on context.
    """
    clean_name = Path(relative_path).name

    if context == 'profile' and identifier:
        base = get_profile_temp_with_date(str(identifier))
    elif context == 'cron' and identifier:
        base = get_cron_temp_with_date(int(identifier))
    elif context == 'workflow' and identifier:
        base = get_workflow_temp_with_date(str(identifier))
    elif (context in ('kanban', 'kanbancorp')) and identifier:
        base = get_kanban_temp_with_date(
            project_id or "project",
            int(identifier),
            feature_id=feature_id,
            is_company=(context == 'kanbancorp' or is_company)
        )
    else:
        base = get_profile_temp_with_date('default')

    full_path = base / clean_name
    return full_path


def ensure_date_subfolder_exists(
    context: str,
    identifier: Optional[Union[int, str]] = None,
    project_id: Optional[Union[int, str]] = None,
    feature_id: Optional[int] = None,
    is_company: bool = False
) -> Path:
    """
    Ensure the subfolder exists for given context and return its path.
    """
    if context == 'profile' and identifier:
        return get_profile_temp_with_date(str(identifier))
    elif context == 'cron' and identifier:
        return get_cron_temp_with_date(int(identifier))
    elif context == 'workflow' and identifier:
        return get_workflow_temp_with_date(str(identifier))
    elif (context in ('kanban', 'kanbancorp')) and identifier:
        return get_kanban_temp_with_date(
            project_id or "project",
            int(identifier),
            feature_id=feature_id,
            is_company=(context == 'kanbancorp' or is_company)
        )
    else:
        return get_profile_temp_with_date('default')