from __future__ import annotations

import asyncio
import json
import logging
import uuid
from typing import Any, Dict, Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request

from src.agents.collaboration.bus import A2AMessageBus
from src.agents.collaboration.envelope import AgentMessageEnvelope
from src.api.crews_schemas import (
    SynthesizeCrewPromptPayload,
    _get_db,
    _validate_safe_artifact_type,
)
from src.safety.auth import require_auth_context
from src.services.crew_service import (
    fetch_crew_goal_summaries,
    get_crew_git_status,
    normalize_crew_id,
    recalculate_goal_progress,
    reassign_crew_goal,
    run_autonomous_crew_goal,
    summarize_task_counts,
    unblock_dependent_tasks,
)

logger = logging.getLogger(__name__)

crews_router = APIRouter(prefix="/crews", tags=["Crews"], dependencies=[Depends(require_auth_context)])

_ARTIFACT_FILENAME_MAP = {
    "brief": "executive_brief.md",
    "executive_brief": "executive_brief.md",
    "specs": "specs.md",
    "diff": "diff.patch",
    "todos": "todos.json",
    "audit": "reports/qa_audit.md",
    "qa_audit": "reports/qa_audit.md",
    "reconciliation": "reconciliation.csv",
    "scorecard": "scorecard.json",
    "pipeline": "pipeline.json",
    "deals": "pipeline.json",
    "quotation": "quotation_proposal.md",
    "quotation_proposal": "quotation_proposal.md",
    "draft": "draft.md",
    "review_report": "review_report.md",
}


def _normalize_crew_id(crew_id: str) -> str:
    return normalize_crew_id(crew_id)


@crews_router.post("/synthesize-from-prompt")
async def synthesize_crew_from_prompt_api(payload: SynthesizeCrewPromptPayload):
    """Parses a natural language or Markdown prompt into structured Crew & Bots definitions."""
    if not payload.prompt or len(payload.prompt.strip()) < 5:
        raise HTTPException(status_code=400, detail="Vui lòng cung cấp nội dung mô tả ít nhất 5 ký tự.")

    from src.agents.collaboration.crew_synthesizer import synthesize_crew_and_bots

    try:
        return synthesize_crew_and_bots(payload.prompt)
    except Exception as e:
        logger.exception("Failed to synthesize crew from prompt")
        raise HTTPException(status_code=500, detail=str(e))


@crews_router.post("")
async def create_crew_api(payload: Dict[str, Any] = Body(...)):
    """Creates a new collaboration crew."""
    name = payload.get("name")
    if not name:
        raise HTTPException(status_code=400, detail="Crew 'name' is required")

    repo = _get_db().crew_repo
    return repo.create_crew(
        name=name,
        chief_of_staff_id=payload.get("chief_of_staff_id", "emp_projects_manager_01"),
        description=payload.get("description", ""),
        linked_repo_path=payload.get("linked_repo_path"),
        workspace_dir=payload.get("workspace_dir"),
        allowed_plugins=payload.get("allowed_plugins", []),
        crew_id=payload.get("id"),
        status=payload.get("status", "active"),
        domain_type=payload.get("domain_type", "SOFTWARE_ENGINEERING"),
    )


@crews_router.get("")
async def list_crews_api():
    """Lists all active and archived crews with real DB counts and latest goal."""
    db = _get_db()
    repo = db.crew_repo
    crews = repo.list_crews()
    if not crews:
        return []

    goal_summaries = fetch_crew_goal_summaries(db)
    for c in crews:
        cid = c["id"]
        try:
            members = repo.get_crew_members(cid)
            c["members_count"] = len(members) + (1 if c.get("chief_of_staff_id") else 0)
            c["members"] = members
        except Exception:
            c["members_count"] = 0
            c["members"] = []

        summary = goal_summaries.get(cid, {"count": 0, "latest": None})
        c["goals_count"] = summary["count"]
        c["latest_goal"] = summary["latest"]

    return crews


@crews_router.get("/{crew_id}")
async def get_crew_api(crew_id: str):
    """Retrieves crew details including member list."""
    crew_id = _normalize_crew_id(crew_id)
    repo = _get_db().crew_repo
    crew = repo.get_crew(crew_id)
    if not crew:
        raise HTTPException(status_code=404, detail=f"Crew '{crew_id}' not found")
    crew["members"] = repo.get_crew_members(crew_id)
    return crew


