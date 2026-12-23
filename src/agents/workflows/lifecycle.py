"""Workflow DAG lifecycle controls, resumption, and HITL approval handling."""

from __future__ import annotations
import glob as _glob
import json
import os
import shutil
import signal
import sys
import threading
import time
import uuid
from typing import Any, Dict, List, Optional, Set, Tuple

from src.agents.cancellation import active_workflow_cancels
from src.api.workflow_sse import workflow_broadcaster
from src.memory.db import memory_db
from src.utils.logging import get_logger

logger = get_logger(__name__)

_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))


class UpstreamNodeError(ValueError):
    """Raised when retrying from a node whose upstream dependencies have errors or are incomplete."""


def _clean_wf_id(crew_id: str) -> str:
    return str(crew_id).replace("workflows_", "").replace("workflow_", "").replace("workflow-", "")


def save_run_variables(crew_id: str, run_id: str, variables: Optional[Dict[str, Any]]) -> None:
    """Persist initial run variables for a workflow run so retry/resume preserves variable substitution."""
    if not variables or not run_id:
        return
    clean_id = _clean_wf_id(crew_id)
    wf_dir = os.path.join(_PROJECT_ROOT, "temp", "workflows", f"workflow_{clean_id}")
    try:
        os.makedirs(wf_dir, exist_ok=True)
        vars_path = os.path.join(wf_dir, f".run_vars_{run_id}.json")
        with open(vars_path, "w", encoding="utf-8") as f:
            json.dump(variables, f, ensure_ascii=False)
    except Exception as exc:
        logger.warning(f"[Harness] Could not persist run variables for {crew_id}/{run_id}: {exc}")


def load_run_variables(crew_id: str, run_id: str) -> Dict[str, Any]:
    """Load persisted run variables for a workflow run if present."""
    if not run_id:
        return {}
    clean_id = _clean_wf_id(crew_id)
    vars_path = os.path.join(_PROJECT_ROOT, "temp", "workflows", f"workflow_{clean_id}", f".run_vars_{run_id}.json")
    if not os.path.isfile(vars_path):
        return {}
    try:
        with open(vars_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception as exc:
        logger.warning(f"[Harness] Could not load run variables for {crew_id}/{run_id}: {exc}")
        return {}


def get_upstream_ancestor_ids(target_node_id: str, tasks: List[Dict], edges: List[Dict]) -> List[str]:
    """Return all non-loop ancestor node IDs of target_node_id in BFS order."""
    adj_in: Dict[str, List[str]] = {t["id"]: [] for t in tasks if t.get("id")}
    for e in edges:
        if e.get("is_loop"):
            continue
        f = e.get("from_node", e.get("from"))
        t = e.get("to_node", e.get("to"))
        if t in adj_in and f:
            adj_in[t].append(f)

    ancestors: List[str] = []
    visited = {target_node_id}
    queue = list(adj_in.get(target_node_id, []))
    while queue:
        curr = queue.pop(0)
        if curr in visited:
            continue
        visited.add(curr)
        ancestors.append(curr)
        for parent in adj_in.get(curr, []):
            if parent not in visited:
                queue.append(parent)
    return ancestors


def validate_resume_upstream(
    crew_id: str,
    run_id: str,
    target_node_id: str,
    tasks: List[Dict],
    edges: List[Dict],
) -> Tuple[bool, Optional[str]]:
    """Ensure all non-loop upstream ancestors of target_node_id completed without error."""
    ancestors = get_upstream_ancestor_ids(target_node_id, tasks, edges)
    if not ancestors:
        return True, None

    existing_rows = memory_db.get_workflow_results(crew_id, run_id=run_id)
    status_by_node = {r.get("node_id"): r.get("status") for r in existing_rows}
    labels_by_id = {t.get("id"): (t.get("label") or t.get("id")) for t in tasks}

    for anc_id in ancestors:
        st = status_by_node.get(anc_id)
        if st not in ("done", "skipped"):
            anc_label = labels_by_id.get(anc_id, anc_id)
            if st in ("error", "aborted", "rejected"):
                return (
                    False,
                    f"Không thể chạy lại từ node này vì node phía trước '{anc_label}' đang bị lỗi hoặc đã dừng ({st}).",
                )
            return (
                False,
                f"Không thể chạy lại từ node này vì node phía trước '{anc_label}' chưa hoàn thành ({st or 'idle'}).",
            )
    return True, None


def _engine_attr(name: str, fallback: Any) -> Any:
    """Resolve attribute via engine facade so test monkeypatches on engine.* apply."""
    eng = sys.modules.get("src.agents.workflows.engine")
    if eng is not None and hasattr(eng, name):
        return getattr(eng, name)
    return fallback


def stop_workflow_execution(crew_id: str) -> bool:
    """Forcibly cancels a running DAG workflow, setting abort flags and updating DB status."""
    logger.info(f"[Harness] Stop workflow requested for crew_id='{crew_id}'")

    cancel_evt = active_workflow_cancels.get(crew_id)
    if cancel_evt:
        cancel_evt.set()

    try:
        with memory_db.connection_scope() as conn:
            c = conn.cursor()
            c.execute(
                "UPDATE workflow_node_results SET status = 'aborted', result = 'Workflow stopped by user', updated_at = ? "
                "WHERE crew_id = ? AND status IN ('running', 'in_progress', 'pending', 'idle')",
                (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), crew_id),
            )
    except Exception as e:
        logger.error(f"Failed to update workflow_node_results DB during stop: {e}")

    return True


