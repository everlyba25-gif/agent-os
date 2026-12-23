#!/usr/bin/env python3
"""Thread-safe batched translation, glossary generation, and meta-merge runner.

Uses OpenAI-compatible HTTP calls via httpx with explicit per-request timeouts,
provider cooldowns + fallbacks, and per-chunk wall-clock timeouts so no single
hanging request can stall the entire workflow.
"""

from __future__ import annotations

import concurrent.futures
import json
import os
import re
import signal
import sqlite3
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx
from dotenv import dotenv_values

SCRIPTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPTS_DIR.parent.parent.parent

# SyncConcurrencyLimiter for rate limiting - always available when running in agent-os context
try:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))
    from agents.workflows.concurrency import SyncConcurrencyLimiter
    CONCURRENCY_CONTROL_AVAILABLE = True
except ImportError:
    CONCURRENCY_CONTROL_AVAILABLE = False
    SyncConcurrencyLimiter = None  # type: ignore


def _create_rate_limiter(
    max_concurrent: int,
    rpm: Optional[int] = None,
    tpm: Optional[int] = None,
    min_concurrent: int = 1,
    name: str = "translate-batches",
) -> Optional["SyncConcurrencyLimiter"]:
    """
    Create a SyncConcurrencyLimiter with rate limiting from environment or defaults.
    Reads LLM_RPM and LLM_TPM from environment if not provided.
    """
    if not CONCURRENCY_CONTROL_AVAILABLE or SyncConcurrencyLimiter is None:
        return None

    if rpm is None:
        rpm = int(os.getenv("LLM_RPM", "60"))
    if tpm is None:
        tpm = int(os.getenv("LLM_TPM", "100000"))

    # Cap max_concurrent by rate limit (RPM / 6 ≈ max concurrent requests)
    rate_limit_max = max(1, rpm // 6)
    effective_max = min(max_concurrent, rate_limit_max)

    return SyncConcurrencyLimiter(
        max_concurrent=effective_max,
        rpm=rpm,
        tpm=tpm,
        min_concurrent=min_concurrent,
        name=name,
    )

_PROVIDER_BASE_URLS = (
    ("openrouter", "https://openrouter.ai/api/v1"),
    ("nvidia", "https://integrate.api.nvidia.com/v1"),
    ("anthropic", "https://api.anthropic.com/v1"),
    ("groq", "https://api.groq.com/openai/v1"),
    ("gemini", "https://generativelanguage.googleapis.com/v1beta/openai/"),
    ("gemm", "https://generativelanguage.googleapis.com/v1beta/openai/"),
)

_PROVIDER_API_KEY_ENVS = (
    ("openrouter", "OPENROUTER_API_KEY"),
    ("nvidia", "NVIDIA_API_KEY"),
    ("anthropic", "ANTHROPIC_API_KEY"),
    ("groq", "GROQ_API_KEY"),
    ("gemini", "GEMINI_API_KEY"),
    ("gemm", "GEMINI_API_KEY"),
)

_COOLDOWN_LOCK = threading.Lock()
_COOLDOWNS: Dict[int, float] = {}


def _run_py(script_name: str, args: List[str], stdin_text: Optional[str] = None, check: bool = True) -> subprocess.CompletedProcess:
    cmd = [sys.executable, str(SCRIPTS_DIR / script_name), *args]
    res = subprocess.run(cmd, input=stdin_text, capture_output=True, text=True, encoding="utf-8")
    if check and res.returncode != 0:
        raise RuntimeError(
            f"{script_name} exited with {res.returncode}:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
        )
    return res


def _load_json(path: Path, default: Any) -> Any:
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _save_json(path: Path, data: Any) -> None:
    tmp_path = path.with_name(f".{path.name}.tmp.{threading.get_ident()}")
    tmp_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp_path, path)


