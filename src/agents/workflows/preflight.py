"""Pre-flight health checks for DAG Workflows (LLM endpoints + required skill credentials/binaries)."""

from __future__ import annotations

import concurrent.futures
import json
import os
import shutil
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from src.utils.logging import get_logger

logger = get_logger(__name__)

# Short-lived cache (20s) so consecutive runs don't re-ping LLMs unnecessarily
_LLM_HEALTH_CACHE: Dict[str, Any] = {"ts": 0.0, "result": None}
_CACHE_TTL_SECONDS = 20.0


def _read_skill_env(skill_name: str) -> Dict[str, str]:
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    env_path = os.path.join(project_root, "skills", skill_name, ".env")
    values: Dict[str, str] = {}
    if not os.path.isfile(env_path):
        return values
    try:
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                values[k.strip()] = v.strip().strip('"').strip("'")
    except Exception:
        pass
    return values


def _check_skill_requirements(tasks: List[Dict[str, Any]]) -> List[str]:
    """Verify required env vars and binaries for skills referenced in workflow tasks."""
    errors: List[str] = []
    combined_text = "\n".join(
        f"{t.get('toolName', '')} {t.get('prompt', '')} {t.get('items_source', '')}"
        for t in tasks
    ).lower()

    if "imap-smtp-email" in combined_text:
        skill_env = _read_skill_env("imap-smtp-email")
        missing = [
            key for key in ("IMAP_HOST", "IMAP_USER", "IMAP_PASS")
            if not (os.getenv(key) or skill_env.get(key))
        ]
        if missing:
            errors.append(
                f"Skill 'imap-smtp-email' thiếu cấu hình môi trường: {', '.join(missing)}. "
                "Vui lòng bổ sung vào .env."
            )

    if "video-audio-tools" in combined_text or "merge_audio" in combined_text or "extract_audio" in combined_text:
        if not shutil.which("ffmpeg"):
            errors.append("Không tìm thấy 'ffmpeg' trên PATH (bắt buộc cho xử lý video/audio).")

    return errors


def _ping_single_llm_config(idx: int, cfg: Dict[str, Any], timeout: float = 2.5) -> Tuple[int, bool, str]:
    base_url = str(cfg.get("base_url") or cfg.get("api_base") or "").rstrip("/")
    api_key = str(cfg.get("api_key") or "")
    model = str(cfg.get("model") or "")
    provider = str(cfg.get("provider") or f"config_{idx}")

    if not base_url or not model:
        return idx, False, f"{provider}: thiếu base_url hoặc model"

    # Google Gemini native endpoint check vs OpenAI-compatible /chat/completions
    if "generativelanguage.googleapis.com" in base_url and "/openai" not in base_url:
        return idx, bool(api_key), f"{provider} ({model}): {'OK' if api_key else 'thiếu API key'}"

    url = f"{base_url}/chat/completions"
    payload = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": "ping"}],
        "max_tokens": 1,
    }).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return idx, (200 <= resp.status < 300), f"{provider} ({model}): HTTP {resp.status}"
    except urllib.error.HTTPError as http_err:
        detail = ""
        try:
            detail = http_err.read().decode("utf-8", errors="replace")[:140]
        except Exception:
            pass
        return idx, False, f"{provider} ({model}): HTTP {http_err.code} {detail}".strip()
    except Exception as exc:
        return idx, False, f"{provider} ({model}): {type(exc).__name__}: {str(exc)[:120]}"


def check_llm_endpoints_health(timeout: float = 2.5, use_cache: bool = True) -> Tuple[bool, List[str]]:
    """Checks FALLBACK_CONFIGS in parallel; succeeds as soon as at least one endpoint is healthy."""
    now = time.monotonic()
    if use_cache and _LLM_HEALTH_CACHE["result"] is not None and (now - _LLM_HEALTH_CACHE["ts"]) < _CACHE_TTL_SECONDS:
        return _LLM_HEALTH_CACHE["result"]

    try:
        from src.api.llm import FALLBACK_CONFIGS, is_provider_cooling_down
    except Exception as exc:
        return False, [f"Không thể nạp cấu hình LLM: {exc}"]

    if not FALLBACK_CONFIGS:
        return False, ["Chưa cấu hình LLM nào trong FALLBACK_CONFIGS."]

    active_indices = [i for i in range(len(FALLBACK_CONFIGS)) if not is_provider_cooling_down(i)]
    if not active_indices:
        active_indices = list(range(len(FALLBACK_CONFIGS)))

    errors: List[str] = []
    any_ok = False
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, len(active_indices))) as pool:
        futures = [pool.submit(_ping_single_llm_config, i, FALLBACK_CONFIGS[i], timeout) for i in active_indices]
        for fut in concurrent.futures.as_completed(futures):
            _idx, ok, msg = fut.result()
            if ok:
                any_ok = True
            else:
                errors.append(msg)

    res = (any_ok, [] if any_ok else errors)
    _LLM_HEALTH_CACHE["ts"] = now
    _LLM_HEALTH_CACHE["result"] = res
    return res


def run_workflow_preflight(
    tasks: List[Dict[str, Any]],
    check_llm: Optional[bool] = None,
    timeout: float = 2.5,
) -> Dict[str, Any]:
    """
    Runs fast pre-flight checks before dispatching a DAG workflow:
    1. Required skill credentials (.env) & system binaries (ffmpeg)
    2. LLM endpoint availability (skipped if workflow has no LLM-backed nodes)
    """
    errors = _check_skill_requirements(tasks)

    needs_llm = any(
        (t.get("type") or "agent") in ("agent", "router", "output")
        or ((t.get("type") or "") in ("for_each", "batch") and not t.get("toolName"))
        for t in tasks
    )

    if check_llm is None:
        # Skip live network ping inside pytest unless explicitly requested
        check_llm = needs_llm and not bool(os.getenv("PYTEST_CURRENT_TEST") or os.getenv("WORKFLOW_SKIP_PREFLIGHT"))

    if check_llm and needs_llm:
        llm_ok, llm_errors = check_llm_endpoints_health(timeout=timeout)
        if not llm_ok:
            errors.append(
                "Tất cả LLM endpoints (Primary & Fallback) đều không khả dụng:\n- " + "\n- ".join(llm_errors)
            )

    return {
        "ok": len(errors) == 0,
        "errors": errors,
    }