def dispatch_workflow_layer(
    crew_id: str,
    tasks: List[Dict],
    edges: List[Dict],
    kanban_task_id: Optional[int] = None,
    run_id: Optional[str] = None,
    is_resume: bool = False,
):
    """Dispatches a DAG workflow to execute asynchronously in a background thread."""
    from src.agents.workflows.dag_scheduler import _execute_dag_workflow

    cancel_evt = threading.Event()
    active_workflow_cancels[crew_id] = cancel_evt

    thread = threading.Thread(
        target=_execute_dag_workflow,
        args=(crew_id, tasks, edges, cancel_evt, kanban_task_id, run_id, is_resume),
    )
    thread.daemon = True
    thread.start()


def _safe_unlink(path: str, root_dir: str) -> None:
    """Remove a file only if its resolved path is strictly inside `root_dir`."""
    try:
        real_p = os.path.realpath(path)
        if real_p.startswith(root_dir + os.sep) and os.path.isfile(real_p):
            os.remove(real_p)
    except OSError as exc:
        logger.debug(f"[Harness] Could not remove stale file '{path}': {exc}")


def _safe_rmtree(path: str, root_dir: str) -> None:
    """Remove a directory tree only if its resolved path is strictly inside `root_dir`."""
    try:
        real_p = os.path.realpath(path)
        if real_p.startswith(root_dir + os.sep) and os.path.isdir(real_p):
            shutil.rmtree(real_p, ignore_errors=True)
    except OSError as exc:
        logger.debug(f"[Harness] Could not remove stale dir '{path}': {exc}")


def _terminate_stale_batch_pid(pid_file: str) -> None:
    """Terminate an active translate-batches subprocess if its PID marker is still alive."""
    if not os.path.isfile(pid_file):
        return
    try:
        pid = int(open(pid_file, "r", encoding="utf-8").read().strip())
        if pid > 0 and pid != os.getpid():
            os.kill(pid, signal.SIGTERM)
    except Exception:
        pass


def _resolve_translate_book_temp_dirs(target_run_dir: str) -> List[str]:
    """Find translate-book *_temp directories strictly inside `target_run_dir`."""
    found: List[str] = []
    target_real = os.path.realpath(target_run_dir)
    marker = os.path.join(target_run_dir, ".translate_book_temp_dir.txt")
    if os.path.isfile(marker):
        try:
            raw = open(marker, "r", encoding="utf-8").read().strip()
            if raw:
                # Handle both absolute and relative paths in marker
                cand = raw if os.path.isabs(raw) else os.path.join(target_run_dir, raw)
                real_c = os.path.realpath(cand)
                # Check if the resolved path is inside target_run_dir (using realpath for both)
                if real_c.startswith(target_real + os.sep) and os.path.isdir(real_c):
                    found.append(real_c)
        except OSError:
            pass

    # Fallback: scan for directories containing manifest.json or chunk*.md
    try:
        for entry in os.listdir(target_run_dir):
            sub = os.path.realpath(os.path.join(target_run_dir, entry))
            if not sub.startswith(target_real + os.sep) or not os.path.isdir(sub) or sub in found:
                continue
            if os.path.isfile(os.path.join(sub, "manifest.json")) or _glob.glob(os.path.join(sub, "chunk*.md")):
                found.append(sub)
    except OSError:
        pass
    return found


