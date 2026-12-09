"""
Kanban Repository — Projects, Categories, Phases, Features, Tasks, and Activity Logs
"""
import json
import sqlite3
from typing import Optional, List, Dict, Any
from src.repositories.base import BaseRepository


class KanbanRepository(BaseRepository):
    # --- Projects ---
    def create_project(self, name: str, description: str = "", color: str = "#388bfd", **kwargs) -> Dict[str, Any]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO kanban_projects (name, description, color, created_at, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        ''', (name, description, color))
        proj_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return {"id": proj_id, "name": name, "title": name, "description": description, "color": color}

    def get_projects(self) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM kanban_projects ORDER BY name ASC")
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        for r in rows:
            r["title"] = r.get("name", "")
        return rows

    def get_project(self, project_id: int) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM kanban_projects WHERE id = ? LIMIT 1", (project_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            d = dict(row)
            d["title"] = d.get("name", "")
            return d
        return None

    def update_project(self, project_id: int, **kwargs) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        fields = []
        vals = []
        for k, v in kwargs.items():
            if k == "title":
                k = "name"
            fields.append(f"{k} = ?")
            vals.append(v)
        if fields:
            fields.append("updated_at = CURRENT_TIMESTAMP")
            vals.append(project_id)
            cursor.execute(f"UPDATE kanban_projects SET {', '.join(fields)} WHERE id = ?", vals)
            conn.commit()
        conn.close()
        return self.get_project(project_id)

    def delete_project(self, project_id: int) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM kanban_tasks WHERE project_id = ?", (project_id,))
        cursor.execute("DELETE FROM kanban_categories WHERE project_id = ?", (project_id,))
        cursor.execute("DELETE FROM project_phases WHERE project_id = ?", (project_id,))
        cursor.execute("DELETE FROM project_features WHERE project_id = ?", (project_id,))
        cursor.execute("DELETE FROM kanban_projects WHERE id = ?", (project_id,))
        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

    # --- Categories ---
    def get_categories(self, project_id: Optional[int] = None) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        if project_id is not None:
            cursor.execute("SELECT * FROM kanban_categories WHERE project_id = ? ORDER BY order_index ASC", (project_id,))
        else:
            cursor.execute("SELECT * FROM kanban_categories ORDER BY order_index ASC")
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    def create_category(self, project_id: int, name: str, color: str = "#388bfd", order_index: int = 0) -> Dict[str, Any]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO kanban_categories (project_id, name, color, order_index, created_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        ''', (project_id, name, color, order_index))
        cat_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return {"id": cat_id, "project_id": project_id, "name": name, "color": color, "order_index": order_index}

    # --- Phases & Features ---
    def create_project_phase(self, project_id: int, name: str, description: str = '', order_index: int = 0, gate_type: str = 'AUTO_ADVANCE') -> Dict[str, Any]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO project_phases (project_id, name, description, order_index, gate_type, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        ''', (project_id, name, description, order_index, gate_type))
        phase_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return {"id": phase_id, "project_id": project_id, "name": name, "description": description, "order_index": order_index, "gate_type": gate_type}

    def get_project_phases(self, project_id: int) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM project_phases WHERE project_id = ? ORDER BY order_index ASC", (project_id,))
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    def create_project_feature(self, project_id: int, phase_id: int, name: str, description: str = '', pattern_id: str = None) -> Dict[str, Any]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO project_features (project_id, phase_id, name, description, pattern_id, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        ''', (project_id, phase_id, name, description, pattern_id))
        fid = cursor.lastrowid
        conn.commit()
        conn.close()
        return {"id": fid, "project_id": project_id, "phase_id": phase_id, "name": name, "description": description, "pattern_id": pattern_id}

    def get_project_features(self, project_id: int, phase_id: Optional[int] = None) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        if phase_id is not None:
            cursor.execute("SELECT * FROM project_features WHERE project_id = ? AND phase_id = ? ORDER BY id ASC", (project_id, phase_id))
        else:
            cursor.execute("SELECT * FROM project_features WHERE project_id = ? ORDER BY id ASC", (project_id,))
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    # --- Tasks ---
    def add_task(
        self,
        title: str,
        description: str = "",
        assigned_agent: Optional[str] = None,
        parent_id: Optional[int] = None,
        skills: Optional[str] = None,
        project_id: Optional[int] = None,
        status: str = "todo",
        crew_id: Optional[str] = None,
        goal_id: Optional[str] = None,
        node_type: str = "WORKER",
        output_artifact_path: Optional[str] = None,
        input_artifact_paths: Optional[str] = None,
        blocked_by_task_ids: Optional[str] = None,
        order_index: int = 0,
        **kwargs
    ) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        assignee = kwargs.get("assignee", assigned_agent or "")
        assignee_id = kwargs.get("assignee_id", assigned_agent or "emp_lead_pm")
        priority = kwargs.get("priority", "medium")
        cursor.execute('''
            INSERT INTO kanban_tasks (
                title, description, assigned_agent, assignee, assignee_id, parent_id, skills, 
                project_id, status, priority, crew_id, goal_id, node_type, output_artifact_path, 
                input_artifact_paths, blocked_by_task_ids, order_index, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        ''', (
            title, description, assigned_agent, assignee, assignee_id, parent_id, skills, 
            project_id, status, priority, crew_id, goal_id, node_type, output_artifact_path, 
            input_artifact_paths or "[]", blocked_by_task_ids or "[]", order_index
        ))
        task_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return task_id

    def get_tasks_by_crew(self, crew_id: str, goal_id: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            if goal_id and goal_id != "all":
                cursor.execute(
                    """
                    SELECT t.*, g.title as goal_title 
                    FROM kanban_tasks t 
                    LEFT JOIN crew_goals g ON t.goal_id = g.id 
                    WHERE t.goal_id = ?
                    ORDER BY t.order_index ASC, t.id ASC
                    """,
                    (goal_id,)
                )
            else:
                cursor.execute(
                    """
                    SELECT t.*, g.title as goal_title 
                    FROM kanban_tasks t 
                    LEFT JOIN crew_goals g ON t.goal_id = g.id 
                    WHERE t.crew_id = ? 
                    ORDER BY t.goal_id ASC, t.order_index ASC, t.id ASC
                    """,
                    (crew_id,)
                )
            rows = [dict(r) for r in cursor.fetchall()]
            for r in rows:
                raw_blocked = r.get("blocked_by_task_ids")
                if isinstance(raw_blocked, str):
                    try:
                        r["blocked_by_task_ids"] = json.loads(raw_blocked)
                    except Exception:
                        r["blocked_by_task_ids"] = []
                elif not isinstance(raw_blocked, list):
                    r["blocked_by_task_ids"] = []
            return rows
        finally:
            conn.close()

    def get_tasks_by_goal(self, crew_id: str, goal_id: str) -> List[Dict[str, Any]]:
        return self.get_tasks_by_crew(crew_id, goal_id)

    def add_kanban_task(self, title: str, description: str = "", assigned_agent: str = None, parent_id: int = None, skills: str = None, **kwargs) -> int:
        return self.add_task(title=title, description=description, assigned_agent=assigned_agent, parent_id=parent_id, skills=skills, **kwargs)

    def create_task(self, title: str, description: str = "", project_id: Optional[int] = None, **kwargs) -> Dict[str, Any]:
        task_id = self.add_task(title=title, description=description, project_id=project_id, **kwargs)
        return self.get_task(task_id) or {"id": task_id, "title": title}

    def update_task_status(self, task_id: int, status: str, result: Optional[str] = None) -> bool:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            if result is not None:
                cursor.execute(
                    "UPDATE kanban_tasks SET status = ?, result = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (status, result, task_id)
                )
            else:
                cursor.execute(
                    "UPDATE kanban_tasks SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (status, task_id)
                )
            if status == 'done':
                cursor.execute("SELECT checklist FROM kanban_tasks WHERE id = ?", (task_id,))
                row = cursor.fetchone()
                if row and row[0]:
                    try:
                        checklist = json.loads(row[0])
                        updated = [dict(item, done=True) for item in checklist]
                        cursor.execute("UPDATE kanban_tasks SET checklist = ? WHERE id = ?", (json.dumps(updated), task_id))
                    except Exception:
                        pass
            affected = cursor.rowcount > 0
            conn.commit()
            return affected
        finally:
            conn.close()

    def get_tasks_by_status(self, status: Optional[str] = None, project_id: Optional[int] = None, phase_id: Optional[int] = None, feature_id: Optional[int] = None) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            query = 'SELECT * FROM kanban_tasks WHERE 1=1'
            params = []
            if status:
                query += ' AND status = ?'
                params.append(status)
            if project_id is not None:
                query += ' AND project_id = ?'
                params.append(project_id)
            if phase_id is not None:
                query += ' AND phase_id = ?'
                params.append(phase_id)
            if feature_id is not None:
                query += ' AND feature_id = ?'
                params.append(feature_id)
            cursor.execute(query, tuple(params))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_kanban_tasks(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        return self.get_tasks_by_status(status=status)

    def get_tasks(self, project_id: Optional[int] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        return self.get_tasks_by_status(status=status, project_id=project_id)

    def list_tasks(self, project_id: Optional[int] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        return self.get_tasks(project_id=project_id, status=status)

    def get_task(self, task_id: int) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM kanban_tasks WHERE id = ? LIMIT 1", (task_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def update_task(self, task_id: int, **kwargs) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        fields = []
        vals = []
        for k, v in kwargs.items():
            fields.append(f"{k} = ?")
            vals.append(v)
        if fields:
            fields.append("updated_at = CURRENT_TIMESTAMP")
            vals.append(task_id)
            cursor.execute(f"UPDATE kanban_tasks SET {', '.join(fields)} WHERE id = ?", vals)
            conn.commit()
        conn.close()
        return self.get_task(task_id)

    def delete_task(self, task_id: int) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM kanban_tasks WHERE id = ?", (task_id,))
        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

    # --- Task Activity Logs ---
    def add_task_activity_log(self, task_id: int, author_id: str, author_name: str, activity_type: str, content: str, metadata_json: str = '{}', metadata: Optional[Dict[str, Any]] = None) -> int:
        if metadata is not None:
            metadata_json = json.dumps(metadata, ensure_ascii=False)
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO task_activity_logs (task_id, author_id, author_name, activity_type, content, metadata_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ''', (task_id, author_id, author_name, activity_type, content, metadata_json))
        log_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return log_id

    def add_task_activity(self, task_id: int, author_id: str, author_name: str, activity_type: str, content: str, metadata_json: str = '{}', metadata: Optional[Dict[str, Any]] = None) -> int:
        return self.add_task_activity_log(task_id, author_id, author_name, activity_type, content, metadata_json=metadata_json, metadata=metadata)

    def update_task_refinement(self, task_id: int, refined_path: str, notes: str = "") -> None:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE kanban_tasks SET user_refined_artifact_path = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (refined_path, task_id),
            )
            conn.commit()
        finally:
            conn.close()

    def get_task_activity_logs(self, task_id: int) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM task_activity_logs WHERE task_id = ? ORDER BY id ASC", (task_id,))
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows
