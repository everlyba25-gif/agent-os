"""Workflow node execution, router branching, cycle detection, and for-each fan-out."""

from __future__ import annotations

import concurrent.futures
import contextvars
import glob as _glob
import json
import os
import re
import threading
import uuid
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

from langchain_core.messages import SystemMessage
from langchain_core.prompts import ChatPromptTemplate

from src.agents.harness import HarnessConfig
from src.api.tools import AGENT_TOOLS
from src.utils.logging import get_logger

from .context import build_upstream_context
from .engine import SyncConcurrencyLimiter
from .prompts import get_tools_for_role
from .retry import execute_with_node_retry
from .router import call_fast_router_llm
from .state import WorkflowStateContainer

logger = get_logger(__name__)

_LIST_CONTAINER_KEYS = ("items", "data", "results", "records", "articles", "list")


def _extract_list_from_dict(data: Dict[str, Any]) -> Optional[List[Any]]:
    for key in _LIST_CONTAINER_KEYS:
        if isinstance(data.get(key), list):
            return list(data[key])
    return None


def evaluate_router_branches(
    selected_branch: Union[str, Dict[str, Any]],
    outgoing_edges: List[Dict[str, Any]],
    router_id: str = "node_router",
) -> Dict[Tuple[str, str], str]:
    """
    Evaluates outgoing edges of a router node against the selected branch decision.
    Supports switch-case categorical branching beyond binary YES/NO.
    """
    available_labels = [
        str(edge["label"]).strip().upper()
        for edge in outgoing_edges
        if edge.get("label") is not None and str(edge["label"]).strip()
    ]

    norm_sel = ""
    if isinstance(selected_branch, dict):
        cand = selected_branch.get("selected_branch") or selected_branch.get("decision") or selected_branch.get("branch")
        if cand is not None:
            norm_sel = str(cand).strip().upper()
    elif isinstance(selected_branch, str):
        text = re.sub(r"\s*```$", "", re.sub(r"^```(?:json)?\s*", "", selected_branch.strip())).strip()
        if "{" in text and "}" in text:
            try:
                if json_match := re.search(r"(\{.*\})", text, re.DOTALL):
                    parsed = json.loads(json_match.group(1))
                    if isinstance(parsed, dict):
                        cand = parsed.get("selected_branch") or parsed.get("decision") or parsed.get("branch")
                        if cand is not None:
                            norm_sel = str(cand).strip().upper()
            except (json.JSONDecodeError, TypeError, ValueError):
                pass

        if not norm_sel:
            if ":" in text:
                prefix = text.split(":", 1)[0].strip().upper()
                if prefix in available_labels or prefix in ("YES", "NO"):
                    norm_sel = prefix

            if not norm_sel:
                upper_text = text.upper()
                if upper_text in available_labels:
                    norm_sel = upper_text
                else:
                    for lbl in sorted(available_labels, key=len, reverse=True):
                        if re.search(r"\b" + re.escape(lbl) + r"\b", upper_text):
                            norm_sel = lbl
                            break

            if not norm_sel:
                m_dec = re.search(r"\b(YES|NO)\b", text.upper())
                norm_sel = m_dec.group(1) if m_dec else text.upper()
    elif selected_branch is not None:
        norm_sel = str(selected_branch).strip().upper()

    signals: Dict[Tuple[str, str], str] = {}
    for edge in outgoing_edges:
        to_id = edge.get("to") or edge.get("to_node")
        if not to_id:
            continue
        label = str(edge.get("label") or "").strip().upper()
        signals[(router_id, to_id)] = "RESULT" if (not label or label == norm_sel) else "SKIPPED"
    return signals


def resolve_agent_profile_for_node(task: dict) -> str:
    """Resolves the profile/identity for an execution node."""
    if task.get("assignee_id"):
        return str(task["assignee_id"])
    if task.get("assigned_agent"):
        return str(task["assigned_agent"])
    return f"dag_{task.get('type', 'agent')}"


