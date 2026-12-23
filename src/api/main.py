from typing import Optional, List, Any, Dict
from fastapi import FastAPI, HTTPException, BackgroundTasks, Request, Depends
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os
import re
import json
from dotenv import load_dotenv
import langchain

langchain.debug = os.getenv("LANGCHAIN_DEBUG", "false").lower() in ("true", "1", "yes")

from langchain_openai import ChatOpenAI
from langchain.agents.format_scratchpad.tools import format_to_tool_messages
from langchain.agents.output_parsers.tools import ToolsAgentOutputParser
from langchain_core.runnables import RunnablePassthrough
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

def create_single_tool_calling_agent(llm, tools, prompt):
    llm_with_tools = llm.bind_tools(tools, parallel_tool_calls=False)
    agent = (
        RunnablePassthrough.assign(
            agent_scratchpad=lambda x: format_to_tool_messages(
                x["intermediate_steps"]
            )
        )
        | prompt
        | llm_with_tools
        | ToolsAgentOutputParser()
    )
    return agent

from langchain_core.callbacks import BaseCallbackHandler

from src.memory.db import memory_db
from src.api.tools import AGENT_TOOLS
from src.skills.manager import skill_manager
from src.api.pty_server import pty_router
from src.gateway.router import gateway_router
from src.api.skills_router import skills_router
from src.api.safety_router import safety_router
from src.api.workflow_router import workflow_router
from src.api.cron_router import cron_router
from src.api.settings_router import settings_router
from src.api.mcp_router import mcp_router
from src.api.channels_router import channels_router
from src.api.metrics_router import metrics_router
from src.api.documents_router import documents_router
from src.api.smartnotes_router import smartnotes_router
from src.api.kanban_router import kanban_router
from src.api.kanban.ai_ops import decompose_task_api
from src.api.employees_router import employees_router
from src.api.patterns_router import patterns_router
from src.api.crews_router import crews_router
from src.api.auth_router import auth_router
from src.safety.telemetry import telemetry_router, telemetry_manager, current_trace_id, generate_trace_id
from src.api.workspace_router import router as workspace_router
from src.api.spaces_router import spaces_router
from src.api.voice_router import voice_router
from src.api.compute_router import compute_router
from src.api.sandbox_router import sandbox_router
from src.api.learning_router import learning_router
from src.api.workforce_router import workforce_router
from src.api.v1 import v1_router
from src.api.common.response import ApiResponse
from src.api.common.exceptions import AgentOSException
from src.safety.ratelimit import RateLimitMiddleware
from src.safety.tenant import TenantIsolationMiddleware
from src.safety.deprecation import LegacyDeprecationMiddleware
from src.safety.auth import require_auth_context
from src.agents.scheduler import start_scheduler
from src.api.llm import (
    FALLBACK_CONFIGS,
    get_llm,
    is_provider_cooling_down,
    mark_provider_failed,
    get_active_profile_llm_config,
    clear_provider_cooldowns,
)
import logging
import os
from src.api.chat import (
    chat_router,
    agent_status,
    current_session_id,
    StatusUpdateCallbackHandler,
    get_cached_system_prompt,
    clear_prompt_cache,
    sys_prompt_cache,
    execute_agent_with_fallbacks,
    clean_thinking,
    format_thinking_content,
    run_agent_in_background,
    ChatRequest,
    ChatResponse,
    CancelRequest,
    RespondRequest,
)


# Configure logging
from logging.handlers import RotatingFileHandler
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOG_DIR = os.path.join(PROJECT_ROOT, "var", "log")
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "agent-os.log")
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        RotatingFileHandler(LOG_FILE, maxBytes=10 * 1024 * 1024, backupCount=5, encoding="utf-8"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Suppress verbose third-party logs
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("openai").setLevel(logging.WARNING)

env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".env")
load_dotenv(env_path, override=False)

logger.info(f"Loaded LLM env from: {env_path}")