def _write_progress(
    temp_dir: Path,
    batch: int,
    total_batches: int,
    completed_chunks: int,
    total_chunks: int,
    failed_count: int,
    phase: str,
) -> None:
    try:
        prog_path = temp_dir.parent / "translate_progress.json"
        _save_json(
            prog_path,
            {
                "batch": batch,
                "total_batches": total_batches,
                "completed_chunks": completed_chunks,
                "total_chunks": total_chunks,
                "failed_count": failed_count,
                "phase": phase,
                "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            },
        )
    except Exception:
        pass


def _is_same_translate_process(pid: int) -> bool:
    """Check if a PID belongs to a translate-batches process."""
    if pid <= 0 or pid == os.getpid():
        return False
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    try:
        # Use ps with wider command capture; works on Linux/macOS
        res = subprocess.run(
            ["ps", "-p", str(pid), "-o", "command="],
            capture_output=True,
            text=True,
            timeout=2,
        )
        cmd = res.stdout.strip()
        # Match the actual command pattern used to invoke translate-batches
        return ("workflow_helper.py" in cmd and "translate-batches" in cmd) or \
               ("batch_translator.py" in cmd and "translate_all_batches" in cmd)
    except Exception:
        return False


def _acquire_pid_lock(temp_dir: Path) -> Path:
    """Ensure only one translate-batches process runs for a given temp_dir (kills stale orphan sibling)."""
    pid_file = temp_dir / ".translate_batches.pid"
    
    # Use a file lock to prevent race conditions during PID file check/write
    lock_file = temp_dir / ".translate_batches.pid.lock"
    lock_acquired = False
    try:
        # Simple file-based lock with timeout
        for _ in range(50):  # 5 second max wait
            try:
                lock_file.write_text(str(os.getpid()), encoding="utf-8")
                lock_acquired = True
                break
            except OSError:
                time.sleep(0.1)
        
        if pid_file.is_file():
            try:
                old_pid = int(pid_file.read_text(encoding="utf-8").strip())
                if _is_same_translate_process(old_pid):
                    print(f"[PID Guard] Terminating stale duplicate translate-batches PID {old_pid}", file=sys.stderr, flush=True)
                    os.kill(old_pid, signal.SIGTERM)
                    # Wait for process to terminate
                    for _ in range(20):
                        time.sleep(0.1)
                        try:
                            os.kill(old_pid, 0)
                        except OSError:
                            break
                    else:
                        # Force kill if still alive
                        try:
                            os.kill(old_pid, signal.SIGKILL)
                        except OSError:
                            pass
            except (ValueError, OSError):
                pass
    finally:
        if lock_acquired and lock_file.is_file():
            try:
                lock_file.unlink()
            except OSError:
                pass
    
    # Write our PID atomically
    tmp_pid = pid_file.with_name(f".{pid_file.name}.tmp.{os.getpid()}")
    tmp_pid.write_text(str(os.getpid()), encoding="utf-8")
    os.replace(tmp_pid, pid_file)
    return pid_file


def _release_pid_lock(pid_file: Path) -> None:
    try:
        if pid_file.is_file():
            content = pid_file.read_text(encoding="utf-8").strip()
            if content == str(os.getpid()):
                pid_file.unlink()
    except Exception:
        pass


def _resolve_provider_default(prov: str, table: Tuple[Tuple[str, str], ...], fallback: str) -> str:
    for prefix, value in table:
        if prefix in prov:
            return value
    return fallback


def load_llm_configs() -> List[Dict[str, str]]:
    """Load ordered LLM provider configs from active profile (RO SQLite) and .env without mutating os.environ."""
    env_map: Dict[str, str] = {}
    env_file = PROJECT_ROOT / ".env"
    if env_file.is_file():
        for k, v in dotenv_values(env_file).items():
            if v is not None:
                env_map[k] = str(v)
    for k, v in os.environ.items():
        if k not in env_map and v:
            env_map[k] = v

    configs: List[Dict[str, str]] = []

    # Try reading active profile from memory.db in read-only mode (no lock contention)
    db_path = PROJECT_ROOT / "memory.db"
    if db_path.is_file():
        try:
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=2.0)
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT name, provider, model, base_url, api_key FROM agent_profiles WHERE is_active = 1 LIMIT 1"
            ).fetchone()
            conn.close()
            if row:
                prov = (row["provider"] or "").strip().lower()
                if prov and "default" not in prov and "models manager" not in prov:
                    base_url = (row["base_url"] or "").strip() or _resolve_provider_default(
                        prov, _PROVIDER_BASE_URLS, env_map.get("LLM_BASE_URL", "")
                    )
                    key_env = _resolve_provider_default(prov, _PROVIDER_API_KEY_ENVS, "")
                    api_key = (row["api_key"] or "").strip() or (
                        env_map.get(key_env, "") if key_env else ""
                    ) or env_map.get("LLM_API_KEY", "")
                    model = (row["model"] or "").strip()
                    if base_url and model:
                        configs.append(
                            {
                                "provider": row["provider"] or "active",
                                "base_url": base_url.rstrip("/"),
                                "api_key": api_key,
                                "model": model,
                            }
                        )
        except Exception:
            pass

    if env_map.get("LLM_MODEL") and env_map.get("LLM_BASE_URL"):
        configs.append(
            {
                "provider": env_map.get("LLM_PROVIDER_NAME") or "primary",
                "base_url": env_map["LLM_BASE_URL"].strip().rstrip("/"),
                "api_key": env_map.get("LLM_API_KEY", "").strip(),
                "model": env_map["LLM_MODEL"].strip(),
            }
        )

    for i in range(1, 10):
        prov = env_map.get(f"FALLBACK_{i}_PROVIDER")
        base_url = env_map.get(f"FALLBACK_{i}_BASE_URL", "").strip().rstrip("/")
        model = env_map.get(f"FALLBACK_{i}_MODEL", "").strip()
        api_key = env_map.get(f"FALLBACK_{i}_API_KEY", "").strip()
        if prov and base_url and model:
            configs.append(
                {
                    "provider": prov.strip(),
                    "base_url": base_url,
                    "api_key": api_key,
                    "model": model,
                }
            )

    # Deduplicate while preserving priority order
    seen = set()
    unique: List[Dict[str, str]] = []
    for c in configs:
        key = (c["base_url"], c["model"])
        if key not in seen:
            seen.add(key)
            unique.append(c)
    return unique


def _is_cooling_down(idx: int) -> bool:
    with _COOLDOWN_LOCK:
        exp = _COOLDOWNS.get(idx)
        if exp is None:
            return False
        if time.time() < exp:
            return True
        del _COOLDOWNS[idx]
        return False


def _mark_failed(idx: int, status_code: Optional[int] = None, error_text: str = "") -> None:
    low = (error_text or "").lower()
    if status_code in (401, 402, 403, 404, 410) or "degraded" in low or "end of life" in low:
        dur = 3600.0
    elif status_code == 429 or "timed out" in low or "timeout" in low:
        dur = 15.0
    else:
        dur = 60.0
    with _COOLDOWN_LOCK:
        _COOLDOWNS[idx] = time.time() + dur


