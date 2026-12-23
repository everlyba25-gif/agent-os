from __future__ import annotations

import asyncio
import os
import random
import re
import shutil
import string
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime
from functools import wraps
from pathlib import Path
from typing import Any, List, Optional

from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain.tools import tool

from src.api.tools import (
    AGENT_TOOLS,
    create_cron_task,
    create_kanban_task,
    image_generate,
    memory,
    merge_book_chapters,
    read_file,
    read_skill,
    run_skill,
    sandbox_execute,
    skill_manage,
    terminal,
    update_memory,
    web_extract,
    web_search,
    write_file,
)
from src.utils.logging import get_logger

logger = get_logger(__name__)

# Context variable to track active execution context
execution_subfolder: ContextVar[str] = ContextVar("execution_subfolder", default="")
active_temp_files: ContextVar[List[str]] = ContextVar("active_temp_files", default=[])

BASE_TEMP_DIR = Path(__file__).resolve().parent.parent.parent / "temp"


def register_temp_file(file_path: str):
    """Register a temporary file to be cleaned up at the end of the run."""
    try:
        current = active_temp_files.get()
        new_list = list(current)
        if file_path not in new_list:
            new_list.append(file_path)
            active_temp_files.set(new_list)
    except Exception as _exc:
        logger.debug(f"Suppressed exception in harness.py: {_exc}")


def _cleanup_registered_temp_files(on_exception: bool = False) -> None:
    suffix = " on exception" if on_exception else ""
    for f in active_temp_files.get():
        try:
            if os.path.exists(f):
                if os.path.isdir(f):
                    shutil.rmtree(f, ignore_errors=True)
                else:
                    os.remove(f)
                logger.info(f"[Harness] Cleaned up temporary file{suffix}: {f}")
        except Exception as e:
            logger.warning(f"[Harness] Failed to cleanup temporary file {f}: {e}")


@contextmanager
def track_and_cleanup_temp_files():
    """Context manager to initialize temporary file tracking list and clean up at the end."""
    token = active_temp_files.set([])
    errored = False
    try:
        yield
    except BaseException:
        errored = True
        _cleanup_registered_temp_files(on_exception=True)
        raise
    finally:
        if not errored:
            _cleanup_registered_temp_files(on_exception=False)
        active_temp_files.reset(token)


