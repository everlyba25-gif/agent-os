"""Database baseline workflow seeding extracted from schema.py."""

import glob
import json
import logging
import sqlite3
import uuid
from pathlib import Path

logger = logging.getLogger(__name__)


def seed_builtin_workflows(conn: sqlite3.Connection):
    """Seeds built-in workflows from workflows/*.json if not already present."""
    project_root = Path(__file__).resolve().parent.parent.parent.parent
    workflows_dir = project_root / "workflows"
    if not workflows_dir.exists():
        return

    cursor = conn.cursor()
    try:
        cursor.execute(
            "CREATE TABLE IF NOT EXISTS deleted_workflows (crew_id TEXT PRIMARY KEY, deleted_at DATETIME DEFAULT CURRENT_TIMESTAMP)"
        )
        cursor.execute("SELECT crew_id FROM workflows")
        existing_crew_ids = {row[0] for row in cursor.fetchall()}
        cursor.execute("SELECT crew_id FROM deleted_workflows")
        deleted_crew_ids = {row[0] for row in cursor.fetchall()}
    except Exception as err:
        logger.debug(f"[Seeds] Could not query existing workflows: {err}")
        existing_crew_ids = set()
        deleted_crew_ids = set()

    for path in sorted(glob.glob(str(workflows_dir / "*.json"))):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            crew_id = data.get("crew_id")
            if not crew_id or crew_id in existing_crew_ids or crew_id in deleted_crew_ids:
                continue

            tasks = json.dumps(data.get("tasks", []), ensure_ascii=False)
            edges = json.dumps(data.get("edges", []), ensure_ascii=False)
            label = data.get("label", crew_id)
            wid = str(uuid.uuid4())

            cursor.execute(
                '''
                INSERT INTO workflows (id, crew_id, name, tasks, edges, status, created_at)
                VALUES (?, ?, ?, ?, ?, 'active', '2020-01-01 00:00:00')
                ''',
                (wid, crew_id, label, tasks, edges),
            )
            existing_crew_ids.add(crew_id)
        except Exception as err:
            logger.debug(f"[Seeds] Skipping workflow seed '{path}': {err}")
            continue

    conn.commit()
