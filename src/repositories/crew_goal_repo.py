from __future__ import annotations
import json
import uuid
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import sqlite3

class CrewGoalRepository:
    """Repository managing Executive Goals (Missions) under Crews."""

    def __init__(self, db_conn: Optional[Any] = None):
        self._db_conn = db_conn

    def _is_raw_conn(self) -> bool:
        return self._db_conn is not None and not hasattr(self._db_conn, "get_connection")

    def _get_conn(self) -> sqlite3.Connection:
        if self._db_conn is not None:
            if hasattr(self._db_conn, "get_connection"):
                return self._db_conn.get_connection()
            return self._db_conn
        from src.memory.db import memory_db
        return memory_db.get_connection()

    def create_goal(
        self,
        crew_id: str,
        title: str,
        raw_prompt: str,
        goal_id: Optional[str] = None,
        status: str = "in_progress",
        active_agent_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        progress_percentage: int = 0,
        domain_type: str = "SOFTWARE_ENGINEERING",
        target_deliverables: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        gid = goal_id or f"goal_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:6]}"
        meta_json = json.dumps(metadata or {})
        
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO crew_goals (
                    id, crew_id, title, raw_prompt, status, 
                    progress_percentage, active_agent_id, metadata,
                    domain_type, target_deliverables
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (gid, crew_id, title, raw_prompt, status, progress_percentage, active_agent_id, meta_json, domain_type, json.dumps(target_deliverables or []))
            )
            if not self._is_raw_conn():
                conn.commit()
            return self.get_goal(gid, conn=conn)  # type: ignore
        finally:
            if not self._is_raw_conn():
                conn.close()

    def get_goal(self, goal_id: str, conn: Optional[sqlite3.Connection] = None) -> Optional[Dict[str, Any]]:
        c = conn or self._get_conn()
        try:
            cursor = c.cursor()
            cursor.execute(
                """
                SELECT id, crew_id, title, raw_prompt, status, progress_percentage, 
                       active_agent_id, created_at, updated_at, completed_at, metadata
                FROM crew_goals
                WHERE id = ?
                """,
                (goal_id,)
            )
            row = cursor.fetchone()
            if not row:
                return None
            return {
                "id": row[0],
                "crew_id": row[1],
                "title": row[2],
                "raw_prompt": row[3],
                "status": row[4],
                "progress_percentage": row[5],
                "active_agent_id": row[6],
                "created_at": str(row[7]),
                "updated_at": str(row[8]),
                "completed_at": str(row[9]) if row[9] else None,
                "metadata": json.loads(row[10] or "{}")
            }
        finally:
            if not self._is_raw_conn() and conn is None:
                c.close()

    def get_goals_by_crew(self, crew_id: str, **kwargs) -> List[Dict[str, Any]]:
        """Convenience alias for list_goals_for_crew."""
        return self.list_goals_for_crew(crew_id, **kwargs)

    def list_goals_for_crew(
        self, 
        crew_id: str, 
        status: Optional[str] = None, 
        limit: int = 50,
        exclude_chat_delegated: bool = True,
        conn: Optional[sqlite3.Connection] = None
    ) -> List[Dict[str, Any]]:
        c = conn or self._get_conn()
        try:
            cursor = c.cursor()
            query = """
                SELECT id, crew_id, title, raw_prompt, status, progress_percentage, 
                       active_agent_id, created_at, updated_at, completed_at, metadata
                FROM crew_goals
                WHERE crew_id = ?
            """
            params: List[Any] = [crew_id]
            if status:
                query += " AND status = ?"
                params.append(status)
            query += " ORDER BY created_at DESC LIMIT ?"
            params.append(limit * 2 if exclude_chat_delegated else limit)
            
            cursor.execute(query, tuple(params))
            rows = cursor.fetchall()
            goals = []
            for r in rows:
                try:
                    meta = json.loads(r[10] or "{}") if r[10] else {}
                except Exception:
                    meta = {}

                # Lọc bỏ các mục tiêu xuất phát từ Chatbot "Default" khi exclude_chat_delegated = True
                if exclude_chat_delegated:
                    if meta.get("is_chat_delegated") is True or meta.get("source") == "chat" or meta.get("origin_agent") == "default":
                        continue
                    if str(r[0]).startswith("chat_"):
                        continue

                goals.append({
                    "id": r[0],
                    "crew_id": r[1],
                    "title": r[2],
                    "raw_prompt": r[3],
                    "status": r[4],
                    "progress_percentage": r[5],
                    "active_agent_id": r[6],
                    "created_at": str(r[7]),
                    "updated_at": str(r[8]),
                    "completed_at": str(r[9]) if r[9] else None,
                    "metadata": meta
                })

            return goals[:limit]
        finally:
            if not self._is_raw_conn() and conn is None:
                c.close()

    def get_goals_by_crew(self, crew_id: str, **kwargs) -> List[Dict[str, Any]]:
        """Convenience alias for list_goals_for_crew."""
        return self.list_goals_for_crew(crew_id, **kwargs)

    def update_goal_status(
        self,
        goal_id: str,
        status: str,
        progress_percentage: Optional[int] = None,
        active_agent_id: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            now = datetime.now(timezone.utc).isoformat()
            completed_at = now if status in ("completed", "done") else None
            
            updates = ["status = ?", "updated_at = ?"]
            params: List[Any] = [status, now]
            
            if progress_percentage is not None:
                updates.append("progress_percentage = ?")
                params.append(progress_percentage)
            if active_agent_id is not None:
                updates.append("active_agent_id = ?")
                params.append(active_agent_id)
            if completed_at:
                updates.append("completed_at = ?")
                params.append(completed_at)
                
            params.append(goal_id)
            cursor.execute(f"UPDATE crew_goals SET {', '.join(updates)} WHERE id = ?", tuple(params))
            if not self._is_raw_conn():
                conn.commit()
            return self.get_goal(goal_id, conn=conn)
        finally:
            if not self._is_raw_conn():
                conn.close()

    def update_goal(
        self,
        goal_id: str,
        title: Optional[str] = None,
        raw_prompt: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        progress_percentage: Optional[int] = None,
        status: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            now = datetime.now(timezone.utc).isoformat()
            updates = ["updated_at = ?"]
            params: List[Any] = [now]
            
            if title is not None:
                updates.append("title = ?")
                params.append(title)
            if raw_prompt is not None:
                updates.append("raw_prompt = ?")
                params.append(raw_prompt)
            if metadata is not None:
                updates.append("metadata = ?")
                params.append(json.dumps(metadata))
            if progress_percentage is not None:
                updates.append("progress_percentage = ?")
                params.append(progress_percentage)
            if status is not None:
                updates.append("status = ?")
                params.append(status)
                if status in ("completed", "done"):
                    updates.append("completed_at = ?")
                    params.append(now)
                
            params.append(goal_id)
            cursor.execute(f"UPDATE crew_goals SET {', '.join(updates)} WHERE id = ?", tuple(params))
            if not self._is_raw_conn():
                conn.commit()
            return self.get_goal(goal_id, conn=conn)
        finally:
            if not self._is_raw_conn():
                conn.close()

    def get_active_goal(self, crew_id: str, auto_create: bool = True) -> Optional[Dict[str, Any]]:
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id FROM crew_goals
                WHERE crew_id = ? AND status IN ('in_progress', 'paused', 'review')
                ORDER BY updated_at DESC LIMIT 1
                """,
                (crew_id,)
            )
            row = cursor.fetchone()
            if row:
                return self.get_goal(row[0], conn=conn)
            if auto_create:
                return self.create_goal(
                    crew_id=crew_id,
                    title="General Workspace Operations",
                    raw_prompt="Default operational session goal",
                    goal_id=f"goal_default_{crew_id}"
                )
            return None
        finally:
            if not self._is_raw_conn():
                conn.close()

    def delete_goal(self, goal_id: str, crew_id: Optional[str] = None) -> bool:
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            if crew_id:
                cursor.execute("DELETE FROM crew_goals WHERE id = ? AND crew_id = ?", (goal_id, crew_id))
            else:
                cursor.execute("DELETE FROM crew_goals WHERE id = ?", (goal_id,))
            affected = cursor.rowcount > 0

            # Clean up associated kanban tasks, team_messages, approvals
            try:
                cursor.execute("DELETE FROM kanban_tasks WHERE goal_id = ?", (goal_id,))
                cursor.execute("DELETE FROM team_messages WHERE goal_id = ? OR json_extract(metadata, '$.goal_id') = ?", (goal_id, goal_id))
                cursor.execute("DELETE FROM action_approvals WHERE goal_id = ? OR json_extract(action_payload, '$.goal_id') = ?", (goal_id, goal_id))
            except Exception:
                pass

            if not self._is_raw_conn():
                conn.commit()
            return affected
        finally:
            if not self._is_raw_conn():
                conn.close()
