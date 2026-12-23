"""
Unified Audit Ledger with Initiator Tracking, Secret Redaction, and Safe CSV Export.
"""

from __future__ import annotations

import csv
import io
import json
import logging
import uuid
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

MAX_EXPORT_ROWS = 5000

_REDACTED_KEYS = {
    "password", "passwd", "secret", "token", "api_key", "apikey",
    "authorization", "cookie", "credential", "private_key", "client_secret",
    "access_token", "refresh_token", "new_password", "old_password",
}

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def redact_payload(value: Any) -> Any:
    """Recursively redacts sensitive fields from audit payloads."""
    if isinstance(value, dict):
        sanitized: Dict[str, Any] = {}
        for k, v in value.items():
            key_lower = str(k).lower()
            if key_lower in _REDACTED_KEYS or any(s in key_lower for s in ("secret", "password", "token", "api_key")):
                length = len(str(v)) if v is not None else 0
                sanitized[str(k)] = f"[REDACTED len={length}]"
            else:
                sanitized[str(k)] = redact_payload(v)
        return sanitized
    if isinstance(value, list):
        return [redact_payload(item) for item in value]
    if isinstance(value, str) and len(value) > 1000:
        return value[:1000] + "…"
    return value


def escape_csv_cell(value: Any) -> str:
    """Prevents spreadsheet formula injection per RFC 4180 + OpenBot export policy."""
    if value is None:
        return ""
    text = str(value)
    if text and text[0] in _FORMULA_PREFIXES:
        return "'" + text
    return text


def record_audit_event(
    conn: Any,
    tool_name: str,
    outcome: str,
    *,
    crew_id: Optional[str] = None,
    session_id: Optional[str] = None,
    bot_id: Optional[str] = None,
    actor_id: Optional[str] = "user",
    initiator_kind: str = "person",
    initiator_id: Optional[str] = None,
    credential_kind: Optional[str] = "session",
    risk_category: Optional[str] = None,
    policy_rule: Optional[str] = None,
    payload: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Writes a redacted audit record into action_audit_logs."""
    audit_id = f"aud_{uuid.uuid4().hex[:16]}"
    safe_payload = redact_payload(payload or {})
    payload_json = json.dumps(safe_payload, ensure_ascii=False)

    conn.execute(
        """
        INSERT INTO action_audit_logs (
            id, crew_id, session_id, bot_id, actor_id,
            initiator_kind, initiator_id, credential_kind,
            tool_name, risk_category, outcome, policy_rule, payload_summary
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            audit_id, crew_id, session_id, bot_id, actor_id,
            initiator_kind or "unknown", initiator_id, credential_kind,
            tool_name, risk_category, outcome, policy_rule, payload_json,
        ),
    )
    conn.commit()
    return {
        "id": audit_id,
        "crew_id": crew_id,
        "session_id": session_id,
        "bot_id": bot_id,
        "actor_id": actor_id,
        "initiator_kind": initiator_kind or "unknown",
        "initiator_id": initiator_id,
        "credential_kind": credential_kind,
        "tool_name": tool_name,
        "risk_category": risk_category,
        "outcome": outcome,
        "policy_rule": policy_rule,
        "payload_summary": safe_payload,
    }


