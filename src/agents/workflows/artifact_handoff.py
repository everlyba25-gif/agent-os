"""Workflow artifact resolution and run workspace handoff helpers."""

from __future__ import annotations

import os
import shutil
import time
from typing import Dict, List, Optional, Tuple

from src.agents.harness import cleanup_circular_symlinks
from src.utils.logging import get_logger

logger = get_logger(__name__)


def _resolve_and_read_artifacts(
    task: dict, search_dirs: List[str]
) -> Tuple[List[Dict[str, str]], Optional[str]]:
    """
    Resolves and reads literal contents of all input artifacts for the task.
    Returns (artifacts_data, output_artifact_path).
    """
    raw_inputs = (
        task.get("input_artifacts")
        or task.get("inputArtifacts")
        or task.get("input_artifact")
        or task.get("inputArtifact")
        or []
    )
    if isinstance(raw_inputs, str):
        raw_inputs = [raw_inputs]
    elif isinstance(raw_inputs, dict):
        raw_inputs = [raw_inputs.get("path", "")]

    input_paths: List[str] = []
    for item in raw_inputs:
        if isinstance(item, str) and item.strip():
            input_paths.append(item.strip())
        elif isinstance(item, dict) and item.get("path"):
            input_paths.append(str(item["path"]).strip())

    artifacts_data: List[Dict[str, str]] = []
    for art_path in input_paths:
        resolved_content = None
        found_path = None
        candidate_paths: List[str] = []
        if os.path.isabs(art_path):
            candidate_paths.append(art_path)
        else:
            for s_dir in search_dirs:
                if s_dir:
                    candidate_paths.append(os.path.join(s_dir, art_path))
            candidate_paths.append(os.path.abspath(art_path))

        for cand in candidate_paths:
            if os.path.isfile(cand):
                try:
                    with open(cand, "r", encoding="utf-8", errors="replace") as f:
                        resolved_content = f.read(50000)
                        found_path = cand
                        break
                except (OSError, UnicodeDecodeError) as read_err:
                    logger.warning(f"[Harness] Error reading artifact at {cand}: {read_err}")

        if resolved_content is not None:
            artifacts_data.append(
                {
                    "path": art_path,
                    "resolved_path": found_path,
                    "content": resolved_content,
                }
            )
        else:
            artifacts_data.append(
                {
                    "path": art_path,
                    "resolved_path": None,
                    "content": f"[Note: Artifact file '{art_path}' does not exist on disk yet.]",
                }
            )

    output_art = (
        task.get("output_artifact")
        or task.get("outputArtifact")
        or task.get("output_artifact_path")
    )
    if isinstance(output_art, dict):
        output_art = output_art.get("path")
    if output_art and isinstance(output_art, str):
        output_art = output_art.strip()
    else:
        output_art = None

    return artifacts_data, output_art


def _run_has_deliverables(run_path: str) -> bool:
    """Return True if a run workspace already produced final user-facing deliverables."""
    deliverable_exts = (".pdf", ".epub", ".docx", ".mp4", ".mp3")
    deliverable_names = {"build_outputs.json", "book.html"}
    for _root, _dirs, files in os.walk(run_path):
        for fname in files:
            low = fname.lower()
            if low in deliverable_names or low.endswith(deliverable_exts):
                return True
    return False


def prune_old_run_workspaces(
    runs_dir: str,
    current_folder: Optional[str] = None,
    max_incomplete_runs: int = 5,
    max_completed_runs: int = 20,
) -> None:
    """Prune old incomplete workspaces beyond retention while protecting completed deliverables."""
    if not os.path.exists(runs_dir):
        return
    all_runs = sorted(
        [d for d in os.listdir(runs_dir) if os.path.isdir(os.path.join(runs_dir, d))]
    )
    completed_runs: List[str] = []
    incomplete_runs: List[str] = []
    for d in all_runs:
        if current_folder and d == current_folder:
            continue
        p = os.path.join(runs_dir, d)
        if _run_has_deliverables(p):
            completed_runs.append(d)
        else:
            incomplete_runs.append(d)

    prune_targets: List[str] = []
    if max_incomplete_runs >= 0 and len(incomplete_runs) > max_incomplete_runs:
        prune_targets.extend(incomplete_runs[:-max_incomplete_runs] if max_incomplete_runs > 0 else incomplete_runs)
    if max_completed_runs >= 0 and len(completed_runs) > max_completed_runs:
        prune_targets.extend(completed_runs[:-max_completed_runs] if max_completed_runs > 0 else completed_runs)

    for old_run in prune_targets:
        old_path = os.path.join(runs_dir, old_run)
        shutil.rmtree(old_path, ignore_errors=True)
        logger.info(f"[Harness] Pruned old run workspace: {old_path}")


def prepare_run_workspace(
    project_root: str,
    clean_workflow_id: str,
    run_id: str,
    is_resume: bool = False,
    max_retained_runs: int = 5,
) -> Tuple[str, str]:
    """Prepares an isolated run folder, maintains 'latest' symlink, and prunes old runs."""
    wf_base_dir = os.path.join(project_root, "temp", "workflows", f"workflow_{clean_workflow_id}")
    runs_dir = os.path.join(wf_base_dir, "runs")

    run_folder_name = None
    if is_resume and os.path.isdir(runs_dir):
        for d in sorted(os.listdir(runs_dir), reverse=True):
            if d.endswith(f"_{run_id[:6]}") or f"_{run_id[:6]}" in d:
                run_folder_name = d
                break

    if not run_folder_name:
        run_folder_name = f"{time.strftime('%Y%m%d_%H%M%S')}_{run_id[:6]}"

    workflow_subfolder = f"workflows/workflow_{clean_workflow_id}/runs/{run_folder_name}"
    cleanup_circular_symlinks(project_root)

    target_temp_dir = os.path.join(project_root, "temp", workflow_subfolder)
    os.makedirs(target_temp_dir, exist_ok=True)

    latest_symlink = os.path.join(wf_base_dir, "latest")
    try:
        if os.path.islink(latest_symlink) or os.path.exists(latest_symlink):
            os.remove(latest_symlink)
        rel_target = os.path.join("runs", run_folder_name)
        os.symlink(rel_target, latest_symlink)
    except OSError as _e:
        logger.warning(f"[Harness] Could not update 'latest' symlink: {_e}")

    try:
        prune_old_run_workspaces(
            runs_dir,
            current_folder=run_folder_name,
            max_incomplete_runs=max_retained_runs,
        )
    except OSError as _e:
        logger.warning(f"[Harness] Auto-retention cleanup warning: {_e}")

    return workflow_subfolder, target_temp_dir