@crews_router.patch("/{crew_id}")
async def update_crew_api(crew_id: str, payload: Dict[str, Any] = Body(...)):
    """Updates crew details such as name and description."""
    repo = _get_db().crew_repo
    updated = repo.update_crew(
        crew_id,
        name=payload.get("name"),
        description=payload.get("description"),
        status=payload.get("status"),
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Crew '{crew_id}' not found")
    updated["members"] = repo.get_crew_members(crew_id)
    return updated


@crews_router.delete("/{crew_id}")
async def delete_crew_api(crew_id: str):
    """Deletes a crew and all associated data."""
    repo = _get_db().crew_repo
    if not repo.delete_crew(crew_id):
        raise HTTPException(status_code=404, detail=f"Crew '{crew_id}' not found")
    return {"status": "success", "message": f"Crew '{crew_id}' deleted successfully"}


@crews_router.post("/{crew_id}/members")
async def add_crew_member_api(crew_id: str, payload: Dict[str, Any] = Body(...)):
    """Adds a bot template or employee agent to a crew."""
    repo = _get_db().crew_repo
    if not repo.get_crew(crew_id):
        raise HTTPException(status_code=404, detail=f"Crew '{crew_id}' not found")

    employee_id = payload.get("bot_template_id") or payload.get("employee_id")
    if not employee_id:
        raise HTTPException(status_code=400, detail="'bot_template_id' or 'employee_id' is required")

    role = payload.get("role_type") or payload.get("role_in_crew") or "WORKER"
    member = repo.add_crew_member(crew_id, employee_id, role, payload.get("priority_order", 0))
    member["bot_template_id"] = employee_id
    member["role_type"] = role
    return member


@crews_router.get("/{crew_id}/members")
async def list_crew_members_api(crew_id: str):
    """Lists all members of a crew."""
    repo = _get_db().crew_repo
    if not repo.get_crew(crew_id):
        raise HTTPException(status_code=404, detail=f"Crew '{crew_id}' not found")
    members = repo.get_crew_members(crew_id)
    for m in members:
        m.setdefault("bot_template_id", m.get("employee_id"))
        m.setdefault("role_type", m.get("role_in_crew", "WORKER"))
    return members


@crews_router.delete("/{crew_id}/members/{member_id}")
async def remove_crew_member_api(crew_id: str, member_id: str):
    """Removes a bot template or employee agent from a crew."""
    repo = _get_db().crew_repo
    if not repo.get_crew(crew_id):
        raise HTTPException(status_code=404, detail=f"Crew '{crew_id}' not found")
    if not repo.remove_crew_member(crew_id, member_id):
        raise HTTPException(status_code=404, detail=f"Member '{member_id}' not found in crew '{crew_id}'")
    return {"status": "success", "message": f"Member '{member_id}' removed from crew '{crew_id}'"}


@crews_router.get("/{crew_id}/messages")
async def list_crew_messages_api(
    crew_id: str,
    limit: int = Query(100, ge=1, le=500),
    goal_id: Optional[str] = Query(None),
):
    """Retrieves chronological messages for the crew war room, optionally filtered by goal_id."""
    repo = _get_db().crew_repo
    messages = repo.get_team_messages(crew_id, limit=limit, goal_id=goal_id)
    for m in messages:
        if "metadata" in m and isinstance(m["metadata"], dict):
            m.setdefault("mentions", m["metadata"].get("mentions", []))
            m.setdefault("receiver_id", m["metadata"].get("receiver_id") or m.get("recipient_id"))
        else:
            m.setdefault("mentions", [])
            m.setdefault("receiver_id", m.get("recipient_id"))
    return messages


@crews_router.post("/{crew_id}/messages")
async def send_crew_message_api(crew_id: str, payload: Dict[str, Any] = Body(...)):
    """Publishes a message to the A2A message bus and persists to team_messages."""
    repo = _get_db().crew_repo
    if not repo.get_crew(crew_id):
        raise HTTPException(status_code=404, detail=f"Crew '{crew_id}' not found")

    sender_id = payload.get("sender_id", "user")
    sender_name = payload.get("sender_name", sender_id)
    sender_type = payload.get("sender_type", "agent" if sender_id != "user" else "user")
    receiver_id = payload.get("receiver_id") or payload.get("recipient_id") or "all"
    message_type = payload.get("message_type", "CHAT")
    content = payload.get("content", "")
    metadata = payload.get("metadata", {})
    gid = metadata.get("goal_id") if isinstance(metadata, dict) else None

    bus = A2AMessageBus.get_instance(crew_id)
    envelope = AgentMessageEnvelope.create(
        crew_id=crew_id,
        sender_id=sender_id,
        receiver_id=receiver_id,
        message_type=message_type,
        content=content,
        metadata=metadata,
    )

    saved = repo.create_team_message(
        crew_id=crew_id,
        sender_type=sender_type,
        sender_id=sender_id,
        sender_name=sender_name,
        content=content,
        message_type=message_type,
        recipient_type="agent" if receiver_id != "all" else "all",
        recipient_id=receiver_id if receiver_id != "all" else None,
        metadata={"mentions": envelope.mentions, **envelope.metadata},
        reply_to_id=envelope.reply_to_id,
        goal_id=gid,
    )

    try:
        await bus.publish(envelope)
    except Exception as e:
        logger.warning(f"Error publishing message to in-memory bus: {e}")

    from src.agents.collaboration.orchestrator_service import CrewOrchestratorService

    orch = CrewOrchestratorService.get_instance()
    await orch.ensure_crew_subscribed(crew_id)
    asyncio.create_task(orch.handle_incoming_message(envelope))

    return {
        **saved,
        "mentions": envelope.mentions,
        "receiver_id": receiver_id,
        "sender_id": sender_id,
    }


@crews_router.get("/{crew_id}/approvals")
async def list_crew_approvals_api(crew_id: str, status: Optional[str] = Query(None)):
    """Lists pending and resolved action approvals."""
    return _get_db().crew_repo.get_action_approvals(crew_id, status=status)


@crews_router.post("/{crew_id}/conversations/{session_id}/move")
async def move_conversation_api(
    crew_id: str,
    session_id: str,
    payload: Dict[str, Any] = Body(...),
):
    """
    Moves a conversation (team_messages belonging to goal_id/session_id)
    to another target crew/bot and records a 'conversation.bot_changed' audit event.
    """
    from src.safety.audit_ledger import record_audit_event

    target_crew_id = str(payload.get("target_crew_id") or "").strip()
    target_bot_id = str(payload.get("target_bot_id") or "").strip() or None
    actor_id = str(payload.get("actor_id") or "user")
    if not target_crew_id:
        raise HTTPException(status_code=400, detail="target_crew_id is required")

    db = _get_db()
    conn = db.get_connection() if hasattr(db, "get_connection") else getattr(db, "conn", None)
    if conn is None:
        raise HTTPException(status_code=500, detail="Database connection unavailable")

    cur_msgs = conn.execute(
        "UPDATE team_messages SET crew_id = ? WHERE crew_id = ? AND (goal_id = ? OR id = ?)",
        (target_crew_id, crew_id, session_id, session_id),
    )
    moved_messages = cur_msgs.rowcount

    cur_goal = conn.execute(
        "UPDATE crew_goals SET crew_id = ?, active_agent_id = COALESCE(?, active_agent_id) WHERE crew_id = ? AND id = ?",
        (target_crew_id, target_bot_id, crew_id, session_id),
    )
    moved_goals = cur_goal.rowcount
    conn.commit()

    record_audit_event(
        conn,
        tool_name="conversation.bot_changed",
        outcome="allowed",
        crew_id=target_crew_id,
        session_id=session_id,
        bot_id=target_bot_id,
        actor_id=actor_id,
        initiator_kind="person",
        policy_rule="conversation:move",
        payload={
            "from_crew_id": crew_id,
            "to_crew_id": target_crew_id,
            "target_bot_id": target_bot_id,
            "moved_messages": moved_messages,
            "moved_goals": moved_goals,
        },
    )

    return {
        "moved": True,
        "from_crew_id": crew_id,
        "to_crew_id": target_crew_id,
        "target_bot_id": target_bot_id,
        "session_id": session_id,
        "moved_messages": moved_messages,
        "moved_goals": moved_goals,
    }


@crews_router.post("/{crew_id}/approvals/{approval_id}/resolve")
async def resolve_crew_approval_api(
    crew_id: str,
    approval_id: str,
    payload: Dict[str, Any] = Body(...),
):
    """
    Resolves an action approval with OpenBot-style scoped decision:
      - allow_once / APPROVED
      - allow_conversation (creates temporary conversation approval rule)
      - always_allow_bot (creates persistent bot approval rule)
      - deny / REJECTED
    """
    import uuid
    from src.safety.audit_ledger import record_audit_event

    db = _get_db()
    repo = db.crew_repo
    raw_decision = str(payload.get("decision") or payload.get("status") or "APPROVED").strip().lower()
    reviewer_id = payload.get("reviewer_id") or payload.get("resolved_by") or "user"
    notes = payload.get("notes") or payload.get("comment") or ""
    session_id = payload.get("session_id") or payload.get("goal_id") or crew_id

    if raw_decision in ("deny", "rejected", "reject"):
        db_status = "REJECTED"
        audit_outcome = "refused"
    elif raw_decision in ("allow_once", "allow_conversation", "always_allow_bot", "approved", "approve"):
        db_status = "APPROVED"
        audit_outcome = "allowed"
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid approval decision '{raw_decision}'. Expected allow_once, allow_conversation, always_allow_bot, or deny.",
        )

    resolved = repo.resolve_action_approval(
        approval_id=approval_id,
        status=db_status,
        resolved_by=reviewer_id,
        comment=notes or f"decision:{raw_decision}",
    )

    # Persist scoped rule when user grants conversation-level or bot-level permission
    action_type = (resolved or {}).get("action_type") or payload.get("action_type") or "*"
    bot_id = (resolved or {}).get("requesting_agent_id") or payload.get("bot_id") or ""
    created_rule_id = None
    conn = db.get_connection() if hasattr(db, "get_connection") else getattr(db, "conn", None)

    if conn is not None and raw_decision in ("allow_conversation", "always_allow_bot"):
        rule_scope = "conversation" if raw_decision == "allow_conversation" else "bot"
        rule_scope_id = session_id if rule_scope == "conversation" else bot_id
        if rule_scope_id:
            created_rule_id = f"rl_{uuid.uuid4().hex[:14]}"
            conn.execute(
                """
                INSERT INTO approval_rules (id, scope, scope_id, effect, tool_pattern, created_by)
                VALUES (?, ?, ?, 'allow', ?, ?)
                """,
                (created_rule_id, rule_scope, rule_scope_id, action_type, reviewer_id),
            )
            conn.commit()

    if conn is not None:
        try:
            record_audit_event(
                conn,
                tool_name=action_type,
                outcome=audit_outcome,
                crew_id=crew_id,
                session_id=session_id,
                bot_id=bot_id or None,
                actor_id=reviewer_id,
                initiator_kind="person",
                policy_rule=f"approval:{raw_decision}",
                payload={"approval_id": approval_id, "notes": notes, "rule_id": created_rule_id},
            )
        except Exception as exc:
            logger.warning(f"Error recording audit event for approval resolution: {exc}")

    try:
        from src.agents.collaboration.orchestrator_service import CrewOrchestratorService

        CrewOrchestratorService.get_instance().resolve_pending_approval(approval_id, db_status)
    except Exception as e:
        logger.warning(f"Error waking up orchestrator approval: {e}")

    if isinstance(resolved, dict):
        return {**resolved, "decision": raw_decision, "rule_id": created_rule_id}
    return resolved