def find_cycle_nodes(start_node: str, end_node: str, adj_out: Dict[str, list]) -> set[str]:
    """Finds all nodes on forward paths from start_node to end_node in the workflow graph."""
    reachable_from_start = set()
    queue = [start_node]
    while queue:
        curr = queue.pop(0)
        if curr not in reachable_from_start:
            reachable_from_start.add(curr)
            for out in adj_out.get(curr, []):
                if not out.get("is_loop") and out.get("to"):
                    queue.append(out["to"])

    adj_in_forward: Dict[str, list] = {}
    for u, outs in adj_out.items():
        for out in outs:
            if not out.get("is_loop") and out.get("to"):
                adj_in_forward.setdefault(out["to"], []).append(u)

    can_reach_end = set()
    queue = [end_node]
    while queue:
        curr = queue.pop(0)
        if curr not in can_reach_end:
            can_reach_end.add(curr)
            queue.extend(adj_in_forward.get(curr, []))

    return (reachable_from_start & can_reach_end) | {start_node, end_node}


def _resolve_item_placeholders(
    val: Any,
    item: Any,
    local_state: Optional[WorkflowStateContainer] = None,
    item_idx: Optional[int] = None,
) -> Any:
    """Resolves {{item}}, {{item.field}}, {{item_index}}, and local_state placeholders for a Sub-DAG task."""
    if not isinstance(val, str):
        return val

    item_str = json.dumps(item, ensure_ascii=False) if isinstance(item, (dict, list)) else str(item)
    out = val.replace("{{item}}", item_str).replace("{item}", item_str)
    if item_idx is not None:
        out = out.replace("{{item_index}}", str(item_idx)).replace("{item_index}", str(item_idx))

    if isinstance(item, dict):
        def _repl_field(m):
            cur: Any = item
            for part in m.group(1).strip().split("."):
                if isinstance(cur, dict) and part in cur:
                    cur = cur[part]
                else:
                    return m.group(0)
            return json.dumps(cur, ensure_ascii=False) if isinstance(cur, (dict, list)) else str(cur)

        out = re.sub(r"\{\{item\.([a-zA-Z0-9_.\-]+)\}\}", _repl_field, out)

    if local_state is not None:
        resolved = local_state.resolve_value(out)
        return json.dumps(resolved, ensure_ascii=False) if isinstance(resolved, (dict, list)) else resolved
    return out


def _toposort_subdag(
    tasks_by_id: Dict[str, Dict[str, Any]], sub_edges: List[Dict[str, Any]]
) -> Tuple[Dict[str, List[Dict[str, Any]]], Dict[str, List[Dict[str, Any]]], List[List[str]]]:
    adj_out: Dict[str, List[Dict[str, Any]]] = {tid: [] for tid in tasks_by_id}
    adj_in: Dict[str, List[Dict[str, Any]]] = {tid: [] for tid in tasks_by_id}
    in_degree: Dict[str, int] = {tid: 0 for tid in tasks_by_id}

    for ed in sub_edges:
        u, v = ed.get("from"), ed.get("to")
        if u in tasks_by_id and v in tasks_by_id:
            adj_out[u].append(ed)
            adj_in[v].append(ed)
            in_degree[v] += 1

    layers: List[List[str]] = []
    ready = [tid for tid, deg in in_degree.items() if deg == 0]
    visited = set()
    while ready:
        layers.append(list(ready))
        visited.update(ready)
        next_ready = []
        for u in ready:
            for ed in adj_out.get(u, []):
                v = ed["to"]
                in_degree[v] -= 1
                if in_degree[v] == 0 and v not in visited:
                    next_ready.append(v)
        ready = next_ready

    if len(visited) < len(tasks_by_id):
        layers.append([tid for tid in tasks_by_id if tid not in visited])

    return adj_out, adj_in, layers