def call_llm_with_fallbacks(
    messages: List[Dict[str, str]],
    configs: List[Dict[str, str]],
    request_timeout: float = 75.0,
    max_continuations: int = 2,
    cancel_event: Optional[threading.Event] = None,
    total_deadline: Optional[float] = None,
) -> str:
    """Call OpenAI-compatible chat/completions endpoint with explicit timeout, deadline, continuation, and fallback."""
    if not configs:
        raise RuntimeError("No LLM provider configurations found in .env or agent_profiles.")

    deadline = total_deadline if total_deadline is not None else (time.monotonic() + max(150.0, float(request_timeout) * 2.5))
    errors: List[str] = []
    # Try non-cooling providers first; if all are cooling, try all anyway
    indices = [i for i in range(len(configs)) if not _is_cooling_down(i)]
    if not indices:
        indices = list(range(len(configs)))

    for idx in indices:
        if cancel_event and cancel_event.is_set():
            raise TimeoutError("Cancelled after batch timeout")
        remaining = deadline - time.monotonic()
        if remaining <= 2.0:
            break

        cfg = configs[idx]
        url = f"{cfg['base_url']}/chat/completions"
        headers = {"Content-Type": "application/json"}
        if cfg["api_key"]:
            headers["Authorization"] = f"Bearer {cfg['api_key']}"

        per_call_timeout = min(float(request_timeout), max(5.0, remaining))
        is_local = any(h in cfg["base_url"] for h in ("127.0.0.1", "localhost"))
        client_kwargs: Dict[str, Any] = {
            "timeout": httpx.Timeout(per_call_timeout, connect=min(10.0, per_call_timeout)),
        }
        if is_local:
            client_kwargs["trust_env"] = False

        try:
            with httpx.Client(**client_kwargs) as client:
                conv = list(messages)
                parts: List[str] = []
                for cont in range(max_continuations + 1):
                    if cancel_event and cancel_event.is_set():
                        raise TimeoutError("Cancelled after batch timeout")
                    cont_remaining = deadline - time.monotonic()
                    if cont_remaining <= 2.0:
                        raise TimeoutError("Chunk deadline exceeded")

                    payload: Dict[str, Any] = {
                        "model": cfg["model"],
                        "messages": conv,
                        "temperature": 0.0,
                        "stream": False,
                    }
                    if "integrate.api.nvidia.com" in url and "qwen" in cfg["model"].lower():
                        payload["chat_template_kwargs"] = {"enable_thinking": False}

                    resp = client.post(
                        url,
                        headers=headers,
                        json=payload,
                        timeout=min(float(request_timeout), max(5.0, cont_remaining)),
                    )
                    if resp.status_code == 400 and "chat_template_kwargs" in payload and "chat_template_kwargs" in resp.text:
                        payload.pop("chat_template_kwargs", None)
                        resp = client.post(
                            url,
                            headers=headers,
                            json=payload,
                            timeout=min(float(request_timeout), max(5.0, cont_remaining)),
                        )
                    if resp.status_code >= 400:
                        _mark_failed(idx, resp.status_code, resp.text[:250])
                        raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:250]}")

                    data = resp.json()
                    choice = (data.get("choices") or [{}])[0]
                    msg = choice.get("message") or {}
                    text = msg.get("content") or ""
                    parts.append(text)
                    finish_reason = choice.get("finish_reason")
                    if finish_reason != "length" or not text.strip():
                        return "".join(parts).strip()

                    conv.append({"role": "assistant", "content": text})
                    conv.append(
                        {
                            "role": "user",
                            "content": (
                                "[System: Output was truncated at length limit. "
                                "Continue strictly from where you stopped without repeating prior text.]"
                            ),
                        }
                    )
                return "".join(parts).strip()
        except Exception as exc:
            _mark_failed(idx, error_text=str(exc))
            errors.append(f"{cfg['provider']}/{cfg['model']}: {exc}")

    if cancel_event and cancel_event.is_set():
        raise TimeoutError("Cancelled after batch timeout")
    if not errors and (deadline - time.monotonic()) <= 2.0:
        raise TimeoutError("Chunk deadline exceeded before provider attempt")
    raise RuntimeError("All LLM providers failed: " + " | ".join(errors))


def sanitize_glossary(glossary_path: Path) -> int:
    data = _load_json(glossary_path, {})
    terms = data.get("terms")
    if not isinstance(terms, list):
        return 0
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
        term.setdefault("id", src)
        term.setdefault("target", src)
        term.setdefault("category", "concept")
        term.setdefault("gender", "unknown")
        term.setdefault("confidence", "medium")
        term.setdefault("frequency", 0)
        term.setdefault("evidence_refs", [])
        term.setdefault("notes", "")
        cleaned_terms.append(term)
    data["version"] = 2
    data["terms"] = cleaned_terms
    data.setdefault("high_frequency_top_n", 20)
    data.setdefault("applied_meta_hashes", {})
    _save_json(glossary_path, data)
    return len(cleaned_terms)


