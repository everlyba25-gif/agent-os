"""
LLM module — centralizes LLM client construction, fallback configuration,
circuit breaking, and response continuation logic.

Extracted from ``src/api/main.py`` during refactoring to keep the API
entrypoint focused on request handling.
"""

import ast
import asyncio
import json
import os
import re
import threading
import time
import uuid
from typing import Any, Optional

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI

# ─── Module-level persistent event loop ──────────────────────────────────────
# Re-using a single event loop across invocations prevents the
# "Event loop is closed" RuntimeError that occurs when asyncio creates a new
# loop per thread but the previous one has already been closed.

_tool_loop = None  # type: Optional[asyncio.AbstractEventLoop]
_tool_loop_lock = threading.RLock()


def _get_tool_loop() -> asyncio.AbstractEventLoop:
    """Return (and lazily create) the module-level persistent event loop (thread-safe)."""
    global _tool_loop
    with _tool_loop_lock:
        if _tool_loop is None or _tool_loop.is_closed():
            _tool_loop = asyncio.new_event_loop()
            asyncio.set_event_loop(_tool_loop)
        return _tool_loop


# Load from the project-root .env once without overriding test/container environment variables
_env_path = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    ".env",
)
load_dotenv(_env_path, override=False)

from src.memory.db import memory_db  # noqa: E402


# ─── Structured LLM Fallback Configurations ─────────────────────────────────

def _load_fallback_configs() -> list[dict]:
    configs: list[dict] = []
    primary_provider = os.getenv("LLM_PROVIDER_NAME")
    if primary_provider:
        configs.append({
            "provider": primary_provider,
            "base_url": os.getenv("LLM_BASE_URL", ""),
            "api_key": os.getenv("LLM_API_KEY", ""),
            "model": os.getenv("LLM_MODEL", ""),
        })

    for i in range(1, 10):
        prov = os.getenv(f"FALLBACK_{i}_PROVIDER")
        if prov:
            configs.append({
                "provider": prov,
                "base_url": os.getenv(f"FALLBACK_{i}_BASE_URL", ""),
                "api_key": os.getenv(f"FALLBACK_{i}_API_KEY", ""),
                "model": os.getenv(f"FALLBACK_{i}_MODEL", ""),
            })
    return configs


FALLBACK_CONFIGS: list[dict] = _load_fallback_configs()

_CONTINUATION_PROMPT = (
    "[System: Your previous response was truncated by the output length limit. "
    "Continue exactly where you left off. Do not restart or repeat prior text. "
    "Finish the answer directly.]"
)

_PROVIDER_BASE_URLS: tuple[tuple[str, str], ...] = (
    ("openrouter", "https://openrouter.ai/api/v1"),
    ("nvidia", "https://integrate.api.nvidia.com/v1"),
    ("anthropic", "https://api.anthropic.com/v1"),
    ("groq", "https://api.groq.com/openai/v1"),
    ("gemini", "https://generativelanguage.googleapis.com/v1beta/openai/"),
    ("gemm", "https://generativelanguage.googleapis.com/v1beta/openai/"),
)

_PROVIDER_API_KEY_ENVS: tuple[tuple[str, str], ...] = (
    ("openrouter", "OPENROUTER_API_KEY"),
    ("nvidia", "NVIDIA_API_KEY"),
    ("anthropic", "ANTHROPIC_API_KEY"),
    ("groq", "GROQ_API_KEY"),
    ("gemini", "GEMINI_API_KEY"),
    ("gemm", "GEMINI_API_KEY"),
)


def _safe_parse_dict_or_literal(raw: str) -> Any:
    try:
        return json.loads(raw)
    except Exception:
        try:
            return ast.literal_eval(raw)
        except Exception:
            return None