def _resolve_subdag_tool_input(tool_name: str, raw_prompt: Any) -> Any:
    if isinstance(raw_prompt, str) and not raw_prompt.strip().startswith("{"):
        stripped = raw_prompt.strip()
        if tool_name == "run_skill":
            parts = stripped.split(" ", 2)
            return {
                "skill_name": parts[0] if len(parts) > 0 else "",
                "action": parts[1] if len(parts) > 1 else "",
                "action_args": parts[2] if len(parts) > 2 else "",
            }
        if tool_name == "read_file":
            return {"file_path": stripped}
        return raw_prompt
    if isinstance(raw_prompt, str) and raw_prompt.strip().startswith("{"):
        try:
            return json.loads(raw_prompt)
        except json.JSONDecodeError:
            return raw_prompt
    return raw_prompt


def _execute_subdag_for_item(
    item: Any,
    item_idx: int,
    total_items: int,
    parent_task: Dict[str, Any],
    crew_id: str,
    run_id: Optional[str] = None,
    parent_state: Optional[WorkflowStateContainer] = None,
    cancel_evt: Optional[threading.Event] = None,
    progress_cb: Optional[Any] = None,
) -> Any:
    """Executes an isolated Sub-DAG (sub_tasks + sub_edges) for a single for_each item."""
    if cancel_evt and cancel_evt.is_set():
        raise RuntimeError("Workflow execution was cancelled by user.")

    if skip_tpl := parent_task.get("skip_if_exists"):
        target_path = str(_resolve_item_placeholders(skip_tpl, item, parent_state, item_idx=item_idx)).strip()
        if target_path and os.path.isfile(target_path) and os.path.getsize(target_path) > 0:
            if progress_cb:
                progress_cb(item_idx, "cache", f"⏭️ Dùng cache: {os.path.basename(target_path)}")
            return {"status": "skipped_cached", "output": target_path, "item": item}

    sub_tasks = parent_task.get("sub_tasks") or []
    sub_edges = parent_task.get("sub_edges") or []
    if not sub_tasks:
        return item

    init_vars = parent_state.get_all_variables() if parent_state else {}
    local_state = WorkflowStateContainer(initial_state={"variables": init_vars, "nodes": {}})
    local_results: Dict[str, Any] = {}
    skipped_nodes: set = set()

    tasks_by_id = {t["id"]: t for t in sub_tasks if t.get("id")}
    adj_out, adj_in, layers = _toposort_subdag(tasks_by_id, sub_edges)

    def _run_sub_node(sub_id: str) -> Tuple[str, Any]:
        if cancel_evt and cancel_evt.is_set():
            raise RuntimeError("Workflow execution was cancelled by user.")
        if sub_id in skipped_nodes:
            return sub_id, None

        st = tasks_by_id[sub_id]
        st_type = st.get("type", "agent")
        st_label = st.get("label", sub_id)

        if progress_cb:
            progress_cb(item_idx, st_label, f"⏳ Đang chạy: {st_label}...")

        if callable(st.get("worker_func")):
            res = st["worker_func"](item, local_results, local_state)
            local_results[sub_id] = res
            local_state.set_node_output(sub_id, res)
            return sub_id, res

        upstream_ctx = build_upstream_context(
            sub_id, adj_in, local_results, tasks_by_id,
            is_output_node=(st_type == "output"),
            state_container=local_state,
        )

        if st_type == "tool" or st.get("toolName"):
            tool_name = st.get("toolName", "")
            tool_func = next((t for t in AGENT_TOOLS if t.name == tool_name), None)
            if not tool_func:
                raise RuntimeError(f"Sub-DAG tool '{tool_name}' not found in AGENT_TOOLS.")
            raw_prompt = _resolve_item_placeholders(st.get("prompt", ""), item, local_state, item_idx=item_idx)
            res = tool_func.invoke(_resolve_subdag_tool_input(tool_name, raw_prompt))
            local_results[sub_id] = res
            local_state.set_node_output(sub_id, res)
            return sub_id, res

        if st_type == "router":
            from src.api.llm import get_llm

            cond_part = _resolve_item_placeholders(st.get("condition") or "", item, local_state, item_idx=item_idx).strip()
            prompt_part = _resolve_item_placeholders(st.get("prompt") or "", item, local_state, item_idx=item_idx).strip()
            if cond_part and prompt_part and cond_part != prompt_part:
                cond = f"{cond_part}\n\n{prompt_part}"
            else:
                cond = cond_part or prompt_part
            router_res = call_fast_router_llm(get_llm(0), cond, upstream_ctx, st_label)
            decision = router_res.get("decision", "NO")
            for ed in adj_out.get(sub_id, []):
                lbl = (ed.get("label") or "").strip().upper()
                if lbl and lbl != decision:
                    skipped_nodes.add(ed["to"])
            out_str = f"{decision}: {router_res.get('reason', '')}"
            local_results[sub_id] = out_str
            local_state.set_node_output(sub_id, out_str)
            return sub_id, out_str

        from src.agents.runner import execute_runner_with_fallbacks

        node_prof = resolve_agent_profile_for_node(st)
        dag_config = HarnessConfig(
            surface=node_prof,
            tools=get_tools_for_role(st_type, subfolder=crew_id),
            max_iterations=int(st.get("max_iterations") or 6),
            max_execution_time=int(st.get("max_execution_time") or 120),
        )
        prompt_text = _resolve_item_placeholders(st.get("prompt", ""), item, local_state, item_idx=item_idx)
        if upstream_ctx:
            prompt_text = f"{prompt_text}\n\n{upstream_ctx}"

        prompt_tpl = ChatPromptTemplate.from_messages([
            SystemMessage(content=f"You are a Sub-DAG worker processing item {item_idx + 1}/{total_items}."),
            ("human", "{input}"),
            ("placeholder", "{agent_scratchpad}"),
        ])
        res = execute_runner_with_fallbacks(
            prompt=prompt_tpl,
            config=dag_config,
            input_text=prompt_text,
            chat_history=[],
            callbacks=[],
            session_id=f"subdag_{crew_id}_{sub_id}_{uuid.uuid4().hex[:6]}",
            profile_name=node_prof,
            is_async=False,
        )
        out_val = res.get("output", "")
        local_results[sub_id] = out_val
        local_state.set_node_output(sub_id, out_val)
        return sub_id, out_val

    for layer in layers:
        if cancel_evt and cancel_evt.is_set():
            raise RuntimeError("Workflow execution was cancelled by user.")
        if len(layer) == 1:
            _run_sub_node(layer[0])
        else:
            with concurrent.futures.ThreadPoolExecutor(max_workers=len(layer)) as sub_exec:
                futs = [sub_exec.submit(contextvars.copy_context().run, _run_sub_node, sid) for sid in layer]
                for f in concurrent.futures.as_completed(futs):
                    f.result()

    sink_ids = [sid for sid in tasks_by_id if not adj_out.get(sid) and sid not in skipped_nodes]
    if len(sink_ids) == 1:
        return local_results.get(sink_ids[0])
    return {sid: local_results.get(sid) for sid in sink_ids}