from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(app):
    logger.info("Starting up Agent OS Backend...")
    try:
        from src.memory.db import memory_db
        memory_db.ensure_schema()
    except Exception as schema_err:
        logger.error(f"Failed to ensure DB schema at startup: {schema_err}")

    try:
        from src.agents.orchestrator import recover_stale_running_tasks, trigger_orchestrator
        from src.api.llm import get_llm
        recovered_count = recover_stale_running_tasks(force_all=True)
        if recovered_count > 0:
            logger.info(f"Startup: Recovered {recovered_count} orphaned tasks from previous session.")
        # Trigger orchestrator to resume any pending ready tasks
        trigger_orchestrator(get_llm)
    except Exception as e:
        logger.warning(f"Startup task recovery failed: {e}")

    try:
        from src.agents.workflows.daemon import scan_and_recover_runs
        recovered_wf = scan_and_recover_runs()
        if recovered_wf:
            logger.info(f"Startup: Recovered {len(recovered_wf)} interrupted workflow runs: {recovered_wf}")
    except Exception as wf_err:
        logger.warning(f"Startup workflow recovery failed: {wf_err}")
        
    start_scheduler()

    # Pre-warm Laya System 1 in background to eliminate webhook cold-start latency
    try:
        import asyncio
        from src.agents.laya_engine import get_laya_engine
        asyncio.create_task(asyncio.to_thread(get_laya_engine().warmup))
    except Exception as laya_warm_err:
        logger.warning(f"Laya background warmup task scheduling failed: {laya_warm_err}")

    # Auto-start Living Spaces disk watchers for mounted spaces
    try:
        from src.spaces.disk_sync import space_file_watcher
        space_file_watcher.start_all_watchers()
    except Exception as watcher_err:
        logger.warning(f"Failed to auto-start space file watchers at startup: {watcher_err}")

    yield
    logger.info("Shutting down Agent OS Backend...")
    try:
        from src.spaces.disk_sync import space_file_watcher
        space_file_watcher.stop_all_watchers()
    except Exception as watcher_stop_err:
        logger.warning(f"Error stopping space file watchers: {watcher_stop_err}")
    try:
        from src.memory.db import memory_db
        memory_db.close()
    except Exception as e:
        logger.warning(f"Error closing memory_db pool: {e}")


app = FastAPI(title="Agent OS Backend API", lifespan=lifespan)

default_origins = [
    "http://localhost:5020",
    "http://127.0.0.1:5020",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]
custom_origins_env = os.getenv("CORS_ALLOWED_ORIGINS", "")
if custom_origins_env.strip():
    custom_origins = [o.strip().rstrip("/") for o in custom_origins_env.split(",") if o.strip()]
    allowed_origins = list(dict.fromkeys(default_origins + custom_origins))
else:
    allowed_origins = default_origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(RateLimitMiddleware, requests_per_minute=300)
app.add_middleware(TenantIsolationMiddleware)
app.add_middleware(LegacyDeprecationMiddleware)

class TraceMiddleware:
    """Pure ASGI middleware for trace ID propagation and request counting without buffering SSE streams."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        telemetry_manager.increment_counter("http_requests_total")
        headers_dict = {
            k.decode("latin-1").lower(): v.decode("latin-1")
            for k, v in scope.get("headers", [])
        }
        trace_id = headers_dict.get("x-trace-id") or generate_trace_id()
        token = current_trace_id.set(trace_id)

        async def send_with_trace_headers(message):
            if message["type"] == "http.response.start":
                raw_headers = list(message.get("headers", []))
                trace_bytes = trace_id.encode("latin-1")
                raw_headers.extend([
                    (b"x-trace-id", trace_bytes),
                    (b"x-request-id", trace_bytes),
                ])
                message["headers"] = raw_headers
            await send(message)

        try:
            await self.app(scope, receive, send_with_trace_headers)
        finally:
            current_trace_id.reset(token)


app.add_middleware(TraceMiddleware)


class SecurityHeadersMiddleware:
    """Adds security headers to all HTTP responses."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_security_headers(message):
            if message["type"] == "http.response.start":
                raw_headers = list(message.get("headers", []))
                # Add security headers
                raw_headers.extend([
                    (b"x-content-type-options", b"nosniff"),
                    (b"x-frame-options", b"DENY"),
                    (b"x-xss-protection", b"1; mode=block"),
                    (b"referrer-policy", b"strict-origin-when-cross-origin"),
                    (b"permissions-policy", b"geolocation=(), microphone=(), camera=()"),
                ])
                # CSP - restrictive but allows inline styles/scripts for Swagger UI
                csp = (
                    "default-src 'self'; "
                    "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
                    "style-src 'self' 'unsafe-inline'; "
                    "img-src 'self' data:; "
                    "font-src 'self'; "
                    "connect-src 'self'; "
                    "frame-ancestors 'none'; "
                    "base-uri 'self'; "
                    "form-action 'self'"
                )
                raw_headers.append((b"content-security-policy", csp.encode("latin-1")))
                # HSTS - only in production
                import os
                if os.getenv("ENVIRONMENT", "development").lower() in ("production", "prod"):
                    raw_headers.append((b"strict-transport-security", b"max-age=31536000; includeSubDomains; preload"))
                message["headers"] = raw_headers
            await send(message)

        await self.app(scope, receive, send_with_security_headers)


