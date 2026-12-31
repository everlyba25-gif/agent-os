"""Helper functions and callback handlers extracted from dag_scheduler.py."""

from __future__ import annotations

import json
import os
import re
import shutil
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import SystemMessage
from langchain_core.prompts import ChatPromptTemplate

from src.agents.harness import HarnessConfig, cleanup_circular_symlinks
from src.api.workflow_sse import workflow_broadcaster
from src.memory.db import memory_db
from src.utils.logging import get_logger
from src.utils.path_utils import normalize_file_path_variables

from .artifact_handoff import prune_old_run_workspaces
from .node_runner import evaluate_router_branches, find_cycle_nodes, resolve_agent_profile_for_node
from .prompts import get_system_prompt_for_type, get_tools_for_role, parse_tool_arguments_with_llm
from .state import WorkflowStateContainer

logger = get_logger(__name__)


def publish_sse_safe(run_id: str, event: str, data: Dict[str, Any]) -> None:
    """Publishes a workflow SSE event without letting broadcast errors interrupt execution."""
    try:
        workflow_broadcaster.publish_sync(run_id, event, data)
    except Exception as sse_err:
        logger.debug(f"[SSE] {event} publish error: {sse_err}")


def prepare_dag_run_workspace(
    crew_id: str,
    run_id: Optional[str],
    is_resume: bool,
    tasks: List[Dict[str, Any]],
) -> Tuple[str, str, str, str, str, str, str]:
    """Initializes run-scoped temp directory, `latest` symlink, retention pruning, and task sys_vars."""
    clean_workflow_id = str(crew_id).replace("workflows_", "").replace("workflow_", "").replace("workflow-", "")
    if not run_id:
        run_id = str(uuid.uuid4())

    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    wf_base_dir = os.path.join(project_root, "temp", "workflows", f"workflow_{clean_workflow_id}")
    runs_dir = os.path.join(wf_base_dir, "runs")

    run_folder_name = None
    if is_resume and os.path.isdir(runs_dir):
        for d in sorted(os.listdir(runs_dir), reverse=True):
            if d.endswith(f"_{run_id[:6]}") or f"_{run_id[:6]}" in d:
                run_folder_name = d
                break

    if not run_folder_name:
        run_folder_name = f"{time.strftime('%Y%m%d_%H%M%S')}_{run_id[:6]}"

    workflow_subfolder = f"workflows/workflow_{clean_workflow_id}/runs/{run_folder_name}"
    cleanup_circular_symlinks(project_root)

    target_temp_dir = os.path.join(project_root, "temp", workflow_subfolder)
    os.makedirs(target_temp_dir, exist_ok=True)

    latest_symlink = os.path.join(wf_base_dir, "latest")
    try:
        if os.path.islink(latest_symlink) or os.path.exists(latest_symlink):
            os.remove(latest_symlink)
        os.symlink(os.path.join("runs", run_folder_name), latest_symlink)
    except Exception as _e:
        logger.warning(f"[Harness] Could not update 'latest' symlink: {_e}")

    try:
        prune_old_run_workspaces(runs_dir, current_folder=run_folder_name)
    except Exception as _e:
        logger.warning(f"[Harness] Auto-retention cleanup warning: {_e}")

    sys_vars = {"run_id": run_id[:8], "crew_id": crew_id, "workflow_id": clean_workflow_id}
    for t in tasks:
        for field in ("prompt", "condition"):
            if isinstance(t.get(field), str):
                t[field] = normalize_file_path_variables(t[field], sys_vars)
        if t.get("type", "agent") == "agent" and isinstance(t.get("prompt"), str):
            _stage_local_input_files(t, project_root, target_temp_dir)

    return clean_workflow_id, run_id, workflow_subfolder, target_temp_dir, wf_base_dir, runs_dir, project_root


def _stage_local_input_files(task: Dict[str, Any], project_root: str, target_temp_dir: str) -> None:
    """Copy local input files referenced in an agent task prompt into target_temp_dir so sandboxed tools can access them."""
    import re
    prompt = task.get("prompt", "")
    # Match quoted or backticked or whitespace-delimited paths pointing to existing files in project_root
    candidates = re.findall(r"(?:`([^`\n]+)`|\"([^\"\n]+)\"|'([^'\n]+)')", prompt)
    flat = [c for grp in candidates for c in grp if c]
    for raw_path in flat:
        if raw_path.startswith(("http://", "https://")) or " " in raw_path:
            continue
        abs_src = raw_path if os.path.isabs(raw_path) else os.path.abspath(os.path.join(project_root, raw_path))
        if not os.path.isfile(abs_src):
            continue
        if not abs_src.startswith(project_root + os.sep):
            continue
        if abs_src.startswith(target_temp_dir + os.sep):
            continue
        staged_name = os.path.basename(abs_src)
        staged_path = os.path.join(target_temp_dir, staged_name)
        try:
            if not os.path.exists(staged_path):
                shutil.copy2(abs_src, staged_path)
            task["prompt"] = task["prompt"].replace(raw_path, staged_name)
            logger.info(f"[Harness] Staged local input '{raw_path}' -> '{staged_name}' in run workspace")
        except Exception as exc:
            logger.warning(f"[Harness] Could not stage local input '{raw_path}': {exc}")