def _cleanup_reset_node_workspace_artifacts(
    crew_id: str,
    run_id: str,
    to_reset: Set[str],
    tasks: List[Dict[str, Any]],
) -> None:
    """Remove stale workspace artifacts produced by `to_reset` nodes so retried nodes start from 0%."""
    clean_id = _clean_wf_id(crew_id)
    runs_dir = os.path.join(_PROJECT_ROOT, "temp", "workflows", f"workflow_{clean_id}", "runs")
    if not run_id or not os.path.isdir(runs_dir):
        return

    target_run_dir = None
    for d in sorted(os.listdir(runs_dir), reverse=True):
        if d.endswith(f"_{run_id[:6]}") or f"_{run_id[:6]}" in d:
            target_run_dir = os.path.realpath(os.path.join(runs_dir, d))
            break
    if not target_run_dir or not os.path.isdir(target_run_dir):
        return

    # 1. Remove declared output_artifact files of reset nodes
    for t in tasks:
        if t.get("id") not in to_reset:
            continue
        out_art = t.get("output_artifact") or t.get("outputArtifact") or t.get("output_artifact_path")
        if isinstance(out_art, dict):
            out_art = out_art.get("path")
        if isinstance(out_art, str) and out_art.strip() and not os.path.isabs(out_art.strip()):
            _safe_unlink(os.path.join(target_run_dir, out_art.strip()), target_run_dir)

    # 1b. Remove declarative workspace_outputs declared on reset nodes (string or list of files/globs/dirs)
    target_real = os.path.realpath(target_run_dir)
    for t in tasks:
        if t.get("id") not in to_reset:
            continue
        raw_outs = t.get("workspace_outputs") or t.get("workspaceOutputs")
        if not raw_outs:
            continue
        patterns = [raw_outs] if isinstance(raw_outs, str) else list(raw_outs) if isinstance(raw_outs, (list, tuple)) else []
        for pat in patterns:
            if not isinstance(pat, str) or not pat.strip() or os.path.isabs(pat.strip()):
                continue
            full_pat = os.path.join(target_real, pat.strip())
            matches = _glob.glob(full_pat, recursive=True)
            if not matches and os.path.exists(full_pat):
                matches = [full_pat]
            for m in matches:
                real_m = os.path.realpath(m)
                if not real_m.startswith(target_real + os.sep):
                    continue
                if os.path.isdir(real_m):
                    _safe_rmtree(real_m, target_real)
                elif os.path.isfile(real_m):
                    _safe_unlink(real_m, target_real)

    # 2. Clean translate-book intermediate/output files belonging to reset nodes
    if to_reset & {"prepare-request", "convert-split", "ensure-glossary", "translate-batches"}:
        _safe_unlink(os.path.join(target_run_dir, "translate_progress.json"), target_run_dir)
    if "prepare-request" in to_reset:
        _safe_unlink(os.path.join(target_run_dir, "translate-book-request.json"), target_run_dir)

    tb_temp_dirs = _resolve_translate_book_temp_dirs(target_run_dir)
    if not tb_temp_dirs and (to_reset & {"prepare-request", "convert-split", "ensure-glossary", "translate-batches", "translate-title", "merge-and-build"}):
        logger.warning(f"[Harness] translate-book temp dirs not found in {target_run_dir} for reset nodes: {to_reset & {'prepare-request', 'convert-split', 'ensure-glossary', 'translate-batches', 'translate-title', 'merge-and-build'}}")
    if to_reset & {"prepare-request", "convert-split"}:
        for td in tb_temp_dirs:
            _terminate_stale_batch_pid(os.path.join(td, ".translate_batches.pid"))
            _safe_rmtree(td, target_run_dir)
        _safe_unlink(os.path.join(target_run_dir, ".translate_book_temp_dir.txt"), target_run_dir)
    else:
        for td in tb_temp_dirs:
            if "ensure-glossary" in to_reset:
                _safe_unlink(os.path.join(td, "glossary.json"), target_run_dir)
            if "translate-batches" in to_reset:
                _terminate_stale_batch_pid(os.path.join(td, ".translate_batches.pid"))
                for pattern in ("output_*.md", "output_*.meta.json"):
                    for p in _glob.glob(os.path.join(td, pattern)):
                        _safe_unlink(p, target_run_dir)
                for state_name in (
                    "run_state.json",
                    "chunk_attempts.json",
                    "failed_chunks.json",
                    "current_batch_ids.txt",
                    "record_ids.txt",
                    "pending_merge_proposal.json",
                    "merge_decisions.json",
                    ".translate_batches.pid",
                ):
                    _safe_unlink(os.path.join(td, state_name), target_run_dir)
                glossary_path = os.path.join(td, "glossary.json")
                if "ensure-glossary" not in to_reset and os.path.isfile(glossary_path):
                    try:
                        g_data = json.loads(open(glossary_path, "r", encoding="utf-8").read())
                        if isinstance(g_data, dict) and g_data.get("applied_meta_hashes"):
                            g_data["applied_meta_hashes"] = {}
                            with open(glossary_path, "w", encoding="utf-8") as gf:
                                json.dump(g_data, gf, ensure_ascii=False, indent=2)
                                gf.write("\n")
                    except Exception:
                        pass
            if "translate-title" in to_reset:
                for title_name in ("title.txt", "export_name.txt"):
                    _safe_unlink(os.path.join(td, title_name), target_run_dir)
            if "merge-and-build" in to_reset:
                for built_pat in (
                    "build_outputs.json",
                    "export_copies.json",
                    ".requested_formats.json",
                    "book.html",
                    "book_doc.html",
                    "output.md",
                    "*.pdf",
                    "*.epub",
                    "*.docx",
                ):
                    for base in (td, target_run_dir):
                        for p in _glob.glob(os.path.join(base, built_pat)):
                            _safe_unlink(p, target_run_dir)

    # 3. Clean video-dubbing intermediate/output files belonging to reset nodes
    dubbing_file_cleanup = {
        "extract-audio": ("dubbing_original_audio.wav", "dubbing_original_audio.mp3"),
        "transcribe": ("dubbing_transcript_en.json",),
        "merge-stt-transcripts": ("dubbing_transcript_en.json",),
        "merge-subtitles": ("dubbing_transcript_vi.json",),
        "tts-generate": ("dubbing_vi_audio.mp3", "dubbing_vi_audio.wav"),
        "generate-preview-html": ("preview_player.html",),
        "merge-video": ("output_dubbed_vi.mp4",),
    }
    for nid, rel_names in dubbing_file_cleanup.items():
        if nid in to_reset:
            for rel in rel_names:
                _safe_unlink(os.path.join(target_run_dir, rel), target_run_dir)
    if "split-audio" in to_reset:
        _safe_rmtree(os.path.join(target_run_dir, "audio_chunks"), target_run_dir)
    elif "transcribe-parallel" in to_reset:
        for p in _glob.glob(os.path.join(target_run_dir, "audio_chunks", "*_transcript.json")):
            _safe_unlink(p, target_run_dir)
    if "split-subtitles" in to_reset:
        _safe_rmtree(os.path.join(target_run_dir, "sub_blocks"), target_run_dir)
    elif "translate-parallel" in to_reset:
        for p in _glob.glob(os.path.join(target_run_dir, "sub_blocks", "*_vi.json")):
            _safe_unlink(p, target_run_dir)


