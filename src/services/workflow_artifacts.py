"""Workflow artifact synchronization, dubbing preview discovery, and run history helpers."""

from __future__ import annotations

import datetime
import glob
import json
import logging
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


def _clean_workflow_id(crew_id: str) -> str:
    return str(crew_id).replace("workflows_", "").replace("workflow_", "").replace("workflow-", "")


def sync_workflow_to_json_file(
    crew_id: str,
    tasks: list,
    edges: list,
    name: Optional[str] = None,
    variables: Optional[dict] = None,
) -> None:
    """Finds existing workflow JSON on disk (in skills/ or workflows/) and updates it, or creates workflows/{crew_id}.json."""
    found_paths: List[Path] = []
    search_patterns = [
        str(_PROJECT_ROOT / "workflows" / f"{crew_id}.json"),
        str(_PROJECT_ROOT / "workflows" / "*.json"),
        str(_PROJECT_ROOT / "skills" / "**" / "workflows" / "*.json"),
    ]

    for pattern in search_patterns:
        for p in glob.glob(pattern, recursive=True):
            p_obj = Path(p)
            if p_obj.stem == crew_id or f"{crew_id}.json" in p:
                if p_obj not in found_paths:
                    found_paths.append(p_obj)
            else:
                try:
                    with open(p_obj, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    if data.get("crew_id") == crew_id and p_obj not in found_paths:
                        found_paths.append(p_obj)
                except Exception as read_err:
                    logger.debug(f"Could not parse workflow JSON from {p_obj}: {read_err}")

    if not found_paths:
        target_dir = _PROJECT_ROOT / "workflows"
        target_dir.mkdir(parents=True, exist_ok=True)
        found_paths.append(target_dir / f"{crew_id}.json")

    for target_path in found_paths:
        try:
            existing_data: Dict[str, Any] = {}
            if target_path.exists():
                with open(target_path, "r", encoding="utf-8") as f:
                    existing_data = json.load(f)

            existing_data["crew_id"] = crew_id
            if name:
                existing_data["label"] = name
            existing_data["tasks"] = tasks
            existing_data["edges"] = edges
            if variables is not None:
                existing_data["variables"] = variables

            with open(target_path, "w", encoding="utf-8") as f:
                json.dump(existing_data, f, indent=2, ensure_ascii=False)
                f.write("\n")
        except Exception as write_err:
            logger.error(f"Failed writing workflow JSON to {target_path}: {write_err}")


def delete_workflow_json_file(crew_id: str) -> List[Path]:
    """Removes matching workflow JSON file(s) for crew_id from the workflows/ directory."""
    removed: List[Path] = []
    workflows_dir = _PROJECT_ROOT / "workflows"
    if not workflows_dir.exists():
        return removed

    for p in glob.glob(str(workflows_dir / "*.json")):
        p_obj = Path(p)
        matches = p_obj.stem == crew_id
        if not matches:
            try:
                with open(p_obj, "r", encoding="utf-8") as f:
                    data = json.load(f)
                matches = data.get("crew_id") == crew_id
            except Exception:
                matches = False
        if matches:
            try:
                p_obj.unlink()
                removed.append(p_obj)
            except Exception as unlink_err:
                logger.error(f"Failed deleting workflow JSON {p_obj}: {unlink_err}")
    return removed


def _resolve_run_directory(wf_base_dir: Path, run_id: Optional[str]) -> Path:
    runs_dir = wf_base_dir / "runs"
    if run_id:
        cand_run = runs_dir / run_id
        if cand_run.exists():
            return cand_run
        for pattern in (f"*{run_id}*", f"*{str(run_id)[:6]}*"):
            for r in runs_dir.glob(pattern):
                if r.is_dir():
                    return r

    latest_sym = wf_base_dir / "latest"
    if latest_sym.exists():
        try:
            return latest_sym.resolve()
        except Exception:
            pass

    if runs_dir.exists():
        runs = sorted([d for d in runs_dir.iterdir() if d.is_dir()], key=os.path.getmtime, reverse=True)
        if runs:
            return runs[0]

    return wf_base_dir


def _load_transcript_segments(target_dir: Path, glob_pattern: str) -> Dict[Any, Dict[str, Any]]:
    segments_map: Dict[Any, Dict[str, Any]] = {}
    for p in target_dir.glob(glob_pattern):
        try:
            with open(p, "r", encoding="utf-8") as f:
                d = json.load(f)
            segs = d.get("segments", []) if isinstance(d, dict) else (d if isinstance(d, list) else [])
            for s in segs:
                if isinstance(s, dict) and "start" in s:
                    segments_map[s.get("id", len(segments_map))] = s
        except Exception as _exc:
            logger.debug(f"Suppressed exception loading transcript {p}: {_exc}")
    return segments_map


def collect_dubbing_info(crew_id: str, run_id: Optional[str], db: Any) -> Dict[str, Any]:
    """Collects verified runtime artifacts for video dubbing preview."""
    clean_id = _clean_workflow_id(crew_id)
    wf_base_dir = _PROJECT_ROOT / "temp" / "workflows" / f"workflow_{clean_id}"
    target_dir = _resolve_run_directory(wf_base_dir, run_id)

    if not target_dir or not target_dir.exists():
        return {"status": "not_found", "message": "No runs found for this workflow"}

    audio_file = next(
        (p for p in target_dir.glob("**/*_vi_audio.*") if p.is_file() and p.suffix.lower() in (".mp3", ".wav")),
        None,
    ) or next(
        (p for p in target_dir.glob("**/*.mp3") if p.is_file() and "vi" in p.name.lower()),
        None,
    )

    preview_html = next((p for p in target_dir.glob("**/preview_player.html") if p.is_file()), None)

    en_segments = _load_transcript_segments(target_dir, "**/*transcript_en.json")
    vi_segments = _load_transcript_segments(target_dir, "**/*transcript_vi.json")
    all_keys = list(vi_segments.keys()) if vi_segments else list(en_segments.keys())
    subtitles = [
        {
            "id": k,
            "start": vi_segments.get(k, {}).get("start", en_segments.get(k, {}).get("start", 0)),
            "end": vi_segments.get(k, {}).get("end", en_segments.get(k, {}).get("end", 0)),
            "original": en_segments.get(k, {}).get("text", ""),
            "translated": vi_segments.get(k, {}).get("text", vi_segments.get(k, {}).get("translated", "")),
        }
        for k in all_keys
    ]

    video_url = ""
    try:
        wf_data = db.get_workflow(crew_id)
        if wf_data and wf_data.get("variables"):
            vars_dict = json.loads(wf_data["variables"]) if isinstance(wf_data["variables"], str) else wf_data["variables"]
            video_url = vars_dict.get("input_source", "")
    except Exception as _exc:
        logger.debug(f"Suppressed exception reading workflow variables: {_exc}")

    if not video_url and preview_html and preview_html.exists():
        try:
            content = preview_html.read_text(encoding="utf-8", errors="ignore")
            match = re.search(r"const\s+YOUTUBE_URL\s*=\s*['\"]([^'\"]+)['\"]", content)
            if match:
                video_url = match.group(1)
        except Exception as _exc:
            logger.debug(f"Suppressed exception parsing preview HTML: {_exc}")

    temp_dir_abs = (_PROJECT_ROOT / "temp").resolve()
    audio_rel = f"/temp/{audio_file.resolve().relative_to(temp_dir_abs)}" if audio_file else None
    preview_rel = f"/temp/{preview_html.resolve().relative_to(temp_dir_abs)}" if preview_html else None

    return {
        "status": "success",
        "videoUrl": video_url,
        "audioUrl": audio_rel,
        "previewHtmlUrl": preview_rel,
        "subtitles": subtitles,
        "runDirectory": str(target_dir.name),
    }


def collect_workflow_runs_history(crew_id: str, db: Any) -> List[Dict[str, Any]]:
    """Combines SQLite workflow_node_results and filesystem run workspaces into a unified history list."""
    clean_id = _clean_workflow_id(crew_id)
    runs_dir = _PROJECT_ROOT / "temp" / "workflows" / f"workflow_{clean_id}" / "runs"

    conn = db.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT
                COALESCE(run_id, '') as run_id,
                MIN(updated_at) as started_at,
                MAX(updated_at) as completed_at,
                COUNT(*) as total_nodes,
                SUM(CASE WHEN status = 'error' THEN 1 ELSE 0 END) as error_count,
                SUM(CASE WHEN status = 'aborted' THEN 1 ELSE 0 END) as aborted_count,
                SUM(CASE WHEN status = 'done' THEN 1 ELSE 0 END) as done_count,
                SUM(CASE WHEN status = 'running' THEN 1 ELSE 0 END) as running_count
            FROM workflow_node_results
            WHERE crew_id = ?
              AND run_id NOT LIKE 'chat_%'
              AND run_id NOT LIKE 'chat-%'
            GROUP BY run_id
            ORDER BY completed_at DESC
            """,
            (crew_id,),
        )
        db_runs = [dict(r) for r in cursor.fetchall()]
    finally:
        conn.close()

    fs_folders: Dict[str, Dict[str, Any]] = {}
    if runs_dir.exists():
        for d in sorted([x for x in runs_dir.iterdir() if x.is_dir()], key=os.path.getmtime, reverse=True):
            if d.name.startswith(("chat_", "chat-", "run_chat_")):
                continue
            fs_folders[d.name] = {
                "folder": d.name,
                "mtime": d.stat().st_mtime,
                "has_audio": any(d.glob("**/*_vi_audio.*")) or any(d.glob("**/*.mp3")),
                "has_preview": any(d.glob("**/preview_player.html")),
            }

    runs: List[Dict[str, Any]] = []
    seen_prefixes: set[str] = set()

    for r in db_runs:
        rid = r["run_id"]
        short_id = rid[:6] if rid else "legacy"
        matching_folder = None
        has_audio = False
        has_preview = False

        for fname, finfo in fs_folders.items():
            if short_id != "legacy" and short_id in fname:
                matching_folder = fname
                has_audio = finfo["has_audio"]
                has_preview = finfo["has_preview"]
                seen_prefixes.add(fname)
                break

        if r["running_count"] > 0:
            status = "running"
        elif r["error_count"] > 0:
            status = "error"
        elif r["aborted_count"] > 0:
            status = "aborted"
        elif r["done_count"] == r["total_nodes"] and r["total_nodes"] > 0:
            status = "done"
        else:
            status = "running"

        runs.append({
            "run_id": rid or short_id,
            "short_id": short_id,
            "folder_name": matching_folder,
            "started_at": r["started_at"],
            "completed_at": r["completed_at"],
            "status": status,
            "total_nodes": r["total_nodes"],
            "done_count": r["done_count"],
            "error_count": r["error_count"],
            "has_audio": has_audio,
            "has_preview": has_preview,
        })

    for fname, finfo in fs_folders.items():
        if fname in seen_prefixes:
            continue
        parts = fname.split("_")
        short_id = parts[-1] if len(parts) >= 3 else fname
        dt_str = datetime.datetime.fromtimestamp(finfo["mtime"]).strftime("%Y-%m-%d %H:%M:%S")
        runs.append({
            "run_id": fname,
            "short_id": short_id,
            "folder_name": fname,
            "started_at": dt_str,
            "completed_at": dt_str,
            "status": "done" if finfo["has_audio"] else "unknown",
            "total_nodes": 0,
            "done_count": 0,
            "error_count": 0,
            "has_audio": finfo["has_audio"],
            "has_preview": finfo["has_preview"],
        })

    runs.sort(key=lambda x: x.get("started_at") or "", reverse=True)
    return runs


_IGNORED_ARTIFACT_NAMES = {
    "input.html", "input.md", "output.html", "request.json", "source_fingerprint.json",
    "run_state.json", "manifest.json", "build_outputs.json", "export_copies.json",
    "record_ids.txt", "merge_decisions.json", "pending_merge_proposal.json",
    "chunk_attempts.json", "current_batch_ids.txt", "config.txt",
    "title.txt", "export_name.txt", "author.txt", "glossary.json",
    "translate-book-request.json", ".translate_book_temp_dir.txt",
    "failed_chunks.json", "translate_progress.json", "work.html",
    ".requested_formats.json",
}
_ARTIFACT_EXT_PRIORITY = {
    "pdf": 0, "epub": 1, "docx": 2, "html": 3, "htm": 3, "md": 4,
    "txt": 5, "csv": 6, "tsv": 6, "json": 7,
    "mp4": 8, "mp3": 8, "wav": 8,
    "png": 9, "jpg": 9, "jpeg": 9, "webp": 9, "svg": 9,
}


def collect_run_artifacts(crew_id: str, run_id: Optional[str]) -> Dict[str, Any]:
    """Lists final deliverable output files for a workflow run under temp/workflows/."""
    clean_id = _clean_workflow_id(crew_id)
    wf_base_dir = _PROJECT_ROOT / "temp" / "workflows" / f"workflow_{clean_id}"
    target_dir = _resolve_run_directory(wf_base_dir, run_id)
    if not target_dir or not target_dir.exists():
        return {"artifacts": [], "runDirectory": None}

    temp_root = (_PROJECT_ROOT / "temp").resolve()
    artifacts: List[Dict[str, Any]] = []
    seen_urls: set[str] = set()

    # Read optional requested_formats metadata written by merge_and_build.py
    requested_meta: Dict[Path, Dict[str, Any]] = {}
    for fmt_file in target_dir.glob("*/.requested_formats.json"):
        try:
            data = json.loads(fmt_file.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                requested_meta[fmt_file.parent.resolve()] = data
        except Exception:
            pass

    for p in target_dir.rglob("*"):
        if not p.is_file() or p.is_symlink():
            continue
        name = p.name
        if name.startswith((".", "chunk", "output_chunk")) or name in _IGNORED_ARTIFACT_NAMES:
            continue
        if any(
            part in ("parsed", "images", "media", "audio_chunks", "sub_blocks", "__pycache__", "conversion")
            or part.startswith("book_doc_conversion_")
            for part in p.parts
        ):
            continue
        ext = p.suffix.lstrip(".").lower()
        if ext not in _ARTIFACT_EXT_PRIORITY:
            continue
        try:
            resolved = p.resolve()
            rel_to_temp = resolved.relative_to(temp_root)
        except ValueError:
            continue

        # If build recorded explicit non-"all" formats, hide unrequested canonicals/duplicates
        req_info = requested_meta.get(resolved.parent)
        if req_info and str(req_info.get("formats") or "all").strip().lower() != "all":
            allowed_canonical = set(req_info.get("canonical_outputs") or [])
            aliases = list(req_info.get("aliases") or [])
            allowed_exts = {Path(c).suffix.lstrip(".").lower() for c in allowed_canonical}
            if ext not in allowed_exts:
                continue
            if aliases and name in allowed_canonical and any(Path(al).suffix.lstrip(".").lower() == ext for al in aliases):
                continue

        url = f"/temp/{rel_to_temp.as_posix()}"
        if url in seen_urls:
            continue
        seen_urls.add(url)
        try:
            size = p.stat().st_size
        except OSError:
            size = 0

        artifacts.append({
            "name": name,
            "ext": ext,
            "size": size,
            "url": url,
            "rel_path": f"temp/{rel_to_temp.as_posix()}",
            "is_canonical_book": name.startswith("book.") or name in ("book_doc.html", "output.md"),
        })

    artifacts.sort(
        key=lambda a: (
            0 if not a["is_canonical_book"] else 1,
            _ARTIFACT_EXT_PRIORITY.get(a["ext"], 99),
            a["name"].lower(),
        )
    )
    return {"artifacts": artifacts, "runDirectory": target_dir.name}


def render_document_preview_html(raw_path: str) -> str:
    """Renders a .docx or .epub file inside temp/ into standalone HTML5 using pandoc."""
    if not raw_path or "\x00" in raw_path:
        raise ValueError("Invalid path")

    cleaned = raw_path.strip()
    if "://" in cleaned:
        idx = cleaned.find("/temp/")
        if idx == -1:
            raise ValueError("Path must point inside /temp/")
        cleaned = cleaned[idx:]

    cleaned = cleaned.lstrip("/")
    if cleaned.startswith("temp/"):
        cleaned = cleaned[len("temp/"):]

    temp_root = (_PROJECT_ROOT / "temp").resolve()
    candidate = temp_root / cleaned
    if candidate.is_symlink():
        raise PermissionError("Symbolic links are not permitted")
    resolved = candidate.resolve()
    resolved.relative_to(temp_root)
    curr = temp_root
    for part in resolved.relative_to(temp_root).parts:
        curr = curr / part
        if curr.is_symlink():
            raise PermissionError("Symbolic links are not permitted")
    if not resolved.is_file():
        raise FileNotFoundError(f"File not found: {cleaned}")

    ext = resolved.suffix.lower()
    if ext in (".html", ".htm"):
        return resolved.read_text(encoding="utf-8", errors="replace")
    if ext not in (".docx", ".epub"):
        raise ValueError(f"Preview conversion only supports .docx/.epub (got {ext})")

    pandoc_bin = shutil.which("pandoc") or "/usr/local/bin/pandoc"
    if not os.path.isfile(pandoc_bin):
        raise RuntimeError("pandoc is not installed on this system")

    res = subprocess.run(
        [pandoc_bin, str(resolved), "-t", "html5", "--standalone", "--embed-resources"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=20,
    )
    if res.returncode != 0:
        # Fallback without --embed-resources if an embedded media fails
        res = subprocess.run(
            [pandoc_bin, str(resolved), "-t", "html5", "--standalone"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
        )
    if res.returncode != 0:
        raise RuntimeError(f"pandoc failed: {res.stderr.strip()}")
    return res.stdout


def collect_live_batch_progress(crew_id: str, run_id: Optional[str]) -> Optional[List[Dict[str, str]]]:
    """Reads translate_progress.json or counts output_chunk*.md files for live running workflow progress."""
    clean_id = _clean_workflow_id(crew_id)
    wf_base_dir = _PROJECT_ROOT / "temp" / "workflows" / f"workflow_{clean_id}"
    target_dir = _resolve_run_directory(wf_base_dir, run_id)
    if not target_dir or not target_dir.exists():
        return None

    prog_file = target_dir / "translate_progress.json"
    if prog_file.is_file():
        try:
            p = json.loads(prog_file.read_text(encoding="utf-8"))
            total_c = int(p.get("total_chunks") or 0)
            done_c = int(p.get("completed_chunks") or 0)
            batch = int(p.get("batch") or 0)
            total_b = int(p.get("total_batches") or 0)
            pct = int(round((done_c / total_c) * 100)) if total_c > 0 else 0
            label = f"Batch {batch}/{total_b} · {done_c}/{total_c} chunks ({pct}%)" if total_b > 0 else f"{done_c}/{total_c} chunks ({pct}%)"
            return [{"tool": label, "input": str(p.get("phase") or "translating"), "output": f"{done_c}/{total_c} chunks"}]
        except Exception:
            pass

    # Fallback: count chunk*.md and output_chunk*.md directly in any *_temp directory
    src_chunks = [p for p in target_dir.glob("*/chunk*.md") if not p.name.startswith("output_")]
    if not src_chunks:
        return None
    out_chunks = list(target_dir.glob("*/output_chunk*.md"))
    total_c = len(src_chunks)
    done_c = len(out_chunks)
    pct = int(round((done_c / total_c) * 100)) if total_c > 0 else 0
    return [{"tool": f"Đã dịch {done_c}/{total_c} chunks ({pct}%)", "input": "", "output": f"{done_c}/{total_c} chunks"}]