app.add_middleware(SecurityHeadersMiddleware)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": True, "status_code": exc.status_code, "detail": exc.detail},
    )


@app.exception_handler(AgentOSException)
async def agent_os_exception_handler(request: Request, exc: AgentOSException):
    return JSONResponse(
        status_code=exc.status_code,
        content=ApiResponse.fail(
            code=exc.code,
            message=exc.message,
            details=exc.details
        ).model_dump(),
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled server exception on {request.method} {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": True, "status_code": 500, "detail": "Internal Server Error"},
    )



from pathlib import Path
from fastapi.responses import FileResponse

_TEMP_DIR = Path(PROJECT_ROOT) / "temp"
_INFOGRAPHIC_DIR = _TEMP_DIR / "infographic"
_INFOGRAPHIC_DIR.mkdir(parents=True, exist_ok=True)


def _serve_protected_file(base_dir: Path, file_path: str) -> FileResponse:
    """Safely serves a file from base_dir, blocking path traversal and symlinks."""
    if not file_path or "\x00" in file_path:
        raise HTTPException(status_code=400, detail="Invalid file path")

    base_resolved = base_dir.resolve()
    candidate = base_dir / file_path

    # Reject symlinks along the path or at the target
    if candidate.is_symlink():
        raise HTTPException(status_code=403, detail="Access denied: symbolic links are not permitted")

    try:
        resolved = candidate.resolve()
        resolved.relative_to(base_resolved)
    except ValueError:
        raise HTTPException(status_code=403, detail="Access denied: path traversal detected")

    # Check intermediate path components for symlinks
    rel_parts = resolved.relative_to(base_resolved).parts
    curr = base_resolved
    for part in rel_parts:
        curr = curr / part
        if curr.is_symlink():
            raise HTTPException(status_code=403, detail="Access denied: symbolic links are not permitted")

    if not resolved.is_file():
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(str(resolved))


# Root routers (backward compatibility)
_auth_deps = [Depends(require_auth_context)]


@app.get("/infographic/{file_path:path}", dependencies=_auth_deps)
async def get_infographic_file(file_path: str):
    """Authenticated endpoint for serving generated infographic artifacts."""
    return _serve_protected_file(_INFOGRAPHIC_DIR, file_path)


@app.get("/temp/{file_path:path}", dependencies=_auth_deps)
async def get_temp_file(file_path: str):
    """Authenticated endpoint for serving temporary workspace artifacts."""
    return _serve_protected_file(_TEMP_DIR, file_path)
app.include_router(v1_router)
app.include_router(chat_router, dependencies=_auth_deps)
app.include_router(pty_router)
app.include_router(gateway_router)
app.include_router(skills_router, dependencies=_auth_deps)
app.include_router(safety_router, dependencies=_auth_deps)
app.include_router(workflow_router, dependencies=_auth_deps)
app.include_router(cron_router, dependencies=_auth_deps)
app.include_router(settings_router, dependencies=_auth_deps)
app.include_router(mcp_router, dependencies=_auth_deps)
app.include_router(channels_router, dependencies=_auth_deps)
app.include_router(metrics_router, dependencies=_auth_deps)
app.include_router(documents_router, dependencies=_auth_deps)
app.include_router(smartnotes_router, dependencies=_auth_deps)
app.include_router(kanban_router, dependencies=_auth_deps)
app.include_router(employees_router, dependencies=_auth_deps)
app.include_router(patterns_router, dependencies=_auth_deps)
app.include_router(auth_router)
app.include_router(auth_router, prefix="/api")
app.include_router(telemetry_router, dependencies=_auth_deps)
app.include_router(workspace_router, dependencies=_auth_deps)
app.include_router(spaces_router, dependencies=_auth_deps)
app.include_router(voice_router, dependencies=_auth_deps)
app.include_router(compute_router, dependencies=_auth_deps)
app.include_router(sandbox_router, dependencies=_auth_deps)
app.include_router(learning_router, dependencies=_auth_deps)
app.include_router(crews_router)
app.include_router(workforce_router, prefix="/api", dependencies=_auth_deps)

from src.api.memory_legacy_router import memory_legacy_router
app.include_router(memory_legacy_router)



@app.get("/monitor/logs", dependencies=_auth_deps)
async def get_logs():
    """
    Returns the last 100 lines of the agent-os.log file using memory-bounded reverse tailing.
    """
    try:
        target_log = LOG_FILE
        if not os.path.exists(target_log):
            legacy_src = os.path.join(PROJECT_ROOT, "src", "agent-os.log")
            legacy_root = os.path.join(PROJECT_ROOT, "agent-os.log")
            if os.path.exists(legacy_src):
                target_log = legacy_src
            elif os.path.exists(legacy_root):
                target_log = legacy_root
            else:
                return {"logs": []}
            
        from src.utils.file_tail import read_last_lines
        lines = read_last_lines(target_log, n=100)
        return {"logs": lines}
    except Exception as e:
        logger.error(f"Error reading logs: {e}")
        return {"logs": [f"Error reading logs: {e}"]}




from src.agents.strategy import get_strategy_for_profile
from src.agents.profiles.book_writer_strategy import get_session_workspace_files


def build_resumption_context_prompt(session_id: str, base_message: str, profile_name: str = "book-writer") -> str:
    """Delegates to the appropriate profile ExecutionStrategy."""
    return get_strategy_for_profile(profile_name).build_resumption_prompt(session_id, base_message)



from src.utils.text_utils import has_incomplete_scratchpad


async def generate_hermes_max_iterations_summary(llm, chat_history: list, steps: list, session_id: str) -> str:
    """
    Hermes-Style Grace Summary Call:
    When max_iterations is reached, make one final call with tools stripped (tools=[])
    requesting the LLM to summarize work completed and remaining steps cleanly.
    """
    steps_count = len(steps)
    last_tool = steps[-1][0].tool if steps else "none"
    try:
        summary_user_msg = (
            f"[SYSTEM DIRECTIVE: ITERATION BUDGET EXHAUSTED ({steps_count} steps executed, last tool: '{last_tool}')]\n"
            f"Tools are disabled for this turn. Write a concise, 100% accurate summary of:\n"
            f"1. What progress was completed and saved in this session.\n"
            f"2. Key files written or updated.\n"
            f"3. What remains to be done when the user triggers continuation."
        )
        summary_messages = chat_history + [("human", summary_user_msg)]
        res = await llm.ainvoke(summary_messages)
        summary_text = res.content if hasattr(res, "content") else str(res)
        if summary_text and summary_text.strip():
            return f"⚠️ **[Đạt giới hạn lượt xử lý - {steps_count} bước]**\n\n{summary_text.strip()}"
    except Exception as e:
        logger.warning(f"Grace summary call failed: {e}")
    
    # Fallback to step observation snippet
    if steps:
        action, obs = steps[-1]
        obs_str = str(obs).strip()
        if len(obs_str) > 1000:
            obs_str = obs_str[:1000] + "..."
        return f"✅ **Đã xử lý đợt tạm thời ({steps_count} bước):** Công cụ gần nhất `{action.tool}`:\n\n```\n{obs_str}\n```"
    return "⚠️ **[Thông báo]** Mô hình đã tạm dừng đợt xử lý."


from src.agents.harness import cleanup_temp_files_decorator

@app.get("/health")
async def health_check():
    import asyncio
    import time
    from pathlib import Path

    def _collect_health_sync():
        db_ok = False
        try:
            with memory_db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                db_ok = (cursor.fetchone()[0] == 1)
        except Exception:
            db_ok = False

        temp_size_mb = 0.0
        try:
            project_root = Path(__file__).resolve().parent.parent.parent
            temp_dir = project_root / "temp"
            if temp_dir.exists():
                total_bytes = sum(f.stat().st_size for f in temp_dir.glob('**/*') if f.is_file())
                temp_size_mb = round(total_bytes / (1024 * 1024), 2)
        except Exception as _exc:
            logger.debug(f"Suppressed exception in main.py: {_exc}")
        return db_ok, temp_size_mb

    db_ok, temp_size_mb = await asyncio.to_thread(_collect_health_sync)

    # 3. Provider status
    from src.api.llm import provider_cooldowns
    active_cooldowns = {k: v for k, v in provider_cooldowns.items() if v > time.time()}

    overall_status = "healthy" if db_ok and len(active_cooldowns) == 0 else ("degraded" if db_ok else "unhealthy")

    return {
        "status": overall_status,
        "database": "ok" if db_ok else "error",
        "provider": os.getenv("LLM_PROVIDER_NAME", "Unknown"),
        "active_cooldowns": len(active_cooldowns),
        "temp_disk_mb": temp_size_mb,
        "timestamp": time.time()
    }