def ensure_glossary(temp_dir: Path, target_lang: str, use_glossary_mode: str = "auto") -> Dict[str, Any]:
    glossary_path = temp_dir / "glossary.json"
    chunks = sorted(p.name for p in temp_dir.glob("chunk*.md") if not p.name.startswith("output_"))
    n = len(chunks)

    mode = (use_glossary_mode or "auto").strip().lower()
    if mode == "false":
        should_build = False
    elif mode == "true":
        should_build = True
    else:
        should_build = n > 10

    if glossary_path.is_file():
        existing = _load_json(glossary_path, {})
        if existing.get("terms"):
            sanitize_glossary(glossary_path)
            _run_py("glossary.py", ["count-frequencies", str(temp_dir)], check=True)
            return {
                "status": "reused_existing",
                "temp_dir": str(temp_dir),
                "term_count": len(existing.get("terms") or []),
            }

    if not should_build:
        _save_json(
            glossary_path,
            {"version": 2, "terms": [], "high_frequency_top_n": 20, "applied_meta_hashes": {}},
        )
        return {
            "status": "skipped_short_document",
            "temp_dir": str(temp_dir),
            "chunk_count": n,
            "term_count": 0,
        }

    # Build glossary from up to 5 evenly-spaced sample chunks
    if n <= 5:
        samples = chunks
    else:
        indices = sorted({0, n // 4, n // 2, (3 * n) // 4, n - 1})
        samples = [chunks[i] for i in indices]

    sample_blocks = []
    for name in samples:
        txt = (temp_dir / name).read_text(encoding="utf-8", errors="replace")
        sample_blocks.append(f"=== {name} ===\n{txt[:4500]}")

    prompt = (
        f"Extract 15 to 30 key proper nouns (people, places, products, organizations) and recurring core domain terms "
        f"from these book excerpts, and provide consistent translations into target language '{target_lang}'.\n"
        f"Rules:\n"
        f"- Output ONLY valid JSON matching schema v2:\n"
        f'{{"version": 2, "terms": [{{"id": "...", "source": "...", "target": "...", "category": "person|place|org|concept|other", "aliases": [], "gender": "unknown", "confidence": "high", "frequency": 0, "evidence_refs": [], "notes": ""}}], "high_frequency_top_n": 20, "applied_meta_hashes": {{}}}}\n'
        f"- Do NOT repeat any surface form across `source` and `aliases` of different terms; merge variants into one term's `aliases`.\n"
        f"- Skip generic common words.\n\n"
        + "\n\n".join(sample_blocks)
    )

    configs = load_llm_configs()
    raw = call_llm_with_fallbacks(
        [{"role": "user", "content": prompt}],
        configs=configs,
        request_timeout=120.0,
    )
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.DOTALL).strip()
    m = re.search(r"(\{.*\})", cleaned, re.DOTALL)
    if m:
        cleaned = m.group(1)
    parsed = json.loads(cleaned)
    _save_json(glossary_path, parsed)
    count = sanitize_glossary(glossary_path)
    _run_py("glossary.py", ["count-frequencies", str(temp_dir)], check=True)
    return {
        "status": "built",
        "temp_dir": str(temp_dir),
        "chunk_count": n,
        "term_count": count,
    }


def _build_chunk_prompt(
    chunk_text: str,
    target_lang: str,
    term_table: str,
    neighbor_ctx: str,
    custom_instructions: str,
) -> str:
    rules = [
        "1. 严格保持 Markdown 格式不变，包括标题、链接、图片引用等 / Strictly preserve Markdown formatting.",
        f"2. 仅翻译文字内容为 `{target_lang}`，严禁原样保留原文段落或仅替换个别术语；保留所有 Markdown 语法和文件名：行内公式 `$...$`、公式块 `$$...$$` 原样保留；若原文含 Unicode 数学符号（如 `𝑥`、`𝛼`、`𝜍`、`𝐖`、`𝔼[...]`）或排版拆散的公式/矩阵，请准确还原为标准 LaTeX（`$...$` / `$$...$$`、`\\begin{{bmatrix}}...\\end{{bmatrix}}`、`\\varsigma`、`\\operatorname{{Var}}`），严禁使用 `\\var`、`\\vphantom` 或在 `$...$` 内嵌套 `\\(`/`\\)`；表格保持行列结构；`::: {{.figure-text ...}}` 与 `:::` 保留标记，只逐条翻译 `- ` 文字。",
        "3. 删除多余空链接或行末 `\\`；不要删除独立数字行（可能是年份、章节号、引用编号）。",
        "4. 保证语义准确、自然流畅。",
        "5. 不要添加任何解释或对话，严格按顺序翻译，不要跳过任何内容。",
        "6. 图片与脚注严格 1:1 规则 / Strict 1:1 image & footnote rule: ONLY preserve `![alt](path)` / `<img ...>` and `[^N]` / `[^N]:` that ALREADY EXIST in SOURCE MARKDOWN. NEVER invent or add new image links (`![...](fig.png)` etc.) and NEVER add or convert plain numbers into Markdown footnote syntax (`[^1]`, `[^note]`, `[^1]:`) if SOURCE MARKDOWN does not already contain `[^...]`.",
        "7. 合理保持/识别 Markdown 标题层级（`#`, `##`, `###`, `####`），将分行的章号与章名合并为同一标题。",
    ]
    if custom_instructions:
        rules.append(f"8. 额外指令 / Custom instructions: {custom_instructions}")
    if term_table:
        rules.append(
            "9. 术语一致性（必须严格使用指定译法；原文或别名出现时均译为译文列）:\n" + term_table
        )

    parts = [
        f"请将以下 Markdown 书稿片段翻译为目标语言 `{target_lang}`。\n",
        "REQUIREMENTS:\n" + "\n".join(rules),
    ]
    if neighbor_ctx:
        parts.append(
            "\nNEIGHBOR CONTEXT (READ-ONLY — DO NOT translate or copy into output; use only for pronoun/gender/entity resolution):\n"
            + neighbor_ctx
        )
    parts.append(
        "\nOUTPUT FORMAT (REQUIRED — use exact XML-style wrapper tags):\n"
        "<TRANSLATION>\n"
        "[Translated Markdown content ONLY]\n"
        "</TRANSLATION>\n"
        "<META_JSON>\n"
        '{"schema_version": 1, "new_entities": [], "alias_hypotheses": [], "attribute_hypotheses": [], "used_term_sources": [], "conflicts": []}\n'
        "</META_JSON>\n"
        "(Rules for META_JSON: do NOT include `chunk_id`; only record genuine new proper nouns/aliases/conflicts with <=200-char quote `evidence` from source chunk, or leave arrays empty.)\n\n"
        "SOURCE MARKDOWN:\n" + chunk_text
    )
    return "\n".join(parts)


def _parse_translation_response(raw: str) -> Tuple[str, Dict[str, Any]]:
    empty_meta: Dict[str, Any] = {
        "schema_version": 1,
        "new_entities": [],
        "alias_hypotheses": [],
        "attribute_hypotheses": [],
        "used_term_sources": [],
        "conflicts": [],
    }
    m_trans = re.search(r"<TRANSLATION>\s*(.*?)\s*</TRANSLATION>", raw, re.DOTALL | re.IGNORECASE)
    if m_trans:
        translated = m_trans.group(1).strip()
    else:
        # Fallback if model omitted wrapper tags: strip any trailing <META_JSON> block
        translated = re.sub(r"<META_JSON>.*?</META_JSON>", "", raw, flags=re.DOTALL | re.IGNORECASE).strip()

    meta = dict(empty_meta)
    m_meta = re.search(r"<META_JSON>\s*(.*?)\s*</META_JSON>", raw, re.DOTALL | re.IGNORECASE)
    if m_meta:
        meta_raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", m_meta.group(1).strip(), flags=re.DOTALL).strip()
        try:
            parsed = json.loads(meta_raw)
            if isinstance(parsed, dict):
                parsed.pop("chunk_id", None)
                for k in empty_meta:
                    if k in parsed:
                        meta[k] = parsed[k]
                meta["schema_version"] = 1
        except Exception:
            pass

    return translated, meta


_MD_IMG_RE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
_HTML_IMG_SRC_RE = re.compile(r"<img\b[^>]*\bsrc\s*=\s*([\"'])([^\"']+)\1[^>]*>", re.IGNORECASE)
_FN_MARKER_RE = re.compile(r"\[\^([^\]\s^\[]+)\]")
_VI_DIACRITIC_RE = re.compile(r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]", re.IGNORECASE)


def sanitize_and_validate_translation(src_text: str, translated: str, target_lang: str) -> str:
    """Strip hallucinated images/footnotes not present in source and reject missing markers or untranslated echo."""
    out = translated

    # 1. Strip invented markdown/HTML image references not present in source
    src_md_imgs = set(_MD_IMG_RE.findall(src_text or ""))
    src_html_imgs = {m.group(2) for m in _HTML_IMG_SRC_RE.finditer(src_text or "")}

    def _keep_md_img(m: re.Match) -> str:
        path = m.group(1).strip()
        if path in src_md_imgs:
            return m.group(0)
        return ""

    def _keep_html_img(m: re.Match) -> str:
        path = m.group(2).strip()
        if path in src_html_imgs:
            return m.group(0)
        return ""

    out = _MD_IMG_RE.sub(_keep_md_img, out)
    out = _HTML_IMG_SRC_RE.sub(_keep_html_img, out)
    # Collapse excessive blank lines introduced by stripped image lines
    out = re.sub(r"\n{3,}", "\n\n", out)

    out_md_imgs = set(_MD_IMG_RE.findall(out))
    out_html_imgs = {m.group(2) for m in _HTML_IMG_SRC_RE.finditer(out)}
    missing_imgs = (src_md_imgs - out_md_imgs) | (src_html_imgs - out_html_imgs)
    if missing_imgs:
        raise RuntimeError(f"Translated chunk dropped source image reference(s): {sorted(missing_imgs)}")

    # 2. Strip/convert invented Markdown footnote markers [^label] not present in source
    src_fn_labels = {m.group(1) for m in _FN_MARKER_RE.finditer(src_text or "")}
    out_fn_labels = {m.group(1) for m in _FN_MARKER_RE.finditer(out)}
    extra_fn = out_fn_labels - src_fn_labels
    if extra_fn:
        for lbl in sorted(extra_fn, key=len, reverse=True):
            esc = re.escape(lbl)
            def_re = re.compile(rf"^[ \t]{{0,3}}\[\^{esc}\]:[ \t]*", re.MULTILINE)
            has_def = bool(def_re.search(out))
            if has_def and lbl.isdigit():
                out = def_re.sub(f"(Chú thích {lbl}: " if (target_lang or "").lower().startswith("vi") else f"(Note {lbl}: ", out)
                # Close single-line note cleanly at paragraph end when replaced
                out = re.sub(rf"(\((?:Chú thích|Note) {esc}: [^\n]+)", r"\1)", out)
                out = re.sub(rf"\[\^{esc}\]", f" [{lbl}]", out)
                out = re.sub(r"  +\[", " [", out)
            else:
                out = def_re.sub("", out)
                out = re.sub(rf"[ \t]*\[\^{esc}\]", "", out)

    out_fn_after = {m.group(1) for m in _FN_MARKER_RE.finditer(out)}
    missing_fn = src_fn_labels - out_fn_after
    if missing_fn:
        raise RuntimeError(f"Translated chunk dropped source footnote marker(s): {sorted(missing_fn)}")

    # 3. Guard against untranslated English echo when target_lang is Vietnamese or CJK
    tlang = (target_lang or "").strip().lower()
    if tlang.startswith("vi") and len(src_text or "") > 600 and len(out) > 500:
        vi_hits = len(_VI_DIACRITIC_RE.findall(out))
        if vi_hits < 25:
            raise RuntimeError(
                f"Translation appears untranslated for target_lang={target_lang} (only {vi_hits} Vietnamese diacritics in {len(out)} chars)"
            )
    elif tlang.startswith(("zh", "ja", "ko")) and len(src_text or "") > 600 and len(out) > 500:
        cjk_hits = len(re.findall(r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]", out))
        if cjk_hits < 25:
            raise RuntimeError(
                f"Translation appears untranslated for target_lang={target_lang} (only {cjk_hits} CJK/Hangul chars in {len(out)} chars)"
            )

    return out.strip()


def _translate_single_chunk(
    temp_dir: Path,
    cid: str,
    target_lang: str,
    custom_instructions: str,
    configs: List[Dict[str, str]],
    request_timeout: float,
    cancel_event: Optional[threading.Event] = None,
    total_deadline: Optional[float] = None,
) -> str:
    chunk_filename = f"{cid}.md"
    chunk_path = temp_dir / chunk_filename
    out_md_path = temp_dir / f"output_{cid}.md"
    out_meta_path = temp_dir / f"output_{cid}.meta.json"

    if out_md_path.is_file() and out_md_path.stat().st_size > 0 and out_md_path.read_text(encoding="utf-8", errors="replace").strip():
        if not out_meta_path.is_file():
            _save_json(
                out_meta_path,
                {
                    "schema_version": 1,
                    "new_entities": [],
                    "alias_hypotheses": [],
                    "attribute_hypotheses": [],
                    "used_term_sources": [],
                    "conflicts": [],
                },
            )
        return "cached"

    if cancel_event and cancel_event.is_set():
        raise TimeoutError(f"Cancelled before translating {cid}")

    chunk_text = chunk_path.read_text(encoding="utf-8")
    term_res = _run_py("glossary.py", ["print-terms-for-chunk", str(temp_dir), chunk_filename], check=False)
    term_table = term_res.stdout.strip() if term_res.returncode == 0 else ""

    ctx_res = _run_py("chunk_context.py", [str(temp_dir), chunk_filename], check=False)
    neighbor_ctx = ctx_res.stdout.strip() if ctx_res.returncode == 0 else ""

    prompt = _build_chunk_prompt(chunk_text, target_lang, term_table, neighbor_ctx, custom_instructions)
    last_exc: Optional[Exception] = None
    candidate_slices = [configs]
    if len(configs) > 1:
        candidate_slices.append(configs[1:])

    translated = ""
    meta: Dict[str, Any] = {}
    for cfg_slice in candidate_slices:
        try:
            raw = call_llm_with_fallbacks(
                [{"role": "user", "content": prompt}],
                configs=cfg_slice,
                request_timeout=request_timeout,
                cancel_event=cancel_event,
                total_deadline=total_deadline,
            )
            parsed_text, parsed_meta = _parse_translation_response(raw)
            try:
                from math_normalize import normalize_latex_math
                parsed_text = normalize_latex_math(parsed_text)
            except Exception:
                pass
            parsed_text = sanitize_and_validate_translation(chunk_text, parsed_text, target_lang)
            if not parsed_text or not parsed_text.strip():
                raise RuntimeError(f"Empty translation returned for {cid}")
            translated, meta = parsed_text, parsed_meta
            last_exc = None
            break
        except TimeoutError:
            raise
        except Exception as exc:
            last_exc = exc
            if cancel_event and cancel_event.is_set():
                raise
    if last_exc is not None:
        raise last_exc

    # Do not write late outputs after a batch timeout invalidated this attempt
    if cancel_event and cancel_event.is_set():
        raise TimeoutError(f"Cancelled before writing {cid}")

    tmp_md = out_md_path.with_name(f".{out_md_path.name}.tmp.{threading.get_ident()}")
    tmp_md.write_text(translated.rstrip() + "\n", encoding="utf-8")
    os.replace(tmp_md, out_md_path)
    _save_json(out_meta_path, meta)
    return "translated"


def _resolve_batch_decisions(proposal: Dict[str, Any], configs: List[Dict[str, str]]) -> Dict[str, Any]:
    auto_apply = proposal.get("auto_apply") or []
    decisions_needed = proposal.get("decisions_needed") or []
    consumed = proposal.get("consumed_chunk_ids") or []

    resolved: List[Dict[str, Any]] = []
    if decisions_needed:
        prompt = (
            "Resolve these glossary merge decisions using the provided evidence. "
            "For each item in `decisions_needed`, return an entry keeping `id`, `kind`, identifying fields "
            "(and `variants` for `conflicting_new_entity_proposals`), plus `choice` picked from `options`.\n"
            "Output ONLY a JSON array `decisions`.\n\n"
            + json.dumps(decisions_needed, ensure_ascii=False)
        )
        try:
            raw = call_llm_with_fallbacks([{"role": "user", "content": prompt}], configs=configs, request_timeout=60.0)
            cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.DOTALL).strip()
            parsed = json.loads(cleaned)
            if isinstance(parsed, list):
                resolved = parsed
        except Exception:
            resolved = []

        if len(resolved) != len(decisions_needed):
            # Safe deterministic fallback: choose conservative option (keep_current / skip / options[-1])
            resolved = []
            for d in decisions_needed:
                opts = d.get("options") or []
                choice = "keep_current" if "keep_current" in opts else ("skip" if "skip" in opts else (opts[0] if opts else "skip"))
                entry = dict(d)
                entry.pop("options", None)
                entry["choice"] = choice
                resolved.append(entry)

    return {
        "auto_apply": auto_apply,
        "decisions": resolved,
        "consumed_chunk_ids": consumed,
    }


def translate_all_batches(
    temp_dir: Path,
    target_lang: str = "",
    batch_size: int = 8,
    concurrency: int = 8,
    max_execution_time: int = 300,
    max_attempts: int = 2,
    custom_instructions: str = "",
) -> Dict[str, Any]:
    pid_file = _acquire_pid_lock(temp_dir)
    try:
        return _translate_all_batches_impl(
            temp_dir=temp_dir,
            target_lang=target_lang,
            batch_size=batch_size,
            concurrency=concurrency,
            max_execution_time=max_execution_time,
            max_attempts=max_attempts,
            custom_instructions=custom_instructions,
        )
    finally:
        _release_pid_lock(pid_file)


def _run_chunk_attempt(
    *,
    temp_dir: Path,
    chunk_ids: List[str],
    lang: str,
    custom_instructions: str,
    configs: List[Dict[str, str]],
    request_timeout: float,
    concurrency: int,
    max_execution_time: int,
    b_idx: int,
    total_batches: int,
    total_chunks: int,
    progress_counts: Dict[str, int],
    failed_chunks: Dict[str, str],
    phase: str,
    label_prefix: str,
    # Optional concurrency limiter for rate limiting (when called from workflow engine or skill directly)
    limiter: Optional["SyncConcurrencyLimiter"] = None,
) -> Tuple[List[str], List[str]]:
    """Run one concurrent pass over `chunk_ids`, updating progress per finished chunk and deferring stragglers."""
    succeeded: List[str] = []
    retry_queue: List[str] = []
    workers = min(max(1, concurrency), len(chunk_ids))
    attempt_timeout = max(30, int(max_execution_time))
    cancel_event = threading.Event()
    batch_deadline = time.monotonic() + attempt_timeout

    # Always use ThreadPoolExecutor so chunks run in parallel, optionally gated by SyncConcurrencyLimiter
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=workers)

    try:
        if limiter is not None:
            _run_with_limiter(
                executor=executor,
                limiter=limiter,
                chunk_ids=chunk_ids,
                temp_dir=temp_dir,
                lang=lang,
                custom_instructions=custom_instructions,
                configs=configs,
                request_timeout=request_timeout,
                cancel_event=cancel_event,
                batch_deadline=batch_deadline,
                attempt_timeout=attempt_timeout,
                b_idx=b_idx,
                total_batches=total_batches,
                total_chunks=total_chunks,
                progress_counts=progress_counts,
                failed_chunks=failed_chunks,
                phase=phase,
                label_prefix=label_prefix,
                succeeded=succeeded,
                retry_queue=retry_queue,
            )
        else:
            # Original ThreadPoolExecutor-based execution
            _run_with_executor(
                executor=executor,
                chunk_ids=chunk_ids,
                temp_dir=temp_dir,
                lang=lang,
                custom_instructions=custom_instructions,
                configs=configs,
                request_timeout=request_timeout,
                cancel_event=cancel_event,
                batch_deadline=batch_deadline,
                attempt_timeout=attempt_timeout,
                b_idx=b_idx,
                total_batches=total_batches,
                total_chunks=total_chunks,
                progress_counts=progress_counts,
                failed_chunks=failed_chunks,
                phase=phase,
                label_prefix=label_prefix,
                succeeded=succeeded,
                retry_queue=retry_queue,
            )

    finally:
        if executor:
            executor.shutdown(wait=False, cancel_futures=True)

    return succeeded, retry_queue


