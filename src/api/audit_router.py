"""REST endpoints for the Unified Audit Ledger & safe CSV export."""

from __future__ import annotations

from typing import Optional
from fastapi import APIRouter, Query
from fastapi.responses import PlainTextResponse

from src.safety.audit_ledger import export_audit_events_csv, query_audit_events

audit_router = APIRouter(prefix="/audit-logs", tags=["Audit Logs"])


def _get_conn():
    import src.memory.db as db_mod
    db = db_mod.memory_db
    return db.get_connection() if hasattr(db, "get_connection") else db.conn


@audit_router.get("")
async def list_audit_logs_api(
    crew_id: Optional[str] = Query(None),
    bot_id: Optional[str] = Query(None),
    initiator_kind: Optional[str] = Query(None),
    nobody_watching: bool = Query(False),
    outcome: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    conn = _get_conn()
    items = query_audit_events(
        conn,
        crew_id=crew_id,
        bot_id=bot_id,
        initiator_kind=initiator_kind,
        nobody_watching=nobody_watching,
        outcome=outcome,
        search=search,
        limit=limit,
        offset=offset,
    )
    return {"items": items, "count": len(items), "offset": offset, "limit": limit}


@audit_router.get("/export")
async def export_audit_logs_api(
    crew_id: Optional[str] = Query(None),
    bot_id: Optional[str] = Query(None),
    initiator_kind: Optional[str] = Query(None),
    nobody_watching: bool = Query(False),
    outcome: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
):
    conn = _get_conn()
    csv_text, truncated, row_count = export_audit_events_csv(
        conn,
        crew_id=crew_id,
        bot_id=bot_id,
        initiator_kind=initiator_kind,
        nobody_watching=nobody_watching,
        outcome=outcome,
        search=search,
    )
    headers = {
        "Content-Disposition": 'attachment; filename="openbot-audit-logs.csv"',
        "OpenBot-Export-Row-Count": str(row_count),
    }
    if truncated:
        headers["OpenBot-Export-Truncated"] = str(row_count)
    return PlainTextResponse(content=csv_text, media_type="text/csv; charset=utf-8", headers=headers)
