"""
Chat API Router Module
========================
Provides REST and Server-Sent Events (SSE) endpoints for Chatbot Agents,
history inspection, cancellation, human input response, and metrics.
"""

import asyncio
import json
import logging
import time
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, field_validator

from src.api.chat.execution import (
    build_bounded_chat_history,
    execute_agent_with_fallbacks,
    format_thinking_content,
    run_agent_in_background,
)
from src.api.chat.state_manager import agent_status, current_session_id

logger = logging.getLogger(__name__)

chat_router = APIRouter(tags=["chat"])


def _get_db():
    import src.memory.db as db_mod

    return db_mod.memory_db


# ─── Pydantic Request/Response Models ─────────────────────────────────────────

class ChatRequest(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=128, description="Session ID")
    message: str = Field(..., min_length=1, max_length=50000, description="Chat message")
    project_id: Optional[int] = None
    document_ids: Optional[List[int]] = None
    profile_name: Optional[str] = None

    @field_validator("message")
    @classmethod
    def validate_message(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Message cannot be empty or whitespace.")
        return v


class CancelRequest(BaseModel):
    session_id: str


class RespondRequest(BaseModel):
    session_id: str
    response: str


class ChatResponse(BaseModel):
    response: str


class ProactiveNotificationEvent(BaseModel):
    type: str = Field(default="PROACTIVE_AGENT_NOTIFICATION", description="Notification type identifier")
    content: str = Field(..., description="Message content of the proactive notification")
    actions: List[Any] = Field(default_factory=list, description="Array of interactive or context-switching actions")
    session_id: Optional[str] = Field(None, description="Session ID targeted by this notification")
    timestamp: Optional[float] = Field(default_factory=time.time, description="Timestamp of the event")


class CreateSessionRequest(BaseModel):
    session_id: Optional[str] = Field(None, description="Client-generated session ID")
    title: Optional[str] = Field("Cuộc trò chuyện mới", description="Initial session title")
    profile_name: Optional[str] = Field(None, description="Target profile name")
    space_id: Optional[str] = Field(None, description="Bound Living Space ID")


class SessionMetadataUpdate(BaseModel):
    title: Optional[str] = Field(None, description="New custom title for session")
    is_pinned: Optional[bool] = Field(None, description="Whether session is pinned")
    space_id: Optional[str] = Field(None, description="Bound Living Space ID or empty string to unbind")


def push_proactive_notification(
    session_id: str,
    content: str,
    actions: Optional[List[Any]] = None,
) -> ProactiveNotificationEvent:
    """Pushes a proactive notification to the agent status queue for SSE streaming."""
    event = ProactiveNotificationEvent(
        type="PROACTIVE_AGENT_NOTIFICATION",
        content=content,
        actions=actions or [],
        session_id=session_id,
    )
    if session_id not in agent_status:
        agent_status[session_id] = {
            "status": "idle",
            "steps": [],
            "partial_response": "",
            "notifications": [],
        }
    agent_status[session_id].setdefault("notifications", []).append(event.model_dump())
    return event


# ─── Chat Turn Helpers ────────────────────────────────────────────────────────

active_chat_tasks: Dict[str, asyncio.Task] = {}


async def _resolve_chat_context(memory_db: Any, request: ChatRequest) -> tuple[str, str]:
    """Resolves RAG project context injection and target profile name for a chat turn."""
    target_message = request.message
    target_project_id = request.project_id
    if not target_project_id:
        try:
            active_prof = memory_db.get_active_profile()
            prof_name = active_prof.get("name", "default") if active_prof else "default"
            from poledoc.models import Project
            from poledoc.session import SessionLocal

            with SessionLocal() as db_session:
                proj = db_session.query(Project).filter(Project.name == prof_name).first()
                if proj:
                    target_project_id = proj.id
        except Exception as pe:
            logger.warning(f"Could not resolve project for active profile: {pe}")

    if target_project_id:
        try:
            from poledoc import PoledocClient

            rag_result = await PoledocClient().query(target_project_id, request.message, request.document_ids)
            if rag_result and isinstance(rag_result, dict):
                answer_ctx = rag_result.get("answer", "") or rag_result.get("response", "")
                if answer_ctx:
                    target_message += f"\n\n[Ngữ cảnh tài liệu từ Project (RAG)]:\n{answer_ctx}"
        except Exception as rag_err:
            logger.warning(f"RAG query injection failed: {rag_err}")

    target_profile = request.profile_name
    if not target_profile:
        sess = memory_db.get_session(request.session_id)
        if sess and sess.get("profile_name"):
            target_profile = sess["profile_name"]
        else:
            active_prof = memory_db.get_active_profile()
            target_profile = active_prof.get("name", "default") if active_prof else "default"

    return target_message, target_profile


def _format_final_chat_output(result: Dict[str, Any]) -> tuple[str, str]:
    """Formats thinking prefix, written-files fallback, and team-receipt blocks."""
    thinking_prefix = format_thinking_content(result)
    raw_out = result.get("output", "") or ""
    clean_output = raw_out.replace("\\r\\n", "\n").replace("\\n", "\n")
    ai_message = thinking_prefix + clean_output
    steps = result.get("intermediate_steps", [])

    if not ai_message.strip():
        written_files = [
            action.tool_input["file_path"]
            for action, _obs in steps
            if getattr(action, "tool", "") in ("write_file", "save_file", "sandboxed_write_file")
            and isinstance(getattr(action, "tool_input", None), dict)
            and "file_path" in action.tool_input
        ]
        if written_files:
            from src.agents.runner import format_written_files_summary

            ai_message = format_written_files_summary(written_files)
        else:
            ai_message = "⚠️ Mô hình chưa xuất kết quả. Vui lòng thử lại hoặc gửi câu lệnh tiếp tục."

    receipt_obj = next(
        (
            obs
            for _action, obs in steps
            if isinstance(obs, dict) and (obs.get("action") == "TEAM_DELEGATION" or (obs.get("goal_id") and obs.get("crew_id")))
        ),
        None,
    )
    if receipt_obj and "```team-receipt" not in ai_message:
        ai_message += f"\n\n```team-receipt\n{json.dumps(receipt_obj, ensure_ascii=False, indent=2)}\n```"

    return ai_message, clean_output


def _record_agent_run_async(
    memory_db: Any,
    session_id: str,
    profile_name: str,
    prompt: str,
    output: str,
    steps_trace: List[Dict[str, Any]],
    status: str,
    latency_ms: float,
    model: str,
) -> None:
    try:
        asyncio.create_task(
            asyncio.to_thread(
                memory_db.save_agent_run,
                str(uuid.uuid4()),
                session_id,
                profile_name,
                prompt,
                output,
                steps_trace,
                status,
                round(latency_ms),
                model,
            )
        )
    except Exception as _exc:
        logger.debug(f"Suppressed exception in router.py: {_exc}")


async def _run_chat_turn(request: ChatRequest) -> str:
    """Core execution logic for a chat turn, designed to run to completion even if client disconnects."""
    memory_db = _get_db()
    current_session_id.set(request.session_id)
    agent_status[request.session_id] = {
        "status": "thinking",
        "steps": [],
        "partial_response": "",
        "cancelled": False,
    }
    start_time = time.time()
    try:
        memory_db.add_message(request.session_id, "user", request.message)
        raw_history = memory_db.get_session_history(request.session_id, limit=50)
        chat_history = build_bounded_chat_history(raw_history, current_message=request.message)
        target_message, target_profile = await _resolve_chat_context(memory_db, request)

        result = await execute_agent_with_fallbacks(
            request.session_id,
            target_message,
            chat_history,
            is_background=False,
            profile_override=target_profile,
        )

        ai_message, clean_output = _format_final_chat_output(result)
        memory_db.add_message(request.session_id, "assistant", ai_message)

        latency_ms = (time.time() - start_time) * 1000
        estimated_tokens = len(request.message) // 4 + len(ai_message) // 4
        memory_db.add_metric(token_count=estimated_tokens, request_count=1, api_latency=latency_ms)

        active_profile = memory_db.get_active_profile()
        steps_trace = [
            {
                "tool": getattr(action, "tool", "unknown"),
                "input": str(getattr(action, "tool_input", ""))[:500],
                "output": str(obs)[:1000] + ("…" if len(str(obs)) > 1000 else ""),
                "log": (getattr(action, "log", "") or "")[:300],
            }
            for action, obs in result.get("intermediate_steps", [])
        ]
        used_model = active_profile.get("model", "") if active_profile else ""
        profile_name = target_profile or (active_profile.get("name", "default") if active_profile else "default")
        _record_agent_run_async(
            memory_db, request.session_id, profile_name, request.message, clean_output, steps_trace, "success", latency_ms, used_model
        )
        return ai_message

    except Exception as e:
        latency_ms = (time.time() - start_time) * 1000
        if "CANCELLED_BY_USER" in str(e):
            ai_message, run_status = "*(Đã dừng xử lý theo yêu cầu)*", "cancelled"
        else:
            ai_message, run_status = f"❌ **Lỗi thực thi:** {str(e)}", "error"
        memory_db.add_message(request.session_id, "assistant", ai_message)
        active_profile = memory_db.get_active_profile()
        _record_agent_run_async(
            memory_db,
            request.session_id,
            (active_profile or {}).get("name", "default"),
            request.message,
            ai_message,
            [],
            run_status,
            latency_ms,
            (active_profile or {}).get("model", ""),
        )
        return ai_message
    finally:
        if request.session_id in agent_status:
            st = agent_status[request.session_id]
            st["status"] = "idle"
            st["cancelled"] = False
            st.pop("question", None)
            st.pop("options", None)
            st.pop("response", None)


# ─── Primary Chat Endpoints ───────────────────────────────────────────────────

@chat_router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """Executes a chat message turn with RAG integration, fallbacks, and metrics."""
    session_id = request.session_id
    if session_id in active_chat_tasks and not active_chat_tasks[session_id].done():
        task = active_chat_tasks[session_id]
    else:
        task = asyncio.create_task(_run_chat_turn(request))
        active_chat_tasks[session_id] = task

    try:
        ai_message = await asyncio.shield(task)
        return ChatResponse(response=ai_message)
    except asyncio.CancelledError:
        logger.info(f"Client disconnected for session {session_id}; execution task continues in background.")
        raise
    finally:
        if session_id in active_chat_tasks and active_chat_tasks[session_id].done():
            active_chat_tasks.pop(session_id, None)


@chat_router.post("/background_chat")
async def background_chat_endpoint(request: ChatRequest, background_tasks: BackgroundTasks):
    """Schedules a chat turn to run in the background."""
    background_tasks.add_task(run_agent_in_background, request.session_id, request.message)
    return {"status": "accepted"}


@chat_router.get("/chat/status")
async def get_chat_status(session_id: str):
    """Retrieves current processing status, steps, and notifications for polling UI."""
    return agent_status.get(session_id, {"status": "idle", "steps": [], "notifications": []})


@chat_router.get("/chat/active-sessions")
async def get_active_sessions():
    """Returns list of session IDs currently actively processing in background."""
    active = [
        {
            "session_id": sid,
            "status": st.get("status"),
            "step_count": len(st.get("steps", [])),
            "current_step": st.get("steps", [])[-1] if st.get("steps") else None,
        }
        for sid, st in list(agent_status.items())
        if isinstance(st, dict) and st.get("status") in ("thinking", "running", "waiting_input")
    ]
    return {"active_sessions": active}


@chat_router.post("/chat/proactive")
async def post_proactive_notification(event: ProactiveNotificationEvent):
    """Queues a proactive agent notification to the SSE stream and active status."""
    if event.session_id:
        push_proactive_notification(session_id=event.session_id, content=event.content, actions=event.actions)
    return {"status": "ok", "event": event.model_dump()}


@chat_router.post("/chat/cancel")
async def cancel_chat(request: CancelRequest):
    """Sets cancellation flag to abort active agent execution."""
    sid = request.session_id
    if sid in agent_status:
        agent_status[sid]["cancelled"] = True
    if sid in active_chat_tasks:
        active_chat_tasks[sid].cancel()
        active_chat_tasks.pop(sid, None)
    return {"status": "cancelled"}


@chat_router.post("/chat/respond")
async def respond_endpoint(request: RespondRequest):
    """Responds to interactive user input requests."""
    if request.session_id not in agent_status:
        raise HTTPException(status_code=404, detail="Session not found or not active.")
    if agent_status[request.session_id].get("status") != "waiting_input":
        raise HTTPException(status_code=400, detail="Session is not waiting for input.")
    agent_status[request.session_id]["response"] = request.response
    agent_status[request.session_id]["status"] = "thinking"
    return {"status": "ok"}


# ─── Real-Time Server-Sent Events (SSE) Endpoint ──────────────────────────────

@chat_router.get("/chat/stream")
async def chat_stream_sse(session_id: str):
    """Streams active agent thoughts, tool execution steps, proactive notifications, and tokens via SSE."""
    async def event_generator():
        last_step_count = 0
        last_partial_len = 0
        last_notif_count = 0
        while True:
            st = agent_status.get(session_id, {"status": "idle", "steps": [], "partial_response": "", "notifications": []})
            status = st.get("status", "idle")
            steps = st.get("steps", [])
            partial = st.get("partial_response", "")
            notifications = st.get("notifications", [])

            if len(steps) > last_step_count:
                for s in steps[last_step_count:]:
                    yield f"event: step\ndata: {json.dumps({'step': s}, ensure_ascii=False)}\n\n"
                last_step_count = len(steps)

            if len(notifications) > last_notif_count:
                for n in notifications[last_notif_count:]:
                    payload = n if isinstance(n, dict) else n.model_dump()
                    yield f"event: proactive\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"
                last_notif_count = len(notifications)

            if len(partial) > last_partial_len:
                yield f"event: token\ndata: {json.dumps({'token': partial[last_partial_len:]}, ensure_ascii=False)}\n\n"
                last_partial_len = len(partial)

            if status == "idle" and len(notifications) <= last_notif_count:
                yield f"event: done\ndata: {json.dumps({'status': 'idle'})}\n\n"
                break

            await asyncio.sleep(0.1)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


# ─── Chat History & Session Management Endpoints ──────────────────────────────

@chat_router.get("/chat/history")
async def get_chat_history(session_id: str):
    """Retrieves full chat history for a session."""
    try:
        return {"history": _get_db().get_session_history(session_id, limit=None)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@chat_router.delete("/chat/message/{message_id}")
async def delete_chat_message(message_id: int):
    """Deletes a message pair from session history."""
    try:
        return {"status": "ok", "deleted_ids": _get_db().delete_message(message_id)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@chat_router.post("/chat/session")
async def create_chat_session_endpoint(body: CreateSessionRequest):
    """Creates a new empty chat session for the active profile without calling any LLM API."""
    memory_db = _get_db()
    try:
        sid = body.session_id or f"session_{uuid.uuid4().hex[:8]}"
        clean_space = body.space_id.strip() if body.space_id and body.space_id.strip() else None
        memory_db.create_chat_session(
            session_id=sid,
            profile_name=body.profile_name,
            title=body.title or "Cuộc trò chuyện mới",
            space_id=clean_space,
        )
        return {"status": "ok", "session_id": sid, "sessions": memory_db.get_chat_sessions(profile_name=body.profile_name)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@chat_router.post("/chat/sessions/metadata")
async def create_chat_session_metadata_endpoint(body: CreateSessionRequest):
    """Creates/initializes a session and returns updated sessions list (alias)."""
    return await create_chat_session_endpoint(body)


@chat_router.get("/chat/session/{session_id}")
async def get_session_endpoint(session_id: str):
    """Retrieves session metadata including bound space_id and profile_name."""
    sess = _get_db().get_session(session_id)
    if not sess:
        return {"status": "ok", "session_id": session_id, "space_id": None}
    return {
        "status": "ok",
        "session_id": session_id,
        "space_id": sess.get("space_id"),
        "profile_name": sess.get("profile_name"),
        "title": sess.get("title"),
        "is_pinned": bool(sess.get("is_pinned", 0)),
    }


@chat_router.patch("/chat/session/{session_id}")
async def update_session_metadata_endpoint(session_id: str, body: SessionMetadataUpdate):
    """Updates chat session metadata such as custom title, pinned status, and bound space_id."""
    try:
        kwargs = {field: getattr(body, field) for field in ("title", "is_pinned", "space_id") if field in body.model_fields_set}
        _get_db().update_session_metadata(session_id=session_id, **kwargs)
        return {"status": "ok", "session_id": session_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@chat_router.delete("/chat/session/{session_id}")
async def delete_chat_session(session_id: str):
    """Deletes an entire chat session and related checkpoints."""
    try:
        _get_db().delete_session(session_id)
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@chat_router.get("/api/chat/spaces/{space_id}/session")
@chat_router.get("/chat/spaces/{space_id}/session")
async def get_or_create_space_session_endpoint(
    space_id: str,
    title: Optional[str] = None,
    profile: Optional[str] = None,
):
    """Retrieves or creates a dedicated session for a given Living Space."""
    memory_db = _get_db()
    try:
        resolved_profile = profile
        if not resolved_profile:
            active = memory_db.get_active_profile()
            resolved_profile = active.get("name") if isinstance(active, dict) else (active or "default")
        return memory_db.get_or_create_space_session(
            space_id=space_id,
            title=title or f"Sáng tác Space: {space_id}",
            profile_name=resolved_profile or "default",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@chat_router.get("/chat/sessions")
async def get_chat_sessions_endpoint(profile: Optional[str] = None, limit: int = 40):
    """Retrieves active profile chat sessions."""
    try:
        return {"sessions": _get_db().get_chat_sessions(profile_name=profile, limit=limit)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@chat_router.get("/chat/sessions/all")
async def get_all_sessions_endpoint(
    page: int = 1,
    limit: int = 30,
    profile: Optional[str] = None,
    search: Optional[str] = None,
):
    """Retrieves all sessions across profiles with pagination and search."""
    try:
        return _get_db().get_all_sessions(
            page=page,
            limit=limit,
            profile_filter=profile if profile and profile != "all" else None,
            search=search if search and search.strip() else None,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@chat_router.get("/chat/sessions/{session_id}/messages")
async def get_session_messages_endpoint(session_id: str):
    """Retrieves all messages for a specific session with leak-proof SQLite connection."""
    memory_db = _get_db()
    try:
        conn = memory_db.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT role, content, timestamp FROM sessions WHERE session_id = ? ORDER BY timestamp ASC",
                (session_id,),
            )
            return {"messages": [{"role": r, "content": c, "timestamp": t} for r, c, t in cursor.fetchall()]}
        finally:
            conn.close()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@chat_router.get("/agent-runs")
async def get_agent_runs_endpoint(
    page: int = 1,
    limit: int = 25,
    profile: Optional[str] = None,
    search: Optional[str] = None,
):
    """Retrieves agent run logs with pagination and search."""
    try:
        return _get_db().get_agent_runs(
            page=page,
            limit=limit,
            profile_filter=profile if profile and profile != "all" else None,
            search=search if search and search.strip() else None,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
