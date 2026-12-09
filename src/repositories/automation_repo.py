"""
Automation Repository — Cron Tasks, Cron Runs, DAG Workflows, and Node Results
"""

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from src.repositories.base import BaseRepository


def _parse_utc_timestamp(dt_str: str) -> Optional[datetime]:
    if not dt_str:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%d %H:%M:%S.%f"):
        try:
            return datetime.strptime(dt_str, fmt).replace(tzinfo=timezone.utc)
        except Exception:
            pass
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return None


class AutomationRepository(BaseRepository):
    # --- Cron Tasks ---
    def add_cron_task(
        self,
        cron_expression: Optional[str] = None,
        title: Optional[str] = None,
        description: str = "",
        script_path: Optional[str] = None,
        skills: Optional[str] = None,
        deliver_to: str = "Local",
        agent_profile: Optional[str] = None,
        no_agent: bool = False,
        max_runs: Optional[int] = None,
        schedule_kind: str = "cron",
        schedule_interval_minutes: Optional[int] = None,
        schedule_run_at: Optional[str] = None,
        **kwargs,
    ) -> int:
        cron_expr = cron_expression or kwargs.get("schedule") or kwargs.get("cron") or "* * * * *"
        t_title = title or kwargs.get("name") or "Untitled Cron Task"
        t_desc = description or kwargs.get("command") or ""

        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO cron_tasks (
                    cron_expression, title, description, script_path, skills, deliver_to, agent_profile,
                    no_agent, max_runs, run_count, schedule_kind, schedule_interval_minutes, schedule_run_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?)""",
                (
                    cron_expr, t_title, t_desc, script_path, skills, deliver_to, agent_profile,
                    1 if no_agent else 0, max_runs, schedule_kind or "cron", schedule_interval_minutes, schedule_run_at,
                ),
            )
            task_id = cursor.lastrowid
            conn.commit()
            return task_id
        finally:
            conn.close()

    def save_cron_task(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Dict-based helper to create a cron task and return the persisted record."""
        task_id = self.add_cron_task(
            cron_expression=data.get("cron_expression"),
            title=data.get("title") or data.get("name"),
            description=data.get("description") or data.get("action") or "",
            script_path=data.get("script_path"),
            skills=data.get("skills"),
            deliver_to=data.get("deliver_to", "Local"),
            agent_profile=data.get("agent_profile"),
            no_agent=bool(data.get("no_agent", False)),
            max_runs=data.get("max_runs"),
            schedule_kind=data.get("schedule_kind", "cron"),
            schedule_interval_minutes=data.get("schedule_interval_minutes"),
            schedule_run_at=data.get("schedule_run_at"),
        )
        return self.get_cron_task(task_id) or {"id": task_id, **data}

    def update_cron_task(
        self,
        task_id: int,
        cron_expression: str,
        title: str,
        description: str = "",
        script_path: str = None,
        skills: str = None,
        deliver_to: str = "Local",
        agent_profile: str = None,
        no_agent: bool = False,
        max_runs: int = None,
        schedule_kind: str = "cron",
        schedule_interval_minutes: int = None,
        schedule_run_at: str = None,
        **kwargs,
    ) -> bool:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """UPDATE cron_tasks SET
                    cron_expression = ?, title = ?, description = ?, script_path = ?, skills = ?, deliver_to = ?,
                    agent_profile = ?, no_agent = ?, max_runs = ?, schedule_kind = ?, schedule_interval_minutes = ?, schedule_run_at = ?
                WHERE id = ?""",
                (
                    cron_expression, title, description, script_path, skills, deliver_to,
                    agent_profile, 1 if no_agent else 0, max_runs, schedule_kind or "cron",
                    schedule_interval_minutes, schedule_run_at, task_id,
                ),
            )
            affected = cursor.rowcount > 0
            conn.commit()
            return affected
        finally:
            conn.close()

    def get_cron_task(self, task_id: int) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM cron_tasks WHERE id = ?", (task_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_all_cron_tasks(self) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM cron_tasks WHERE id != 0 ORDER BY id ASC")
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    def update_cron_task_status(self, task_id: int, status: str):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("UPDATE cron_tasks SET status = ? WHERE id = ?", (status, task_id))
            conn.commit()
        finally:
            conn.close()

    def delete_cron_task(self, task_id: int):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM cron_runs WHERE cron_task_id = ?", (task_id,))
            cursor.execute("DELETE FROM cron_tasks WHERE id = ?", (task_id,))
            conn.commit()
        finally:
            conn.close()

    def increment_cron_task_runs(self, task_id: int) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("UPDATE cron_tasks SET run_count = coalesce(run_count, 0) + 1 WHERE id = ?", (task_id,))
            cursor.execute("SELECT * FROM cron_tasks WHERE id = ?", (task_id,))
            row = cursor.fetchone()
            if not row:
                conn.commit()
                return None

            task = dict(row)
            should_disable = (
                bool(task.get("max_runs") and task.get("run_count", 0) >= task["max_runs"])
                or task.get("schedule_kind") == "once"
            )
            if should_disable:
                cursor.execute("UPDATE cron_tasks SET status = 'disabled' WHERE id = ?", (task_id,))
                task["status"] = "disabled"

            conn.commit()
            return task
        finally:
            conn.close()

    def increment_cron_failure(self, task_id: int, error_msg: str = "") -> bool:
        """Increments consecutive failure count for a cron task and disables it if threshold reached."""
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(cron_tasks)")
            cols = {row[1] for row in cursor.fetchall()}
            if "consecutive_failures" not in cols:
                cursor.execute("ALTER TABLE cron_tasks ADD COLUMN consecutive_failures INTEGER DEFAULT 0")
            if "disabled_after_failures" not in cols:
                cursor.execute("ALTER TABLE cron_tasks ADD COLUMN disabled_after_failures INTEGER DEFAULT 5")
            cursor.execute(
                "UPDATE cron_tasks SET consecutive_failures = coalesce(consecutive_failures, 0) + 1 WHERE id = ?",
                (task_id,),
            )
            cursor.execute("SELECT consecutive_failures, COALESCE(disabled_after_failures, 5) FROM cron_tasks WHERE id = ?", (task_id,))
            row = cursor.fetchone()
            failures = row[0] if row else 0
            threshold = row[1] if row and row[1] else 5
            is_disabled = False
            if failures >= threshold:
                cursor.execute("UPDATE cron_tasks SET status = 'disabled' WHERE id = ?", (task_id,))
                is_disabled = True
            conn.commit()
            return is_disabled
        except Exception:
            return False
        finally:
            conn.close()

    def reset_cron_failure(self, task_id: int):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(cron_tasks)")
            cols = {row[1] for row in cursor.fetchall()}
            if "consecutive_failures" in cols:
                cursor.execute("UPDATE cron_tasks SET consecutive_failures = 0 WHERE id = ?", (task_id,))
                conn.commit()
        except Exception:
            pass
        finally:
            conn.close()

    def recover_zombie_runs(self, timeout_seconds: int = 600) -> int:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM cron_runs WHERE status = 'running'")
            running_runs = [dict(r) for r in cursor.fetchall()]
            now_utc = datetime.now(timezone.utc)
            recovered_count = 0

            for r in running_runs:
                created_at_str = r.get("created_at", "")
                created_at = _parse_utc_timestamp(created_at_str)
                is_zombie = (
                    (now_utc - created_at).total_seconds() > timeout_seconds
                    if created_at
                    else (not created_at_str)
                )
                if is_zombie:
                    cursor.execute(
                        """UPDATE cron_runs
                           SET status = 'error',
                               completed_at = CURRENT_TIMESTAMP,
                               log_output = coalesce(log_output, '') || char(10) || '[ERROR] Execution timed out or aborted unexpectedly (zombie recovered).'
                           WHERE id = ?""",
                        (r["id"],),
                    )
                    recovered_count += 1
            conn.commit()
            return recovered_count
        finally:
            conn.close()

    # --- Cron Runs ---
    def add_cron_run(self, run_id: str, cron_task_id: int, status: str = "running"):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO cron_runs (id, cron_task_id, status, log_output) VALUES (?, ?, ?, ?)",
                (run_id, cron_task_id, status, ""),
            )
            conn.commit()
        finally:
            conn.close()

    def record_cron_run(
        self,
        cron_task_id: int,
        status: str = "success",
        result: str = "",
        run_id: Optional[str] = None,
    ) -> str:
        """Records a cron execution run with optional result log and returns the run_id."""
        rid = run_id or f"run_{uuid.uuid4().hex[:8]}"
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO cron_runs (id, cron_task_id, status, log_output) VALUES (?, ?, ?, ?)",
                (rid, cron_task_id, status, result or ""),
            )
            conn.commit()
            return rid
        finally:
            conn.close()

    def append_cron_run_log(self, run_id: str, log_chunk: str):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE cron_runs SET log_output = coalesce(log_output, '') || ? || char(10) WHERE id = ?",
                (log_chunk, run_id),
            )
            conn.commit()
        finally:
            conn.close()

    def update_cron_run_status(self, run_id: str, status: str):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE cron_runs SET status = ?, completed_at = CURRENT_TIMESTAMP WHERE id = ?",
                (status, run_id),
            )
            conn.commit()
        finally:
            conn.close()

    def cancel_running_cron_runs(self, cron_task_id: int):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE cron_runs SET status = 'stopped', completed_at = CURRENT_TIMESTAMP WHERE cron_task_id = ? AND status = 'running'",
                (cron_task_id,),
            )
            conn.commit()
        finally:
            conn.close()

    def delete_cron_run(self, run_id: str):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM cron_runs WHERE id = ?", (run_id,))
            conn.commit()
        finally:
            conn.close()

    def get_cron_runs(self, cron_task_id: Optional[int] = None, limit: int = 50) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            if cron_task_id:
                cursor.execute(
                    "SELECT * FROM cron_runs WHERE cron_task_id = ? ORDER BY created_at DESC LIMIT ?",
                    (cron_task_id, limit),
                )
            else:
                cursor.execute(
                    "SELECT * FROM cron_runs WHERE cron_task_id IS NOT NULL AND cron_task_id > 0 ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                )
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    def get_cron_run_by_id(self, run_id: str) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM cron_runs WHERE id = ?", (run_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    # --- DAG Workflows ---
    def log_dag_run(self, run_id: str, crew_id: str, start_ts: str, status: str = "running"):
        try:
            conn = self.get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("INSERT OR REPLACE INTO cron_runs (id, cron_task_id, status) VALUES (?, 0, ?)", (run_id, status))
                conn.commit()
            finally:
                conn.close()
        except Exception:
            pass

    def log_dag_node(self, run_id: str, node_id: str, status: str, output: str = None, duration_ms: int = None):
        try:
            conn = self.get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO cron_nodes (run_id, node_id, status, output, duration_ms) VALUES (?, ?, ?, ?, ?)",
                    (run_id, node_id, status, output, duration_ms),
                )
                conn.commit()
            finally:
                conn.close()
        except Exception:
            pass

    def get_workflow(self, crew_id: str) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM workflows WHERE crew_id = ? OR id = ?", (crew_id, crew_id))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_all_workflows(self) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM workflows ORDER BY created_at DESC")
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    def get_workflows(self) -> List[Dict[str, Any]]:
        return self.get_all_workflows()

    def save_workflow(self, crew_id_or_data: Any = None, tasks: str = None, edges: str = None, name: str = None, created_at: str = None, crew_id: str = None) -> Any:
        if crew_id_or_data is None and crew_id is not None:
            crew_id_or_data = crew_id
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            if isinstance(crew_id_or_data, dict):
                data = crew_id_or_data
                wid = data.get("id") or str(uuid.uuid4())
                crew_id = data.get("crew_id") or wid
                tasks_str = json.dumps(data.get("tasks", [])) if isinstance(data.get("tasks"), list) else data.get("tasks", "[]")
                edges_str = json.dumps(data.get("edges", [])) if isinstance(data.get("edges"), list) else data.get("edges", "[]")
                w_name = data.get("name") or data.get("label") or "Untitled Workflow"
                cursor.execute(
                    """
                    INSERT INTO workflows (id, crew_id, name, tasks, edges, status, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, 'active', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                    ON CONFLICT(id) DO UPDATE SET
                        name = excluded.name, tasks = excluded.tasks, edges = excluded.edges,
                        status = excluded.status, updated_at = CURRENT_TIMESTAMP
                    """,
                    (wid, crew_id, w_name, tasks_str, edges_str),
                )
                try:
                    cursor.execute("DELETE FROM deleted_workflows WHERE crew_id = ?", (crew_id,))
                except Exception:
                    pass
                conn.commit()
            else:
                crew_id = str(crew_id_or_data)
                cursor.execute("SELECT id, name FROM workflows WHERE crew_id = ?", (crew_id,))
                row = cursor.fetchone()
                final_name = name or (row[1] if row and row[1] else "Untitled Workflow")

                if row:
                    cursor.execute(
                        "UPDATE workflows SET name = ?, tasks = ?, edges = ?, status = 'active', updated_at = CURRENT_TIMESTAMP WHERE crew_id = ?",
                        (final_name, tasks, edges, crew_id),
                    )
                else:
                    wid = str(uuid.uuid4())
                    if created_at:
                        cursor.execute(
                            "INSERT INTO workflows (id, crew_id, name, tasks, edges, status, created_at) VALUES (?, ?, ?, ?, ?, 'active', ?)",
                            (wid, crew_id, final_name, tasks, edges, created_at),
                        )
                    else:
                        cursor.execute(
                            "INSERT INTO workflows (id, crew_id, name, tasks, edges, status) VALUES (?, ?, ?, ?, ?, 'active')",
                            (wid, crew_id, final_name, tasks, edges),
                        )
                try:
                    cursor.execute("DELETE FROM deleted_workflows WHERE crew_id = ?", (crew_id,))
                except Exception:
                    pass
                conn.commit()
                return None
        finally:
            conn.close()

        return self.get_workflow(crew_id) or crew_id_or_data

    def delete_workflow(self, crew_id: str) -> bool:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "CREATE TABLE IF NOT EXISTS deleted_workflows (crew_id TEXT PRIMARY KEY, deleted_at DATETIME DEFAULT CURRENT_TIMESTAMP)"
            )
            cursor.execute("SELECT crew_id FROM workflows WHERE crew_id = ? OR id = ?", (crew_id, crew_id))
            matched_crew_ids = {r[0] for r in cursor.fetchall() if r and r[0]}
            matched_crew_ids.add(crew_id)

            cursor.execute("DELETE FROM workflows WHERE crew_id = ? OR id = ?", (crew_id, crew_id))
            deleted = cursor.rowcount > 0
            for cid in matched_crew_ids:
                cursor.execute("DELETE FROM workflow_node_results WHERE crew_id = ?", (cid,))
                cursor.execute(
                    "INSERT OR REPLACE INTO deleted_workflows (crew_id, deleted_at) VALUES (?, CURRENT_TIMESTAMP)",
                    (cid,),
                )
            conn.commit()
            return deleted
        finally:
            conn.close()

    def update_workflow_node_status(
        self,
        crew_id: str,
        node_id: str,
        status: str,
        result: str = None,
        node_type: str = None,
        duration_ms: int = None,
        steps: str = None,
        run_id: str = None,
    ):
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT OR REPLACE INTO workflow_node_results "
                "(crew_id, node_id, status, result, node_type, duration_ms, steps, run_id, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)",
                (crew_id, node_id, status, result, node_type, duration_ms, steps, run_id or ""),
            )
            conn.commit()
        finally:
            conn.close()

    def batch_update_workflow_node_status(self, crew_id: str, node_updates: list, run_id: str = None):
        if not node_updates:
            return
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            rows = [(crew_id, u[0], u[1], u[2] if len(u) > 2 else None, None, None, None, run_id or "") for u in node_updates]
            cursor.executemany(
                "INSERT OR REPLACE INTO workflow_node_results "
                "(crew_id, node_id, status, result, node_type, duration_ms, steps, run_id, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)",
                rows,
            )
            conn.commit()
        finally:
            conn.close()

    def get_workflow_results(self, crew_id: str, run_id: str = None) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            if run_id:
                cursor.execute(
                    "SELECT * FROM workflow_node_results WHERE crew_id = ? AND (run_id = ? OR run_id LIKE ?)",
                    (crew_id, run_id, f"{run_id[:6]}%"),
                )
            else:
                cursor.execute(
                    "SELECT run_id FROM workflow_node_results WHERE crew_id = ? AND run_id != '' ORDER BY updated_at DESC LIMIT 1",
                    (crew_id,),
                )
                latest_row = cursor.fetchone()
                if latest_row and latest_row[0]:
                    cursor.execute(
                        "SELECT * FROM workflow_node_results WHERE crew_id = ? AND run_id = ?",
                        (crew_id, latest_row[0]),
                    )
                else:
                    cursor.execute("SELECT * FROM workflow_node_results WHERE crew_id = ?", (crew_id,))
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    # --- Workflow Scheduling Extensions ---
    def ensure_workflow_schedule_columns(self):
        """Idempotently adds trigger and schedule columns to workflows table if missing."""
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(workflows)")
            existing_cols = {row[1] for row in cursor.fetchall()}

            new_columns = [
                ("status", "TEXT DEFAULT 'active'"),
                ("trigger_type", "TEXT DEFAULT 'manual'"),
                ("cron_expression", "TEXT DEFAULT NULL"),
                ("schedule_kind", "TEXT DEFAULT 'cron'"),
                ("schedule_interval_minutes", "INTEGER DEFAULT NULL"),
                ("schedule_status", "TEXT DEFAULT 'paused'"),
                ("next_run_at", "TEXT DEFAULT NULL"),
                ("last_run_at", "TEXT DEFAULT NULL"),
                ("deliver_to", "TEXT DEFAULT 'local'"),
                ("delivery_target", "TEXT DEFAULT NULL"),
            ]

            for col_name, col_def in new_columns:
                if col_name not in existing_cols:
                    try:
                        cursor.execute(f"ALTER TABLE workflows ADD COLUMN {col_name} {col_def}")
                    except Exception:
                        pass
            conn.commit()
        finally:
            conn.close()

    def update_workflow_schedule(
        self,
        crew_id: str,
        trigger_type: str = "schedule",
        cron_expression: Optional[str] = None,
        schedule_status: str = "active",
        deliver_to: str = "local",
        delivery_target: Optional[str] = None,
        schedule_kind: str = "cron",
        schedule_interval_minutes: Optional[int] = None,
    ) -> bool:
        self.ensure_workflow_schedule_columns()
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """UPDATE workflows SET
                    trigger_type = ?, cron_expression = ?, schedule_status = ?, deliver_to = ?,
                    delivery_target = ?, schedule_kind = ?, schedule_interval_minutes = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE crew_id = ? OR id = ?""",
                (
                    trigger_type, cron_expression, schedule_status, deliver_to,
                    delivery_target, schedule_kind, schedule_interval_minutes, crew_id, crew_id,
                ),
            )
            affected = cursor.rowcount > 0
            conn.commit()
            return affected
        finally:
            conn.close()

    def toggle_workflow_schedule(self, crew_id: str, status: str) -> bool:
        self.ensure_workflow_schedule_columns()
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE workflows SET schedule_status = ?, updated_at = CURRENT_TIMESTAMP WHERE crew_id = ? OR id = ?",
                (status, crew_id, crew_id),
            )
            affected = cursor.rowcount > 0
            conn.commit()
            return affected
        finally:
            conn.close()

    def get_scheduled_workflows(self) -> List[Dict[str, Any]]:
        self.ensure_workflow_schedule_columns()
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM workflows WHERE trigger_type = 'schedule' AND schedule_status = 'active'")
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    def update_workflow_next_run(
        self,
        crew_id: str,
        next_run_at: Optional[str],
        last_run_at: Optional[str] = None,
    ) -> bool:
        self.ensure_workflow_schedule_columns()
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            if last_run_at:
                cursor.execute(
                    "UPDATE workflows SET next_run_at = ?, last_run_at = ?, updated_at = CURRENT_TIMESTAMP WHERE crew_id = ? OR id = ?",
                    (next_run_at, last_run_at, crew_id, crew_id),
                )
            else:
                cursor.execute(
                    "UPDATE workflows SET next_run_at = ?, updated_at = CURRENT_TIMESTAMP WHERE crew_id = ? OR id = ?",
                    (next_run_at, crew_id, crew_id),
                )
            affected = cursor.rowcount > 0
            conn.commit()
            return affected
        finally:
            conn.close()