def _run_with_limiter(
    *,
    executor: Optional[concurrent.futures.ThreadPoolExecutor] = None,
    limiter: "SyncConcurrencyLimiter",
    chunk_ids: List[str],
    temp_dir: Path,
    lang: str,
    custom_instructions: str,
    configs: List[Dict[str, str]],
    request_timeout: float,
    cancel_event: threading.Event,
    batch_deadline: float,
    attempt_timeout: float,
    b_idx: int,
    total_batches: int,
    total_chunks: int,
    progress_counts: Dict[str, int],
    failed_chunks: Dict[str, str],
    phase: str,
    label_prefix: str,
    succeeded: List[str],
    retry_queue: List[str],
) -> None:
    """Execute chunks concurrently using ThreadPoolExecutor gated by SyncConcurrencyLimiter."""
    owned_exec = None
    if executor is None:
        owned_exec = concurrent.futures.ThreadPoolExecutor(max_workers=max(1, len(chunk_ids)))
        executor = owned_exec

    def _worker(cid: str) -> str:
        try:
            acquired = limiter.acquire(cancel_event=cancel_event)
        except TypeError:
            acquired = limiter.acquire()
        if acquired is False or cancel_event.is_set():
            if acquired is not False:
                limiter.release(success=True)
            raise TimeoutError("Cancelled after batch timeout")
        try:
            status = _translate_single_chunk(
                temp_dir,
                cid,
                lang,
                custom_instructions,
                configs,
                request_timeout,
                cancel_event,
                batch_deadline,
            )
            limiter.release(success=True)
            return status
        except Exception as exc:
            limiter.release(success=False, error_type=type(exc).__name__)
            raise

    try:
        fut_map = {executor.submit(_worker, cid): cid for cid in chunk_ids}
        pending_futs = set(fut_map.keys())
        while pending_futs:
            remaining = batch_deadline - time.monotonic()
            if remaining <= 0:
                break
            done, pending_futs = concurrent.futures.wait(
                pending_futs,
                timeout=min(2.0, remaining),
                return_when=concurrent.futures.FIRST_COMPLETED,
            )
            for fut in done:
                cid = fut_map[fut]
                try:
                    status = fut.result()
                    succeeded.append(cid)
                    failed_chunks.pop(cid, None)
                    if status == "cached":
                        progress_counts["cached"] += 1
                    else:
                        progress_counts["translated"] += 1
                except Exception as exc:
                    failed_chunks[cid] = str(exc)
                    retry_queue.append(cid)
                    print(f"[{label_prefix} {b_idx}] Chunk {cid} failed: {exc}", file=sys.stderr, flush=True)
            if done:
                _write_progress(
                    temp_dir,
                    b_idx,
                    total_batches,
                    progress_counts["already_done"] + progress_counts["translated"] + progress_counts["cached"],
                    total_chunks,
                    len(failed_chunks),
                    phase,
                )

        if pending_futs:
            cancel_event.set()
            for fut in pending_futs:
                cid = fut_map[fut]
                fut.cancel()
                err_msg = f"Timed out after {int(attempt_timeout)}s"
                failed_chunks[cid] = err_msg
                retry_queue.append(cid)
                print(f"[{label_prefix} {b_idx}] Chunk {cid} {err_msg}", file=sys.stderr, flush=True)
    finally:
        if owned_exec is not None:
            owned_exec.shutdown(wait=False, cancel_futures=True)


def _run_with_executor(
    *,
    executor: concurrent.futures.ThreadPoolExecutor,
    chunk_ids: List[str],
    temp_dir: Path,
    lang: str,
    custom_instructions: str,
    configs: List[Dict[str, str]],
    request_timeout: float,
    cancel_event: threading.Event,
    batch_deadline: float,
    attempt_timeout: float,
    b_idx: int,
    total_batches: int,
    total_chunks: int,
    progress_counts: Dict[str, int],
    failed_chunks: Dict[str, str],
    phase: str,
    label_prefix: str,
    succeeded: List[str],
    retry_queue: List[str],
) -> None:
    """Execute chunks using ThreadPoolExecutor (original behavior)."""
    fut_map = {
        executor.submit(
            _translate_single_chunk,
            temp_dir,
            cid,
            lang,
            custom_instructions,
            configs,
            request_timeout,
            cancel_event,
            batch_deadline,
        ): cid
        for cid in chunk_ids
    }
    pending_futs = set(fut_map.keys())
    while pending_futs:
        remaining = batch_deadline - time.monotonic()
        if remaining <= 0:
            break
        done, pending_futs = concurrent.futures.wait(
            pending_futs,
            timeout=min(2.0, remaining),
            return_when=concurrent.futures.FIRST_COMPLETED,
        )
        for fut in done:
            cid = fut_map[fut]
            try:
                status = fut.result()
                succeeded.append(cid)
                failed_chunks.pop(cid, None)
                if status == "cached":
                    progress_counts["cached"] += 1
                else:
                    progress_counts["translated"] += 1
            except Exception as exc:
                failed_chunks[cid] = str(exc)
                retry_queue.append(cid)
                print(f"[{label_prefix} {b_idx}] Chunk {cid} failed: {exc}", file=sys.stderr, flush=True)
        if done:
            _write_progress(
                temp_dir,
                b_idx,
                total_batches,
                progress_counts["already_done"] + progress_counts["translated"] + progress_counts["cached"],
                total_chunks,
                len(failed_chunks),
                phase,
            )

        if pending_futs and time.monotonic() >= batch_deadline:
            cancel_event.set()
            for fut in pending_futs:
                cid = fut_map[fut]
                fut.cancel()
                err_msg = f"Timed out after {int(attempt_timeout)}s"
                failed_chunks[cid] = err_msg
                retry_queue.append(cid)
                print(f"[{label_prefix} {b_idx}] Chunk {cid} {err_msg}", file=sys.stderr, flush=True)