def resume_from_node(
    crew_id: str,
    run_id: str,
    target_node_id: str,
    override_prompt: Optional[str] = None,
    variables: Optional[Dict[str, Any]] = None,
) -> bool:
    """
    Resumes/retries execution of a workflow from target_node_id without re-running earlier completed nodes.
    Validates that all upstream ancestors finished without errors, resets target_node_id and its non-loop
    descendants to 'idle', preserves run variables, optionally overrides prompt, and dispatches.
    """
    wf = memory_db.get_workflow(crew_id)
    if not wf:
        return False
    tasks = json.loads(wf["tasks"]) if isinstance(wf["tasks"], str) else wf["tasks"]
    edges = json.loads(wf["edges"]) if isinstance(wf["edges"], str) else wf["edges"]

    if not any(t.get("id") == target_node_id for t in tasks):
        logger.warning(f"[Harness] Target node '{target_node_id}' not found in workflow '{crew_id}'")
        return False

    ok_upstream, reason = validate_resume_upstream(crew_id, run_id, target_node_id, tasks, edges)
    if not ok_upstream:
        raise UpstreamNodeError(reason or "Các node phía trước có lỗi hoặc chưa hoàn thành.")

    adj_out = {t["id"]: [] for t in tasks}
    for e in edges:
        if e.get("is_loop"):
            continue
        f = e.get("from_node", e.get("from"))
        t = e.get("to_node", e.get("to"))
        if f in adj_out:
            adj_out[f].append(t)

    to_reset = {target_node_id}
    queue = [target_node_id]
    while queue:
        curr = queue.pop(0)
        for child in adj_out.get(curr, []):
            if child not in to_reset:
                to_reset.add(child)
                queue.append(child)

    with memory_db.connection_scope() as conn:
        c = conn.cursor()
        for nid in to_reset:
            c.execute(
                "UPDATE workflow_node_results "
                "SET status = 'idle', result = NULL, steps = NULL, duration_ms = NULL, updated_at = CURRENT_TIMESTAMP "
                "WHERE crew_id = ? AND run_id = ? AND node_id = ?",
                (crew_id, run_id, nid),
            )
        try:
            placeholders = ",".join("?" for _ in to_reset)
            c.execute(
                f"DELETE FROM workflow_checkpoints WHERE crew_id = ? AND run_id = ? AND node_id IN ({placeholders})",
                (crew_id, run_id, *to_reset),
            )
        except Exception as chk_del_err:
            logger.debug(f"[Harness] Skipped clearing workflow_checkpoints on retry: {chk_del_err}")

    _cleanup_reset_node_workspace_artifacts(crew_id, run_id, to_reset, tasks)

    merged_vars = load_run_variables(crew_id, run_id)
    if variables:
        merged_vars.update(variables)
        save_run_variables(crew_id, run_id, merged_vars)

    if merged_vars:
        from src.api.tools.workflow_tools import resolve_workflow_vars

        for t in tasks:
            for field in ("prompt", "condition"):
                if isinstance(t.get(field), str):
                    t[field] = resolve_workflow_vars(t[field], merged_vars)

    if override_prompt:
        for t in tasks:
            if t["id"] == target_node_id:
                t["prompt"] = override_prompt

    _engine_attr("dispatch_workflow_layer", dispatch_workflow_layer)(
        crew_id, tasks, edges, run_id=run_id, is_resume=True
    )
    return True