def build_dag_adjacency(
    tasks: List[Dict[str, Any]],
    edges: List[Dict[str, Any]],
) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, list], Dict[str, list], set]:
    """Builds task lookup, outgoing/incoming adjacency lists, and fallback node set."""
    tasks_by_id = {t["id"]: t for t in tasks}
    adj_out: Dict[str, list] = {t["id"]: [] for t in tasks}
    adj_in: Dict[str, list] = {t["id"]: [] for t in tasks}
    fallback_nodes: set = set()

    for e in edges:
        from_id = e.get("from_node", e.get("from"))
        to_id = e.get("to_node", e.get("to"))
        is_loop = bool(e.get("is_loop", False) is True or str(e.get("is_loop", "")).strip().lower() in ("true", "1"))
        max_loops = int(e.get("max_loops", 3) or 3)
        fallback_node = e.get("fallback_node")

        if is_loop and fallback_node:
            fallback_nodes.add(fallback_node)

        if from_id in adj_out and to_id in adj_in:
            entry = {
                "to": to_id,
                "from": from_id,
                "label": e.get("label", ""),
                "is_loop": is_loop,
                "max_loops": max_loops,
                "fallback_node": fallback_node,
            }
            adj_out[from_id].append(entry)
            adj_in[to_id].append(entry)

    return tasks_by_id, adj_out, adj_in, fallback_nodes


def restore_or_reset_dag_state(
    crew_id: str,
    run_id: str,
    is_resume: bool,
    tasks: List[Dict[str, Any]],
    tasks_by_id: Dict[str, Dict[str, Any]],
    adj_out: Dict[str, list],
    state_container: WorkflowStateContainer,
    node_status: Dict[str, str],
    node_results: Dict[str, str],
    edge_signals: Dict[tuple, str],
) -> WorkflowStateContainer:
    """Restores checkpoint + prior results on resume, or resets node statuses to 'idle' for fresh runs."""
    if not is_resume:
        try:
            initial_node_updates = [(t["id"], "idle", None) for t in tasks]
            memory_db.batch_update_workflow_node_status(crew_id, initial_node_updates, run_id=run_id)
        except Exception as _reset_err:
            logger.warning(f"[Harness] Could not reset initial node states in DB: {_reset_err}")
        return state_container

    try:
        from .daemon import get_latest_checkpoint

        chk = get_latest_checkpoint(run_id, crew_id=crew_id)
        if chk:
            if chk.get("state"):
                state_container = WorkflowStateContainer.from_dict(chk["state"])
            if chk.get("node_results"):
                node_results.update(chk["node_results"])
            logger.info(f"[Harness] Restored checkpoint for run {run_id}: node={chk.get('node_id')}")
    except Exception as _chk_err:
        logger.warning(f"[Harness] Could not restore from checkpoint: {_chk_err}")

    try:
        existing_rows = memory_db.get_workflow_results(crew_id, run_id=run_id)
        done_or_skipped = set()
        for r in existing_rows:
            nid = r.get("node_id")
            st = r.get("status")
            res = r.get("result")
            if nid in node_status and st in ("done", "skipped"):
                done_or_skipped.add(nid)
                node_status[nid] = st
                if res is not None:
                    node_results[nid] = str(res)
                    state_container.set_node_output(nid, res)
                t_type = tasks_by_id.get(nid, {}).get("type", "agent")
                if st == "skipped":
                    for out in adj_out.get(nid, []):
                        edge_signals[(nid, out["to"])] = "SKIPPED"
                elif t_type == "router":
                    edge_signals.update(
                        evaluate_router_branches(
                            selected_branch=str(res or ""),
                            outgoing_edges=adj_out.get(nid, []),
                            router_id=nid,
                        )
                    )
                else:
                    for out in adj_out.get(nid, []):
                        edge_signals[(nid, out["to"])] = "RESULT"
        # Prune stale checkpoint outputs for nodes that were reset to idle/non-terminal
        for nid in list(node_status.keys()):
            if nid not in done_or_skipped:
                node_results.pop(nid, None)
                state_container.set_node_output(nid, None)
        logger.info(
            f"[Harness] Resumed run {run_id}: pre-populated {sum(1 for s in node_status.values() if s in ('done', 'skipped'))} completed nodes"
        )
    except Exception as _load_err:
        logger.warning(f"[Harness] Could not load prior node results during resume: {_load_err}")

    return state_container