@crews_router.get("/domains/blueprints")
async def list_domain_blueprints_api():
    """Returns domain schemas, tabs, and prompt blueprints for all 5 business & tech domains."""
    from src.agents.collaboration.domain_registry import DomainRegistry

    return [b.model_dump() for b in DomainRegistry.list_blueprints()]


@crews_router.get("/domains/{domain_id}")
async def get_domain_blueprint_api(domain_id: str):
    """Returns blueprint definition for a specific domain."""
    from src.agents.collaboration.domain_registry import DomainRegistry

    bp = DomainRegistry.get_blueprint(domain_id)
    if not bp:
        raise HTTPException(status_code=404, detail=f"Domain blueprint '{domain_id}' not found.")
    return bp.model_dump()


@crews_router.get("/{crew_id}/artifacts/{artifact_type}")
async def get_crew_artifact_api(crew_id: str, artifact_type: str):
    """Retrieves shared crew artifacts across all 5 domains."""
    _validate_safe_artifact_type(artifact_type)
    from src.agents.harness import get_workspace_path

    filename = _ARTIFACT_FILENAME_MAP.get(
        artifact_type,
        f"{artifact_type}.md" if "." not in artifact_type else artifact_type,
    )
    zone = "artifacts" if "audit" in artifact_type else "shared"
    filepath = get_workspace_path(crew_id, zone=zone, filename=filename)

    if not filepath.exists() and artifact_type == "audit":
        fallback = get_workspace_path(crew_id, zone="shared", filename="qa_report.md")
        if fallback.exists():
            filepath = fallback

    if not filepath.exists():
        return {
            "crew_id": crew_id,
            "artifact_type": artifact_type,
            "filename": filename,
            "exists": False,
            "content": "",
            "message": "Artifact chưa được sinh bởi bot.",
        }

    content = filepath.read_text(encoding="utf-8")
    return {
        "crew_id": crew_id,
        "artifact_type": artifact_type,
        "filename": filename,
        "exists": True,
        "content": content,
        "size_bytes": filepath.stat().st_size,
    }


