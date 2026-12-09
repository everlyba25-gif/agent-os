from __future__ import annotations
import json
from typing import Dict, List, Any, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from .state import WorkflowStateContainer


def trim_context_text(text: str, max_chars: int = 12000) -> str:
    """Trim extremely large context to prevent LLM context window explosion and slow TTFT."""
    if not text or len(text) <= max_chars:
        return text
    head_len = int(max_chars * 0.7)
    tail_len = max_chars - head_len
    return (
        f"{text[:head_len]}\n\n"
        f"... [TRUNCATED {len(text) - max_chars:,} characters to conserve context budget] ...\n\n"
        f"{text[-tail_len:]}"
    )


def resolve_task_placeholders(
    task: Dict[str, Any],
    state_container: Optional[WorkflowStateContainer] = None
) -> Dict[str, Any]:
    """
    Resolves {{nodes.<node_id>.<path>}} and {{variables.<name>}} placeholders
    across task configuration fields before execution without syntax truncation.
    """
    if not state_container:
        return task

    resolved = dict(task)
    for key in ("prompt", "condition", "tool_input", "toolInput", "params", "items_source"):
        if key in resolved and resolved[key] is not None:
            resolved[key] = state_container.resolve_value(resolved[key])

    return resolved


def build_upstream_context(
    tid: str,
    adj_in: Dict[str, List[Dict[str, Any]]],
    node_results: Dict[str, Any],
    tasks_by_id: Dict[str, Dict[str, Any]],
    is_output_node: bool = False,
    state_container: Optional[WorkflowStateContainer] = None,
) -> str:
    """
    Injects the output of upstream nodes into the current node's context.
    For 'output' nodes, if immediate parents didn't provide substantial content
    (e.g., they are routers or brief signals), traverses upstream to include ancestor outputs.
    Preserves valid JSON formatting when outputs are structured objects.
    """
    incoming = adj_in.get(tid, [])
    if not incoming:
        return ""

    parts = []
    seen_parents = set()
    total_content_len = 0

    for inc in incoming:
        parent_id = inc['from']
        seen_parents.add(parent_id)
        parent_task = tasks_by_id.get(parent_id, {})
        parent_label = parent_task.get('label', parent_id)
        
        result = state_container.get_node_output(parent_id) if state_container else node_results.get(parent_id)
        if result is None:
            result = node_results.get(parent_id)

        if result is not None:
            if isinstance(result, (dict, list)):
                res_str = json.dumps(result, indent=2, ensure_ascii=False)
            else:
                res_str = str(result)

            max_ctx_chars = 20000 if is_output_node else 12000
            trimmed_result = trim_context_text(res_str, max_chars=max_ctx_chars)
            edge_label = inc.get('label', '')
            label_note = f" [via edge: {edge_label}]" if edge_label else ""
            parts.append(f"--- Output from '{parent_label}'{label_note} ---\n{trimmed_result}")
            total_content_len += len(res_str)

    # For output nodes or nodes immediately after a router: if direct parents produced little content (< 300 chars),
    # include earlier ancestor node outputs so downstream nodes don't lose context behind router YES/NO decisions.
    has_router_parent = any(
        tasks_by_id.get(inc['from'], {}).get('type') == 'router'
        for inc in incoming
    )
    if (is_output_node or has_router_parent) and total_content_len < 300:
        ancestor_parts = []
        for nid, ntask in tasks_by_id.items():
            if nid != tid and nid not in seen_parents and ntask.get('type') in ('agent', 'tool'):
                anc_res = state_container.get_node_output(nid) if state_container else node_results.get(nid)
                if anc_res is None:
                    anc_res = node_results.get(nid)

                if anc_res is not None:
                    if isinstance(anc_res, (dict, list)):
                        anc_str = json.dumps(anc_res, indent=2, ensure_ascii=False)
                    else:
                        anc_str = str(anc_res)

                    if len(anc_str.strip()) > 50:
                        anc_label = ntask.get('label', nid)
                        trimmed_anc = trim_context_text(anc_str)
                        ancestor_parts.append(f"--- [Ancestor Reference] Output from '{anc_label}' ---\n{trimmed_anc}")
        if ancestor_parts:
            parts = ancestor_parts + parts

    if not parts:
        return ""

    return "\n\n".join(parts)