def execute_for_each_fanout(
    items: Any,
    worker_func: Any,
    max_concurrency: int = 5,
    return_exceptions: bool = True,
    rate_limit_rpm: Optional[int] = None,
    rate_limit_tpm: Optional[int] = None,
    min_concurrency: int = 1,
    limiter_name: str = "for_each",
    item_max_retries: int = 0,
    item_backoff_factor: float = 2.0,
    on_item_retry: Optional[Callable[[int, int, Exception], None]] = None,
) -> list:
    """
    Executes worker_func concurrently over items with rate limiting and adaptive concurrency.
    
    Args:
        items: Items to process
        worker_func: Function to call for each item (can be sync or async)
        max_concurrency: Maximum concurrent workers (hard ceiling)
        return_exceptions: If True, exceptions are returned as error dicts; if False, they propagate
        rate_limit_rpm: Requests per minute limit (optional, for LLM API rate limiting)
        rate_limit_tpm: Tokens per minute limit (optional, for LLM API rate limiting)
        min_concurrency: Minimum concurrency floor
        limiter_name: Name for logging/metrics
        item_max_retries: Per-item retry limit on transient exceptions
        item_backoff_factor: Exponential backoff factor for per-item retries
        on_item_retry: Optional callback `(item_idx, attempt, exc)` triggered before backoff sleep
    
    Returns:
        List of results in same order as input items
    """
    if items is None:
        return []
    if isinstance(items, (list, tuple, set)):
        items_list = list(items)
    else:
        try:
            items_list = list(items)
        except TypeError:
            items_list = [items]

    if not items_list:
        return []

    # Create sync concurrency limiter with rate limiting
    limiter = SyncConcurrencyLimiter(
        max_concurrent=max_concurrency,
        rpm=rate_limit_rpm or 60,
        tpm=rate_limit_tpm or 100_000,
        min_concurrent=min_concurrency,
        name=limiter_name,
    )

    retries_cfg = max(0, int(item_max_retries or 0))
    backoff_cfg = float(item_backoff_factor or 2.0)

    def _safe_worker(idx: int, item: Any) -> Tuple[int, Any]:
        # Acquire concurrency + rate limit tokens
        limiter.acquire()
        try:
            if retries_cfg > 0:
                def _retry_cb(attempt: int, _delay: float, exc: Exception) -> None:
                    if on_item_retry:
                        try:
                            on_item_retry(idx, attempt, exc)
                        except Exception:
                            pass

                result = execute_with_node_retry(
                    lambda: worker_func(item),
                    max_retries=retries_cfg,
                    backoff=backoff_cfg,
                    on_retry=_retry_cb if on_item_retry else None,
                )
            else:
                result = worker_func(item)
            limiter.release(success=True)
            return idx, result
        except Exception as exc:
            error_type = type(exc).__name__
            limiter.release(success=False, error_type=error_type)
            logger.error(f"[ForEach] Worker failed for item at index {idx} ({item}): {exc}", exc_info=True)
            if return_exceptions:
                return idx, {"status": "error", "error": str(exc), "item": item}
            raise

    results: List[Any] = [None] * len(items_list)
    workers_count = min(max(1, int(max_concurrency or 5)), len(items_list))
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers_count) as executor:
        futures = [executor.submit(contextvars.copy_context().run, _safe_worker, i, it) for i, it in enumerate(items_list)]
        for fut in concurrent.futures.as_completed(futures):
            try:
                idx, val = fut.result()
                results[idx] = val
            except Exception as exc:
                if not return_exceptions:
                    raise
                logger.error(f"[ForEach] Unexpected thread error: {exc}")

    return results