@crews_router.get("/{crew_id}/git-status")
async def get_crew_git_status_api(crew_id: str):
    """Retrieves git repository status for the crew's linked repository."""
    return get_crew_git_status(_get_db(), crew_id)


@crews_router.get("/{crew_id}/stream")
async def stream_crew_events_api(crew_id: str, request: Request, limit: Optional[int] = Query(None)):
    """Server-Sent Events streaming real-time A2A messages and events."""
    from src.services.crew_stream_service import create_crew_sse_response

    return create_crew_sse_response(crew_id=crew_id, request=request, limit=limit)


# --- EXECUTIVE GOALS (MISSIONS) REST ENDPOINTS ---

@crews_router.post("/{crew_id}/goals")
async def create_crew_goal_api(crew_id: str, payload: Dict[str, Any] = Body(...)):
    """Creates a new isolated executive goal (mission) for a crew."""
    from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager

    repo = _get_db().crew_goal_repo
    goal = repo.create_goal(
        crew_id=crew_id,
        title=payload.get("title") or "Executive Goal",
        raw_prompt=payload.get("raw_prompt") or payload.get("prompt") or "",
        status=payload.get("status", "in_progress"),
        metadata=payload.get("metadata", {}),
    )
    GoalWorkspaceManager().ensure_goal_dir(crew_id, goal["id"])
    return goal


@crews_router.get("/{crew_id}/goals")
async def list_crew_goals_api(
    crew_id: str,
    status: Optional[str] = Query(None),
    limit: int = Query(30),
    exclude_chat: bool = Query(True),
):
    """Lists all executive goals for a crew with optional limit, filtering out chat-delegated tasks by default."""
    crew_id = _normalize_crew_id(crew_id)
    return _get_db().crew_goal_repo.list_goals_for_crew(
        crew_id, status=status, limit=limit, exclude_chat_delegated=exclude_chat
    )