def cleanup_temp_files_decorator(func):
    if asyncio.iscoroutinefunction(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            token = active_temp_files.set([])
            try:
                return await func(*args, **kwargs)
            finally:
                _cleanup_registered_temp_files()
                active_temp_files.reset(token)

        return async_wrapper

    @wraps(func)
    def sync_wrapper(*args, **kwargs):
        token = active_temp_files.set([])
        try:
            return func(*args, **kwargs)
        finally:
            _cleanup_registered_temp_files()
            active_temp_files.reset(token)

    return sync_wrapper


# ─── Data Structures ────────────────────────────────────────────────────────

@dataclass
class HarnessConfig:
    tools: List[Any]
    max_iterations: int
    max_execution_time: int
    surface: str


# ─── Path Resolution Utilities ───────────────────────────────────────────────

def get_date_folder() -> str:
    """Get current date in YYYY-MM-DD format for folder naming."""
    return datetime.now().strftime("%Y-%m-%d")


def generate_unique_name(base_name: str, existing_files: set) -> str:
    """Generate unique filename by adding random suffix if needed."""
    if base_name not in existing_files:
        return base_name

    stem = Path(base_name).stem
    suffix = Path(base_name).suffix
    while True:
        rand = "".join(random.choices(string.ascii_lowercase + string.digits, k=6))
        new_name = f"{stem}_{rand}{suffix}"
        if new_name not in existing_files:
            return new_name


def get_workspace_path(project_id_or_crew_id: str, zone: str = "shared", filename: str = "") -> Path:
    """
    3-Zone Storage Model resolver for Team Crews / Projects:
    - workspaces/{id}/repo (Linked Git repository working tree)
    - workspaces/{id}/shared (specs.md, diff.patch, checkpoints.json)
    - workspaces/{id}/artifacts (Reports, documentation, deliverables)
    """
    project_root = Path(__file__).resolve().parent.parent.parent
    base_ws_dir = (project_root / "workspaces" / str(project_id_or_crew_id) / zone).resolve()
    base_ws_dir.mkdir(parents=True, exist_ok=True)
    if filename:
        clean_name = filename.strip("/\\")
        target = (base_ws_dir / clean_name).resolve()
        if target.is_relative_to(base_ws_dir):
            return target
        return (base_ws_dir / Path(clean_name).name).resolve()
    return base_ws_dir


def _strip_date_suffix_if_present(sub_path: Path) -> Path:
    if len(sub_path.parts) > 1 and len(sub_path.name) == 10 and sub_path.name[2] == "-" and sub_path.name[5] == "-":
        return sub_path.parent
    return sub_path


def _resolve_active_subfolder_target(
    active_subfolder: str,
    raw_path_norm: str,
    raw_path: str,
    project_root: Path,
    base_temp_dir: Path,
) -> tuple[Path, Path]:
    parts = Path(active_subfolder).parts
    if parts and parts[0] == "workspaces":
        sub_path = Path(active_subfolder)
        target_dir = (project_root / sub_path).resolve()
        target_dir.mkdir(parents=True, exist_ok=True)
        sub_path_str = str(sub_path).replace("\\", "/")
        if raw_path_norm.startswith(f"{sub_path_str}/"):
            raw_path_norm = raw_path_norm[len(sub_path_str) + 1 :]
        target_file = (target_dir / raw_path_norm).resolve()
        if not target_file.is_relative_to(target_dir):
            target_file = (target_dir / Path(raw_path).name).resolve()
        return target_dir, target_file

    wf_id = ""
    run_folder = None
    if "crons" in parts:
        cron_part = [p for p in parts if "cron" in p and p != "crons"][0]
        cron_id = cron_part.replace("cron_", "").replace("cron-", "")
        sub_path = Path("crons") / f"cron_{cron_id}"
    elif "workflows" in parts or "workflow" in parts:
        wf_part = [p for p in parts if "workflow" in p and p != "workflows"][0]
        wf_id = wf_part.replace("workflows_", "").replace("workflow_", "").replace("workflow-", "")
        if "runs" in parts and len(parts) > parts.index("runs") + 1:
            run_folder = parts[parts.index("runs") + 1]
            sub_path = Path("workflows") / f"workflow_{wf_id}" / "runs" / run_folder
        else:
            sub_path = Path("workflows") / f"workflow_{wf_id}"
    elif "kanbancorp" in parts:
        try:
            idx = parts.index("kanbancorp")
            sub_path = Path("kanbancorp") / parts[idx + 1] / parts[idx + 2]
        except Exception:
            sub_path = Path(active_subfolder)
    elif "kanban" in parts:
        try:
            idx = parts.index("kanban")
            sub_path = Path("kanban") / parts[idx + 1] / parts[idx + 2]
        except Exception:
            sub_path = _strip_date_suffix_if_present(Path(active_subfolder))
    else:
        sub_path = _strip_date_suffix_if_present(Path(active_subfolder))

    target_dir = (base_temp_dir / sub_path).resolve()
    sub_path_str = str(sub_path).replace("\\", "/")
    wf_folder_name = f"workflow_{wf_id}" if ("workflows" in parts or "workflow" in parts) else sub_path.name

    if raw_path_norm.startswith(f"{sub_path_str}/"):
        raw_path_norm = raw_path_norm[len(sub_path_str) + 1 :]
    elif raw_path_norm.startswith(f"{sub_path.name}/"):
        raw_path_norm = raw_path_norm[len(sub_path.name) + 1 :]
    elif raw_path_norm.startswith(("crons/", "chats/")):
        parts_norm = raw_path_norm.split("/")
        raw_path_norm = "/".join(parts_norm[2:]) if len(parts_norm) > 2 else Path(raw_path_norm).name
    elif raw_path_norm.startswith("workflows/"):
        raw_path_norm = raw_path_norm[10:]
        if raw_path_norm.startswith(f"{wf_folder_name}/"):
            raw_path_norm = raw_path_norm[len(wf_folder_name) + 1 :]

    if "workflow" in parts or "workflows" in parts:
        prefixes_to_strip = [
            f"{wf_folder_name}/runs/{run_folder}/" if run_folder else None,
            f"workflows_{wf_id}/runs/{run_folder}/" if run_folder else None,
            f"{wf_id}/runs/{run_folder}/" if run_folder else None,
            f"runs/{run_folder}/" if run_folder else None,
            f"{run_folder}/" if run_folder else None,
            f"{wf_folder_name}/",
            f"workflows_{wf_id}/",
            f"{wf_id}/",
        ]
        for pfx in prefixes_to_strip:
            if pfx and raw_path_norm.startswith(pfx):
                raw_path_norm = raw_path_norm[len(pfx) :]
                break

    return target_dir, (target_dir / raw_path_norm).resolve()


def _resolve_fallback_profile_target(
    raw_path_norm: str,
    profile_name: Optional[str],
    base_temp_dir: Path,
) -> tuple[Path, Path]:
    if not profile_name or profile_name.strip() in ("cron", "default"):
        try:
            from src.memory.db import memory_db

            active_prof = memory_db.get_active_profile()
            profile_name = active_prof["name"] if (active_prof and active_prof.get("name")) else "default"
        except Exception:
            profile_name = "default"

    custom_base = None
    if profile_name:
        try:
            from src.memory.db import memory_db

            profile_data = memory_db.get_profile_by_name(profile_name)
            if profile_data and profile_data.get("soul_content"):
                for m in re.findall(r"temp/([a-zA-Z0-9_\-/]+)", profile_data["soul_content"]):
                    m_clean = m.strip().rstrip('/"\' .')
                    if m_clean and m_clean != "chats":
                        custom_base = m_clean
                        break
        except Exception as _exc:
            logger.debug(f"Suppressed exception in harness.py: {_exc}")

    safe_slug = (profile_name or "default").lower().strip()
    if not custom_base and safe_slug != "default":
        custom_base = f"chats/{safe_slug}"

    if custom_base and raw_path_norm.startswith(f"{custom_base}/"):
        raw_path_norm = raw_path_norm[len(custom_base) + 1 :]
    elif raw_path_norm.startswith(f"chats/{safe_slug}/"):
        raw_path_norm = raw_path_norm[len(f"chats/{safe_slug}/") + 1 :]
    elif raw_path_norm.startswith(f"{safe_slug}/"):
        raw_path_norm = raw_path_norm[len(f"{safe_slug}/") + 1 :]

    target_dir = (base_temp_dir / (custom_base or f"chats/{safe_slug}")).resolve()
    return target_dir, (target_dir / raw_path_norm).resolve()


def _enforce_temp_path(
    path: str,
    subfolder: Optional[str] = None,
    profile_name: Optional[str] = None,
    allow_overwrite: bool = True,
) -> str:
    """
    Ensure file path follows surface-specific temp directory structure without date subfolders.
    """
    from src.utils.file_naming import get_unique_filename
    from src.utils.path_utils import normalize_file_path_variables

    raw_path = normalize_file_path_variables(path).strip()
    project_root = Path(__file__).resolve().parent.parent.parent
    base_temp_dir = (project_root / "temp").resolve()

    if raw_path.startswith(("/tmp", "/var/tmp", "/private/tmp", "/var/folders", "/private/var/folders")):
        return os.path.abspath(os.path.expanduser(raw_path))

    if os.path.isabs(raw_path) or raw_path.startswith("~"):
        expanded = Path(os.path.abspath(os.path.expanduser(raw_path)))
        if expanded.is_relative_to(base_temp_dir):
            raw_path = str(expanded.relative_to(base_temp_dir))
        elif expanded.is_relative_to(project_root):
            return str(expanded)
        else:
            raw_path = expanded.name

    raw_path_norm = raw_path.replace("\\", "/").strip("/")
    while raw_path_norm.startswith("./"):
        raw_path_norm = raw_path_norm[2:]
    if raw_path_norm.startswith("temp/"):
        raw_path_norm = raw_path_norm[5:]

    active_subfolder = subfolder or execution_subfolder.get()
    primary_categories = ("chats/", "crons/", "workflows/", "kanban/", "kanbancorp/")
    if not active_subfolder and any(raw_path_norm.startswith(cat) for cat in primary_categories):
        target_file = (base_temp_dir / raw_path_norm).resolve()
        target_file.parent.mkdir(parents=True, exist_ok=True)
        return str(target_file if allow_overwrite else get_unique_filename(target_file))

    if active_subfolder:
        target_dir, target_file = _resolve_active_subfolder_target(
            active_subfolder, raw_path_norm, raw_path, project_root, base_temp_dir
        )
    else:
        target_dir, target_file = _resolve_fallback_profile_target(raw_path_norm, profile_name, base_temp_dir)

    if ".." in Path(raw_path).parts or not target_file.is_relative_to(target_dir):
        target_file = (target_dir / Path(raw_path).name).resolve()

    target_file.parent.mkdir(parents=True, exist_ok=True)
    return str(target_file if allow_overwrite else get_unique_filename(target_file))


# ─── Unified Sandboxed Tools (Strictly confined to ./temp/{subfolder}) ────────

@tool("write_file")
def sandboxed_write_file(file_path: str, content: str, force_run: bool = False) -> str:
    """
    Writes content to a file. For scheduled jobs, workflows, and Kanban tasks,
    this is STRICTLY confined to the isolated ./temp workspace subfolder.
    """
    safe_path = _enforce_temp_path(file_path)
    return write_file.invoke({"file_path": safe_path, "content": content, "force_run": force_run})


@tool("terminal")
def sandboxed_terminal(command: str) -> str:
    """
    Executes a shell command. For scheduled jobs, workflows, and Kanban tasks,
    file modifications and executions MUST be kept within the task workspace directory.
    """
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    subfolder = execution_subfolder.get()
    temp_dir = os.path.join(project_root, "temp", subfolder) if subfolder else os.path.join(project_root, "temp")
    os.makedirs(temp_dir, exist_ok=True)

    if subfolder:
        # Block shell operators entirely in sandboxed context - they enable command chaining bypasses
        if re.search(r"[;&|`$]", command):
            return (
                "Error: Access denied. Shell operators (; & | ` $) are not permitted in sandboxed terminal commands.\n"
                "Each command must be executed separately. Use run_skill for complex operations."
            )

        # Validate ALL cd/pushd commands in the command string (not just the first)
        cd_matches = list(re.finditer(r"\b(?:cd|pushd)\s+([^\s;&|]+)", command))
        for match in cd_matches:
            cd_target = match.group(1).strip("'\"")
            # Resolve the target relative to temp_dir
            expanded_cd = os.path.abspath(os.path.join(temp_dir, os.path.expanduser(cd_target)))
            # Normalize both paths for comparison
            temp_dir_norm = os.path.normpath(temp_dir)
            expanded_cd_norm = os.path.normpath(expanded_cd)
            if not (expanded_cd_norm.startswith(temp_dir_norm + os.sep) or expanded_cd_norm == temp_dir_norm):
                return (
                    f"Error: Access denied. Sandboxed terminal commands are strictly confined to the local task workspace.\n"
                    f"Attempted to cd to '{cd_target}' which resolves outside workspace. Please operate ONLY within the current relative directory."
                )

        for ot in re.findall(r"(?:temp/[^\s'\"|;&]+)", command):
            expanded_ot = os.path.abspath(os.path.join(project_root, ot))
            if not (expanded_ot.startswith(temp_dir) or expanded_ot == temp_dir):
                return (
                    f"Error: Access denied. Sandboxed terminal commands cannot access external temp directories: '{ot}'.\n"
                    "Please operate ONLY within your isolated workspace directory."
                )

    for mp in re.findall(r"(?:/Users|/home|/root|/var|/tmp|/etc|/System|/Library|/Applications|~)[^\s'\"|;&]*", command):
        expanded = os.path.abspath(os.path.expanduser(mp))
        allowed_base = temp_dir if subfolder else project_root
        if not (expanded.startswith(allowed_base) or expanded == allowed_base):
            return (
                f"Error: Access denied. Sandboxed terminal commands are strictly confined to the local task workspace.\n"
                f"Attempted to access external path: '{mp}'. Please operate ONLY within the current relative directory."
            )

    if subfolder:
        command = re.sub(r"(?<![A-Za-z0-9_])temp/([A-Za-z0-9_\-\./]+)", r"\1", command)

    from src.api.tools.io_tools import create_checkpoint, global_read_tracker
    from src.safety.sandbox import safe_terminal_execute

    global_read_tracker.reset_consecutive_reads()
    try:
        if any(cmd in command for cmd in ("rm ", "mv ", "touch ", "mkdir ", ">")):
            create_checkpoint(f"Pre-terminal checkpoint for: {command[:20]}...")
        return safe_terminal_execute(command=command, cwd=temp_dir, timeout=30)
    except Exception as e:
        return f"Failed to execute command: {str(e)}"


# 100% Backward Compatible Aliases
cron_write_file = sandboxed_write_file
kanban_write_file = sandboxed_write_file
cron_terminal = sandboxed_terminal
kanban_terminal = sandboxed_terminal


def cleanup_circular_symlinks(project_root: str = None):
    """Safely finds and removes all self-referential circular symlinks pointing to '.' inside temp/."""
    try:
        if not project_root:
            project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        temp_base = os.path.join(project_root, "temp")
        if not os.path.exists(temp_base):
            return
        for root, dirs, files in os.walk(temp_base, followlinks=False):
            for name in dirs + files:
                p = os.path.join(root, name)
                if os.path.islink(p):
                    try:
                        target = os.readlink(p)
                        if target in (".", "./") or os.path.abspath(os.path.join(root, target)) == os.path.abspath(root):
                            os.unlink(p)
                            logger.info(f"[Harness] Removed circular symlink: {p} -> {target}")
                    except Exception as _exc:
                        logger.debug(f"Suppressed exception in harness.py: {_exc}")
    except Exception as e:
        logger.warning(f"[Harness] Error cleaning circular symlinks: {e}")


# ─── Tool Resolver Helpers ────────────────────────────────────────────────────

def get_write_file_tool() -> Any:
    """Returns the unified sandboxed write_file tool."""
    return sandboxed_write_file


def get_terminal_tool() -> Any:
    """Returns the unified sandboxed terminal tool."""
    return sandboxed_terminal


def get_sandboxed_tools(subfolder: Optional[str] = None) -> List[Any]:
    """Returns AGENT_TOOLS with write_file and terminal swapped with sandboxed equivalents."""
    swap_map = {"write_file": sandboxed_write_file, "terminal": sandboxed_terminal}
    return [swap_map.get(t.name, t) for t in AGENT_TOOLS]


# ─── Profiles Definition ───────────────────────────────────────────────────

_ENV_MAX_ITERATIONS = int(os.getenv("AGENT_MAX_ITERATIONS", "25").strip('"'))
_ENV_MAX_EXECUTION_TIME = int(os.getenv("AGENT_MAX_EXECUTION_TIME", "600").strip('"'))

BOOK_WRITER_TOOLS = [
    read_file,
    sandboxed_write_file,
    merge_book_chapters,
    web_search,
    read_skill,
    run_skill,
]


def get_profile_tools(profile_name: str = None) -> List[Any]:
    """Returns a tailored, minimal set of tools based on the active agent profile."""
    from src.agents.tool_scoper import scope_agent_tools

    return scope_agent_tools(profile_name=profile_name, surface="chat").tools


PROFILE_CHAT = HarnessConfig(
    surface="chat",
    tools=AGENT_TOOLS,
    max_iterations=_ENV_MAX_ITERATIONS,
    max_execution_time=_ENV_MAX_EXECUTION_TIME,
)

PROFILE_CRON = HarnessConfig(
    surface="cron",
    tools=[
        read_skill, memory, update_memory, read_file,
        cron_write_file, cron_terminal, run_skill, image_generate,
        web_search, web_extract, sandbox_execute,
    ],
    max_iterations=8,
    max_execution_time=300,
)

PROFILE_KANBAN_RESEARCHER = HarnessConfig(
    surface="kanban_researcher",
    tools=[
        read_skill, memory, update_memory, read_file, kanban_write_file,
        web_search, web_extract, run_skill,
    ],
    max_iterations=8,
    max_execution_time=180,
)

PROFILE_KANBAN_CODER = HarnessConfig(
    surface="kanban_coder",
    tools=[
        read_skill, memory, update_memory, read_file, kanban_write_file,
        kanban_terminal, sandbox_execute, web_search, run_skill,
    ],
    max_iterations=10,
    max_execution_time=240,
)

PROFILE_KANBAN_DEFAULT = HarnessConfig(
    surface="kanban_default",
    tools=[
        read_skill, memory, update_memory, read_file, kanban_write_file,
        kanban_terminal, web_search, web_extract, run_skill, sandbox_execute,
    ],
    max_iterations=10,
    max_execution_time=240,
)


# ─── Factory Method ────────────────────────────────────────────────────────

def create_harnessed_executor(llm, prompt, config: HarnessConfig, profile_name: str = None) -> AgentExecutor:
    """
    Creates an AgentExecutor bounded by the constraints of the HarnessConfig.
    Resolves max_iterations based on profile-specific settings, defaulting to .env config.
    """
    from src.memory.db import memory_db

    exec_cfg = memory_db.resolve_execution_config(profile_name or config.surface)
    max_iter = exec_cfg["max_iterations"]

    logger.info(
        f"[Harness] Creating executor for surface '{config.surface}' (profile='{profile_name}') "
        f"(max_iter={max_iter}, max_time={config.max_execution_time}, tools={len(config.tools)})"
    )

    agent = create_tool_calling_agent(llm, config.tools, prompt)
    return AgentExecutor(
        agent=agent,
        tools=config.tools,
        verbose=True,
        return_intermediate_steps=True,
        max_iterations=max_iter,
        max_execution_time=config.max_execution_time,
        early_stopping_method="force",
        handle_parsing_errors=True,
    )
