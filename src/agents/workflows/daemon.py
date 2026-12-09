from __future__ import annotations
import json
import os
import uuid
from typing import Dict, Any, List, Optional, Tuple, Union

from src.memory.db import memory_db
from src.utils.logging import get_logger

logger = get_logger(__name__)


class RecoveredRun(dict):
    """
    A dict representing a recovered workflow run, with string equality support
    so that `run_id in recovered_list` or `run_id == recovered_item` evaluates to True.
    """
    @property
    def run_id(self) -> Optional[str]:
        return self.get("run_id")

    @property
    def crew_id(self) -> Optional[str]:
        return self.get("crew_id")

    def __eq__(self, other: Any) -> bool:
        if isinstance(other, str):
            return self.get("run_id") == other
        return super().__eq__(other)

    def __hash__(self) -> int:
        rid = self.get("run_id")
        return hash(rid) if rid else super().__hash__()

    def __repr__(self) -> str:
        return f"RecoveredRun({super().__repr__()})"


def save_checkpoint(
    run_id: str,
    crew_id: str,
    node_id: str,
    state: Union[Dict, str, Any, None] = None,
    node_results: Union[Dict, str, None] = None,
    checkpoint_id: Optional[str] = None
) -> str:
    """
    Persists a durable state checkpoint into the SQLite `workflow_checkpoints` table.
    Captures the snapshot of WorkflowStateContainer and all completed node outputs
    immediately after a node finishes successfully.
    """
    chk_id = checkpoint_id or str(uuid.uuid4())

    # 1. Normalize state to JSON
    if hasattr(state, "to_dict"):
        state_dict = state.to_dict()
        state_json = json.dumps(state_dict, ensure_ascii=False)
    elif isinstance(state, dict):
        state_json = json.dumps(state, ensure_ascii=False)
    elif isinstance(state, str):
        state_json = state
    elif state is None:
        state_json = "{}"
    else:
        try:
            state_json = json.dumps(state, default=str, ensure_ascii=False)
        except Exception:
            state_json = "{}"

    # 2. Normalize node_results to JSON
    if isinstance(node_results, dict):
        node_results_json = json.dumps(node_results, ensure_ascii=False)
    elif isinstance(node_results, str):
        node_results_json = node_results
    elif node_results is None:
        node_results_json = "{}"
    else:
        try:
            node_results_json = json.dumps(node_results, default=str, ensure_ascii=False)
        except Exception:
            node_results_json = "{}"

    conn = memory_db.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO workflow_checkpoints (
                id, run_id, crew_id, node_id, state_json, node_results_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """,
            (chk_id, str(run_id), str(crew_id), str(node_id), state_json, node_results_json)
        )
        conn.commit()
        logger.debug(f"[Daemon] Checkpoint saved: id={chk_id} run_id={run_id} node_id={node_id}")
    finally:
        conn.close()

    return chk_id


def get_latest_checkpoint(run_id: str, crew_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """
    Retrieves the most recent checkpoint for a given workflow execution run_id.
    Returns parsed dictionary containing structured state and node_results dicts.
    """
    conn = memory_db.get_connection()
    try:
        cursor = conn.cursor()
        if crew_id:
            cursor.execute(
                """
                SELECT id, run_id, crew_id, node_id, state_json, node_results_json, created_at
                FROM workflow_checkpoints
                WHERE run_id = ? AND crew_id = ?
                ORDER BY created_at DESC, rowid DESC
                LIMIT 1
                """,
                (str(run_id), str(crew_id))
            )
        else:
            cursor.execute(
                """
                SELECT id, run_id, crew_id, node_id, state_json, node_results_json, created_at
                FROM workflow_checkpoints
                WHERE run_id = ?
                ORDER BY created_at DESC, rowid DESC
                LIMIT 1
                """,
                (str(run_id),)
            )
        row = cursor.fetchone()
        if not row:
            return None

        state_raw = row["state_json"]
        results_raw = row["node_results_json"]

        try:
            state_parsed = json.loads(state_raw) if state_raw else {}
        except Exception:
            state_parsed = {}

        try:
            results_parsed = json.loads(results_raw) if results_raw else {}
        except Exception:
            results_parsed = {}

        return {
            "id": row["id"],
            "run_id": row["run_id"],
            "crew_id": row["crew_id"],
            "node_id": row["node_id"],
            "state_json": state_raw,
            "state": state_parsed,
            "node_results_json": results_raw,
            "node_results": results_parsed,
            "created_at": row["created_at"],
        }
    finally:
        conn.close()


def get_checkpoints(run_id: str) -> List[Dict[str, Any]]:
    """
    Retrieves all checkpoints recorded for a specific run_id in chronological order.
    """
    conn = memory_db.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, run_id, crew_id, node_id, state_json, node_results_json, created_at
            FROM workflow_checkpoints
            WHERE run_id = ?
            ORDER BY created_at ASC, rowid ASC
            """,
            (str(run_id),)
        )
        rows = cursor.fetchall()
        checkpoints = []
        for row in rows:
            try:
                state_parsed = json.loads(row["state_json"]) if row["state_json"] else {}
            except Exception:
                state_parsed = {}

            try:
                results_parsed = json.loads(row["node_results_json"]) if row["node_results_json"] else {}
            except Exception:
                results_parsed = {}

            checkpoints.append({
                "id": row["id"],
                "run_id": row["run_id"],
                "crew_id": row["crew_id"],
                "node_id": row["node_id"],
                "state_json": row["state_json"],
                "state": state_parsed,
                "node_results_json": row["node_results_json"],
                "node_results": results_parsed,
                "created_at": row["created_at"],
            })
        return checkpoints
    finally:
        conn.close()


