from __future__ import annotations
import os
import re
import json
import logging
from typing import Optional, Dict, List, Any

logger = logging.getLogger(__name__)


def _get_db():
    import src.memory.db as db_module
    return db_module.memory_db


def get_task_checklist(task_id: int) -> list:
    conn = _get_db().get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT checklist FROM kanban_tasks WHERE id = ?", (task_id,))
        row = cursor.fetchone()
        if row and row[0]:
            try:
                return json.loads(row[0])
            except Exception:
                return []
        return []
    finally:
        conn.close()


def save_task_checklist(task_id: int, checklist: list):
    conn = _get_db().get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("UPDATE kanban_tasks SET checklist = ? WHERE id = ?", (json.dumps(checklist), task_id))
        conn.commit()
    finally:
        conn.close()


def slugify_name(name: str, fallback_id: Optional[Any] = "general") -> str:
    cleaned = re.sub(r'[^a-zA-Z0-9_\-]', '_', str(name or '').strip().lower())
    cleaned = re.sub(r'_+', '_', cleaned).strip('_')
    return cleaned if cleaned else f"feat_{fallback_id}"


def unblock_downstream_tasks(completed_task_id: int, project_id: Optional[int] = None) -> list:
    """
    Unblocks downstream candidate tasks when an upstream task is done.
    Handles JOIN_ALL fan-in dependencies: only when all upstream task IDs in
    blocked_by_task_ids are removed, the downstream task status is set to 'ready'!
    """
    conn = _get_db().get_connection()
    try:
        cursor = conn.cursor()
        if project_id:
            cursor.execute(
                "SELECT id, blocked_by_task_ids FROM kanban_tasks WHERE project_id = ? AND status IN ('todo', 'blocked')",
                (project_id,)
            )
        else:
            cursor.execute(
                "SELECT id, blocked_by_task_ids FROM kanban_tasks WHERE status IN ('todo', 'blocked')"
            )
        candidates = cursor.fetchall()
        unblocked_ids = []

        target_completed_id = int(completed_task_id)

        for d_id, blocked_by_str in candidates:
            if blocked_by_str:
                try:
                    raw_dep = json.loads(blocked_by_str)
                    dep_ids = [int(x) for x in raw_dep if x is not None]
                    if target_completed_id in dep_ids:
                        remaining = [x for x in dep_ids if x != target_completed_id]
                        cursor.execute(
                            "UPDATE kanban_tasks SET blocked_by_task_ids = ? WHERE id = ?",
                            (json.dumps(remaining), d_id)
                        )
                        if not remaining:
                            cursor.execute("SELECT output_artifact_path FROM kanban_tasks WHERE id = ?", (target_completed_id,))
                            up_row = cursor.fetchone()
                            up_out = up_row[0] if up_row else None

                            cursor.execute("SELECT input_artifact_paths FROM kanban_tasks WHERE id = ?", (d_id,))
                            down_row = cursor.fetchone()
                            down_in_raw = down_row[0] if down_row else "[]"
                            try:
                                down_in = json.loads(down_in_raw) if down_in_raw else []
                                if not isinstance(down_in, list):
                                    down_in = []
                            except Exception:
                                down_in = []

                            if up_out and not any((item if isinstance(item, str) else item.get("path")) == up_out for item in down_in):
                                down_in.append(up_out)

                            cursor.execute(
                                "UPDATE kanban_tasks SET status = 'ready', input_artifact_paths = ? WHERE id = ?",
                                (json.dumps(down_in), d_id)
                            )
                            unblocked_ids.append(d_id)
                except Exception as ex:
                    logger.warning(f"Error checking dependencies for downstream task {d_id}: {ex}")

        conn.commit()
        return unblocked_ids
    finally:
        conn.close()


