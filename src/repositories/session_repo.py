"""
Session Repository — Chat Sessions, Messages, Search, and Run Traces
"""

import json
import re
from typing import Any, Dict, List, Optional

from src.repositories.base import BaseRepository

_UNSET = object()

_WORKFLOW_OR_SYSTEM_PREFIXES = ("cron_", "dag_", "subdag_", "kanban_", "wf_")
_SYSTEM_PREFIXES = _WORKFLOW_OR_SYSTEM_PREFIXES + ("space_",)


def _system_session_filter_sql(col: str = "session_id") -> str:
    return " AND ".join(f"{col} NOT LIKE '{prefix}%'" for prefix in _SYSTEM_PREFIXES)


_SYSTEM_SESSION_FILTER_SQL = _system_session_filter_sql("session_id")


def _truncate_title(title: str, limit: int = 60) -> str:
    if len(title) > limit:
        return title[: limit - 3] + "..."
    return title


def _parse_json_list(raw: Any) -> list:
    try:
        return json.loads(raw or "[]")
    except Exception:
        return []


class SessionRepository(BaseRepository):
    def redact_sensitive_data(self, content: str) -> str:
        """Redacts common PII and API Keys (OpenAI, Anthropic, Bearer tokens)."""
        content = re.sub(r"sk-[a-zA-Z0-9]{32,}", "[REDACTED_API_KEY]", content)
        content = re.sub(r"sk-ant-api03-[a-zA-Z0-9_-]+", "[REDACTED_API_KEY]", content)
        content = re.sub(r"Bearer\s+[a-zA-Z0-9_\-\.]{20,}", "Bearer [REDACTED_TOKEN]", content)
        content = re.sub(r"\b(?:\d[ -]*?){13,16}\b", "[REDACTED_CC]", content)
        return content

    def create_session(
        self,
        session_id: str,
        title: str = "",
        profile_name: str = "default",
        space_id: Optional[str] = None,
        page_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO chat_session_metadata (session_id, title, profile_name, space_id, page_id, is_pinned, updated_at)
                VALUES (?, ?, ?, ?, ?, 0, CURRENT_TIMESTAMP)
                ON CONFLICT(session_id) DO UPDATE SET
                    title = excluded.title,
                    profile_name = excluded.profile_name,
                    space_id = COALESCE(excluded.space_id, chat_session_metadata.space_id),
                    page_id = COALESCE(excluded.page_id, chat_session_metadata.page_id),
                    updated_at = CURRENT_TIMESTAMP
                """,
                (session_id, title or "Cuộc trò chuyện mới", profile_name, space_id, page_id),
            )
            conn.commit()
        finally:
            conn.close()
        return self.get_session(session_id) or {
            "session_id": session_id,
            "title": title,
            "profile_name": profile_name,
            "space_id": space_id,
            "page_id": page_id,
        }

    def create_chat_session(
        self,
        session_id: str,
        profile_name: str = "default",
        title: str = None,
        space_id: Optional[str] = None,
    ) -> str:
        self.create_session(session_id, title=title or "Cuộc trò chuyện mới", profile_name=profile_name, space_id=space_id)
        return session_id

    def get_or_create_space_session(self, space_id: str, title: str = "", profile_name: str = "default") -> Dict[str, Any]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM chat_session_metadata WHERE space_id = ? ORDER BY updated_at DESC LIMIT 1", (space_id,))
            row = cursor.fetchone()
            if row:
                return dict(row)
        finally:
            conn.close()

        session_id = f"space_session_{space_id}"
        return self.create_session(
            session_id=session_id,
            title=title or f"Sáng tác: {space_id}",
            profile_name=profile_name,
            space_id=space_id,
        )

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM chat_session_metadata WHERE session_id = ? LIMIT 1", (session_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def _resolve_session_title(
        self,
        cursor: Any,
        conn: Any,
        session_id: str,
        custom_title: Optional[str],
        cache_resolved: bool = True,
        allow_any_role_fallback: bool = True,
    ) -> str:
        if custom_title and custom_title.strip() and custom_title != "Cuộc trò chuyện mới":
            return _truncate_title(custom_title.strip())

        cursor.execute(
            "SELECT content FROM sessions WHERE session_id = ? AND role = 'user' ORDER BY id ASC LIMIT 1",
            (session_id,),
        )
        first_user_msg = cursor.fetchone()
        if first_user_msg and first_user_msg[0].strip():
            title = first_user_msg[0].strip()
            if cache_resolved:
                try:
                    cursor.execute("UPDATE chat_session_metadata SET title = ? WHERE session_id = ?", (title[:60], session_id))
                    conn.commit()
                except Exception:
                    pass
            return _truncate_title(title)

        if custom_title and custom_title.strip():
            return _truncate_title(custom_title.strip())

        if allow_any_role_fallback:
            cursor.execute("SELECT content FROM sessions WHERE session_id = ? ORDER BY id ASC LIMIT 1", (session_id,))
            first_any_msg = cursor.fetchone()
            if first_any_msg and first_any_msg[0].strip():
                return _truncate_title(first_any_msg[0].strip())

        return "Cuộc trò chuyện mới"

    def get_chat_sessions(self, profile_name: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            if not profile_name:
                cursor.execute("SELECT name FROM agent_profiles WHERE is_active = 1 LIMIT 1")
                row = cursor.fetchone()
                active_profile = row[0] if row else "default"
            else:
                active_profile = profile_name

            cursor.execute(
                f"""
                WITH all_sids AS (
                    SELECT session_id, profile_name, timestamp FROM sessions
                    WHERE LOWER(profile_name) = LOWER(?)
                      AND {_SYSTEM_SESSION_FILTER_SQL}
                    UNION ALL
                    SELECT session_id, profile_name, updated_at as timestamp FROM chat_session_metadata
                    WHERE LOWER(profile_name) = LOWER(?)
                      AND (space_id IS NULL OR space_id = '')
                      AND {_SYSTEM_SESSION_FILTER_SQL}
                )
                SELECT a.session_id, MAX(a.timestamp) as last_activity,
                       COALESCE(m.is_pinned, 0) as is_pinned,
                       m.title as custom_title,
                       m.space_id,
                       (SELECT COUNT(*) FROM sessions s WHERE s.session_id = a.session_id) as message_count
                FROM all_sids a
                LEFT JOIN chat_session_metadata m ON a.session_id = m.session_id
                WHERE {_system_session_filter_sql("a.session_id")}
                  AND (m.space_id IS NULL OR m.space_id = '')
                GROUP BY a.session_id
                ORDER BY is_pinned DESC, last_activity DESC
                LIMIT ?
                """,
                (active_profile, active_profile, limit),
            )

            results = []
            for session_id, last_activity, is_pinned, custom_title, space_id, message_count in cursor.fetchall():
                title = self._resolve_session_title(cursor, conn, session_id, custom_title)
                results.append({
                    "session_id": session_id,
                    "title": title,
                    "timestamp": last_activity,
                    "is_pinned": bool(is_pinned),
                    "space_id": space_id,
                    "message_count": int(message_count or 0),
                })
            return results
        finally:
            conn.close()

    def list_sessions(self, profile_name: Optional[str] = None) -> List[Dict[str, Any]]:
        return self.get_chat_sessions(profile_name=profile_name)

    def get_all_sessions(
        self,
        page: int = 1,
        limit: int = 30,
        profile_filter: str = None,
        search: str = None,
    ) -> Dict[str, Any]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            where_clauses = [_SYSTEM_SESSION_FILTER_SQL]
            params: List[Any] = []
            if profile_filter:
                where_clauses.append("LOWER(profile_name) = LOWER(?)")
                params.append(profile_filter)

            where_sql = "WHERE " + " AND ".join(where_clauses)
            cursor.execute(f"SELECT COUNT(DISTINCT session_id) FROM sessions {where_sql}", params)
            total = cursor.fetchone()[0]

            offset = (page - 1) * limit
            cursor.execute(
                f"""
                SELECT session_id, profile_name, MAX(timestamp) as last_activity, COUNT(*) as message_count
                FROM sessions
                {where_sql}
                GROUP BY session_id, profile_name
                ORDER BY last_activity DESC
                LIMIT ? OFFSET ?
                """,
                params + [limit, offset],
            )

            results = []
            for session_id, profile_name, last_activity, message_count in cursor.fetchall():
                cursor.execute("SELECT title, is_pinned, space_id FROM chat_session_metadata WHERE session_id = ?", (session_id,))
                meta = cursor.fetchone()
                custom_title = meta[0] if meta else None
                is_pinned = bool(meta[1]) if meta else False
                space_id = meta[2] if meta else None

                title = self._resolve_session_title(
                    cursor, conn, session_id, custom_title, cache_resolved=False, allow_any_role_fallback=False
                )
                if search and search.lower() not in title.lower() and search.lower() not in session_id.lower():
                    continue

                results.append({
                    "session_id": session_id,
                    "title": title,
                    "profile_name": profile_name or "default",
                    "timestamp": last_activity,
                    "is_pinned": is_pinned,
                    "message_count": message_count,
                    "space_id": space_id,
                })

            return {"sessions": results, "total": total, "page": page, "limit": limit}
        finally:
            conn.close()

    def update_session_metadata(
        self,
        session_id: str,
        title: Optional[str] = None,
        is_pinned: Optional[bool] = None,
        profile_name: Optional[str] = None,
        space_id: Any = _UNSET,
    ):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT session_id, title, is_pinned, profile_name, space_id FROM chat_session_metadata WHERE session_id = ?",
                (session_id,),
            )
            row = cursor.fetchone()
            new_title = title if title is not None else (row[1] if row else "")
            new_pinned = int(is_pinned) if is_pinned is not None else (row[2] if row else 0)
            new_profile = profile_name if profile_name is not None else (row[3] if row else "default")

            if space_id is not _UNSET:
                clean_s = space_id.strip() if isinstance(space_id, str) else ""
                new_space = clean_s if clean_s and clean_s.lower() != "none" else None
            else:
                new_space = row[4] if row else None

            cursor.execute(
                """
                INSERT INTO chat_session_metadata (session_id, title, is_pinned, profile_name, space_id, updated_at)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(session_id) DO UPDATE SET
                    title = excluded.title,
                    is_pinned = excluded.is_pinned,
                    profile_name = excluded.profile_name,
                    space_id = excluded.space_id,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (session_id, new_title, new_pinned, new_profile, new_space),
            )
            conn.commit()
        finally:
            conn.close()

    def rename_session(self, session_id: str, new_title: str):
        self.update_session_metadata(session_id, title=new_title)

    def pin_session(self, session_id: str, is_pinned: bool = True):
        self.update_session_metadata(session_id, is_pinned=is_pinned)

    def delete_session(self, session_id: str):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM sessions WHERE session_id = ?", (session_id,))
            msg_ids = [row[0] for row in cursor.fetchall()]

            cursor.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
            try:
                for msg_id in msg_ids:
                    cursor.execute("DELETE FROM sessions_fts WHERE rowid = ?", (msg_id,))
            except Exception:
                pass

            cursor.execute("DELETE FROM session_checkpoints WHERE session_id = ?", (session_id,))
            cursor.execute("DELETE FROM chat_session_metadata WHERE session_id = ?", (session_id,))
            conn.commit()
        finally:
            conn.close()

    # --- Messages ---
    def add_message(self, session_id: str, role: str, content: str, **kwargs) -> int:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            safe_content = self.redact_sensitive_data(content)

            profile_override = kwargs.get("profile_name")
            if profile_override:
                assigned_profile = profile_override
            elif session_id.startswith(_WORKFLOW_OR_SYSTEM_PREFIXES):
                assigned_profile = "system"
            else:
                cursor.execute("SELECT profile_name FROM chat_session_metadata WHERE session_id = ? LIMIT 1", (session_id,))
                meta_row = cursor.fetchone()
                if meta_row and meta_row[0]:
                    assigned_profile = meta_row[0]
                else:
                    cursor.execute("SELECT name FROM agent_profiles WHERE is_active = 1 LIMIT 1")
                    row = cursor.fetchone()
                    assigned_profile = row[0] if row else "default"

            cursor.execute(
                "SELECT id, role, content FROM sessions WHERE session_id = ? ORDER BY id DESC LIMIT 1",
                (session_id,),
            )
            last_row = cursor.fetchone()
            if last_row and last_row[1] == role and last_row[2].strip() == safe_content.strip():
                return last_row[0]

            cursor.execute(
                "INSERT INTO sessions (session_id, role, content, profile_name) VALUES (?, ?, ?, ?)",
                (session_id, role, safe_content, assigned_profile),
            )
            inserted_id = cursor.lastrowid

            if not session_id.startswith(_SYSTEM_PREFIXES):
                title_candidate = safe_content[:60].strip() if role == "user" and safe_content.strip() else None
                if title_candidate:
                    cursor.execute(
                        """
                        INSERT INTO chat_session_metadata (session_id, title, profile_name, updated_at)
                        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                        ON CONFLICT(session_id) DO UPDATE SET
                            title = CASE
                                WHEN chat_session_metadata.title IS NULL OR chat_session_metadata.title = '' OR chat_session_metadata.title = 'Cuộc trò chuyện mới'
                                THEN excluded.title
                                ELSE chat_session_metadata.title
                            END,
                            profile_name = COALESCE(chat_session_metadata.profile_name, excluded.profile_name),
                            updated_at = CURRENT_TIMESTAMP
                        """,
                        (session_id, title_candidate, assigned_profile),
                    )
                else:
                    cursor.execute(
                        """
                        INSERT INTO chat_session_metadata (session_id, title, profile_name, updated_at)
                        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                        ON CONFLICT(session_id) DO UPDATE SET
                            profile_name = COALESCE(chat_session_metadata.profile_name, excluded.profile_name),
                            updated_at = CURRENT_TIMESTAMP
                        """,
                        (session_id, "Cuộc trò chuyện mới", assigned_profile),
                    )
            conn.commit()
            return inserted_id
        finally:
            conn.close()

    def get_messages(self, session_id: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        return self.get_session_history(session_id, limit=limit)

    def get_session_history(self, session_id: str, limit: Optional[int] = 50) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            if limit is not None and limit > 0:
                cursor.execute(
                    """
                    SELECT id, role, content FROM (
                        SELECT id, role, content FROM sessions
                        WHERE session_id = ?
                        ORDER BY id DESC LIMIT ?
                    ) ORDER BY id ASC
                    """,
                    (session_id, limit),
                )
            else:
                cursor.execute("SELECT id, role, content FROM sessions WHERE session_id = ? ORDER BY id ASC", (session_id,))

            deduped = []
            for row in cursor.fetchall():
                if not deduped or not (deduped[-1][1] == row[1] and deduped[-1][2].strip() == row[2].strip()):
                    deduped.append(row)
            return deduped
        finally:
            conn.close()

    def delete_message(self, message_id: int) -> List[int]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT session_id, role FROM sessions WHERE id = ?", (message_id,))
            row = cursor.fetchone()

            ids_to_delete = [message_id]
            if row:
                session_id, role = row[0], row[1]
                if role == "assistant":
                    cursor.execute(
                        "SELECT id FROM sessions WHERE session_id = ? AND role = 'user' AND id < ? ORDER BY id DESC LIMIT 1",
                        (session_id, message_id),
                    )
                    if user_row := cursor.fetchone():
                        ids_to_delete.append(user_row[0])
                elif role == "user":
                    cursor.execute(
                        "SELECT id FROM sessions WHERE session_id = ? AND role = 'assistant' AND id > ? ORDER BY id ASC LIMIT 1",
                        (session_id, message_id),
                    )
                    if assistant_row := cursor.fetchone():
                        ids_to_delete.append(assistant_row[0])

                for mid in ids_to_delete:
                    cursor.execute("DELETE FROM sessions WHERE id = ?", (mid,))
                    try:
                        cursor.execute("DELETE FROM sessions_fts WHERE rowid = ?", (mid,))
                    except Exception:
                        pass
            conn.commit()
            return ids_to_delete
        finally:
            conn.close()

    def search_memory(self, query: str):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT session_id, role, content FROM sessions_fts WHERE sessions_fts MATCH ? ORDER BY rank",
                (query,),
            )
            return cursor.fetchall()
        except Exception:
            return []
        finally:
            conn.close()

    # --- Agent Runs ---
    def save_agent_run(
        self,
        run_id: str,
        session_id: str,
        profile_name: str,
        prompt: str,
        output: str,
        steps: list,
        status: str = "success",
        latency_ms: float = 0,
        model: str = "",
    ):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT OR REPLACE INTO agent_runs
                    (run_id, session_id, profile_name, prompt, output, steps_json, status, latency_ms, model)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    session_id,
                    profile_name,
                    self.redact_sensitive_data(prompt),
                    self.redact_sensitive_data(output or ""),
                    json.dumps(steps, ensure_ascii=False),
                    status,
                    latency_ms,
                    model,
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def record_session_checkpoint(
        self,
        session_id: str,
        turn_id: Optional[str] = None,
        step_index: int = 0,
        action_tool: Optional[str] = None,
        action_input: Optional[str] = None,
        observation: Optional[str] = None,
        file_path: Optional[str] = None,
    ):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO session_checkpoints
                (session_id, turn_id, step_index, action_tool, action_input, observation, file_path)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (session_id, turn_id, step_index, action_tool, action_input, observation, file_path),
            )
            conn.commit()
        finally:
            conn.close()

    def get_session_checkpoints(self, session_id: str) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT step_index, action_tool, action_input, observation, file_path, created_at
                FROM session_checkpoints
                WHERE session_id = ?
                ORDER BY id ASC
                """,
                (session_id,),
            )
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    def get_agent_runs(
        self,
        page: int = 1,
        limit: int = 25,
        profile_filter: str = None,
        search: str = None,
    ) -> Dict[str, Any]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            where_clauses = ["LOWER(profile_name) = LOWER(?)"] if profile_filter else []
            params = [profile_filter] if profile_filter else []

            where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""
            cursor.execute(f"SELECT COUNT(*) FROM agent_runs {where_sql}", params)
            total = cursor.fetchone()[0]

            offset = (page - 1) * limit
            cursor.execute(
                f"""
                SELECT run_id, session_id, profile_name, prompt, output,
                       steps_json, status, latency_ms, model, created_at
                FROM agent_runs
                {where_sql}
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
                """,
                params + [limit, offset],
            )
            rows = cursor.fetchall()
        finally:
            conn.close()

        results = []
        for run_id, session_id, profile_name, prompt, output, steps_json, status, latency_ms, model, created_at in rows:
            if search:
                sl = search.lower()
                if not (sl in (prompt or "").lower() or sl in (profile_name or "").lower() or sl in (model or "").lower()):
                    continue
            steps = _parse_json_list(steps_json)
            results.append({
                "run_id": run_id,
                "session_id": session_id,
                "profile_name": profile_name or "default",
                "prompt": prompt[:120] + ("…" if len(prompt) > 120 else ""),
                "prompt_full": prompt,
                "output_preview": (output or "")[:200] + ("…" if len(output or "") > 200 else ""),
                "steps": steps,
                "step_count": len(steps),
                "status": status,
                "latency_ms": round(latency_ms or 0),
                "model": model or "",
                "created_at": created_at,
            })
        return {"runs": results, "total": total, "page": page, "limit": limit}

    # --- Slack Threads ---
    def subscribe_slack_thread(
        self,
        channel_id: str,
        thread_ts: str,
        session_id: str,
        assigned_employee: Optional[str] = None,
    ) -> Dict[str, Any]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO slack_subscribed_threads (channel_id, thread_ts, session_id, assigned_employee, updated_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(channel_id, thread_ts) DO UPDATE SET
                    session_id = excluded.session_id,
                    assigned_employee = COALESCE(excluded.assigned_employee, slack_subscribed_threads.assigned_employee),
                    updated_at = CURRENT_TIMESTAMP
                """,
                (channel_id, thread_ts, session_id, assigned_employee),
            )
            conn.commit()
        finally:
            conn.close()
        return self.get_subscribed_slack_thread(channel_id, thread_ts) or {}

    def get_subscribed_slack_thread(self, channel_id: str, thread_ts: str) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM slack_subscribed_threads WHERE channel_id = ? AND thread_ts = ?", (channel_id, thread_ts))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def unsubscribe_slack_thread(self, channel_id: str, thread_ts: str) -> bool:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM slack_subscribed_threads WHERE channel_id = ? AND thread_ts = ?", (channel_id, thread_ts))
            deleted = cursor.rowcount > 0
            conn.commit()
            return deleted
        finally:
            conn.close()

    def list_subscribed_slack_threads(self, channel_id: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            if channel_id:
                cursor.execute("SELECT * FROM slack_subscribed_threads WHERE channel_id = ? ORDER BY updated_at DESC", (channel_id,))
            else:
                cursor.execute("SELECT * FROM slack_subscribed_threads ORDER BY updated_at DESC")
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    # --- Voice Calls & Receipts ---
    def create_voice_call(self, call_id: str, session_id: str, agent_id: str) -> Dict[str, Any]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO voice_calls (id, session_id, agent_id, status) VALUES (?, ?, ?, 'initiated')", (call_id, session_id, agent_id))
            conn.commit()
        finally:
            conn.close()
        return self.get_voice_call(call_id) or {}

    def get_voice_call(self, call_id: str) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM voice_calls WHERE id = ?", (call_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def update_voice_call_status(
        self,
        call_id: str,
        status: str,
        duration_seconds: int = 0,
        transcript: str = "",
        error: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            if status in ("ended", "failed"):
                cursor.execute(
                    """
                    UPDATE voice_calls
                    SET status = ?, duration_seconds = ?, transcript = ?, error = ?, ended_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (status, duration_seconds, transcript, error, call_id),
                )
            else:
                cursor.execute("UPDATE voice_calls SET status = ?, error = ? WHERE id = ?", (status, error, call_id))
            conn.commit()
        finally:
            conn.close()
        return self.get_voice_call(call_id)

    def save_voice_call_receipt(
        self,
        receipt_id: str,
        call_id: str,
        session_id: str,
        agent_id: str,
        duration_seconds: int,
        summary: str,
        confirmed_decisions: list = None,
        action_items: list = None,
    ) -> Dict[str, Any]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO voice_call_receipts (
                    id, call_id, session_id, agent_id, duration_seconds, summary, confirmed_decisions, action_items
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(call_id) DO UPDATE SET
                    summary = excluded.summary,
                    confirmed_decisions = excluded.confirmed_decisions,
                    action_items = excluded.action_items,
                    duration_seconds = excluded.duration_seconds
                """,
                (
                    receipt_id,
                    call_id,
                    session_id,
                    agent_id,
                    duration_seconds,
                    summary,
                    json.dumps(confirmed_decisions or [], ensure_ascii=False),
                    json.dumps(action_items or [], ensure_ascii=False),
                ),
            )
            conn.commit()
        finally:
            conn.close()
        return self.get_voice_call_receipt(call_id) or {}

    def get_voice_call_receipt(self, call_id: str) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM voice_call_receipts WHERE call_id = ?", (call_id,))
            row = cursor.fetchone()
            if not row:
                return None
            res = dict(row)
            res["confirmed_decisions"] = _parse_json_list(res.get("confirmed_decisions"))
            res["action_items"] = _parse_json_list(res.get("action_items"))
            return res
        finally:
            conn.close()

    def list_voice_calls(self, session_id: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            if session_id:
                cursor.execute("SELECT * FROM voice_calls WHERE session_id = ? ORDER BY started_at DESC LIMIT ?", (session_id, limit))
            else:
                cursor.execute("SELECT * FROM voice_calls ORDER BY started_at DESC LIMIT ?", (limit,))
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()