def resolve_tool_invoke_input(
    tool_name: str,
    resolved_task: Dict[str, Any],
    adj_in: Dict[str, list],
    tid: str,
    state_container: WorkflowStateContainer,
    node_results: Dict[str, str],
    upstream_ctx: str,
    artifacts_data: List[Dict[str, Any]],
    tool_func: Any,
) -> Any:
    """Normalizes raw prompt/upstream output into the structured input expected by `tool_func`."""
    explicit_input = resolved_task.get("tool_input") or resolved_task.get("toolInput") or resolved_task.get("params")
    if isinstance(explicit_input, dict):
        return explicit_input
    if isinstance(explicit_input, str) and explicit_input.strip().startswith("{"):
        try:
            return json.loads(explicit_input)
        except Exception:
            pass

    raw_tool_input = resolved_task.get("prompt", "")
    if isinstance(raw_tool_input, (dict, list)):
        tool_input: Any = raw_tool_input
    elif isinstance(raw_tool_input, str):
        tool_input = raw_tool_input.strip()
    else:
        tool_input = str(raw_tool_input) if raw_tool_input is not None else ""

    if not tool_input and tool_input != 0 and tool_input != []:
        incoming = adj_in.get(tid, [])
        if len(incoming) == 1:
            parent_id = incoming[0]["from"]
            parent_out = state_container.get_node_output(parent_id)
            tool_input = parent_out if parent_out is not None else str(node_results.get(parent_id, "")).strip()
        else:
            tool_input = upstream_ctx.strip()

    if isinstance(tool_input, dict):
        return tool_input

    if isinstance(tool_input, str):
        stripped = tool_input.strip()
        if tool_name == "read_file" and not stripped and artifacts_data:
            first_art = artifacts_data[0].get("resolved_path") or artifacts_data[0].get("path")
            return {"file_path": first_art}
        if tool_name == "run_skill" and not stripped.startswith("{"):
            parts = stripped.split(" ", 2)
            return {
                "skill_name": parts[0] if len(parts) > 0 else "",
                "action": parts[1] if len(parts) > 1 else "",
                "action_args": parts[2] if len(parts) > 2 else "",
            }
        if tool_name == "read_file" and not stripped.startswith("{"):
            if " " in stripped:
                m_path = re.search(r"([a-zA-Z0-9_./-]+\.[a-zA-Z0-9]{1,8})", stripped)
                if m_path:
                    return {"file_path": m_path.group(1)}
            return {"file_path": stripped}
        if tool_name == "web_search" and not stripped.startswith("{"):
            return {"query": stripped}
        if stripped.startswith("{"):
            try:
                return json.loads(tool_input)
            except Exception:
                pass

    invoke_input = tool_input
    if isinstance(invoke_input, str) and not invoke_input.strip().startswith("{"):
        from langchain_core.utils.function_calling import convert_to_openai_tool

        tool_schema = convert_to_openai_tool(tool_func)
        parameters = tool_schema.get("function", {}).get("parameters", {})
        properties = parameters.get("properties", {})
        required = parameters.get("required", [])
        if len(properties) > 1 or len(required) > 1:
            from src.api.llm import get_llm

            llm_parse_source = (
                f"Instruction:\n{tool_input}\n\nUpstream Context:\n{upstream_ctx[:12000]}"
                if upstream_ctx and upstream_ctx.strip()
                else tool_input
            )
            parsed_args = parse_tool_arguments_with_llm(get_llm(0), tool_name, parameters, llm_parse_source)
            if parsed_args:
                invoke_input = parsed_args

    return invoke_input