def _record_and_merge_batch(
    temp_dir: Path,
    succeeded_ids: List[str],
    configs: List[Dict[str, str]],
) -> int:
    """Record completed chunk IDs in run_state and apply glossary meta-merge if new proposals exist."""
    if succeeded_ids:
        (temp_dir / "record_ids.txt").write_text("\n".join(succeeded_ids) + "\n", encoding="utf-8")
        _run_py("run_state.py", ["record", str(temp_dir)], stdin_text="\n".join(succeeded_ids) + "\n", check=True)

    prep_res = _run_py("merge_meta.py", ["prepare-merge", str(temp_dir)], check=True)
    proposal = json.loads(prep_res.stdout)
    if proposal.get("consumed_chunk_ids"):
        decisions_payload = _resolve_batch_decisions(proposal, configs)
        dec_path = temp_dir / "merge_decisions.json"
        _save_json(dec_path, decisions_payload)
        _run_py(
            "merge_meta.py",
            ["apply-merge", str(temp_dir)],
            stdin_text=dec_path.read_text(encoding="utf-8"),
            check=True,
        )
        return 1
    return 0


def _translate_all_batches_impl(
    temp_dir: Path,
    target_lang: str = "",
    batch_size: int = 8,
    concurrency: int = 8,
    max_execution_time: int = 300,
    max_attempts: int = 2,
    custom_instructions: str = "",
) -> Dict[str, Any]:
    req_data = _load_json(temp_dir / "request.json", {})
    lang = (target_lang or req_data.get("target_lang") or "vi").strip()
    configs = load_llm_configs()
    request_timeout = min(120.0, max(45.0, float(max_execution_time) * 0.4))

    plan_res = _run_py("run_state.py", ["plan", str(temp_dir)], check=True)
    plan = json.loads(plan_res.stdout)

    record_only = plan.get("record_only_chunk_ids") or []
    if record_only:
        _run_py("run_state.py", ["record", str(temp_dir)], stdin_text="\n".join(record_only) + "\n", check=True)

    glossary_path = temp_dir / "glossary.json"
    if not glossary_path.is_file():
        _save_json(
            glossary_path,
            {"version": 2, "terms": [], "high_frequency_top_n": 20, "applied_meta_hashes": {}},
        )

    # Create rate limiter for this translation run (RPM/TPM from .env)
    # This ensures we respect provider rate limits when running as a skill outside workflow engine
    limiter = _create_rate_limiter(
        max_concurrent=concurrency,
        min_concurrent=1,
        name="translate-batches",
    )

    pending: List[str] = list(plan.get("translation_chunk_ids") or [])
    effective_batch_size = max(1, batch_size)
    batches = [pending[i : i + effective_batch_size] for i in range(0, len(pending), effective_batch_size)]

    source_chunks = [p for p in temp_dir.glob("chunk*.md") if not p.name.startswith("output_")]
    total_source_chunks = max(len(source_chunks), len(pending))
    progress_counts = {
        "already_done": max(0, total_source_chunks - len(pending)),
        "translated": 0,
        "cached": 0,
    }
    failed_chunks: Dict[str, str] = {}
    deferred_retry: List[str] = []
    meta_merged_batches = 0

    _write_progress(
        temp_dir,
        0,
        len(batches),
        progress_counts["already_done"],
        total_source_chunks,
        0,
        "starting",
    )

    for b_idx, batch_ids in enumerate(batches, start=1):
        print(f"[Batch {b_idx}/{len(batches)}] Translating {len(batch_ids)} chunk(s): {batch_ids[0]}..{batch_ids[-1]}", file=sys.stderr, flush=True)
        _write_progress(
            temp_dir,
            b_idx,
            len(batches),
            progress_counts["already_done"] + progress_counts["translated"] + progress_counts["cached"],
            total_source_chunks,
            len(failed_chunks),
            "translating",
        )
        succeeded_in_batch, stragglers = _run_chunk_attempt(
            temp_dir=temp_dir,
            chunk_ids=batch_ids,
            lang=lang,
            custom_instructions=custom_instructions,
            configs=configs,
            request_timeout=request_timeout,
            concurrency=concurrency,
            max_execution_time=max_execution_time,
            b_idx=b_idx,
            total_batches=len(batches),
            total_chunks=total_source_chunks,
            progress_counts=progress_counts,
            failed_chunks=failed_chunks,
            phase="translating",
            label_prefix="Batch",
            limiter=limiter,
        )
        deferred_retry.extend(stragglers)
        meta_merged_batches += _record_and_merge_batch(temp_dir, succeeded_in_batch, configs)

        _write_progress(
            temp_dir,
            b_idx,
            len(batches),
            progress_counts["already_done"] + progress_counts["translated"] + progress_counts["cached"],
            total_source_chunks,
            len(failed_chunks),
            "batch_done",
        )

    # Deferred retry rounds so one slow chunk never blocks subsequent batches in pass 1
    retry_candidates = list(dict.fromkeys(deferred_retry))
    for retry_round in range(2, max(1, max_attempts) + 1):
        if not retry_candidates:
            break
        retry_batches = [
            retry_candidates[i : i + effective_batch_size]
            for i in range(0, len(retry_candidates), effective_batch_size)
        ]
        next_round: List[str] = []
        for r_idx, r_ids in enumerate(retry_batches, start=1):
            print(
                f"[Retry {retry_round} - {r_idx}/{len(retry_batches)}] Retrying {len(r_ids)} deferred chunk(s)",
                file=sys.stderr,
                flush=True,
            )
            succeeded_retry, still_failed = _run_chunk_attempt(
                temp_dir=temp_dir,
                chunk_ids=r_ids,
                lang=lang,
                custom_instructions=custom_instructions,
                configs=configs,
                request_timeout=request_timeout,
                concurrency=concurrency,
                max_execution_time=max_execution_time,
                b_idx=len(batches),
                total_batches=len(batches),
                total_chunks=total_source_chunks,
                progress_counts=progress_counts,
                failed_chunks=failed_chunks,
                phase="retrying",
                label_prefix=f"Retry{retry_round}",
                limiter=limiter,
            )
            next_round.extend(still_failed)
            meta_merged_batches += _record_and_merge_batch(temp_dir, succeeded_retry, configs)
        retry_candidates = next_round

    failed_file = temp_dir / "failed_chunks.json"
    if failed_chunks:
        _save_json(failed_file, sorted(failed_chunks.keys()))
    elif failed_file.is_file():
        failed_file.unlink()

    _write_progress(
        temp_dir,
        len(batches),
        len(batches),
        progress_counts["already_done"] + progress_counts["translated"] + progress_counts["cached"],
        total_source_chunks,
        len(failed_chunks),
        "done" if not failed_chunks else "completed_with_errors",
    )

    return {
        "status": "completed_with_errors" if failed_chunks else "ok",
        "temp_dir": str(temp_dir),
        "batches_processed": len(batches),
        "translated_count": progress_counts["translated"],
        "cached_count": progress_counts["cached"],
        "meta_merged_batches": meta_merged_batches,
        "failed_chunks": failed_chunks,
    }