def process_approval_decision(
    crew_id: str,
    run_id: str,
    node_id: str,
    decision: str,
    feedback: Optional[str] = None,
) -> bool:
    """Records a human-in-the-loop approval decision in DB and updates the node result."""
    decision_clean = (decision or "").strip().upper()
    if decision_clean not in ("APPROVED", "REJECTED"):
        logger.warning(f"[Harness] Invalid approval decision '{decision}' for node {node_id}")
        return False

    status_str = "approved" if decision_clean == "APPROVED" else "rejected"
    node_status_str = "done" if decision_clean == "APPROVED" else "rejected"
    result_text = feedback if feedback else decision_clean

    try:
        with memory_db.connection_scope() as conn:
            c = conn.cursor()
            c.execute(
                "SELECT id FROM workflow_approvals WHERE crew_id = ? AND run_id = ? AND node_id = ?",
                (crew_id, run_id, node_id),
            )
            existing = c.fetchone()
            if existing:
                c.execute(
                    "UPDATE workflow_approvals SET status = ?, decision = ?, feedback = ?, resolved_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (status_str, decision_clean, feedback, existing[0]),
                )
            else:
                approval_id = str(uuid.uuid4())
                c.execute(
                    "INSERT INTO workflow_approvals (id, run_id, crew_id, node_id, status, decision, feedback, created_at, resolved_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)",
                    (approval_id, run_id, crew_id, node_id, status_str, decision_clean, feedback),
                )

        memory_db.update_workflow_node_status(
            crew_id,
            node_id,
            node_status_str,
            result_text,
            node_type="approval",
            run_id=run_id,
        )
        return True
    except Exception as e:
        logger.error(f"[Harness] Failed to process approval decision for node {node_id}: {e}")
        return False


