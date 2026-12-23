"""REST endpoints for Approval Policies, Tool Permissions, and Approval Rules."""

from __future__ import annotations

import uuid
from typing import Any, Dict, Optional, Tuple
from fastapi import APIRouter, Body, Depends, Header, HTTPException, Query

from src.safety.auth import require_auth_context
from src.safety.audit_ledger import record_audit_event
from src.safety.policy_gateway import load_policy_snapshot

approvals_router = APIRouter(prefix="/approvals", tags=["Approvals Policy"])

_VALID_MODES = {"manual", "auto"}
_VALID_ASK_BEFORE = {"risky", "every_change"}
_VALID_LEVELS = {"always_allow", "needs_approval", "always_ask", "blocked"}
_VALID_SCOPES = {"org", "crew", "bot", "user", "conversation"}


def _get_conn():
    import src.memory.db as db_mod
    db = db_mod.memory_db
    return db.get_connection() if hasattr(db, "get_connection") else db.conn


@approvals_router.get("/policy")
async def get_approval_policy_api(
    crew_id: Optional[str] = Query(None),
    bot_id: Optional[str] = Query(None),
    session_id: Optional[str] = Query(None),
):
    conn = _get_conn()
    return load_policy_snapshot(conn, crew_id=crew_id, bot_id=bot_id, session_id=session_id)


def _derive_initiator(
    current_user: dict,
    x_openbot_initiator: Optional[str] = None,
    payload_initiator: Optional[str] = None,
) -> Tuple[str, str]:
    """
    Derives (initiator_kind, actor_id) from server-side auth context.
    Defense-in-depth: a non-person marker from either the header or payload
    can tighten restrictions to 'unattended', but payload can NEVER elevate
    an unattended request to 'person'.
    """
    actor_id = str(current_user.get("username") or "unknown")
    hdr = (x_openbot_initiator or "").strip().lower()
    body_kind = (payload_initiator or "").strip().lower()

    if hdr and hdr != "person":
        return hdr, actor_id
    if body_kind and body_kind != "person":
        return body_kind, actor_id
    if not current_user.get("is_active"):
        return "unknown", actor_id
    return "person", actor_id


@approvals_router.put("/policy")
async def update_approval_policy_api(
    payload: Dict[str, Any] = Body(...),
    current_user: dict = Depends(require_auth_context),
    x_openbot_initiator: Optional[str] = Header(None, alias="X-OpenBot-Initiator"),
):
    scope = str(payload.get("scope") or "crew").lower()
    scope_id = str(payload.get("scope_id") or "default")
    mode = str(payload.get("mode") or "manual").lower()
    ask_before = str(payload.get("ask_before") or "risky").lower()
    initiator_kind, updated_by = _derive_initiator(
        current_user, x_openbot_initiator, payload.get("initiator_kind")
    )

    if scope not in _VALID_SCOPES:
        raise HTTPException(status_code=400, detail=f"Invalid scope: {scope}")
    if mode not in _VALID_MODES:
        raise HTTPException(status_code=400, detail=f"Invalid mode: {mode}")
    if ask_before not in _VALID_ASK_BEFORE:
        raise HTTPException(status_code=400, detail=f"Invalid ask_before: {ask_before}")

    # One-way safety lock: unattended runs cannot loosen policy to auto/risky
    if initiator_kind != "person" and (mode == "auto" or ask_before == "risky"):
        conn = _get_conn()
        record_audit_event(
            conn,
            tool_name="update_approval_policy",
            outcome="refused",
            crew_id=scope_id if scope == "crew" else None,
            bot_id=scope_id if scope == "bot" else None,
            actor_id=updated_by,
            initiator_kind=initiator_kind,
            policy_rule="safety_lock:unattended_loosening",
            payload={"scope": scope, "mode": mode, "ask_before": ask_before},
        )
        raise HTTPException(
            status_code=403,
            detail="Safety-loosening policy changes are forbidden in unattended runs.",
        )

    conn = _get_conn()
    conn.execute(
        """
        INSERT INTO approval_policies (scope, scope_id, mode, ask_before, updated_by, updated_at)
        VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(scope, scope_id) DO UPDATE SET
            mode = excluded.mode,
            ask_before = excluded.ask_before,
            updated_by = excluded.updated_by,
            updated_at = CURRENT_TIMESTAMP
        """,
        (scope, scope_id, mode, ask_before, updated_by),
    )
    conn.commit()

    record_audit_event(
        conn,
        tool_name="update_approval_policy",
        outcome="allowed",
        crew_id=scope_id if scope == "crew" else None,
        bot_id=scope_id if scope == "bot" else None,
        actor_id=updated_by,
        initiator_kind=initiator_kind,
        policy_rule="approval_policy:updated",
        payload={"scope": scope, "scope_id": scope_id, "mode": mode, "ask_before": ask_before},
    )
    return {"scope": scope, "scope_id": scope_id, "mode": mode, "ask_before": ask_before}