@crews_router.get("/{crew_id}/goals/{goal_id}")
async def get_crew_goal_api(crew_id: str, goal_id: str):
    """Retrieves single goal details."""
    goal = _get_db().crew_goal_repo.get_goal(goal_id)
    if not goal:
        raise HTTPException(status_code=404, detail=f"Goal '{goal_id}' not found")
    return goal


@crews_router.patch("/{crew_id}/goals/{goal_id}")
async def update_crew_goal_api(crew_id: str, goal_id: str, payload: Dict[str, Any] = Body(...)):
    """Updates status, progress, title, raw_prompt, or metadata of an executive goal."""
    repo = _get_db().crew_goal_repo
    status = payload.get("status")
    progress = payload.get("progress_percentage")
    title = payload.get("title")
    raw_prompt = payload.get("raw_prompt") or payload.get("description") or payload.get("prompt")
    metadata = payload.get("metadata")
    if status is not None or progress is not None:
        repo.update_goal_status(goal_id, status=status or "in_progress", progress_percentage=progress)
    if title is not None or raw_prompt is not None or metadata is not None:
        repo.update_goal(goal_id, title=title, raw_prompt=raw_prompt, metadata=metadata)
    updated = repo.get_goal(goal_id)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Goal '{goal_id}' not found")
    return updated


@crews_router.delete("/{crew_id}/goals/{goal_id}")
async def delete_crew_goal_api(crew_id: str, goal_id: str):
    """Deletes an executive goal session and its associated tasks/messages."""
    if not _get_db().crew_goal_repo.delete_goal(goal_id=goal_id, crew_id=crew_id):
        raise HTTPException(status_code=404, detail=f"Không tìm thấy mục tiêu '{goal_id}'")
    return {"success": True, "goal_id": goal_id}


@crews_router.post("/{new_crew_id}/goals/{goal_id}/reassign")
async def reassign_crew_goal_api(new_crew_id: str, goal_id: str):
    """Tầng 3: Fail-safe Override / 1-Click Team Switcher."""
    return await reassign_crew_goal(
        db=_get_db(),
        new_crew_id=new_crew_id,
        goal_id=goal_id,
        launch_goal_fn=run_autonomous_crew_goal,
    )


@crews_router.get("/{crew_id}/goals/{goal_id}/artifacts/{artifact_type}")
async def get_goal_artifact_api(crew_id: str, goal_id: str, artifact_type: str):
    """Retrieves an artifact specifically scoped to an executive goal."""
    from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager

    crew_id = _normalize_crew_id(crew_id)
    _validate_safe_artifact_type(artifact_type)
    mgr = GoalWorkspaceManager()
    content = mgr.read_artifact(crew_id, goal_id, artifact_type)
    filename = mgr.resolve_filename(artifact_type)
    if content is None:
        return {
            "crew_id": crew_id,
            "goal_id": goal_id,
            "artifact_type": artifact_type,
            "filename": filename,
            "exists": False,
            "content": "",
            "message": "Artifact chưa được sinh cho goal này.",
        }
    return {
        "crew_id": crew_id,
        "goal_id": goal_id,
        "artifact_type": artifact_type,
        "filename": filename,
        "exists": True,
        "content": content,
    }


@crews_router.put("/{crew_id}/goals/{goal_id}/artifacts/{artifact_type}")
async def put_goal_artifact_api(crew_id: str, goal_id: str, artifact_type: str, payload: Dict[str, Any] = Body(...)):
    """Updates/edits an artifact directly for a goal (e.g. human-edited specs)."""
    from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager

    crew_id = _normalize_crew_id(crew_id)
    _validate_safe_artifact_type(artifact_type)
    path = GoalWorkspaceManager().write_artifact(crew_id, goal_id, artifact_type, payload.get("content", ""))
    return {
        "crew_id": crew_id,
        "goal_id": goal_id,
        "artifact_type": artifact_type,
        "saved": True,
        "path": str(path),
    }


@crews_router.get("/{crew_id}/goals/{goal_id}/files")
@crews_router.get("/{crew_id}/files")
async def list_goal_files_api(crew_id: str, goal_id: Optional[str] = None):
    """Lists all artifacts / deliverables files for a goal or crew with hierarchical roles."""
    from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager

    crew_id = _normalize_crew_id(crew_id)
    categorized = GoalWorkspaceManager().get_categorized_artifacts(crew_id, goal_id)
    return {
        "crew_id": crew_id,
        "goal_id": goal_id,
        "primary_file": categorized.get("primary"),
        "supporting_files": categorized.get("supporting", []),
        "audit_files": categorized.get("audit", []),
        "files": categorized.get("all", []),
        "count": len(categorized.get("all", [])),
    }