def instantiate_pattern_tasks(
    project_id: int,
    phase_id: int,
    feature_id: Optional[int],
    feature_name: str,
    pattern_graph_def: dict,
    feature_description: str = ""
) -> list:
    """
    Creates tasks in kanban_tasks from a pattern graph definition.
    Handles Parallel Fan-Out, Barrier Join (JOIN_ALL), Review targets, and contextual prompts.
    """
    feature_slug = slugify_name(feature_name, feature_id or 'general')
    nodes = pattern_graph_def.get("nodes", [])
    edges = pattern_graph_def.get("edges", [])

    if not nodes:
        return []

    conn = _get_db().get_connection()
    try:
        cursor = conn.cursor()

        node_to_task_id: Dict[str, int] = {}
        node_fanout_task_ids: Dict[str, List[int]] = {}
        created_tasks = []

        # Pass 1: Insert tasks (handling Parallel Fan-Out & Barrier Join)
        for node in nodes:
            node_id = node.get("id")
            title = node.get("title", f"Step {node_id}")
            instruction = node.get("instruction", "")
            full_title = f"[{feature_name}] {title}" if feature_name else title
            
            desc_parts = []
            if feature_name or feature_description:
                desc_header = f"📌 Chức năng: {feature_name}"
                if feature_description:
                    desc_header += f"\n📝 Mô tả yêu cầu: {feature_description}"
                desc_parts.append(desc_header)
                desc_parts.append("---")
            if instruction:
                desc_parts.append(f"🎯 Hướng dẫn thực hiện bước ({title}):\n{instruction}")
            
            task_description = "\n\n".join(desc_parts) if desc_parts else instruction
            assignee_id = node.get("assignee_id", "emp_lead_pm")
            is_human = 1 if (node.get("is_human") or assignee_id == "emp_human") else 0
            node_type = node.get("node_type", "WORKER")
            max_retry_loops = int(node.get("max_retry_loops") or node.get("max_loops") or 3)
            on_fail_action = node.get("on_fail_action", "RETRY_TARGET")
            execution_mode = node.get("execution_mode", "SEQUENTIAL")
            parallel_assignees = node.get("parallel_assignees") or []

            # Output artifact parsing
            out_raw = node.get("output_artifact")
            out_path = ""
            out_type = "file"
            if isinstance(out_raw, dict):
                out_path = out_raw.get("path", "").strip()
                out_type = out_raw.get("type", "file")
            elif isinstance(out_raw, str):
                out_path = out_raw.strip()
                out_type = "dir" if out_path.endswith("/") else "file"

            # Raw inputs parsing
            raw_inputs = node.get("input_artifacts") or node.get("input_artifact_paths") or node.get("input_artifact") or []
            if isinstance(raw_inputs, str):
                raw_inputs = [{"path": raw_inputs, "type": "file"}]
            elif isinstance(raw_inputs, list):
                normalized = []
                for item in raw_inputs:
                    if isinstance(item, str):
                        normalized.append({"path": item, "type": "file"})
                    elif isinstance(item, dict):
                        normalized.append(item)
                raw_inputs = normalized

            # PARALLEL FAN-OUT PROCESSING
            if execution_mode == "PARALLEL" and len(parallel_assignees) > 1:
                fanout_ids = []
                for p_idx, p_assignee in enumerate(parallel_assignees):
                    sub_title = f"{full_title} (Nhánh {p_idx + 1}: {p_assignee})"
                    p_is_human = 1 if p_assignee == "emp_human" else 0
                    cursor.execute('''
                        INSERT INTO kanban_tasks (
                            title, description, project_id, phase_id, feature_id, assigned_agent,
                            assignee_id, is_human_task, status, input_artifact_path, input_artifact_paths,
                            output_artifact_path, output_artifact_type, blocked_by_task_ids,
                            node_type, retry_count, max_retry_loops, on_fail_action
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'todo', ?, ?, ?, ?, '[]', ?, 0, ?, ?)
                    ''', (
                        sub_title, task_description, project_id, phase_id, feature_id,
                        p_assignee, p_assignee, p_is_human,
                        out_path, json.dumps(raw_inputs, ensure_ascii=False),
                        out_path, out_type, node_type, max_retry_loops, on_fail_action
                    ))
                    t_sub_id = cursor.lastrowid
                    fanout_ids.append(t_sub_id)

                    if feature_id:
                        sub_out = f"temp/kanbancorp/{project_id}/feature_{feature_id}/{out_path}".rstrip('/') if out_path else f"temp/kanbancorp/{project_id}/feature_{feature_id}"
                    else:
                        sub_out = f"temp/kanban/{project_id}/task_{t_sub_id}/{out_path}".rstrip('/') if out_path else f"temp/kanban/{project_id}/task_{t_sub_id}"
                    cursor.execute("UPDATE kanban_tasks SET output_artifact_path = ? WHERE id = ?", (sub_out, t_sub_id))

                    created_tasks.append({
                        "node_id": node_id, "task_id": t_sub_id, "title": sub_title,
                        "assignee_id": p_assignee, "node_type": node_type,
                        "output_artifact_path": sub_out, "output_artifact_type": out_type
                    })

                node_fanout_task_ids[node_id] = fanout_ids

                # BARRIER JOIN TASK GENERATION (Fan-in)
                join_title = f"{full_title} - 🔒 Hội Tụ & Gộp Kết Quả"
                cursor.execute('''
                    INSERT INTO kanban_tasks (
                        title, description, project_id, phase_id, feature_id, assigned_agent,
                        assignee_id, is_human_task, status, input_artifact_path, input_artifact_paths,
                        output_artifact_path, output_artifact_type, blocked_by_task_ids,
                        node_type, retry_count, max_retry_loops, on_fail_action
                    ) VALUES (?, ?, ?, ?, ?, 'emp_lead_pm', 'emp_lead_pm', 0, 'todo', ?, '[]', ?, ?, ?, 'BARRIER_JOIN', 0, 3, 'RETRY_TARGET')
                ''', (
                    join_title, f"Task hội tụ và gộp kết quả artifacts từ các nhánh song song của bước {title}",
                    project_id, phase_id, feature_id, out_path, out_path, out_type,
                    json.dumps(fanout_ids)
                ))
                t_join_id = cursor.lastrowid
                node_to_task_id[node_id] = t_join_id

                if feature_id:
                    join_out = f"temp/kanbancorp/{project_id}/feature_{feature_id}/{out_path}".rstrip('/') if out_path else f"temp/kanbancorp/{project_id}/feature_{feature_id}"
                else:
                    join_out = f"temp/kanban/{project_id}/task_{t_join_id}/{out_path}".rstrip('/') if out_path else f"temp/kanban/{project_id}/task_{t_join_id}"
                cursor.execute("UPDATE kanban_tasks SET output_artifact_path = ? WHERE id = ?", (join_out, t_join_id))

                created_tasks.append({
                    "node_id": node_id, "task_id": t_join_id, "title": join_title,
                    "assignee_id": "emp_lead_pm", "node_type": "BARRIER_JOIN",
                    "output_artifact_path": join_out, "output_artifact_type": out_type
                })

            else:
                # NORMAL SINGLE SEQUENTIAL TASK
                cursor.execute('''
                    INSERT INTO kanban_tasks (
                        title, description, project_id, phase_id, feature_id, assigned_agent,
                        assignee_id, is_human_task, status, input_artifact_path, input_artifact_paths,
                        output_artifact_path, output_artifact_type, blocked_by_task_ids,
                        node_type, retry_count, max_retry_loops, on_fail_action
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'todo', ?, ?, ?, ?, '[]', ?, 0, ?, ?)
                ''', (
                    full_title, task_description, project_id, phase_id, feature_id,
                    assignee_id, assignee_id, is_human,
                    out_path, json.dumps(raw_inputs, ensure_ascii=False),
                    out_path, out_type, node_type, max_retry_loops, on_fail_action
                ))

                t_id = cursor.lastrowid
                node_to_task_id[node_id] = t_id
                node_fanout_task_ids[node_id] = [t_id]

                if feature_id:
                    formatted_out_path = f"temp/kanbancorp/{project_id}/feature_{feature_id}/{out_path}".rstrip('/') if out_path else f"temp/kanbancorp/{project_id}/feature_{feature_id}"
                else:
                    formatted_out_path = f"temp/kanban/{project_id}/task_{t_id}/{out_path}".rstrip('/') if out_path else f"temp/kanban/{project_id}/task_{t_id}"
                cursor.execute("UPDATE kanban_tasks SET output_artifact_path = ? WHERE id = ?", (formatted_out_path, t_id))

                created_tasks.append({
                    "node_id": node_id, "task_id": t_id, "title": full_title,
                    "assignee_id": assignee_id, "node_type": node_type,
                    "output_artifact_path": formatted_out_path, "output_artifact_type": out_type
                })

        # Pass 2: Map dependencies & review targets
        dependency_map: Dict[str, List[str]] = {n["id"]: [] for n in nodes}
        review_target_map: Dict[str, str] = {}

        for e in edges:
            cond = e.get("condition", "ON_SUCCESS")
            from_val = e.get("from")
            to_val = e.get("to")

            from_list = from_val if isinstance(from_val, list) else ([from_val] if from_val else [])
            to_list = to_val if isinstance(to_val, list) else ([to_val] if to_val else [])

            if cond in ["ON_QA_FAIL", "REVIEW_FAIL"]:
                for fn in from_list:
                    for tn in to_list:
                        review_target_map[fn] = tn
            else:
                for fn in from_list:
                    for tn in to_list:
                        if tn in dependency_map and fn not in dependency_map[tn]:
                            dependency_map[tn].append(fn)

        for node in nodes:
            node_id = node.get("id")
            t_id = node_to_task_id[node_id]

            upstream_node_ids = dependency_map.get(node_id, [])
            dep_task_ids = [node_to_task_id[u] for u in upstream_node_ids if u in node_to_task_id]

            review_target_node = node.get("review_target_node") or review_target_map.get(node_id)
            review_target_task_id = node_to_task_id.get(review_target_node) if review_target_node else None

            # Build resolved input_artifact_paths
            raw_inputs = node.get("input_artifacts") or node.get("input_artifact_paths") or node.get("input_artifact") or []
            if isinstance(raw_inputs, str):
                raw_inputs = [{"path": raw_inputs, "type": "file"}]
            elif isinstance(raw_inputs, list):
                normalized = []
                for item in raw_inputs:
                    if isinstance(item, str):
                        normalized.append({"path": item, "type": "file"})
                    elif isinstance(item, dict):
                        normalized.append(item)
                raw_inputs = normalized

            resolved_inputs = []
            for item in raw_inputs:
                item_dict = dict(item)
                from_n = item_dict.get("from_node")
                if from_n and from_n in node_to_task_id:
                    upstream_t_id = node_to_task_id[from_n]
                    cursor.execute("SELECT output_artifact_path, output_artifact_type FROM kanban_tasks WHERE id = ?", (upstream_t_id,))
                    up_row = cursor.fetchone()
                    if up_row:
                        item_dict["resolved_path"] = up_row[0]
                        item_dict["type"] = up_row[1] or item_dict.get("type", "file")
                        item_dict["from_task_id"] = upstream_t_id
                resolved_inputs.append(item_dict)

            initial_status = 'ready' if not dep_task_ids else 'todo'

            target_ids_to_update = node_fanout_task_ids.get(node_id, [t_id])
            for target_t_id in target_ids_to_update:
                cursor.execute('''
                    UPDATE kanban_tasks SET
                        blocked_by_task_ids = ?,
                        review_target_task_id = ?,
                        input_artifact_paths = ?,
                        status = ?
                    WHERE id = ?
                ''', (
                    json.dumps(dep_task_ids),
                    review_target_task_id,
                    json.dumps(resolved_inputs, ensure_ascii=False),
                    initial_status,
                    target_t_id
                ))

        conn.commit()
        return created_tasks
    finally:
        conn.close()