def _extract_json_candidates(content: str) -> list[str]:
    """Extracts fenced JSON blocks and balanced `{...}` objects mentioning tool/function keys."""
    candidates = [m.group(1) for m in re.finditer(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", content)]

    i = 0
    length = len(content)
    while i < length:
        if content[i] == "{":
            start = i
            depth = 0
            in_str = False
            escape = False
            while i < length:
                ch = content[i]
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == '"':
                    in_str = not in_str
                elif not in_str:
                    if ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                        if depth == 0:
                            matched = content[start : i + 1].strip()
                            if any(k in matched for k in ('"name"', '"tool"', '"function"')):
                                candidates.append(matched)
                            break
                i += 1
        i += 1
    return candidates


def _parse_tool_call_candidate(candidate_str: str) -> Optional[tuple[str, dict[str, Any]]]:
    parsed = _safe_parse_dict_or_literal(candidate_str.strip())
    if not isinstance(parsed, dict):
        return None

    tool_name: Optional[str] = None
    tool_args: Any = {}

    if "name" in parsed and ("parameters" in parsed or "arguments" in parsed):
        tool_name = parsed["name"]
        tool_args = parsed.get("parameters") or parsed.get("arguments") or {}
    elif "tool" in parsed and "tool_input" in parsed:
        tool_name = parsed["tool"]
        tool_args = parsed.get("tool_input") or {}
    elif "function" in parsed and isinstance(parsed["function"], dict):
        tool_name = parsed["function"].get("name")
        tool_args = parsed["function"].get("arguments") or {}
    elif "name" in parsed and isinstance(parsed["name"], str) and len(parsed) > 1:
        tool_name = parsed["name"]
        tool_args = {k: v for k, v in parsed.items() if k != "name"}

    if not tool_name or not isinstance(tool_name, str):
        return None

    if isinstance(tool_args, str):
        parsed_args = _safe_parse_dict_or_literal(tool_args)
        tool_args = parsed_args if parsed_args is not None else {"input": tool_args}

    if not isinstance(tool_args, dict):
        tool_args = {"input": tool_args}

    for k, v in list(tool_args.items()):
        if isinstance(v, str) and v.startswith("[") and v.endswith("]"):
            try:
                parsed_list = ast.literal_eval(v)
                if isinstance(parsed_list, list):
                    tool_args[k] = parsed_list
            except Exception:
                pass

    return tool_name, tool_args


def _extract_raw_tool_calls_from_text(content: str) -> list[dict]:
    """
    Auto-healing parser: Extracts unparsed tool/function calling JSON payloads
    that some LLMs output as plain text rather than structured tool_calls.
    """
    if not content or not isinstance(content, str):
        return []

    extracted = []
    seen_calls: set[tuple[str, str]] = set()

    for candidate in _extract_json_candidates(content):
        parsed = _parse_tool_call_candidate(candidate)
        if not parsed:
            continue
        tool_name, tool_args = parsed
        call_key = (tool_name, json.dumps(tool_args, sort_keys=True, default=str))
        if call_key not in seen_calls:
            seen_calls.add(call_key)
            extracted.append({
                "name": tool_name,
                "args": tool_args,
                "id": f"call_autoheal_{uuid.uuid4().hex[:8]}",
            })

    return extracted


MAX_CONTINUATION_ROUNDS = int(os.getenv("MAX_CONTINUATION_ROUNDS", "3"))


def _is_length_truncated(res: Any) -> bool:
    return res.response_metadata.get("finish_reason") in ("length", "length_limit")


def _build_continuation_messages(input_msgs: Any, current_res: Any) -> list[Any]:
    continuation_msgs = list(input_msgs) if isinstance(input_msgs, list) else input_msgs.to_messages()
    continuation_msgs.append(current_res)
    continuation_msgs.append(HumanMessage(content=_CONTINUATION_PROMPT))
    return continuation_msgs


def _finalize_resilient_response(res: Any, combined_content: Any, combined_tool_calls: list[Any]) -> Any:
    res.content = combined_content
    if combined_tool_calls:
        res.tool_calls = combined_tool_calls
    elif hasattr(res, "tool_calls") and not res.tool_calls:
        auto_healed = _extract_raw_tool_calls_from_text(combined_content)
        if auto_healed:
            res.tool_calls = auto_healed
    return res


class ResilientChatOpenAI(ChatOpenAI):
    """
    Custom ChatOpenAI subclass that transparently captures 'finish_reason = length'
    truncations, requests continuations, stitches responses together, and auto-heals
    unparsed plain-text tool calls.
    """

    def invoke(self, input_msgs, config=None, **kwargs):
        res = super().invoke(input_msgs, config=config, **kwargs)
        retries = 0
        current_res = res
        combined_content = current_res.content
        combined_tool_calls = list(current_res.tool_calls) if getattr(current_res, "tool_calls", None) else []

        while _is_length_truncated(current_res) and retries < MAX_CONTINUATION_ROUNDS:
            retries += 1
            next_res = super().invoke(
                _build_continuation_messages(input_msgs, current_res),
                config=config,
                **kwargs,
            )
            combined_content = _merge_content(combined_content, next_res.content)
            if getattr(next_res, "tool_calls", None):
                combined_tool_calls.extend(next_res.tool_calls)
            current_res = next_res

        return _finalize_resilient_response(res, combined_content, combined_tool_calls)

    async def ainvoke(self, input_msgs, config=None, **kwargs):
        res = await super().ainvoke(input_msgs, config=config, **kwargs)
        retries = 0
        current_res = res
        combined_content = current_res.content
        combined_tool_calls = list(current_res.tool_calls) if getattr(current_res, "tool_calls", None) else []

        while _is_length_truncated(current_res) and retries < MAX_CONTINUATION_ROUNDS:
            retries += 1
            next_res = await super().ainvoke(
                _build_continuation_messages(input_msgs, current_res),
                config=config,
                **kwargs,
            )
            combined_content = _merge_content(combined_content, next_res.content)
            if getattr(next_res, "tool_calls", None):
                combined_tool_calls.extend(next_res.tool_calls)
            current_res = next_res

        return _finalize_resilient_response(res, combined_content, combined_tool_calls)


def _merge_content(combined, new):
    if isinstance(combined, str) and isinstance(new, str):
        return combined + new
    if isinstance(combined, list) and isinstance(new, list):
        return combined + new
    if isinstance(combined, list) and isinstance(new, str):
        return combined + [{"type": "text", "text": new}]
    if isinstance(combined, str) and isinstance(new, list):
        return [{"type": "text", "text": combined}] + new
    return combined


# ─── Circuit breaker for fallback providers ─────────────────────────────────

provider_cooldowns: dict[int, float] = {}
COOLDOWN_DURATION = 300  # 5 minutes


def is_provider_cooling_down(idx: int) -> bool:
    now = time.time()
    if idx in provider_cooldowns:
        if now < provider_cooldowns[idx]:
            return True
        del provider_cooldowns[idx]
    return False


def mark_provider_failed(idx: int, error: Exception = None):
    if error:
        if isinstance(error, (asyncio.CancelledError, GeneratorExit)):
            return
        err_str = str(error).lower()
        if any(msg in err_str for msg in ("cancellederror", "cancelled_by_user", "client disconnected")):
            return

    cooldown = COOLDOWN_DURATION
    if error:
        err_str = str(error).lower()
        if any(msg in err_str for msg in ("401", "unauthorized", "invalid_api_key", "authentication failed")):
            cooldown = 86400 * 30  # 30 days
    provider_cooldowns[idx] = time.time() + cooldown


def clear_provider_cooldowns():
    """Reset all provider cooldowns (used when every provider is down)."""
    provider_cooldowns.clear()


# ─── Active profile resolution ──────────────────────────────────────────────

def _resolve_provider_default(prov: str, table: tuple[tuple[str, str], ...], fallback: str) -> str:
    for prefix, value in table:
        if prefix in prov:
            return value
    return fallback


def get_active_profile_llm_config(profile_name: str = None) -> dict:
    """Resolve the effective LLM config based on the active agent profile or profile override."""
    load_dotenv(_env_path, override=True)
    active = memory_db.get_profile_by_name(profile_name) if profile_name else memory_db.get_active_profile()
    active_provider = active.get("provider", "") if active else ""
    if (
        not active
        or active["name"] == "default"
        or "default" in active_provider.lower()
        or "models manager" in active_provider.lower()
    ):
        return {
            "provider": os.getenv("LLM_PROVIDER_NAME", "OpenRouter"),
            "base_url": os.getenv("LLM_BASE_URL", ""),
            "api_key": os.getenv("LLM_API_KEY", ""),
            "model": os.getenv("LLM_MODEL", "openrouter/owl-alpha"),
            "soul_content": active.get("soul_content", "") if active else "",
            "llm_timeout": active.get("llm_timeout", 15) if active else 15,
        }

    prov = active["provider"].strip().lower()
    base_url = active.get("base_url", "").strip() if active.get("base_url") else ""
    api_key = active.get("api_key", "").strip() if active.get("api_key") else ""

    if not base_url:
        base_url = _resolve_provider_default(prov, _PROVIDER_BASE_URLS, os.getenv("LLM_BASE_URL", ""))

    if not api_key:
        env_key = _resolve_provider_default(prov, _PROVIDER_API_KEY_ENVS, "")
        api_key = (os.getenv(env_key) if env_key else None) or os.getenv("LLM_API_KEY", "")

    return {
        "provider": active["provider"],
        "base_url": base_url,
        "api_key": api_key,
        "model": active["model"],
        "soul_content": active.get("soul_content", ""),
        "llm_timeout": active.get("llm_timeout", 15),
    }


def get_llm(index: int = 0, profile_name: str = None) -> ResilientChatOpenAI:
    """Construct an LLM client for the given fallback index (0 = active profile)."""
    if index >= len(FALLBACK_CONFIGS):
        index = 0

    if index == 0:
        active = get_active_profile_llm_config(profile_name)
        api_key = active["api_key"]
        base_url = active["base_url"]
        model = active["model"]
        timeout_val = max(float(active.get("llm_timeout", 60) or 60), 30.0)
    else:
        cfg = FALLBACK_CONFIGS[index]
        api_key = cfg["api_key"]
        base_url = cfg["base_url"]
        model = cfg["model"]
        timeout_val = float(os.getenv("FALLBACK_LLM_TIMEOUT", "90.0"))

    os.environ["OPENAI_API_KEY"] = api_key
    if base_url:
        os.environ["OPENAI_API_BASE"] = base_url
    else:
        os.environ.pop("OPENAI_API_BASE", None)

    return ResilientChatOpenAI(
        api_key=api_key,
        openai_api_key=api_key,
        base_url=base_url,
        openai_api_base=base_url,
        model=model,
        model_name=model,
        temperature=0.0,
        streaming=True,
        timeout=timeout_val,
        request_timeout=timeout_val,
        max_retries=1,
    )