@crews_router.post("/{crew_id}/goals/{goal_id}/todos")
async def append_goal_todo_api(crew_id: str, goal_id: str, payload: Dict[str, Any] = Body(...)):
    """Appends a new task item to the goal's todos.json."""
    from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager

    todo_item = {
        "id": payload.get("id") or f"todo_{uuid.uuid4().hex[:6]}",
        "title": payload.get("title", "Untitled task"),
        "assigned_to": payload.get("assigned_to", "worker"),
        "status": payload.get("status", "pending"),
    }
    todos = GoalWorkspaceManager().append_todo(crew_id, goal_id, todo_item)
    return {
        "crew_id": crew_id,
        "goal_id": goal_id,
        "todo": todo_item,
        "todos": todos,
    }


@crews_router.get("/{crew_id}/goals/{goal_id}/todos")
async def get_goal_todos_api(crew_id: str, goal_id: str):
    """Retrieves all tasks from the goal's todos.json."""
    from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager

    content = GoalWorkspaceManager().read_artifact(crew_id, goal_id, "todos")
    if not content or not content.strip():
        return []
    try:
        return json.loads(content)
    except Exception:
        return []


@crews_router.post("/{crew_id}/brief/generate")
async def generate_crew_brief_api(crew_id: str, payload: Dict[str, Any] = Body(default={})):
    """Generates a Grok Bot style Executive Brief (< 300 words) by the Chief of Staff."""
    from src.agents.collaboration.chief_of_staff import ChiefOfStaffOrchestrator
    from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager

    goal_id = payload.get("goal_id")
    brief_content = await ChiefOfStaffOrchestrator(crew_id=crew_id).generate_executive_brief(
        crew_id=crew_id,
        goal_id=goal_id,
        workspace_manager=GoalWorkspaceManager(),
    )
    return {
        "crew_id": crew_id,
        "goal_id": goal_id,
        "artifact_type": "brief",
        "filename": "executive_brief.md",
        "content": brief_content,
        "success": True,
    }


@crews_router.get("/{crew_id}/brief")
async def get_crew_brief_api(crew_id: str, goal_id: Optional[str] = None):
    """Retrieves current Executive Brief for a squad or generates one if missing."""
    from src.agents.collaboration.chief_of_staff import ChiefOfStaffOrchestrator
    from src.agents.collaboration.goal_workspace_manager import GoalWorkspaceManager
    from src.agents.harness import get_workspace_path

    mgr = GoalWorkspaceManager()
    content = mgr.read_artifact(crew_id, goal_id, "brief") or "" if goal_id else ""

    if not content:
        fp = get_workspace_path(crew_id, zone="shared", filename="executive_brief.md")
        if fp.exists():
            content = fp.read_text(encoding="utf-8")

    if not content:
        content = await ChiefOfStaffOrchestrator(crew_id=crew_id).generate_executive_brief(
            crew_id=crew_id,
            goal_id=goal_id,
            workspace_manager=mgr,
        )

    return {
        "crew_id": crew_id,
        "goal_id": goal_id,
        "artifact_type": "brief",
        "filename": "executive_brief.md",
        "content": content,
        "exists": bool(content),
    }


# --- UNIFIED CREW KANBAN & EXECUTION ENGINE ENDPOINTS ---

@crews_router.get("/{crew_id}/tasks")
async def get_crew_tasks_api(crew_id: str, goal_id: Optional[str] = None):
    """Retrieves kanban tasks for a crew with Macro (all goals) or Micro (single goal) support."""
    crew_id = _normalize_crew_id(crew_id)
    db = _get_db()
    crew_goals = db.crew_goal_repo.list_goals_for_crew(crew_id)
    tasks = db.kanban_repo.get_tasks_by_crew(crew_id, goal_id)
    counts = summarize_task_counts(tasks)

    goal_summaries = []
    for g in crew_goals:
        gid = g["id"]
        g_tasks = [t for t in tasks if t.get("goal_id") == gid]
        g_counts = summarize_task_counts(g_tasks)
        goal_summaries.append({
            "goal_id": gid,
            "title": g.get("title", "Untitled Goal"),
            "status": g.get("status", "in_progress"),
            "total_tasks": g_counts["total_tasks"],
            "completed_tasks": g_counts["completed_tasks"],
            "progress_percentage": g_counts["progress_percentage"] if g_counts["total_tasks"] > 0 else (g.get("progress_percentage") or 0),
        })

    return {
        "crew_id": crew_id,
        "goal_id": goal_id or "all",
        **counts,
        "goal_summaries": goal_summaries,
        "tasks": tasks,
    }


@crews_router.get("/{crew_id}/goals/{goal_id}/tasks")
async def get_crew_goal_tasks_api(crew_id: str, goal_id: str):
    """Retrieves all kanban tasks for a specific crew goal (or 'all' for macro view) with progress metrics."""
    crew_id = _normalize_crew_id(crew_id)
    if goal_id == "all":
        return await get_crew_tasks_api(crew_id, goal_id=None)

    db = _get_db()
    tasks = db.kanban_repo.get_tasks_by_crew(crew_id, goal_id)
    counts = summarize_task_counts(tasks)
    total = counts["total_tasks"]
    done_count = counts["completed_tasks"]

    goal = db.crew_goal_repo.get_goal(goal_id) if hasattr(db, "crew_goal_repo") else None
    goal_status = (goal.get("status") if goal else None) or ("completed" if total > 0 and done_count == total else "in_progress")
    if goal_status == "completed" or (total > 0 and done_count == total):
        counts["progress_percentage"] = 100
        goal_status = "completed"

    return {
        "crew_id": crew_id,
        "goal_id": goal_id,
        "status": goal_status,
        **counts,
        "tasks": tasks,
    }


