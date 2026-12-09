"""
Time-Travel Checkpoint Replay and Rollback Engine.
Provides:
  - Granular state snapshotting at each DAG workflow and task execution step
  - Rollback and replay capability to rewind a task to a previous known-good state
"""

import json
import logging
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)


def _get_db():
    import src.memory.db as db_mod
    return db_mod.memory_db


def init_checkpoint_tables():
    """Initializes task_checkpoints table in SQLite if not exists."""
    try:
        conn = _get_db().get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS task_checkpoints (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id INTEGER NOT NULL,
                    step_name TEXT NOT NULL,
                    state_json TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()
        finally:
            conn.close()
    except Exception as e:
        logger.warning(f"Failed to init checkpoint tables: {e}")


# Initialize once safely
init_checkpoint_tables()


def save_checkpoint(
    task_id: int,
    step_name: str,
    state_data: Dict[str, Any]
) -> int:
    """Saves a point-in-time state checkpoint for a task."""
    init_checkpoint_tables()
    conn = _get_db().get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO task_checkpoints (task_id, step_name, state_json) VALUES (?, ?, ?)",
            (task_id, step_name, json.dumps(state_data, ensure_ascii=False))
        )
        checkpoint_id = cursor.lastrowid
        conn.commit()
        return checkpoint_id
    finally:
        conn.close()


def get_task_checkpoints(task_id: int) -> List[Dict[str, Any]]:
    """Retrieves all historical checkpoints for a given task."""
    init_checkpoint_tables()
    conn = _get_db().get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, task_id, step_name, state_json, created_at FROM task_checkpoints WHERE task_id = ? ORDER BY id ASC",
            (task_id,)
        )
        rows = cursor.fetchall()
    finally:
        conn.close()

    results = []
    for r in rows:
        try:
            state = json.loads(r[3])
        except Exception:
            state = {}
        results.append({
            "id": r[0],
            "task_id": r[1],
            "step_name": r[2],
            "state": state,
            "created_at": r[4]
        })
    return results


def rewind_task_to_checkpoint(task_id: int, checkpoint_id: int) -> Dict[str, Any]:
    """
    Rewinds a task to a specific checkpoint:
      1. Restores task state
      2. Resets task status to 'ready'
      3. Clears trailing checkpoints
      4. Logs a ROLLBACK system event
    """
    init_checkpoint_tables()
    conn = _get_db().get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, step_name, state_json FROM task_checkpoints WHERE id = ? AND task_id = ?",
            (checkpoint_id, task_id)
        )
        target = cursor.fetchone()
        if not target:
            raise ValueError(f"Checkpoint #{checkpoint_id} not found for Task #{task_id}")

        step_name = target[1]
        try:
            state_data = json.loads(target[2])
        except Exception:
            state_data = {}

        # Reset task status to ready
        cursor.execute("UPDATE kanban_tasks SET status = 'ready' WHERE id = ?", (task_id,))

        # Remove downstream checkpoints created after this one
        cursor.execute("DELETE FROM task_checkpoints WHERE task_id = ? AND id > ?", (task_id, checkpoint_id))
        conn.commit()
    finally:
        conn.close()

    # Update in memory_db layer
    _get_db().update_task_status(task_id, 'ready')

    # Add activity log
    _get_db().add_task_activity(
        task_id=task_id,
        author_id="emp_lead_pm",
        author_name="Lead PM Agent",
        activity_type="SYSTEM",
        content=f"⏪ Time-Travel Rewind: Task #{task_id} rolled back to checkpoint #{checkpoint_id} ({step_name})"
    )

    return {
        "status": "success",
        "task_id": task_id,
        "restored_checkpoint_id": checkpoint_id,
        "step_name": step_name,
        "restored_state": state_data
    }