def build_agent_prompt_and_config(
    crew_id: str,
    tid: str,
    t_type: str,
    task: Dict[str, Any],
    resolved_task: Dict[str, Any],
    artifact_prompt_block: str,
    upstream_ctx: str,
) -> Tuple[str, ChatPromptTemplate, HarnessConfig, str]:
    """Resolves employee/role prompt, tools, HarnessConfig, and formatted prompt text for agent/output nodes."""
    node_prof = resolve_agent_profile_for_node(task)
    emp_record = None
    try:
        from src.agents.employee_manager import employee_manager

        if task.get("assignee_id"):
            emp_record = employee_manager.get_employee(str(task["assignee_id"]))
        elif task.get("assigned_agent") and not str(task.get("assigned_agent")).startswith("dag_"):
            emp_record = employee_manager.get_employee(str(task["assigned_agent"]))
    except Exception as e_emp:
        logger.warning(f"[Harness] Could not load employee record for {node_prof}: {e_emp}")

    has_output_art = bool(task.get("output_artifact") or task.get("output_artifact_path"))
    if emp_record:
        from src.agents.employee_manager import employee_manager

        sys_prompt = employee_manager.build_system_prompt(
            emp_record,
            task_context={"project_name": crew_id, "task_id": tid, "task_title": task.get("label", tid)},
        )
        scoped_tools = employee_manager.resolve_tools_for_employee(emp_record, subfolder_context=crew_id)
        if t_type == 'output' and has_output_art:
            scoped_tools = [t for t in scoped_tools if getattr(t, "name", "") != "write_file"]
    else:
        sys_prompt = get_system_prompt_for_type(t_type, task.get("label", tid), crew_id=crew_id)
        scoped_tools = get_tools_for_role(t_type, subfolder=crew_id, has_output_artifact=has_output_art)

    context_block = ""
    if artifact_prompt_block:
        safe_art = str(artifact_prompt_block).replace("{", "{{").replace("}", "}}")
        context_block = f"\n\n{safe_art}"
        if upstream_ctx:
            safe_ctx = str(upstream_ctx).replace("{", "{{").replace("}", "}}")
            context_block += f"\n\n=== Upstream Node Logs (Supplemental) ===\n{safe_ctx}\n=== End Upstream Logs ==="
    elif upstream_ctx:
        safe_ctx = str(upstream_ctx).replace("{", "{{").replace("}", "}}")
        context_block = f"\n\n=== Upstream Node Outputs (use these as your primary inputs) ===\n{safe_ctx}\n=== End Upstream Outputs ==="

    raw_prompt_text = resolved_task.get("prompt", "")
    prompt_text = (
        json.dumps(raw_prompt_text, indent=2, ensure_ascii=False)
        if isinstance(raw_prompt_text, (dict, list))
        else str(raw_prompt_text)
    )

    prompt_tpl = ChatPromptTemplate.from_messages([
        SystemMessage(content=sys_prompt + context_block),
        ("human", "{input}"),
        ("placeholder", "{agent_scratchpad}"),
    ])
    default_max_iter = int(emp_record.get("max_iterations", 12)) if (emp_record and emp_record.get("max_iterations")) else 12
    node_max_iter = int(task.get("max_iterations") or default_max_iter)
    node_timeout = int(task.get("timeoutSeconds") or 240)
    dag_config = HarnessConfig(
        surface=node_prof,
        tools=scoped_tools,
        max_iterations=node_max_iter,
        max_execution_time=node_timeout,
    )
    return node_prof, prompt_tpl, dag_config, prompt_text


class LiveMonitoringCallbackHandler(BaseCallbackHandler):
    """Streams tool start/end and token events via SSE and persists intermediate steps."""

    def __init__(self, crew_id: str, tid: str, t_type: str, db: Any, run_id: str):
        self.crew_id = crew_id
        self.tid = tid
        self.t_type = t_type
        self.db = db
        self.run_id = run_id
        self.steps: List[Dict[str, Any]] = []

    def on_tool_start(self, serialized: dict, input_str: str, **kwargs) -> None:
        tool_name = serialized.get("name", "unknown")
        self.steps.append({
            "tool": str(tool_name),
            "input": str(input_str)[:500],
            "output": "⏳ Đang chạy...",
        })
        publish_sse_safe(
            self.run_id,
            "tool_start",
            {"node_id": self.tid, "tool": str(tool_name), "input": str(input_str)[:500]},
        )
        self._update_db()

    def on_tool_end(self, output: str, **kwargs) -> None:
        tool_name = self.steps[-1].get("tool", "unknown") if self.steps else "unknown"
        publish_sse_safe(
            self.run_id,
            "tool_end",
            {"node_id": self.tid, "tool": str(tool_name), "output": str(output)[:500]},
        )
        if self.steps:
            self.steps[-1]["output"] = str(output)[:500]
            self._update_db()

    def on_llm_new_token(self, token: str, **kwargs) -> None:
        publish_sse_safe(self.run_id, "node_token", {"node_id": self.tid, "token": token})

    def _update_db(self) -> None:
        try:
            self.db.update_workflow_node_status(
                self.crew_id,
                self.tid,
                "running",
                None,
                node_type=self.t_type,
                steps=json.dumps(self.steps, ensure_ascii=False),
                run_id=self.run_id,
            )
        except Exception as e:
            logger.error(f"[Callback] Failed to update steps in DB: {e}")