@crews_router.post("/{crew_id}/goals/{goal_id}/tasks")
async def create_crew_goal_task_api(crew_id: str, goal_id: str, payload: Dict[str, Any] = Body(...)):
    """Creates a new task tied directly to a crew goal."""
    title = payload.get("title")
    if not title:
        raise HTTPException(status_code=400, detail="Task 'title' is required")

    repo = _get_db().kanban_repo
    input_artifacts = payload.get("input_artifacts") or payload.get("input_artifact_paths") or []
    blocked_by = payload.get("blocked_by") or payload.get("blocked_by_task_ids") or []

    task_id = repo.add_task(
        title=title,
        description=payload.get("description", ""),
        assigned_agent=payload.get("assigned_agent") or payload.get("assignee"),
        status="todo",
        priority=payload.get("priority", "medium"),
        crew_id=crew_id,
        goal_id=goal_id,
        node_type=payload.get("node_type", "WORKER"),
        output_artifact_path=payload.get("output_artifact_path"),
        input_artifact_paths=json.dumps(input_artifacts) if isinstance(input_artifacts, list) else str(input_artifacts),
        blocked_by_task_ids=json.dumps(blocked_by) if isinstance(blocked_by, list) else str(blocked_by),
        order_index=payload.get("order_index", 0),
    )
    return repo.get_task(task_id)


@crews_router.post("/{crew_id}/goals/{goal_id}/tasks/decompose")
async def decompose_crew_goal_tasks_api(crew_id: str, goal_id: str, payload: Dict[str, Any] = Body(default={})):
    """Uses Chief of Staff to decompose an executive goal into structured Kanban tasks."""
    if not goal_id or goal_id == "all":
        raise HTTPException(status_code=400, detail="Vui lòng chọn một mục tiêu cụ thể để phân rã tác vụ.")

    from src.agents.collaboration.chief_of_staff import ChiefOfStaffOrchestrator

    db = _get_db()
    goal_repo = db.crew_goal_repo
    goal = goal_repo.get_goal(goal_id)
    if not goal:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy mục tiêu '{goal_id}'")

    crew_repo = db.crew_repo
    crew = crew_repo.get_crew(crew_id)
    domain_type = crew.get("domain_type", "SOFTWARE_ENGINEERING") if crew else "SOFTWARE_ENGINEERING"

    members = crew_repo.get_crew_members(crew_id) if crew_repo else []
    templates = [
        {
            "id": m.get("employee_id") or m.get("bot_id") or m.get("id"),
            "name": m.get("name") or m.get("bot_id"),
            "role": m.get("role", "specialist"),
        }
        for m in members
    ]

    staged_subtasks = ChiefOfStaffOrchestrator(crew_id=crew_id).decompose_goal(
        goal=goal.get("title", "New Goal"),
        available_templates=templates,
        goal_id=goal_id,
        domain_type=domain_type,
    )

    kanban_repo = db.kanban_repo
    order_to_id_map: Dict[int, int] = {}
    created_tasks = []

    for item in staged_subtasks:
        order_num = item.get("order", 1)
        depends_on = item.get("depends_on", [])
        blocked_by_ids = [order_to_id_map[dep] for dep in depends_on if dep in order_to_id_map]

        t_id = kanban_repo.add_task(
            title=item.get("title", f"Subtask {order_num}"),
            description=item.get("description", ""),
            assigned_agent=item.get("assigned_template_id", "senior_developer"),
            status="todo",
            priority="medium",
            crew_id=crew_id,
            goal_id=goal_id,
            node_type=item.get("node_type", "WORKER"),
            output_artifact_path=item.get("output_artifact_path"),
            input_artifact_paths=json.dumps(item.get("input_artifacts", [])),
            blocked_by_task_ids=json.dumps(blocked_by_ids),
            order_index=order_num,
        )
        order_to_id_map[order_num] = t_id
        created_tasks.append(kanban_repo.get_task(t_id))

    goal_repo.update_goal(goal_id, progress_percentage=0, status="in_progress")

    auto_exec = bool(payload.get("auto_execute", True))
    if auto_exec:
        asyncio.create_task(run_autonomous_crew_goal(crew_id, goal_id))

    return {
        "crew_id": crew_id,
        "goal_id": goal_id,
        "created_count": len(created_tasks),
        "tasks": created_tasks,
        "executing": auto_exec,
    }


