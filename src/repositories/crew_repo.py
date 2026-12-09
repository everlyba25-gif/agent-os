from __future__ import annotations
import json
import uuid
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import sqlite3

class CrewRepository:
    """Repository managing Crews, Crew Memberships, Team Messages, and Action Approvals."""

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

    def create_crew(
        self,
        name: str,
        chief_of_staff_id: str,
        description: str = "",
        linked_repo_path: Optional[str] = None,
        workspace_dir: Optional[str] = None,
        allowed_plugins: Optional[List[str]] = None,
        crew_id: Optional[str] = None,
        status: str = "active",
        domain_type: str = "SOFTWARE_ENGINEERING"
    ) -> Dict[str, Any]:
        cid = crew_id or f"crew_{uuid.uuid4().hex[:8]}"
        plugins_json = json.dumps(allowed_plugins or [])
        ws_dir = workspace_dir or f"workspaces/{cid}"
        
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO crews (id, name, description, chief_of_staff_id, linked_repo_path, workspace_dir, allowed_plugins, status, domain_type)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (cid, name, description, chief_of_staff_id, linked_repo_path, ws_dir, plugins_json, status, domain_type)
            )
            if not self._is_raw_conn():
                conn.commit()
            return self.get_crew(cid, conn=conn)  # type: ignore
        finally:
            if not self._is_raw_conn():
                conn.close()

    def get_crew(self, crew_id: str, conn: Optional[sqlite3.Connection] = None) -> Optional[Dict[str, Any]]:
        c = conn or self._get_conn()
        try:
            cursor = c.cursor()
            cursor.execute("SELECT * FROM crews WHERE id = ?", (crew_id,))
            row = cursor.fetchone()
            if not row:
                return None
            keys = [d[0] for d in cursor.description]
            res = dict(zip(keys, row))
            if isinstance(res.get("allowed_plugins"), str):
                try:
                    res["allowed_plugins"] = json.loads(res["allowed_plugins"])
                except Exception:
                    res["allowed_plugins"] = []
            return res
        finally:
            if conn is None and not self._is_raw_conn():
                c.close()

    def list_crews(self) -> List[Dict[str, Any]]:
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM crews ORDER BY created_at DESC")
            rows = cursor.fetchall()
            keys = [d[0] for d in cursor.description]
            crews = []
            for r in rows:
                item = dict(zip(keys, r))
                if isinstance(item.get("allowed_plugins"), str):
                    try:
                        item["allowed_plugins"] = json.loads(item["allowed_plugins"])
                    except Exception:
                        item["allowed_plugins"] = []
                crews.append(item)
            return crews
        finally:
            if not self._is_raw_conn():
                conn.close()

    def update_crew(
        self,
        crew_id: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
        status: Optional[str] = None,
        domain_type: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            updates = []
            params = []
            if name is not None:
                updates.append("name = ?")
                params.append(name.strip())
            if description is not None:
                updates.append("description = ?")
                params.append(description.strip())
            if status is not None:
                updates.append("status = ?")
                params.append(status)
            if domain_type is not None:
                updates.append("domain_type = ?")
                params.append(domain_type)
            if not updates:
                return self.get_crew(crew_id, conn=conn)

            params.append(crew_id)
            cursor.execute(f"UPDATE crews SET {', '.join(updates)} WHERE id = ?", tuple(params))
            if not self._is_raw_conn():
                conn.commit()
            return self.get_crew(crew_id, conn=conn)
        finally:
            if not self._is_raw_conn():
                conn.close()

    def delete_crew(self, crew_id: str) -> bool:
        """Deletes a crew and cascades deletion of members, messages, approvals, goals, and tasks."""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            for tbl in ["crew_members", "team_messages", "action_approvals", "crew_goals", "kanban_tasks", "workflows"]:
                try:
                    cursor.execute(f"DELETE FROM {tbl} WHERE crew_id = ?", (crew_id,))
                except sqlite3.OperationalError:
                    pass
            cursor.execute("DELETE FROM crews WHERE id = ?", (crew_id,))
            affected = cursor.rowcount > 0
            if not self._is_raw_conn():
                conn.commit()
            return affected
        finally:
            if not self._is_raw_conn():
                conn.close()

    def add_crew_member(self, crew_id: str, employee_id: str, role_in_crew: str = "specialist", priority_order: int = 0) -> Dict[str, Any]:
        member_id = f"cm_{uuid.uuid4().hex[:8]}"
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO crew_members (id, crew_id, employee_id, role_in_crew, priority_order)
                VALUES (?, ?, ?, ?, ?)
                """,
                (member_id, crew_id, employee_id, role_in_crew, priority_order)
            )
            if not self._is_raw_conn():
                conn.commit()
            return {"id": member_id, "crew_id": crew_id, "employee_id": employee_id, "role_in_crew": role_in_crew, "priority_order": priority_order}
        finally:
            if not self._is_raw_conn():
                conn.close()

    def get_crew_members(self, crew_id: str) -> List[Dict[str, Any]]:
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM crew_members WHERE crew_id = ? ORDER BY priority_order ASC", (crew_id,))
            rows = cursor.fetchall()
            keys = [d[0] for d in cursor.description]
            return [dict(zip(keys, r)) for r in rows]
        finally:
            if not self._is_raw_conn():
                conn.close()

    def remove_crew_member(self, crew_id: str, member_id: str) -> bool:
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM crew_members WHERE crew_id = ? AND (id = ? OR employee_id = ?)",
                (crew_id, member_id, member_id)
            )
            affected = cursor.rowcount > 0
            if not self._is_raw_conn():
                conn.commit()
            return affected
        finally:
            if not self._is_raw_conn():
                conn.close()

    def create_team_message(
        self,
        crew_id: str,
        sender_type: str,
        sender_id: str,
        sender_name: str,
        content: str,
        message_type: str = "text",
        recipient_type: str = "all",
        recipient_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        reply_to_id: Optional[str] = None,
        goal_id: Optional[str] = None
    ) -> Dict[str, Any]:
        msg_id = f"tmsg_{uuid.uuid4().hex[:10]}"
        gid = goal_id or (metadata or {}).get("goal_id")
        meta_json = json.dumps(metadata or {})
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            try:
                cursor.execute(
                    """
                    INSERT INTO team_messages (id, crew_id, sender_type, sender_id, sender_name, recipient_type, recipient_id, message_type, content, metadata, reply_to_id, goal_id)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (msg_id, crew_id, sender_type, sender_id, sender_name, recipient_type, recipient_id, message_type, content, meta_json, reply_to_id, gid)
                )
            except sqlite3.OperationalError as oe:
                if "no column named goal_id" in str(oe):
                    cursor.execute(
                        """
                        INSERT INTO team_messages (id, crew_id, sender_type, sender_id, sender_name, recipient_type, recipient_id, message_type, content, metadata, reply_to_id)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (msg_id, crew_id, sender_type, sender_id, sender_name, recipient_type, recipient_id, message_type, content, meta_json, reply_to_id)
                    )
                else:
                    raise
            if not self._is_raw_conn():
                conn.commit()
            return {
                "id": msg_id,
                "crew_id": crew_id,
                "sender_type": sender_type,
                "sender_id": sender_id,
                "sender_name": sender_name,
                "recipient_type": recipient_type,
                "recipient_id": recipient_id,
                "message_type": message_type,
                "content": content,
                "metadata": metadata or {},
                "reply_to_id": reply_to_id,
                "goal_id": gid
            }
        finally:
            if not self._is_raw_conn():
                conn.close()

    def get_team_messages(self, crew_id: str, limit: int = 50, goal_id: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            if goal_id:
                cursor.execute(
                    """
                    SELECT * FROM (
                        SELECT * FROM team_messages 
                        WHERE crew_id = ? AND (goal_id = ? OR json_extract(metadata, '$.goal_id') = ?)
                        ORDER BY created_at DESC LIMIT ?
                    ) sub ORDER BY created_at ASC
                    """,
                    (crew_id, goal_id, goal_id, limit)
                )
            else:
                cursor.execute(
                    "SELECT * FROM (SELECT * FROM team_messages WHERE crew_id = ? ORDER BY created_at DESC LIMIT ?) sub ORDER BY created_at ASC",
                    (crew_id, limit)
                )
            rows = cursor.fetchall()
            keys = [d[0] for d in cursor.description]
            msgs = []
            for r in rows:
                m = dict(zip(keys, r))
                if isinstance(m.get("metadata"), str):
                    try:
                        m["metadata"] = json.loads(m["metadata"])
                    except Exception:
                        m["metadata"] = {}
                msgs.append(m)
            return msgs
        finally:
            if not self._is_raw_conn():
                conn.close()

    def create_action_approval(
        self,
        crew_id: str,
        requesting_agent_id: Optional[str] = "agent",
        action_type: Optional[str] = None,
        action_payload: Optional[Dict[str, Any]] = None,
        risk_level: str = "medium",
        task_id: Optional[int] = None,
        reason: Optional[str] = None,
        payload: Optional[Dict[str, Any]] = None,
        goal_id: Optional[str] = None,
        **kwargs: Any
    ) -> Dict[str, Any]:
        approval_id = f"appr_{uuid.uuid4().hex[:10]}"
        final_payload = payload or action_payload or {}
        if task_id is not None:
            final_payload["task_id"] = task_id
        if reason:
            final_payload["reason"] = reason
        payload_json = json.dumps(final_payload)
        req_agent = requesting_agent_id or "agent"
        final_action_type = action_type or kwargs.get("action_type") or "CUSTOM_ACTION"
        gid = goal_id or kwargs.get("goal_id") or final_payload.get("goal_id")
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            try:
                cursor.execute(
                    """
                    INSERT INTO action_approvals (id, crew_id, requesting_agent_id, action_type, action_payload, risk_level, status, goal_id)
                    VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)
                    """,
                    (approval_id, crew_id, req_agent, final_action_type, payload_json, risk_level, gid)
                )
            except sqlite3.OperationalError as oe:
                if "no column named goal_id" in str(oe):
                    cursor.execute(
                        """
                        INSERT INTO action_approvals (id, crew_id, requesting_agent_id, action_type, action_payload, risk_level, status)
                        VALUES (?, ?, ?, ?, ?, ?, 'pending')
                        """,
                        (approval_id, crew_id, req_agent, final_action_type, payload_json, risk_level)
                    )
                else:
                    raise
            if not self._is_raw_conn():
                conn.commit()
            return {
                "id": approval_id,
                "crew_id": crew_id,
                "requesting_agent_id": req_agent,
                "action_type": final_action_type,
                "action_payload": final_payload,
                "risk_level": risk_level,
                "status": "pending"
            }
        finally:
            if not self._is_raw_conn():
                conn.close()

    def resolve_action_approval(
        self,
        approval_id: str,
        status: str,
        resolved_by: str,
        comment: Optional[str] = None
    ) -> Dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE action_approvals
                SET status = ?, resolved_by = ?, resolution_comment = ?, resolved_at = ?
                WHERE id = ?
                """,
                (status, resolved_by, comment, now, approval_id)
            )
            if not self._is_raw_conn():
                conn.commit()
            cursor.execute("SELECT * FROM action_approvals WHERE id = ?", (approval_id,))
            row = cursor.fetchone()
            if not row:
                raise ValueError(f"Approval {approval_id} not found")
            keys = [d[0] for d in cursor.description]
            res = dict(zip(keys, row))
            if isinstance(res.get("action_payload"), str):
                try:
                    res["action_payload"] = json.loads(res["action_payload"])
                except Exception:
                    res["action_payload"] = {}
            return res
        finally:
            if not self._is_raw_conn():
                conn.close()

    def get_action_approvals(self, crew_id: str, status: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            if status:
                cursor.execute("SELECT * FROM action_approvals WHERE crew_id = ? AND status = ? ORDER BY created_at DESC", (crew_id, status))
            else:
                cursor.execute("SELECT * FROM action_approvals WHERE crew_id = ? ORDER BY created_at DESC", (crew_id,))
            rows = cursor.fetchall()
            keys = [d[0] for d in cursor.description]
            approvals = []
            for r in rows:
                item = dict(zip(keys, r))
                if isinstance(item.get("action_payload"), str):
                    try:
                        item["action_payload"] = json.loads(item["action_payload"])
                    except Exception:
                        item["action_payload"] = {}
                approvals.append(item)
            return approvals
        finally:
            if not self._is_raw_conn():
                conn.close()

    create_approval = create_action_approval
    resolve_approval = resolve_action_approval