@approvals_router.get("/tool-permissions")
async def list_tool_permissions_api(
    scope: Optional[str] = Query(None),
    scope_id: Optional[str] = Query(None),
):
    conn = _get_conn()
    clauses, params = [], []
    if scope:
        clauses.append("scope = ?")
        params.append(scope)
    if scope_id:
        clauses.append("scope_id = ?")
        params.append(scope_id)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = conn.execute(
        f"SELECT id, scope, scope_id, app_id, tool_name, level, updated_by, updated_at FROM tool_permissions {where}",
        tuple(params),
    ).fetchall()
    return [
        {
            "id": r[0], "scope": r[1], "scope_id": r[2], "app_id": r[3],
            "tool_name": r[4], "level": r[5], "updated_by": r[6], "updated_at": r[7],
        }
        for r in rows
    ]


@approvals_router.put("/tool-permissions")
async def upsert_tool_permission_api(
    payload: Dict[str, Any] = Body(...),
    current_user: dict = Depends(require_auth_context),
    x_openbot_initiator: Optional[str] = Header(None, alias="X-OpenBot-Initiator"),
):
    scope = str(payload.get("scope") or "crew").lower()
    scope_id = str(payload.get("scope_id") or "default")
    app_id = str(payload.get("app_id") or "internal").strip()
    tool_name = str(payload.get("tool_name") or "").strip()
    level = str(payload.get("level") or "needs_approval").lower()
    initiator_kind, updated_by = _derive_initiator(
        current_user, x_openbot_initiator, payload.get("initiator_kind")
    )

    if scope not in _VALID_SCOPES:
        raise HTTPException(status_code=400, detail=f"Invalid scope: {scope}")
    if level not in _VALID_LEVELS:
        raise HTTPException(status_code=400, detail=f"Invalid level: {level}")
    if not tool_name:
        raise HTTPException(status_code=400, detail="tool_name is required")

    if initiator_kind != "person" and level == "always_allow":
        raise HTTPException(
            status_code=403,
            detail="Granting always_allow is forbidden in unattended runs.",
        )

    conn = _get_conn()
    perm_id = f"tp_{uuid.uuid4().hex[:14]}"
    conn.execute(
        """
        INSERT INTO tool_permissions (id, scope, scope_id, app_id, tool_name, level, updated_by, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(scope, scope_id, app_id, tool_name) DO UPDATE SET
            level = excluded.level,
            updated_by = excluded.updated_by,
            updated_at = CURRENT_TIMESTAMP
        """,
        (perm_id, scope, scope_id, app_id, tool_name, level, updated_by),
    )
    conn.commit()

    record_audit_event(
        conn,
        tool_name="upsert_tool_permission",
        outcome="allowed",
        crew_id=scope_id if scope == "crew" else None,
        bot_id=scope_id if scope == "bot" else None,
        actor_id=updated_by,
        initiator_kind=initiator_kind,
        policy_rule="tool_permission:updated",
        payload={"scope": scope, "scope_id": scope_id, "app_id": app_id, "tool_name": tool_name, "level": level},
    )
    return {"scope": scope, "scope_id": scope_id, "app_id": app_id, "tool_name": tool_name, "level": level}


@approvals_router.delete("/rules/{rule_id}")
async def delete_approval_rule_api(
    rule_id: str,
    initiator_kind: Optional[str] = Query(None),
    current_user: dict = Depends(require_auth_context),
    x_openbot_initiator: Optional[str] = Header(None, alias="X-OpenBot-Initiator"),
):
    resolved_kind, actor_id = _derive_initiator(
        current_user, x_openbot_initiator, initiator_kind
    )
    if resolved_kind != "person":
        raise HTTPException(
            status_code=403,
            detail="Deleting approval rules is forbidden in unattended runs.",
        )
    conn = _get_conn()
    cur = conn.execute("DELETE FROM approval_rules WHERE id = ?", (rule_id,))
    conn.commit()
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail=f"Rule '{rule_id}' not found")
    record_audit_event(
        conn,
        tool_name="delete_approval_rule",
        outcome="allowed",
        actor_id=actor_id,
        initiator_kind="person",
        policy_rule="approval_rule:deleted",
        payload={"rule_id": rule_id},
    )
    return {"deleted": True, "id": rule_id}
