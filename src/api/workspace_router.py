"""
workspace_router.py — Secure filesystem browser and workspace file management API.
Provides directory traversal protection and lists workspace files/folders without unnecessary HTTP uploads.
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional, List
from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException, Query, UploadFile, File

router = APIRouter(prefix="/api/workspace", tags=["Workspace"])

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


class NativePickerRequest(BaseModel):
    mode: str = Field("file", description="'file' or 'folder'")
    initial_path: Optional[str] = Field("temp", description="Initial directory to open")
    prompt: Optional[str] = Field(None, description="Custom prompt title in native dialog")


def _is_container() -> bool:
    """Check if running inside a Docker or containerized environment."""
    if os.path.exists("/.dockerenv"):
        return True
    if os.getenv("DOCKER_CONTAINER", "").lower() in ("true", "1", "yes"):
        return True
    if os.getenv("CONTAINER", "").lower() in ("docker", "podman"):
        return True
    return False


def _is_native_picker_supported() -> bool:
    """Determine whether the host environment supports popping up an OS native dialog."""
    mode = os.getenv("AGENT_OS_FILE_PICKER_MODE", "auto").strip().lower()
    if mode == "workspace":
        return False
    if mode == "native":
        return True

    # auto mode:
    if _is_container():
        return False

    if sys.platform == "darwin":
        return shutil.which("osascript") is not None
    elif sys.platform.startswith("linux"):
        has_display = bool(os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY"))
        has_tool = bool(shutil.which("zenity") or shutil.which("kdialog"))
        return has_display and has_tool
    elif sys.platform == "win32":
        return True

    return False

# Sensitive items that must never be exposed or browsed
EXCLUDED_NAMES = {
    ".git",
    ".github",
    ".superpowers",
    ".pytest_cache",
    ".pytest-cache",
    ".codegraph",
    "node_modules",
    "venv",
    "__pycache__",
    ".DS_Store",
}


def _is_sensitive(name: str) -> bool:
    """Check if file or directory name is sensitive or should be hidden."""
    if name in EXCLUDED_NAMES:
        return True
    if name.startswith(".env"):
        return True
    if name.endswith(".pyc") or name.endswith(".pyo"):
        return True
    return False


def _resolve_safe_path(rel_path: str) -> Path:
    """Resolve and enforce that rel_path stays strictly inside PROJECT_ROOT."""
    clean_p = rel_path.strip().lstrip("/\\")
    target = (PROJECT_ROOT / clean_p).resolve()
    root_resolved = PROJECT_ROOT.resolve()

    # Path traversal guard
    if target != root_resolved and root_resolved not in target.parents:
        raise HTTPException(
            status_code=403,
            detail="Access denied: Target path escapes project workspace."
        )

    return target


@router.get("/fs")
def list_workspace_fs(
    path: str = Query("temp", description="Relative path within workspace"),
    mode: str = Query("all", description="Selection mode: file, folder, all"),
    extensions: str = Query("", description="Comma-separated allowed extensions (e.g. '.txt,.md')")
):
    """
    List contents of a workspace directory for direct path selection.
    Safely restricted to the project root with path traversal protection.
    """
    target_path = _resolve_safe_path(path)

    if not target_path.exists():
        # If default temp doesn't exist, create it
        if path.strip().strip("/") == "temp":
            target_path.mkdir(parents=True, exist_ok=True)
        else:
            raise HTTPException(status_code=404, detail=f"Directory '{path}' not found.")

    if not target_path.is_dir():
        raise HTTPException(status_code=400, detail=f"Path '{path}' is not a directory.")

    root_resolved = PROJECT_ROOT.resolve()
    rel_current = "" if target_path == root_resolved else target_path.relative_to(root_resolved).as_posix()
    rel_parent = ""
    if target_path != root_resolved:
        parent_dir = target_path.parent
        rel_parent = "" if parent_dir == root_resolved else parent_dir.relative_to(root_resolved).as_posix()

    allowed_exts = set()
    if extensions.strip():
        allowed_exts = {e.strip().lower() if e.strip().startswith(".") else f".{e.strip().lower()}" for e in extensions.split(",") if e.strip()}

    items = []
    try:
        with os.scandir(target_path) as entries:
            for entry in entries:
                if _is_sensitive(entry.name):
                    continue

                is_dir = entry.is_dir(follow_symlinks=False)
                entry_path = Path(entry.path)
                ext = entry_path.suffix.lower() if not is_dir else ""

                # Apply extension filter to files
                if not is_dir and allowed_exts and ext not in allowed_exts:
                    continue

                try:
                    stat = entry.stat(follow_symlinks=False)
                    size = stat.st_size if not is_dir else 0
                    mtime = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat()
                except Exception:
                    size = 0
                    mtime = ""

                item_rel = entry_path.relative_to(root_resolved).as_posix()
                items.append({
                    "name": entry.name,
                    "path": item_rel,
                    "is_dir": is_dir,
                    "size": size,
                    "extension": ext,
                    "modified_at": mtime
                })
    except PermissionError:
        raise HTTPException(status_code=403, detail="Permission denied reading directory.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading directory: {str(e)}")

    # Sort: directories first (alphabetical), then files (alphabetical)
    items.sort(key=lambda x: (not x["is_dir"], x["name"].lower()))

    return {
        "current_path": rel_current,
        "parent_path": rel_parent,
        "items": items
    }


@router.post("/upload")
async def upload_to_workspace(
    file: UploadFile = File(...),
    target_dir: str = Query("temp", description="Destination directory in workspace")
):
    """
    Optional upload endpoint for copying files into the workspace (e.g. temp/).
    Only invoked when explicit upload is requested.
    """
    dest_dir = _resolve_safe_path(target_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)

    safe_name = os.path.basename(file.filename or "uploaded_file").replace("..", "_")
    target_file = dest_dir / safe_name

    try:
        with open(target_file, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        size = target_file.stat().st_size
        rel_path = target_file.relative_to(PROJECT_ROOT.resolve()).as_posix()

        return {
            "status": "success",
            "filename": safe_name,
            "path": rel_path,
            "size": size
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload file: {str(e)}")


@router.get("/capabilities")
def get_workspace_capabilities():
    """
    Returns environment capabilities regarding file browsing and native OS dialog support.
    """
    is_cont = _is_container()
    native_supported = _is_native_picker_supported()
    mode = os.getenv("AGENT_OS_FILE_PICKER_MODE", "auto").strip().lower()
    resolved = "native" if native_supported else "workspace"

    return {
        "native_picker_supported": native_supported,
        "platform": sys.platform,
        "is_container": is_cont,
        "picker_mode": mode,
        "resolved_mode": resolved,
    }


@router.post("/native-picker")
def open_native_picker(req: NativePickerRequest):
    """
    Trigger the host operating system's native file or folder picker dialog (e.g. macOS Finder).
    Returns absolute path and relative path (if within workspace root).
    """
    if not _is_native_picker_supported():
        raise HTTPException(
            status_code=400,
            detail="Native file picker is not available in container or headless mode. Please use workspace browser."
        )

    mode = req.mode.lower().strip()
    if mode not in ("file", "folder"):
        raise HTTPException(status_code=400, detail="mode must be either 'file' or 'folder'")

    root_resolved = PROJECT_ROOT.resolve()

    # Determine initial directory
    initial_dir = root_resolved
    if req.initial_path:
        candidate = (root_resolved / req.initial_path.strip().lstrip("/\\")).resolve()
        if candidate.exists() and candidate.is_dir():
            initial_dir = candidate

    prompt_text = req.prompt or ("Chọn tệp cho Agent OS" if mode == "file" else "Chọn thư mục cho Agent OS")
    safe_prompt = prompt_text.replace('"', '\\"')
    safe_initial = initial_dir.as_posix().replace('"', '\\"')

    if sys.platform == "darwin":
        if mode == "folder":
            script = f'set chosenFolder to choose folder with prompt "{safe_prompt}" default location (POSIX file "{safe_initial}")\nPOSIX path of chosenFolder'
        else:
            script = f'set chosenFile to choose file with prompt "{safe_prompt}" default location (POSIX file "{safe_initial}")\nPOSIX path of chosenFile'

        try:
            result = subprocess.run(
                ["osascript", "-e", script],
                capture_output=True,
                text=True,
                timeout=120
            )
        except subprocess.TimeoutExpired:
            raise HTTPException(status_code=408, detail="Native dialog timed out after 120s.")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to trigger native picker: {str(e)}")

        if result.returncode != 0:
            err = result.stderr.strip()
            # User canceled in macOS AppleScript produces error code -128 or "User canceled"
            if "User canceled" in err or "-128" in err:
                return {
                    "canceled": True,
                    "path": None,
                    "relative_path": None
                }
            raise HTTPException(status_code=500, detail=f"Native picker error: {err}")

        raw_path = result.stdout.strip().rstrip("/")
        if not raw_path:
            return {
                "canceled": True,
                "path": None,
                "relative_path": None
            }

        chosen_path = Path(raw_path).resolve()
        rel_p = None
        if chosen_path == root_resolved:
            rel_p = ""
        elif root_resolved in chosen_path.parents:
            rel_p = chosen_path.relative_to(root_resolved).as_posix()

        return {
            "canceled": False,
            "path": chosen_path.as_posix(),
            "relative_path": rel_p
        }

    raise HTTPException(status_code=501, detail=f"Native picker not implemented for platform '{sys.platform}'")
