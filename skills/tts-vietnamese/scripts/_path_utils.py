"""
_path_utils.py — Shared path resolution utility for agent-os skill scripts.

Rule: ALL output files MUST be saved inside ./temp directory.
This matches the app-wide convention in tools.py:resolve_safe_write_path().
"""

import os


def get_project_root() -> str:
    """Returns the absolute path to the agent-os project root."""
    # This file lives at skills/<skill-name>/scripts/_path_utils.py
    # So project root is 3 levels up
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))


def get_temp_dir() -> str:
    """Returns the absolute path to the temp directory."""
    return os.path.join(get_project_root(), "temp")


def resolve_output_path(path: str) -> str:
    """
    Ensure any output path resolves inside ./temp directory.

    Rules:
    - If path is already inside project_root/temp/ → use as-is
    - If path starts with 'temp/' (relative) → resolve to project_root/temp/
    - If path is a bare filename (no directory) → put in project_root/temp/
    - If path is absolute and inside project → use as-is (trust it)
    - Anything else (external absolute, ~ paths, ../escapes) → redirect to temp/basename
    """
    project_root = get_project_root()
    temp_dir = get_temp_dir()
    home_dir = os.path.expanduser("~")

    # Expand ~ first
    if path.startswith("~"):
        path = os.path.join(home_dir, path[1:].lstrip("/\\"))

    # Resolve relative paths relative to project_root
    if not os.path.isabs(path):
        resolved = os.path.abspath(os.path.join(project_root, path))
    else:
        resolved = os.path.abspath(path)

    # If already inside temp dir → OK
    if resolved.startswith(temp_dir):
        return resolved

    # If inside project root but not temp → still allow (agent-os internal paths)
    if resolved.startswith(project_root):
        return resolved

    # External path → redirect basename to temp/
    basename = os.path.basename(resolved)
    redirected = os.path.join(temp_dir, basename)
    print(f"[path_utils] Redirected output path: {path!r} → {redirected!r}")
    return redirected


def ensure_output_dir(path: str) -> str:
    """Resolve output path to temp and create parent directories."""
    safe_path = resolve_output_path(path)
    os.makedirs(os.path.dirname(os.path.abspath(safe_path)), exist_ok=True)
    return safe_path
