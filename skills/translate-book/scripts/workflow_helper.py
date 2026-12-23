#!/usr/bin/env python3
"""Workflow helper for running translate-book inside agent-os DAG workflows.

All book paths, titles, chunk contents, and merge decisions are passed via files
in the working/temp directory rather than shell arguments.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

SCRIPTS_DIR = Path(__file__).resolve().parent
TEMP_DIR_MARKER = ".translate_book_temp_dir.txt"
MAX_CHUNK_ATTEMPTS = 2


def _run_py(script_name: str, args: List[str], stdin_text: Optional[str] = None, check: bool = True) -> subprocess.CompletedProcess:
    script_path = SCRIPTS_DIR / script_name
    cmd = [sys.executable, str(script_path), *args]
    res = subprocess.run(
        cmd,
        input=stdin_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if check and res.returncode != 0:
        raise RuntimeError(
            f"{script_name} exited with {res.returncode}:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
        )
    return res


def _resolve_temp_dir(temp_dir: Optional[str]) -> Path:
    if temp_dir and temp_dir.strip():
        p = Path(temp_dir.strip())
        if p.is_dir():
            return p
    marker = Path.cwd() / TEMP_DIR_MARKER
    if marker.is_file():
        val = marker.read_text(encoding="utf-8").strip()
        if val and Path(val).is_dir():
            return Path(val)
    raise FileNotFoundError(
        f"Could not resolve temp_dir (checked '{temp_dir}' and '{marker}'). Run convert first."
    )


def _normalize_chunk_id(chunk_id: str) -> str:
    cid = chunk_id.strip()
    if cid.endswith(".md"):
        cid = cid[:-3]
    if cid.startswith("output_"):
        cid = cid[len("output_"):]
    return cid


def _load_json(path: Path, default: Any) -> Any:
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _save_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def cmd_write_request(args: argparse.Namespace) -> None:
    input_path = (args.input or "").strip()
    if not input_path:
        raise ValueError("--input is required and cannot be empty.")

    parser_val = (args.parser or "").strip().lower()
    if parser_val in ("", "auto", "none", "null"):
        parser_out: Optional[str] = None
    else:
        parser_out = parser_val

    cover_val = (args.cover or "").strip() or None
    temp_root_val = (args.temp_root or "").strip() or None

    req = {
        "input": input_path,
        "target_lang": (args.target_lang or "vi").strip() or "vi",
        "temp_root": temp_root_val,
        "cover": cover_val,
        "parser": parser_out,
    }
    req_path = Path(args.request_file)
    _save_json(req_path, req)
    print(json.dumps({"status": "ok", "request_file": str(req_path.resolve()), "request": req}, ensure_ascii=False))


def cmd_convert(args: argparse.Namespace) -> None:
    req_path = Path(args.request_file)
    if not req_path.is_file():
        raise FileNotFoundError(f"Request file not found: {req_path}")

    extra = ["--request", str(req_path)]
    if args.detect_page_numbers:
        extra.append("--detect-page-numbers")

    res = _run_py("convert.py", extra, check=True)
    stdout = res.stdout or ""
    if res.stderr:
        print(res.stderr, file=sys.stderr, end="")

    m = re.search(r"^Temp directory:\s*(.+)$", stdout, re.MULTILINE)
    if not m:
        raise RuntimeError(f"convert.py did not print 'Temp directory:'. Output:\n{stdout}")

    temp_dir = Path(m.group(1).strip())
    Path(TEMP_DIR_MARKER).write_text(str(temp_dir) + "\n", encoding="utf-8")

    chunks = sorted(
        p.name for p in temp_dir.glob("chunk*.md") if not p.name.startswith("output_")
    )
    n = len(chunks)
    if n <= 5:
        samples = chunks
    else:
        indices = sorted({0, n // 4, n // 2, (3 * n) // 4, n - 1})
        samples = [chunks[i] for i in indices]

    use_glossary_mode = (getattr(args, "use_glossary", "auto") or "auto").strip().lower()
    if use_glossary_mode == "false":
        should_build_glossary = False
    elif use_glossary_mode == "true":
        should_build_glossary = True
    else:
        should_build_glossary = n > 10

    glossary_path = temp_dir / "glossary.json"
    if not should_build_glossary and not glossary_path.is_file():
        _save_json(
            glossary_path,
            {"version": 2, "terms": [], "high_frequency_top_n": 20, "applied_meta_hashes": {}},
        )

    stdout_lines = [ln for ln in stdout.splitlines() if ln.strip()]
    non_chunk_lines = [ln for ln in stdout_lines if not re.match(r"^\s*chunk\d+\.md:\s*\d+\s+characters\s*$", ln)]
    compact_stdout = "\n".join(non_chunk_lines)

    out = {
        "status": "ok",
        "should_build_glossary": should_build_glossary,
        "use_glossary_mode": use_glossary_mode,
        "temp_dir": str(temp_dir),
        "chunk_count": n,
        "sample_chunks": [str(temp_dir / s) for s in samples],
        "has_glossary": glossary_path.is_file(),
        "convert_summary": compact_stdout,
    }
    print(json.dumps(out, ensure_ascii=False))


def cmd_next_batch(args: argparse.Namespace) -> None:
    temp_dir = _resolve_temp_dir(args.temp_dir)
    batch_size = max(1, int(args.batch_size or 8))

    plan_res = _run_py("run_state.py", ["plan", str(temp_dir)], check=True)
    plan = json.loads(plan_res.stdout)

    record_only = plan.get("record_only_chunk_ids") or []
    if record_only:
        rec_file = temp_dir / "record_ids.txt"
        rec_file.write_text("\n".join(record_only) + "\n", encoding="utf-8")
        _run_py("run_state.py", ["record", str(temp_dir)], stdin_text=rec_file.read_text(encoding="utf-8"), check=True)

    attempts_path = temp_dir / "chunk_attempts.json"
    attempts: Dict[str, int] = _load_json(attempts_path, {})
    failed_path = temp_dir / "failed_chunks.json"
    failed_chunks: List[str] = _load_json(failed_path, [])

    all_needed: List[str] = list(plan.get("translation_chunk_ids") or [])
    eligible: List[str] = []
    newly_failed: List[str] = []
    for cid in all_needed:
        if cid in failed_chunks:
            continue
        if int(attempts.get(cid, 0)) >= MAX_CHUNK_ATTEMPTS:
            if cid not in failed_chunks:
                failed_chunks.append(cid)
                newly_failed.append(cid)
            continue
        eligible.append(cid)

    if newly_failed:
        _save_json(failed_path, failed_chunks)

    batch_ids = eligible[:batch_size]
    for cid in batch_ids:
        attempts[cid] = int(attempts.get(cid, 0)) + 1
    if batch_ids:
        _save_json(attempts_path, attempts)
        (temp_dir / "current_batch_ids.txt").write_text("\n".join(batch_ids) + "\n", encoding="utf-8")
    else:
        (temp_dir / "current_batch_ids.txt").write_text("", encoding="utf-8")

    req_data = _load_json(temp_dir / "request.json", {})
    target_lang = (args.target_lang or req_data.get("target_lang") or "vi").strip()

    # Keep items compact so stdout stays well under tool_result_guard threshold even for 8+ chunks
    items = [
        {
            "chunk_id": cid,
            "temp_dir": str(temp_dir),
            "target_lang": target_lang,
        }
        for cid in batch_ids
    ]

    out = {
        "has_more": len(items) > 0,
        "remaining_total": len(eligible),
        "temp_dir": str(temp_dir),
        "items": items,
    }
    print(json.dumps(out, ensure_ascii=False))


def cmd_prepare_chunk_context(args: argparse.Namespace) -> None:
    temp_dir = _resolve_temp_dir(args.temp_dir)
    cid = _normalize_chunk_id(args.chunk_id)
    chunk_filename = f"{cid}.md"

    term_res = _run_py("glossary.py", ["print-terms-for-chunk", str(temp_dir), chunk_filename], check=False)
    term_table = term_res.stdout.strip() if term_res.returncode == 0 else ""

    ctx_res = _run_py("chunk_context.py", [str(temp_dir), chunk_filename], check=False)
    neighbor_ctx = ctx_res.stdout.strip() if ctx_res.returncode == 0 else ""

    out = {
        "chunk_id": cid,
        "chunk_file": str(temp_dir / chunk_filename),
        "output_file": str(temp_dir / f"output_{cid}.md"),
        "meta_file": str(temp_dir / f"output_{cid}.meta.json"),
        "term_table": term_table,
        "neighbor_context": neighbor_ctx,
    }
    print(json.dumps(out, ensure_ascii=False))


def cmd_record_batch(args: argparse.Namespace) -> None:
    temp_dir = _resolve_temp_dir(args.temp_dir)
    batch_file = temp_dir / "current_batch_ids.txt"
    if batch_file.is_file():
        batch_ids = [line.strip() for line in batch_file.read_text(encoding="utf-8").splitlines() if line.strip()]
    else:
        batch_ids = []

    valid_ids: List[str] = []
    missing_or_incomplete: List[str] = []

    for cid in batch_ids:
        out_md = temp_dir / f"output_{cid}.md"
        out_meta = temp_dir / f"output_{cid}.meta.json"
        if out_md.is_file() and out_md.stat().st_size > 0 and out_md.read_text(encoding="utf-8", errors="replace").strip():
            if out_meta.is_file() and out_meta.stat().st_size > 0:
                valid_ids.append(cid)
            else:
                # Output text exists; create minimal valid meta if sub-agent missed meta so run_state can proceed
                _save_json(
                    out_meta,
                    {
                        "schema_version": 1,
                        "new_entities": [],
                        "alias_hypotheses": [],
                        "attribute_hypotheses": [],
                        "used_term_sources": [],
                        "conflicts": [],
                    },
                )
                valid_ids.append(cid)
        else:
            missing_or_incomplete.append(cid)

    if valid_ids:
        rec_file = temp_dir / "record_ids.txt"
        rec_file.write_text("\n".join(valid_ids) + "\n", encoding="utf-8")
        _run_py("run_state.py", ["record", str(temp_dir)], stdin_text="\n".join(valid_ids) + "\n", check=True)

    glossary_path = temp_dir / "glossary.json"
    if not glossary_path.is_file():
        _save_json(
            glossary_path,
            {"version": 2, "terms": [], "high_frequency_top_n": 20, "applied_meta_hashes": {}},
        )

    prep_res = _run_py("merge_meta.py", ["prepare-merge", str(temp_dir)], check=True)
    proposal = json.loads(prep_res.stdout)
    _save_json(temp_dir / "pending_merge_proposal.json", proposal)

    out = {
        "temp_dir": str(temp_dir),
        "recorded_chunk_ids": valid_ids,
        "incomplete_chunk_ids": missing_or_incomplete,
        "proposal_file": str(temp_dir / "pending_merge_proposal.json"),
        "proposal": proposal,
    }
    print(json.dumps(out, ensure_ascii=False))


def cmd_apply_merge(args: argparse.Namespace) -> None:
    temp_dir = _resolve_temp_dir(args.temp_dir)
    decisions_path = Path(args.decisions_file) if args.decisions_file else (temp_dir / "merge_decisions.json")
    if not decisions_path.is_file():
        raise FileNotFoundError(f"Decisions file not found: {decisions_path}")

    res = _run_py(
        "merge_meta.py",
        ["apply-merge", str(temp_dir)],
        stdin_text=decisions_path.read_text(encoding="utf-8"),
        check=True,
    )
    print(res.stdout.strip())


def _find_suspect_headings(headings_text: str) -> List[str]:
    """Identify adjacent/split headings inside the same chunk (e.g. `Part I` on line 1 + title on line 3)."""
    suspects: List[str] = []
    parsed: List[tuple[str, int, str]] = []
    for raw in headings_text.splitlines():
        m = re.match(r"^([^:]+):(\d+):\s*(.+)$", raw.strip())
        if m:
            parsed.append((m.group(1), int(m.group(2)), m.group(3)))
    for i in range(len(parsed) - 1):
        f1, l1, h1 = parsed[i]
        f2, l2, h2 = parsed[i + 1]
        if f1 == f2 and 0 < (l2 - l1) <= 3:
            suspects.append(f"{f1}:{l1}-{l2}: {h1} | {h2}")
    return suspects


def cmd_verify_outputs(args: argparse.Namespace) -> None:
    temp_dir = _resolve_temp_dir(args.temp_dir)
    manifest = _load_json(temp_dir / "manifest.json", {})
    chunks = manifest.get("chunks") or []

    missing: List[str] = []
    empty: List[str] = []
    ok_count = 0

    for entry in chunks:
        cid = entry.get("id") or _normalize_chunk_id(entry.get("filename", ""))
        if not cid:
            continue
        out_md = temp_dir / f"output_{cid}.md"
        if not out_md.is_file():
            missing.append(cid)
        else:
            txt = out_md.read_text(encoding="utf-8", errors="replace").strip()
            if not txt:
                empty.append(cid)
            else:
                ok_count += 1

    # Reconcile late-finished threads on disk with run_state and failed_chunks.json
    bad_set = set(missing) | set(empty)
    failed_path = temp_dir / "failed_chunks.json"
    prev_failed = _load_json(failed_path, [])
    if isinstance(prev_failed, list):
        reconciled_failed = [cid for cid in prev_failed if cid in bad_set]
        if reconciled_failed != prev_failed:
            if reconciled_failed:
                _save_json(failed_path, reconciled_failed)
            elif failed_path.is_file():
                failed_path.unlink()
        failed_chunks = reconciled_failed
    else:
        failed_chunks = []

    run_status_res = _run_py("run_state.py", ["status", str(temp_dir)], check=False)
    try:
        run_status_obj = json.loads(run_status_res.stdout or "{}")
    except Exception:
        run_status_obj = {}
    if not bad_set and (run_status_obj.get("record_only_needed", 0) > 0 or run_status_obj.get("translation_needed", 0) > 0):
        _run_py("run_state.py", ["record-all", str(temp_dir)], check=False)
        run_status_res = _run_py("run_state.py", ["status", str(temp_dir)], check=False)
        try:
            run_status_obj = json.loads(run_status_res.stdout or "{}")
        except Exception:
            pass

    headings_res = _run_py("merge_and_build.py", ["--temp-dir", str(temp_dir), "--headings"], check=False)
    headings_raw = headings_res.stdout.strip()
    heading_lines = [ln for ln in headings_raw.splitlines() if ln.strip() and not ln.startswith("No headings")]
    suspect_headings = _find_suspect_headings(headings_raw)

    meta_status_res = _run_py("merge_meta.py", ["status", str(temp_dir)], check=False)
    try:
        meta_status_obj = json.loads(meta_status_res.stdout or "{}")
        meta_status_obj.pop("malformed_meta_chunk_ids", None)
    except Exception:
        meta_status_obj = meta_status_res.stdout.strip()

    out = {
        "temp_dir": str(temp_dir),
        "total_manifest_chunks": len(chunks),
        "valid_translated_chunks": ok_count,
        "missing_chunks": missing,
        "empty_chunks": empty,
        "failed_chunks": failed_chunks,
        "all_complete": (len(missing) == 0 and len(empty) == 0 and len(chunks) > 0),
        "heading_count": len(heading_lines),
        "suspect_headings": suspect_headings,
        "headings_sample": "\n".join(heading_lines[:20]),
        "meta_status": meta_status_obj,
        "run_state_status": run_status_obj,
    }
    print(json.dumps(out, ensure_ascii=False))


def cmd_build(args: argparse.Namespace) -> None:
    temp_dir = _resolve_temp_dir(args.temp_dir)
    cmd_args = ["--temp-dir", str(temp_dir), "--formats", (args.formats or "all").strip() or "all"]
    if args.cleanup:
        cmd_args.append("--cleanup")
    res = _run_py("merge_and_build.py", cmd_args, check=True)
    if res.stdout:
        print(res.stdout, end="")
    if res.stderr:
        print(res.stderr, file=sys.stderr, end="")


def cmd_count_frequencies(args: argparse.Namespace) -> None:
    """Sanitize duplicate surface forms in glossary.json (if any) and run glossary.py count-frequencies."""
    temp_dir = _resolve_temp_dir(args.temp_dir)
    glossary_path = temp_dir / "glossary.json"
    if glossary_path.is_file():
        data = _load_json(glossary_path, {})
        terms = data.get("terms")
        if isinstance(terms, list):
            seen_surfaces = set()
            cleaned_terms = []
            for term in terms:
                if not isinstance(term, dict):
                    continue
                src = str(term.get("source") or "").strip()
                if not src:
                    continue
                src_key = src.lower()
                if src_key in seen_surfaces:
                    continue
                seen_surfaces.add(src_key)
                new_aliases = []
                for al in term.get("aliases") or []:
                    al_s = str(al).strip()
                    if not al_s:
                        continue
                    al_key = al_s.lower()
                    if al_key not in seen_surfaces:
                        seen_surfaces.add(al_key)
                        new_aliases.append(al_s)
                term["aliases"] = new_aliases
                cleaned_terms.append(term)
            data["terms"] = cleaned_terms
            _save_json(glossary_path, data)
    res = _run_py("glossary.py", ["count-frequencies", str(temp_dir)], check=True)
    if res.stdout:
        print(res.stdout, end="")
    print(json.dumps({"status": "ok", "temp_dir": str(temp_dir), "term_count": len(_load_json(glossary_path, {}).get("terms") or [])}, ensure_ascii=False))


def cmd_ensure_glossary(args: argparse.Namespace) -> None:
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    from batch_translator import ensure_glossary

    temp_dir = _resolve_temp_dir(args.temp_dir)
    req_data = _load_json(temp_dir / "request.json", {})
    target_lang = (args.target_lang or req_data.get("target_lang") or "vi").strip()
    result = ensure_glossary(temp_dir, target_lang=target_lang, use_glossary_mode=args.use_glossary)
    print(json.dumps(result, ensure_ascii=False))


def cmd_translate_batches(args: argparse.Namespace) -> None:
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    from batch_translator import translate_all_batches

    temp_dir = _resolve_temp_dir(args.temp_dir)
    result = translate_all_batches(
        temp_dir=temp_dir,
        target_lang=args.target_lang,
        batch_size=args.batch_size,
        concurrency=args.concurrency,
        max_execution_time=args.max_execution_time,
        max_attempts=args.max_attempts,
        custom_instructions=args.custom_instructions,
    )
    print(json.dumps(result, ensure_ascii=False))
    failed_map = result.get("failed_chunks") or {}
    if failed_map:
        total_attempted = int(result.get("translated_count", 0)) + len(failed_map)
        failure_threshold = max(5, int(total_attempted * 0.25))
        if (result.get("translated_count", 0) == 0 and result.get("cached_count", 0) == 0) or len(failed_map) > failure_threshold:
            sample_errs = list(dict.fromkeys(str(v)[:200] for v in failed_map.values()))[:3]
            raise RuntimeError(
                f"Translation failed for {len(failed_map)}/{total_attempted} chunks "
                f"(sample errors: {sample_errs})"
            )


def main() -> None:
    parser = argparse.ArgumentParser(description="Workflow helper for translate-book in agent-os")
    sub = parser.add_subparsers(dest="command", required=True)

    p_req = sub.add_parser("write-request")
    p_req.add_argument("--input", required=True)
    p_req.add_argument("--target-lang", default="vi")
    p_req.add_argument("--parser", default="auto")
    p_req.add_argument("--cover", default="")
    p_req.add_argument("--temp-root", default="")
    p_req.add_argument("--request-file", default="translate-book-request.json")
    p_req.set_defaults(func=cmd_write_request)

    p_conv = sub.add_parser("convert")
    p_conv.add_argument("--request-file", default="translate-book-request.json")
    p_conv.add_argument("--detect-page-numbers", action="store_true")
    p_conv.add_argument("--use-glossary", default="auto")
    p_conv.set_defaults(func=cmd_convert)

    p_nb = sub.add_parser("next-batch")
    p_nb.add_argument("--temp-dir", default="")
    p_nb.add_argument("--batch-size", type=int, default=8)
    p_nb.add_argument("--target-lang", default="")
    p_nb.add_argument("--custom-instructions", default="")
    p_nb.set_defaults(func=cmd_next_batch)

    p_ctx = sub.add_parser("prepare-chunk-context")
    p_ctx.add_argument("--temp-dir", default="")
    p_ctx.add_argument("--chunk-id", required=True)
    p_ctx.set_defaults(func=cmd_prepare_chunk_context)

    p_rec = sub.add_parser("record-batch")
    p_rec.add_argument("--temp-dir", default="")
    p_rec.set_defaults(func=cmd_record_batch)

    p_app = sub.add_parser("apply-merge")
    p_app.add_argument("--temp-dir", default="")
    p_app.add_argument("--decisions-file", default="")
    p_app.set_defaults(func=cmd_apply_merge)

    p_ver = sub.add_parser("verify-outputs")
    p_ver.add_argument("--temp-dir", default="")
    p_ver.set_defaults(func=cmd_verify_outputs)

    p_bld = sub.add_parser("build")
    p_bld.add_argument("--temp-dir", default="")
    p_bld.add_argument("--formats", default="all")
    p_bld.add_argument("--cleanup", action="store_true")
    p_bld.set_defaults(func=cmd_build)

    p_cf = sub.add_parser("count-frequencies")
    p_cf.add_argument("--temp-dir", default="")
    p_cf.set_defaults(func=cmd_count_frequencies)

    p_eg = sub.add_parser("ensure-glossary")
    p_eg.add_argument("--temp-dir", default="")
    p_eg.add_argument("--target-lang", default="")
    p_eg.add_argument("--use-glossary", default="auto")
    p_eg.set_defaults(func=cmd_ensure_glossary)

    p_tb = sub.add_parser("translate-batches")
    p_tb.add_argument("--temp-dir", default="")
    p_tb.add_argument("--target-lang", default="")
    p_tb.add_argument("--batch-size", type=int, default=8)
    p_tb.add_argument("--concurrency", type=int, default=8)
    p_tb.add_argument("--max-execution-time", type=int, default=300)
    p_tb.add_argument("--max-attempts", type=int, default=2)
    p_tb.add_argument("--custom-instructions", default="")
    p_tb.set_defaults(func=cmd_translate_batches)

    p_tm = sub.add_parser("translate-missing")
    p_tm.add_argument("--temp-dir", default="")
    p_tm.add_argument("--target-lang", default="")
    p_tm.add_argument("--batch-size", type=int, default=8)
    p_tm.add_argument("--concurrency", type=int, default=8)
    p_tm.add_argument("--max-execution-time", type=int, default=300)
    p_tm.add_argument("--max-attempts", type=int, default=2)
    p_tm.add_argument("--custom-instructions", default="")
    p_tm.set_defaults(func=cmd_translate_batches)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    try:
        main()
        sys.stdout.flush()
        sys.stderr.flush()
    except SystemExit:
        sys.stdout.flush()
        sys.stderr.flush()
        raise
    except Exception:
        sys.stderr.flush()
        raise
    # Avoid _Py_Finalize deadlocking on timed-out ThreadPoolExecutor stragglers when CLI work is done
    os._exit(0)