def query_audit_events(
    conn: Any,
    *,
    crew_id: Optional[str] = None,
    bot_id: Optional[str] = None,
    initiator_kind: Optional[str] = None,
    nobody_watching: bool = False,
    outcome: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
) -> List[Dict[str, Any]]:
    clauses: List[str] = []
    params: List[Any] = []

    if crew_id:
        clauses.append("crew_id = ?")
        params.append(crew_id)
    if bot_id:
        clauses.append("bot_id = ?")
        params.append(bot_id)
    if nobody_watching:
        clauses.append("initiator_kind IN ('routine', 'goal', 'handoff', 'memory')")
    elif initiator_kind:
        clauses.append("initiator_kind = ?")
        params.append(initiator_kind)
    if outcome:
        clauses.append("outcome = ?")
        params.append(outcome)
    if search:
        like = f"%{search.strip()}%"
        clauses.append("(tool_name LIKE ? OR policy_rule LIKE ? OR payload_summary LIKE ? OR bot_id LIKE ?)")
        params.extend([like, like, like, like])

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    safe_limit = max(1, min(int(limit), MAX_EXPORT_ROWS))
    safe_offset = max(0, int(offset))

    rows = conn.execute(
        f"""
        SELECT id, crew_id, session_id, bot_id, actor_id,
               initiator_kind, initiator_id, credential_kind,
               tool_name, risk_category, outcome, policy_rule, payload_summary, created_at
        FROM action_audit_logs
        {where_sql}
        ORDER BY created_at DESC, rowid DESC
        LIMIT ? OFFSET ?
        """,
        (*params, safe_limit, safe_offset),
    ).fetchall()

    results: List[Dict[str, Any]] = []
    for r in rows:
        try:
            payload_obj = json.loads(r[12]) if r[12] else {}
        except Exception:
            payload_obj = {"raw": str(r[12])}
        results.append({
            "id": r[0], "crew_id": r[1], "session_id": r[2], "bot_id": r[3],
            "actor_id": r[4], "initiator_kind": r[5], "initiator_id": r[6],
            "credential_kind": r[7], "tool_name": r[8], "risk_category": r[9],
            "outcome": r[10], "policy_rule": r[11], "payload_summary": payload_obj,
            "created_at": r[13],
        })
    return results


def export_audit_events_csv(
    conn: Any,
    *,
    exported_by: str = "user",
    crew_id: Optional[str] = None,
    bot_id: Optional[str] = None,
    initiator_kind: Optional[str] = None,
    nobody_watching: bool = False,
    outcome: Optional[str] = None,
    search: Optional[str] = None,
) -> Tuple[str, bool, int]:
    """
    Exports matching audit rows as RFC 4180 CSV (max 5,000 rows).
    Returns (csv_text, truncated, row_count) and records an 'audit.exported' event.
    """
    rows = query_audit_events(
        conn,
        crew_id=crew_id,
        bot_id=bot_id,
        initiator_kind=initiator_kind,
        nobody_watching=nobody_watching,
        outcome=outcome,
        search=search,
        limit=MAX_EXPORT_ROWS + 1,
        offset=0,
    )
    truncated = len(rows) > MAX_EXPORT_ROWS
    rows = rows[:MAX_EXPORT_ROWS]

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\r\n")
    columns = [
        "id", "created_at", "crew_id", "session_id", "bot_id", "actor_id",
        "initiator_kind", "initiator_id", "credential_kind", "tool_name",
        "risk_category", "outcome", "policy_rule", "payload_summary",
    ]
    writer.writerow(columns)
    for row in rows:
        writer.writerow([
            escape_csv_cell(row.get("id")),
            escape_csv_cell(row.get("created_at")),
            escape_csv_cell(row.get("crew_id")),
            escape_csv_cell(row.get("session_id")),
            escape_csv_cell(row.get("bot_id")),
            escape_csv_cell(row.get("actor_id")),
            escape_csv_cell(row.get("initiator_kind")),
            escape_csv_cell(row.get("initiator_id")),
            escape_csv_cell(row.get("credential_kind")),
            escape_csv_cell(row.get("tool_name")),
            escape_csv_cell(row.get("risk_category")),
            escape_csv_cell(row.get("outcome")),
            escape_csv_cell(row.get("policy_rule")),
            escape_csv_cell(json.dumps(row.get("payload_summary") or {}, ensure_ascii=False)),
        ])

    record_audit_event(
        conn,
        tool_name="audit.exported",
        outcome="allowed",
        crew_id=crew_id,
        actor_id=exported_by,
        initiator_kind="person",
        policy_rule="builtin:audit_export",
        payload={"row_count": len(rows), "truncated": truncated, "search": search},
    )

    return buf.getvalue(), truncated, len(rows)