def resume_after_approval(
    crew_id: str,
    run_id: str,
    node_id: str,
    decision: str,
    feedback: Optional[str] = None,
) -> bool:
    """
    Handles human-in-the-loop approval decision:
    - If APPROVED: records decision, marks node done, publishes SSE, and resumes workflow execution.
    - If REJECTED: records decision, marks node rejected, aborts downstream nodes in DB, publishes SSE, and marks workflow aborted.
    """
    decision_clean = (decision or "").strip().upper()
    if decision_clean not in ("APPROVED", "REJECTED"):
        return False

    wf = memory_db.get_workflow(crew_id)
    if not wf:
        logger.warning(f"[Harness] Workflow '{crew_id}' not found for resume_after_approval")
        return False

    tasks = json.loads(wf["tasks"]) if isinstance(wf["tasks"], str) else wf["tasks"]
    edges = json.loads(wf["edges"]) if isinstance(wf["edges"], str) else wf["edges"]

    if not any(t.get("id") == node_id for t in tasks):
        logger.warning(f"[Harness] Node '{node_id}' not found in workflow '{crew_id}'")
        return False

    ok = process_approval_decision(crew_id, run_id, node_id, decision_clean, feedback)
    if not ok:
        return False

    adj_out = {t["id"]: [] for t in tasks}
    for e in edges:
        f = e.get("from_node", e.get("from"))
        t = e.get("to_node", e.get("to"))
        if f in adj_out:
            adj_out[f].append(t)

    descendants = set()
    queue = list(adj_out.get(node_id, []))
    while queue:
        curr = queue.pop(0)
        if curr not in descendants:
            descendants.add(curr)
            queue.extend(adj_out.get(curr, []))

    if decision_clean == "APPROVED":
        try:
            workflow_broadcaster.publish_sync(
                run_id,
                "node_status_change",
                {
                    "node_id": node_id,
                    "status": "done",
                    "decision": "APPROVED",
                    "feedback": feedback,
                },
            )
        except Exception as sse_err:
            logger.debug(f"[SSE] Publish node approval error: {sse_err}")

        _engine_attr("dispatch_workflow_layer", dispatch_workflow_layer)(
            crew_id, tasks, edges, run_id=run_id, is_resume=True
        )
        return True

    with memory_db.connection_scope() as conn:
        c = conn.cursor()
        for desc_id in descendants:
            c.execute(
                "INSERT OR REPLACE INTO workflow_node_results "
                "(crew_id, node_id, run_id, status, result, updated_at) "
                "VALUES (?, ?, ?, 'aborted', ?, CURRENT_TIMESTAMP)",
                (crew_id, desc_id, run_id, f"Aborted: upstream approval node '{node_id}' was rejected"),
            )

    try:
        workflow_broadcaster.publish_sync(
            run_id,
            "node_status_change",
            {
                "node_id": node_id,
                "status": "rejected",
                "decision": "REJECTED",
                "feedback": feedback,
            },
        )
        for desc_id in descendants:
            workflow_broadcaster.publish_sync(
                run_id,
                "node_status_change",
                {
                    "node_id": desc_id,
                    "status": "aborted",
                    "reason": f"upstream approval node '{node_id}' was rejected",
                },
            )
        workflow_broadcaster.publish_sync(
            run_id,
            "workflow_finished",
            {"crew_id": crew_id, "run_id": run_id, "status": "aborted"},
        )
    except Exception as sse_err:
        logger.debug(f"[SSE] Publish rejection error: {sse_err}")

    try:
        memory_db.update_cron_run_status(run_id, "aborted")
    except Exception as cron_err:
        logger.debug(f"[Harness] Failed updating cron run status to aborted: {cron_err}")

    return True
