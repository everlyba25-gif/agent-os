"""REST endpoints for the unified Chief of Staff 'Needs You' inbox."""

from __future__ import annotations

import uuid
from typing import Any, Dict, Optional
from fastapi import APIRouter, Body, HTTPException, Query

needs_you_router = APIRouter(prefix="/needs-you", tags=["Needs You"])

_VALID_PRIORITIES = {"now", "today"}
_VALID_KINDS = {"approval", "question", "pause", "finding"}
_VALID_FEEDBACK = {"useful", "not_useful"}


def _get_conn():
    import src.memory.db as db_mod
    db = db_mod.memory_db
    return db.get_connection() if hasattr(db, "get_connection") else db.conn


@needs_you_router.get("")
async def list_needs_you_api(
    crew_id: Optional[str] = Query(None),
    status: str = Query("open"),
    limit: int = Query(50, ge=1, le=200),
):
    conn = _get_conn()
    clauses = ["status = ?"]
    params: list[Any] = [status]
    if crew_id:
        clauses.append("crew_id = ?")
        params.append(crew_id)
    where = " AND ".join(clauses)

    rows = conn.execute(
        f"""
        SELECT id, crew_id, bot_id, kind, priority, title, summary,
               status, feedback, ref_id, conversation_id, created_at, resolved_at
        FROM needs_you_items
        WHERE {where}
        ORDER BY CASE priority WHEN 'now' THEN 0 ELSE 1 END, created_at DESC
        LIMIT ?
        """,
        (*params, limit),
    ).fetchall()

    items = [
        {
            "id": r[0], "crew_id": r[1], "bot_id": r[2], "kind": r[3],
            "priority": r[4], "title": r[5], "summary": r[6], "status": r[7],
            "feedback": r[8], "ref_id": r[9], "conversation_id": r[10],
            "created_at": r[11], "resolved_at": r[12],
        }
        for r in rows
    ]
    open_row = conn.execute(
        "SELECT COUNT(*) FROM needs_you_items WHERE status = 'open'"
        + (" AND crew_id = ?" if crew_id else ""),
        ((crew_id,) if crew_id else ()),
    ).fetchone()
    return {"items": items, "open_count": int(open_row[0]) if open_row else 0}


@needs_you_router.post("")
async def create_needs_you_api(payload: Dict[str, Any] = Body(...)):
    kind = str(payload.get("kind") or "finding").lower()
    priority = str(payload.get("priority") or "today").lower()
    title = str(payload.get("title") or "").strip()
    if kind not in _VALID_KINDS:
        raise HTTPException(status_code=400, detail=f"Invalid kind: {kind}")
    if priority not in _VALID_PRIORITIES:
        raise HTTPException(status_code=400, detail=f"Invalid priority: {priority}")
    if not title:
        raise HTTPException(status_code=400, detail="title is required")

    item_id = f"ny_{uuid.uuid4().hex[:14]}"
    conn = _get_conn()
    conn.execute(
        """
        INSERT INTO needs_you_items (id, crew_id, bot_id, kind, priority, title, summary, ref_id, conversation_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            item_id, payload.get("crew_id"), payload.get("bot_id"),
            kind, priority, title, payload.get("summary"),
            payload.get("ref_id"), payload.get("conversation_id"),
        ),
    )
    conn.commit()
    return {"id": item_id, "status": "open", "priority": priority, "kind": kind, "title": title}


@needs_you_router.post("/{item_id}/feedback")
async def feedback_needs_you_api(item_id: str, payload: Dict[str, Any] = Body(...)):
    fb = str(payload.get("feedback") or "").lower()
    if fb not in _VALID_FEEDBACK:
        raise HTTPException(status_code=400, detail="feedback must be 'useful' or 'not_useful'")

    conn = _get_conn()
    if fb == "not_useful":
        cur = conn.execute(
            "UPDATE needs_you_items SET feedback = ?, status = 'dismissed', resolved_at = CURRENT_TIMESTAMP WHERE id = ?",
            (fb, item_id),
        )
    else:
        cur = conn.execute(
            "UPDATE needs_you_items SET feedback = ? WHERE id = ?",
            (fb, item_id),
        )
    conn.commit()
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail=f"NeedsYou item '{item_id}' not found")
    return {"id": item_id, "feedback": fb, "dismissed": fb == "not_useful"}


@needs_you_router.post("/{item_id}/dismiss")
async def dismiss_needs_you_api(item_id: str):
    conn = _get_conn()
    cur = conn.execute(
        "UPDATE needs_you_items SET status = 'dismissed', resolved_at = CURRENT_TIMESTAMP WHERE id = ?",
        (item_id,),
    )
    conn.commit()
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail=f"NeedsYou item '{item_id}' not found")
    return {"id": item_id, "status": "dismissed"}