def _extract_run_dedup_key(crew_id: str, existing_results: List[Dict[str, Any]]) -> Optional[Tuple[str, str]]:
    """Return `(crew_id, normalized_input_path)` if run recorded a deterministic input target."""
    for row in existing_results:
        if row.get("node_id") != "prepare-request":
            continue
        raw_res = str(row.get("result") or "")
        idx = raw_res.find("{")
        if idx == -1:
            continue
        try:
            parsed = json.loads(raw_res[idx : raw_res.rfind("}") + 1])
            inp = (parsed.get("request") or {}).get("input")
            if isinstance(inp, str) and inp.strip():
                return (crew_id, os.path.normpath(inp.strip()))
        except Exception:
            pass
    return None


def scan_and_recover_runs(auto_resume: bool = True, timeout_seconds: Optional[int] = None) -> List[RecoveredRun]:
    """
    Scans the database for interrupted workflow runs (e.g. runs aborted by a crash,
    power outage, or server restart while still in 'running' status).
    
    For each interrupted run:
    1. Identifies the workflow definition and task list.
    2. Deduplicates concurrent interrupted runs targeting the same `(crew_id, input_file)`, keeping the newest run.
    3. Resets any crashed mid-flight nodes (status 'running') back to 'idle'.
    4. If auto_resume is True, dispatches workflow resumption via `dispatch_workflow_layer(..., is_resume=True)`.
    
    Returns a list of RecoveredRun dicts.
    """
    conn = memory_db.get_connection()
    candidate_runs: Dict[str, Dict[str, Any]] = {}

    try:
        cursor = conn.cursor()

        # 1. Candidate runs from cron_runs where status = 'running'
        cursor.execute(
            "SELECT id as run_id, created_at FROM cron_runs WHERE status = 'running' ORDER BY created_at DESC"
        )
        for row in cursor.fetchall():
            rid = row["run_id"]
            if rid and rid not in candidate_runs:
                candidate_runs[rid] = {"run_id": rid, "source": "cron_runs", "sort_ts": str(row["created_at"] or "")}

        # 2. Candidate runs from workflow_node_results where status = 'running' (newest first)
        cursor.execute(
            """
            SELECT run_id, crew_id, MAX(updated_at) as last_ts
            FROM workflow_node_results
            WHERE status = 'running' AND run_id IS NOT NULL AND run_id != ''
            GROUP BY run_id, crew_id
            ORDER BY last_ts DESC
            """
        )
        for row in cursor.fetchall():
            rid = row["run_id"]
            if rid:
                last_ts = str(row["last_ts"] or "")
                if rid not in candidate_runs:
                    candidate_runs[rid] = {
                        "run_id": rid,
                        "crew_id": row["crew_id"],
                        "source": "workflow_node_results",
                        "sort_ts": last_ts,
                    }
                else:
                    if not candidate_runs[rid].get("crew_id"):
                        candidate_runs[rid]["crew_id"] = row["crew_id"]
                    if last_ts > str(candidate_runs[rid].get("sort_ts") or ""):
                        candidate_runs[rid]["sort_ts"] = last_ts

        # 3. For any candidate missing crew_id, resolve from checkpoints or node_results
        for rid, info in list(candidate_runs.items()):
            if not info.get("crew_id"):
                cursor.execute(
                    "SELECT crew_id FROM workflow_checkpoints WHERE run_id = ? LIMIT 1",
                    (rid,)
                )
                chk_row = cursor.fetchone()
                if chk_row and chk_row["crew_id"]:
                    info["crew_id"] = chk_row["crew_id"]
                else:
                    cursor.execute(
                        "SELECT crew_id FROM workflow_node_results WHERE run_id = ? LIMIT 1",
                        (rid,)
                    )
                    res_row = cursor.fetchone()
                    if res_row and res_row["crew_id"]:
                        info["crew_id"] = res_row["crew_id"]

    finally:
        conn.close()

    recovered_list: List[RecoveredRun] = []
    seen_dedup_keys: Dict[Tuple[str, str], str] = {}
    ordered_candidates = sorted(
        candidate_runs.items(),
        key=lambda item: str(item[1].get("sort_ts") or ""),
        reverse=True,
    )

    for run_id, info in ordered_candidates:
        crew_id = info.get("crew_id")
        if not crew_id:
            logger.warning(f"[Daemon] Candidate run {run_id} missing crew_id; cannot recover.")
            continue

        wf = memory_db.get_workflow(crew_id)
        if not wf:
            logger.warning(f"[Daemon] Workflow definition for '{crew_id}' not found; aborting zombie run {run_id}.")
            try:
                memory_db.update_cron_run_status(run_id, "aborted")
            except Exception as _exc:
                logger.debug(f"Suppressed exception in daemon.py: {_exc}")
            continue

        try:
            tasks = json.loads(wf["tasks"]) if isinstance(wf["tasks"], str) else wf["tasks"]
            edges = json.loads(wf["edges"]) if isinstance(wf["edges"], str) else wf["edges"]
        except Exception as parse_err:
            logger.error(f"[Daemon] Failed to parse workflow {crew_id} structure: {parse_err}")
            continue

        existing_results = memory_db.get_workflow_results(crew_id, run_id=run_id)
        status_map = {r["node_id"]: r["status"] for r in existing_results}

        # Check if workflow is waiting for human approval
        if any(s == "waiting_approval" for s in status_map.values()):
            logger.info(f"[Daemon] Run {run_id} is paused waiting for approval. Skipping crash recovery.")
            continue

        # Check if all tasks have already reached a terminal state
        terminal_states = {"done", "skipped", "aborted", "error"}
        task_ids = [t["id"] for t in tasks]
        all_finished = task_ids and all(status_map.get(tid) in terminal_states for tid in task_ids)

        if all_finished:
            # Run was already completed before crash, sync status
            final_st = "done" if all(status_map.get(tid) in ("done", "skipped") for tid in task_ids) else "error"
            try:
                memory_db.update_cron_run_status(run_id, final_st)
            except Exception as _exc:
                logger.debug(f"Suppressed exception in daemon.py: {_exc}")
            continue

        # Deduplicate older interrupted runs sharing the exact same (crew_id, input_file)
        dedup_key = _extract_run_dedup_key(crew_id, existing_results)
        if dedup_key:
            newer_run_id = seen_dedup_keys.get(dedup_key)
            if newer_run_id:
                logger.info(
                    f"[Daemon] Marking superseded duplicate run {run_id} as aborted (keeping newer run {newer_run_id})"
                )
                conn = memory_db.get_connection()
                try:
                    cursor = conn.cursor()
                    cursor.execute(
                        """
                        UPDATE workflow_node_results
                        SET status = 'aborted', result = ?
                        WHERE crew_id = ? AND run_id = ? AND status IN ('running', 'idle')
                        """,
                        (f"Aborted: superseded by newer interrupted run {newer_run_id}", crew_id, run_id),
                    )
                    conn.commit()
                finally:
                    conn.close()
                try:
                    memory_db.update_cron_run_status(run_id, "aborted")
                except Exception as _exc:
                    logger.debug(f"Suppressed exception in daemon.py: {_exc}")
                continue
            seen_dedup_keys[dedup_key] = run_id

        # Reset any crashed mid-flight nodes from 'running' back to 'idle'
        conn = memory_db.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE workflow_node_results
                SET status = 'idle', result = NULL
                WHERE crew_id = ? AND run_id = ? AND status = 'running'
                """,
                (crew_id, run_id)
            )
            reset_count = cursor.rowcount
            conn.commit()
            if reset_count > 0:
                logger.info(f"[Daemon] Reset {reset_count} crashed 'running' nodes to 'idle' for run {run_id}")
        finally:
            conn.close()

        rec_entry = RecoveredRun({
            "run_id": run_id,
            "crew_id": crew_id,
            "workflow_name": wf.get("name", crew_id),
            "status": "resumed" if auto_resume else "recovered"
        })
        recovered_list.append(rec_entry)

        if auto_resume:
            logger.info(f"[Daemon] Auto-resuming interrupted workflow: crew={crew_id}, run={run_id}")
            from src.agents.workflows.engine import dispatch_workflow_layer
            dispatch_workflow_layer(crew_id, tasks, edges, run_id=run_id, is_resume=True)

    return recovered_list


recover_interrupted_workflows = scan_and_recover_runs