def handle_loop_edges_and_breaker(
    crew_id: str,
    run_id: str,
    tid: str,
    output_val: Any,
    adj_out: Dict[str, list],
    tasks_by_id: Dict[str, Dict[str, Any]],
    edge_signals: Dict[tuple, Optional[str]],
    node_status: Dict[str, str],
    node_results: Dict[str, str],
    state_container: WorkflowStateContainer,
    loop_counters: Dict[Tuple[str, str], int],
    fallback_activated: set,
) -> None:
    """Processes bounded feedback loop edges or trips the loop breaker to `fallback_node` (must be called under lock)."""
    for out in adj_out.get(tid, []):
        if not out.get("is_loop"):
            continue
        out_tid = out["to"]
        if edge_signals.get((tid, out_tid)) != "RESULT":
            continue

        loop_pair = (tid, out_tid)
        loop_count = loop_counters.get(loop_pair, 0) + 1
        loop_counters[loop_pair] = loop_count
        max_loops = int(out.get("max_loops", 3) or 3)
        fallback_node = out.get("fallback_node")

        if loop_count <= max_loops:
            logger.info(
                f"[Harness] Bounded feedback loop triggered: '{tid}' -> '{out_tid}' (cycle {loop_count}/{max_loops})"
            )
            cycle_nodes = find_cycle_nodes(out_tid, tid, adj_out)
            target_task = tasks_by_id.get(out_tid, {})
            if target_task.get("type") not in ("tool", "router"):
                if "_orig_prompt" not in target_task:
                    target_task["_orig_prompt"] = target_task.get("prompt", "")
                feedback_text = str(output_val)
                target_task["prompt"] = (
                    f"{target_task['_orig_prompt']}\n\n"
                    f"[Review / Error Feedback from '{tid}' (Loop Iteration {loop_count}/{max_loops})]:\n"
                    f"{feedback_text}"
                )
            else:
                feedback_text = str(output_val)
            target_task["feedback_context"] = feedback_text
            target_task["loop_iteration"] = loop_count

            for cn in cycle_nodes:
                node_status[cn] = "idle"
                if cn != tid:
                    node_results.pop(cn, None)
                    state_container.set_node_output(cn, None)
                try:
                    memory_db.update_workflow_node_status(
                        crew_id, cn, "idle", f"Reset for loop iteration {loop_count}/{max_loops}", run_id=run_id
                    )
                except Exception as _db_err:
                    logger.warning(f"[Harness] Could not reset node status in DB: {_db_err}")

            for cn1 in cycle_nodes:
                for cn2 in cycle_nodes:
                    if (cn1, cn2) in edge_signals:
                        edge_signals[(cn1, cn2)] = None
            for o in adj_out.get(tid, []):
                edge_signals[(tid, o["to"])] = None

            publish_sse_safe(
                run_id,
                "loop_iteration",
                {
                    "from_node": tid,
                    "to_node": out_tid,
                    "loop_count": loop_count,
                    "max_loops": max_loops,
                    "feedback": feedback_text[:500],
                },
            )
        else:
            logger.warning(
                f"[Harness] Loop breaker TRIPPED: '{tid}' -> '{out_tid}' "
                f"exceeded max_loops ({loop_count} > {max_loops}). Routing to fallback_node '{fallback_node}'."
            )
            edge_signals[(tid, out_tid)] = "SKIPPED"
            if fallback_node and fallback_node in tasks_by_id:
                fallback_activated.add(fallback_node)
                edge_signals[(tid, fallback_node)] = "RESULT"
                fb_task = tasks_by_id[fallback_node]
                if "_orig_prompt" not in fb_task:
                    fb_task["_orig_prompt"] = fb_task.get("prompt", "")
                fb_task["prompt"] = (
                    f"{fb_task['_orig_prompt']}\n\n"
                    f"[ALERT: Loop Breaker Tripped]: Loop ({tid} -> {out_tid}) exceeded {max_loops} attempts. "
                    f"Final output/error from '{tid}':\n{output_val}"
                )
                if node_status.get(fallback_node) != "running":
                    node_status[fallback_node] = "idle"

            publish_sse_safe(
                run_id,
                "loop_breaker_tripped",
                {
                    "from_node": tid,
                    "to_node": out_tid,
                    "loop_count": loop_count,
                    "max_loops": max_loops,
                    "fallback_node": fallback_node,
                    "reason": f"Exceeded maximum loops ({max_loops})",
                },
            )