@crews_router.post("/{crew_id}/goals/{goal_id}/execute")
async def execute_crew_goal_api(crew_id: str, goal_id: str, payload: Dict[str, Any] = Body(default={})):
    """Kicks off autonomous execution for a crew goal. Decomposes first if no tasks exist."""
    if not goal_id or goal_id == "all":
        raise HTTPException(status_code=400, detail="Vui lòng chọn một mục tiêu cụ thể để thực thi.")

    db = _get_db()
    if not db.crew_goal_repo.get_goal(goal_id):
        raise HTTPException(status_code=404, detail=f"Không tìm thấy mục tiêu '{goal_id}'")

    if not db.kanban_repo.get_tasks_by_goal(crew_id, goal_id):
        await decompose_crew_goal_tasks_api(crew_id, goal_id, {"auto_execute": False})

    asyncio.create_task(run_autonomous_crew_goal(crew_id, goal_id))
    return {
        "status": "executing",
        "crew_id": crew_id,
        "goal_id": goal_id,
        "message": "Chief of Staff đã khởi động tiến trình thực thi tự hành của Crew.",
    }


@crews_router.post("/{crew_id}/tasks/{task_id}/run")
async def run_single_crew_task_api(crew_id: str, task_id: int):
    """Executes a single task in the background and cascades to unblocked dependents."""
    db = _get_db()
    task = db.kanban_repo.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")

    goal_id = task.get("goal_id")
    crew_id = task.get("crew_id") or crew_id
    if goal_id:
        db.kanban_repo.update_task_status(task_id, "in_progress")
        asyncio.create_task(run_autonomous_crew_goal(crew_id, goal_id))

    return {"status": "started", "task_id": task_id, "crew_id": crew_id, "goal_id": goal_id}


@crews_router.post("/{crew_id}/tasks/{task_id}/transition")
async def transition_crew_task_api(crew_id: str, task_id: int, payload: Dict[str, Any] = Body(...)):
    """Transitions a task through the autonomous lifecycle with role-based quality gates."""
    new_status = payload.get("new_status")
    if not new_status or new_status not in ("todo", "in_progress", "review", "done", "blocked"):
        raise HTTPException(status_code=400, detail=f"Invalid status '{new_status}'")

    db = _get_db()
    repo = db.kanban_repo
    task = repo.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")

    goal_id = task.get("goal_id")
    is_high_risk = bool(
        payload.get("is_high_risk", False)
        or task.get("priority") == "critical"
        or task.get("is_human_task") == 1
    )
    approval_required = False
    effective_status = new_status

    if new_status == "review":
        node_type = task.get("node_type", "WORKER")
        reviewer_id = (task.get("reviewer_id") or "").lower()
        is_auditor = node_type == "AUDITOR" or any(
            k in reviewer_id for k in ("qa", "reviewer", "critic", "evaluator")
        )
        if is_auditor and not is_high_risk:
            effective_status = "done"
            logger.info(f"[QualityGate] Auto-approving task {task_id} via role-based auditor verification.")
        elif is_high_risk:
            approval_required = True
            try:
                approval_id = f"appr_{uuid.uuid4().hex[:8]}"
                with db.connection_scope() as conn:
                    conn.execute(
                        """
                        INSERT INTO action_approvals (
                            id, crew_id, goal_id, requesting_agent_id, action_type,
                            action_payload, risk_level, status
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, 'pending')
                        """,
                        (
                            approval_id,
                            crew_id,
                            goal_id,
                            task.get("assigned_agent") or "bot",
                            "TASK_EXECUTION_APPROVAL",
                            json.dumps({"task_id": task_id, "title": task.get("title")}),
                            "high",
                        ),
                    )
            except Exception as e:
                logger.warning(f"Could not log action approval: {e}")

    repo.update_task_status(task_id, effective_status, result=payload.get("result"))

    if effective_status == "done":
        unblock_dependent_tasks(db, crew_id, goal_id, task_id)
    recalculate_goal_progress(db, crew_id, goal_id)

    return {
        "task": repo.get_task(task_id),
        "effective_status": effective_status,
        "approval_required": approval_required,
    }


@crews_router.post("/{crew_id}/tasks/{task_id}/approve")
async def approve_crew_task_api(crew_id: str, task_id: int, payload: Dict[str, Any] = Body(default={})):
    """Explicit human approval for a task waiting in review column."""
    db = _get_db()
    repo = db.kanban_repo
    task = repo.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")

    goal_id = task.get("goal_id")
    comment = payload.get("comment", "Approved by human operator")
    repo.update_task_status(task_id, "done", result=comment)

    try:
        with db.connection_scope() as conn:
            conn.execute(
                """
                UPDATE action_approvals
                SET status = 'approved', resolved_by = 'human_operator', resolution_comment = ?
                WHERE crew_id = ? AND status = 'pending' AND action_payload LIKE ?
                """,
                (payload.get("comment", "Approved"), crew_id, f"%{task_id}%"),
            )
    except Exception as e:
        logger.warning(f"Error resolving approvals: {e}")

    unblock_dependent_tasks(db, crew_id, goal_id, task_id)
    recalculate_goal_progress(db, crew_id, goal_id)

    return {"status": "success", "task": repo.get_task(task_id)}
