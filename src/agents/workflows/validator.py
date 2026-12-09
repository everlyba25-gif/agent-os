from __future__ import annotations
from typing import List, Dict, Tuple, Optional


def validate_workflow_graph(tasks: List[Dict], edges: List[Dict]) -> Tuple[bool, Optional[str]]:
    """
    Pre-flight validation for workflow graphs supporting bounded cyclical feedback loops.
    Validates task existence, node uniqueness, edge references, loop configuration (max_loops > 0, fallback_node),
    and ensures that the base skeleton (forward edges) forms a Directed Acyclic Graph (DAG) using Kahn's algorithm.
    """
    if not tasks:
        return True, None

    task_ids = {t['id'] for t in tasks if 'id' in t}
    if len(task_ids) != len(tasks):
        return False, "Duplicate node IDs detected in workflow tasks."

    forward_adj: Dict[str, List[str]] = {tid: [] for tid in task_ids}
    forward_in_degree: Dict[str, int] = {tid: 0 for tid in task_ids}

    for e in edges:
        from_id = e.get('from_node', e.get('from'))
        to_id = e.get('to_node', e.get('to'))
        if not from_id or not to_id:
            continue
        if from_id not in task_ids:
            return False, f"Edge references nonexistent source node: '{from_id}'"
        if to_id not in task_ids:
            return False, f"Edge references nonexistent target node: '{to_id}'"

        is_loop = e.get('is_loop', False)
        is_loop_bool = is_loop is True or str(is_loop).strip().lower() in ('true', '1')

        if is_loop_bool:
            # Validate max_loops
            max_loops = e.get('max_loops')
            try:
                max_loops_val = int(max_loops)
                if max_loops_val <= 0:
                    return False, f"Loop edge from '{from_id}' to '{to_id}' must specify max_loops > 0."
            except (TypeError, ValueError):
                return False, f"Loop edge from '{from_id}' to '{to_id}' must specify a valid integer max_loops > 0."

            # Validate fallback_node
            fallback_node = e.get('fallback_node')
            if not fallback_node:
                return False, f"Loop edge from '{from_id}' to '{to_id}' must specify a fallback_node."
            if fallback_node not in task_ids:
                return False, f"Loop edge from '{from_id}' to '{to_id}' references nonexistent fallback_node: '{fallback_node}'"
        else:
            forward_adj[from_id].append(to_id)
            forward_in_degree[to_id] += 1

    # Kahn's algorithm for forward DAG cycle detection
    queue = [tid for tid, deg in forward_in_degree.items() if deg == 0]
    visited_count = 0

    while queue:
        curr = queue.pop(0)
        visited_count += 1
        for nxt in forward_adj[curr]:
            forward_in_degree[nxt] -= 1
            if forward_in_degree[nxt] == 0:
                queue.append(nxt)

    if visited_count != len(task_ids):
        return False, "Cycle detected: Uncontrolled cycle detected in workflow graph! Workflows must be a Directed Acyclic Graph (DAG) or use bounded loops with 'is_loop: true'."

    return True, None


def validate_workflow_dag(tasks: List[Dict], edges: List[Dict]) -> Tuple[bool, Optional[str]]:
    """
    Pre-flight validation for workflow graphs.
    Delegates to validate_workflow_graph supporting both pure DAGs and bounded cyclical graphs.
    """
    return validate_workflow_graph(tasks, edges)