def _parse_json_items_from_str(s_val: str) -> Optional[List[Any]]:
    clean_s = s_val
    if s_val.startswith("```"):
        clean_s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s_val, flags=re.DOTALL).strip()
    elif not ((s_val.startswith("[") and s_val.endswith("]")) or (s_val.startswith("{") and s_val.endswith("}"))):
        return None

    try:
        parsed = json.loads(clean_s)
        if isinstance(parsed, list):
            return parsed
        if isinstance(parsed, dict):
            return _extract_list_from_dict(parsed)
    except (json.JSONDecodeError, TypeError):
        pass
    return None


def _resolve_glob_items(
    pattern: str,
    run_workspace_dir: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Expand a workspace-relative glob pattern into sorted file metadata dicts."""
    clean_pat = str(pattern or "").strip()
    if not clean_pat:
        return []

    base_dir = os.path.realpath(run_workspace_dir) if run_workspace_dir else os.path.realpath(os.getcwd())
    search_pat = clean_pat if os.path.isabs(clean_pat) else os.path.join(base_dir, clean_pat)

    matched: List[Dict[str, Any]] = []
    for cand in sorted(_glob.glob(search_pat, recursive=True)):
        real_c = os.path.realpath(cand)
        if not (real_c == base_dir or real_c.startswith(base_dir + os.sep)):
            logger.warning(f"[ForEach] Skipping glob match outside workspace boundary: {cand}")
            continue
        if not os.path.isfile(real_c):
            continue
        fname = os.path.basename(real_c)
        matched.append({
            "path": real_c,
            "rel_path": os.path.relpath(real_c, base_dir),
            "name": fname,
            "stem": os.path.splitext(fname)[0],
            "size": os.path.getsize(real_c),
        })
    return matched


def extract_for_each_items(
    task: Dict[str, Any],
    state_container: Optional[WorkflowStateContainer] = None,
    upstream_ctx: str = "",
    node_results: Optional[Dict[str, Any]] = None,
    adj_in: Optional[Dict[str, Any]] = None,
    run_workspace_dir: Optional[str] = None,
) -> List[Any]:
    """Extracts a list of items to iterate over for a 'for_each' node."""
    raw_source = task.get("items_source")
    if raw_source is None:
        raw_source = task.get("items")
    if raw_source is None:
        raw_source = task.get("prompt")

    items_mode = str(task.get("items_mode") or "").strip().lower()
    if isinstance(raw_source, str):
        s_glob = raw_source.strip()
        if items_mode == "glob" or s_glob.lower().startswith("glob:"):
            glob_pat = s_glob[5:].strip() if s_glob.lower().startswith("glob:") else s_glob
            if state_container and "{{" in glob_pat:
                resolved_pat = state_container.resolve_value(glob_pat)
                if resolved_pat is not None:
                    glob_pat = str(resolved_pat)
            return _resolve_glob_items(glob_pat, run_workspace_dir=run_workspace_dir)

    if isinstance(raw_source, str) and state_container:
        s_clean = raw_source.strip()
        if "{{" in s_clean:
            resolved = state_container.resolve_value(s_clean)
            if resolved is not None and resolved != s_clean:
                raw_source = resolved
        elif s_clean.startswith(("nodes.", "variables.", "vars.")):
            resolved = state_container.resolve_json_path(s_clean)
            if resolved is not None:
                raw_source = resolved
        elif hasattr(state_container, "get_node_output"):
            p_out = state_container.get_node_output(s_clean)
            if p_out is not None:
                raw_source = p_out

    if isinstance(raw_source, (list, tuple, set)):
        return list(raw_source)
    if isinstance(raw_source, dict):
        extracted = _extract_list_from_dict(raw_source)
        return extracted if extracted is not None else list(raw_source.values())

    if isinstance(raw_source, str):
        s_val = raw_source.strip()
        if s_val.startswith("STDOUT:"):
            s_val = s_val[len("STDOUT:") :].strip()
        s_val = re.sub(r"\n?Exit Code:\s*-?\d+\s*$", "", s_val).strip()

        if parsed_items := _parse_json_items_from_str(s_val):
            return parsed_items

        lines = [line.strip() for line in s_val.splitlines() if line.strip()]
        if len(lines) > 1:
            return lines
        if len(lines) == 1 and not lines[0].startswith(("{", "[")) and (task.get("items_source") or task.get("items")):
            return lines

    if adj_in and task.get("id"):
        for inc in adj_in.get(task["id"], []):
            p_id = inc.get("from")
            if not p_id:
                continue
            if state_container:
                p_out = state_container.get_node_output(p_id)
                if isinstance(p_out, list):
                    return list(p_out)
                if isinstance(p_out, dict):
                    if extracted := _extract_list_from_dict(p_out):
                        return extracted
            if node_results and p_id in node_results:
                p_raw = str(node_results[p_id]).strip()
                if p_raw.startswith("[") and p_raw.endswith("]"):
                    try:
                        p_parsed = json.loads(p_raw)
                        if isinstance(p_parsed, list):
                            return p_parsed
                    except (json.JSONDecodeError, TypeError):
                        pass

    return []
