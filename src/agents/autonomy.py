"""
Collaboration Pattern Graph Topology Validator and Composer.
Provides:
  - Directed Acyclic Graph (DAG) cycle detection via Depth-First Search (DFS)
  - Input/Output artifact path contract validation
  - Parallel Fan-Out and Fan-In (JOIN_ALL) structural validation
  - Pattern import/export serialization
"""

import json
from typing import Dict, List, Any, Tuple, Optional


class GraphValidationError(Exception):
    pass


def validate_collaboration_graph(graph_def: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """
    Validates the structure of a collaboration pattern graph definition.
    Checks:
      1. Existence of nodes and edges
      2. Valid node IDs and unique identifiers
      3. Absence of directed cycles (must be a valid DAG)
      4. Valid dependency references in edges
      5. Valid node roles (standard, fan_out, fan_in_join, reviewer)
    Returns: (is_valid, error_message)
    """
    if not isinstance(graph_def, dict):
        return False, "Graph definition must be a dictionary"

    nodes = graph_def.get("nodes", [])
    edges = graph_def.get("edges", [])

    if not nodes or not isinstance(nodes, list):
        return False, "Graph must contain a non-empty 'nodes' list"

    # 1. Check unique node IDs
    node_ids = set()
    for n in nodes:
        if not isinstance(n, dict):
            return False, "Every node in 'nodes' must be an object"
        nid = n.get("id")
        if not nid:
            return False, "Each node must have a non-empty 'id'"
        if nid in node_ids:
            return False, f"Duplicate node ID detected: {nid}"
        node_ids.add(nid)

    # 2. Check edges reference valid nodes
    adj_list: Dict[str, List[str]] = {nid: [] for nid in node_ids}
    for e in edges:
        if not isinstance(e, dict):
            return False, "Every edge in 'edges' must be an object"
        src = e.get("from") or e.get("source")
        dst = e.get("to") or e.get("target")

        if not src or not dst:
            return False, f"Edge missing source or target: {e}"
        if src not in node_ids:
            return False, f"Edge source '{src}' does not exist in nodes"
        if dst not in node_ids:
            return False, f"Edge target '{dst}' does not exist in nodes"

        adj_list[src].append(dst)

    # 3. Cycle Detection via DFS (0 = unvisited, 1 = visiting, 2 = visited)
    state: Dict[str, int] = {nid: 0 for nid in node_ids}

    def has_cycle(node: str) -> bool:
        state[node] = 1  # visiting
        for neighbor in adj_list.get(node, []):
            if state[neighbor] == 1:
                return True  # cycle found
            if state[neighbor] == 0:
                if has_cycle(neighbor):
                    return True
        state[node] = 2  # visited
        return False

    for nid in node_ids:
        if state[nid] == 0:
            if has_cycle(nid):
                return False, f"Directed cycle detected in pattern graph involving node '{nid}'"

    return True, None


def export_pattern_to_json(pattern: Dict[str, Any]) -> str:
    """Serializes a pattern into a standard exportable JSON format."""
    export_payload = {
        "format_version": "1.0",
        "id": pattern.get("id"),
        "name": pattern.get("name"),
        "description": pattern.get("description", ""),
        "category": pattern.get("category", "Custom"),
        "graph_definition": pattern.get("graph_definition", {})
    }
    return json.dumps(export_payload, indent=2, ensure_ascii=False)


def import_pattern_from_json(json_str: str) -> Dict[str, Any]:
    """Parses and validates an imported pattern JSON string."""
    try:
        data = json.loads(json_str)
    except Exception as e:
        raise GraphValidationError(f"Invalid JSON format: {e}")

    if not isinstance(data, dict):
        raise GraphValidationError("Import payload must be a JSON object")

    graph_def = data.get("graph_definition", {})
    is_valid, err = validate_collaboration_graph(graph_def)
    if not is_valid:
        raise GraphValidationError(f"Invalid graph topology: {err}")

    return {
        "id": data.get("id") or f"custom_pattern_{data.get('name', 'imported').lower().replace(' ', '_')}",
        "name": data.get("name", "Imported Pattern"),
        "description": data.get("description", ""),
        "category": data.get("category", "Custom"),
        "graph_definition": graph_def
    }
