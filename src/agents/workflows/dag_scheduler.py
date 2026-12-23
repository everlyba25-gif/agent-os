"""Workflow DAG scheduler, lifecycle controls, and HITL approval resumption."""

from __future__ import annotations

import concurrent.futures
import json
import os
import re
import threading
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple

from langchain_core.messages import SystemMessage
from langchain_core.prompts import ChatPromptTemplate

from src.agents.cancellation import active_workflow_cancel_var
from src.agents.harness import HarnessConfig, execution_subfolder
from src.api.tools import AGENT_TOOLS
from src.i18n import _
from src.memory.db import memory_db
from src.utils.logging import get_logger

from .artifact_handoff import _resolve_and_read_artifacts
from .context import build_upstream_context, resolve_task_placeholders
from .dag_helpers import (
    LiveMonitoringCallbackHandler,
    build_agent_prompt_and_config,
    build_dag_adjacency,
    handle_loop_edges_and_breaker,
    prepare_dag_run_workspace,
    publish_sse_safe,
    resolve_tool_invoke_input,
    restore_or_reset_dag_state,
)
from .lifecycle import (
    _engine_attr,
    dispatch_workflow_layer,
    process_approval_decision,
    resume_after_approval,
    resume_from_node,
    stop_workflow_execution,
)
from .node_runner import (
    _execute_subdag_for_item,
    _resolve_item_placeholders,
    evaluate_router_branches,
    execute_for_each_fanout,
    extract_for_each_items,
    resolve_agent_profile_for_node,
)
from .prompts import format_artifact_handoff_prompt, get_tools_for_role
from .retry import execute_with_node_retry
from .router import call_fast_router_llm
from .state import WorkflowStateContainer
from .validator import validate_workflow_graph

logger = get_logger(__name__)

restart_workflow_from_node = resume_from_node


def _latest_workspace_mtime(workspace_dir: str) -> float:
    """Return latest file modification timestamp (epoch seconds) inside workspace_dir."""
    if not workspace_dir or not os.path.isdir(workspace_dir):
        return 0.0
    latest = 0.0
    try:
        for root, dirs, files in os.walk(workspace_dir):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for name in files:
                try:
                    mtime = os.path.getmtime(os.path.join(root, name))
                    if mtime > latest:
                        latest = mtime
                except OSError:
                    continue
    except OSError:
        return latest
    return latest


def _wait_with_activity_extension(
    done_event: threading.Event,
    target_temp_dir: str,
    base_timeout: int,
    max_total_timeout: int,
    inactivity_grace: int,
    crew_id: str,
) -> bool:
    """Wait for done_event, automatically extending past base_timeout while workspace shows active writes."""
    wait_start_wall = time.time()
    wait_start_mono = time.monotonic()

    if done_event.wait(timeout=max(1, base_timeout)):
        return True

    while True:
        elapsed = time.monotonic() - wait_start_mono
        if elapsed >= max_total_timeout:
            return False

        latest_mtime = _latest_workspace_mtime(target_temp_dir)
        idle_for = time.time() - latest_mtime if latest_mtime > 0 else float("inf")
        if latest_mtime > wait_start_wall and idle_for <= inactivity_grace:
            slice_wait = min(120.0, max(1.0, max_total_timeout - elapsed))
            logger.info(
                f"[Harness] Extending workflow timeout for crew={crew_id} "
                f"(active output {idle_for:.0f}s ago; elapsed={elapsed:.0f}s/{max_total_timeout}s)"
            )
            if done_event.wait(timeout=slice_wait):
                return True
        else:
            return False


def _execute_dag_workflow(
    crew_id: str,
    tasks: List[Dict],
    edges: List[Dict],
    cancel_evt: Optional[threading.Event] = None,
    kanban_task_id: Optional[int] = None,
    run_id: Optional[str] = None,
    is_resume: bool = False,
    state_container: Optional[WorkflowStateContainer] = None,
):
    """
    Core execution loop for a DAG Workflow:
    - Pre-flight cycle validation
    - Workspace isolation in temp/workflows/{clean_id}/runs/{timestamp}_{id}/
    - Dependency resolution and concurrent node dispatching
    - Ancestor context propagation & Fast-path routing
    - Timeout protection and graceful abort cascading
    - Typed state mapping across nodes and tasks
    """
    valid, err = validate_workflow_graph(tasks, edges)
    if not valid:
        logger.error(f"[Harness] Workflow DAG validation failed for crew={crew_id}: {err}")
        memory_db.update_workflow_node_status(crew_id, "workflow", "error", f"Validation Error: {err}", run_id=run_id)
        if kanban_task_id is not None:
            try:
                memory_db.update_task_status(kanban_task_id, "blocked")
            except Exception as _exc:
                logger.debug(f"Suppressed exception in dag_scheduler.py: {_exc}")
        return

    (
        _clean_wf_id,
        run_id,
        workflow_subfolder,
        target_temp_dir,
        wf_base_dir,
        runs_dir,
        project_root,
    ) = prepare_dag_run_workspace(crew_id, run_id, is_resume, tasks)

    token = execution_subfolder.set(workflow_subfolder)
    start_ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    logger.info(
        f"[Harness] DAG Execution started — crew={crew_id}, run={run_id}, resume={is_resume}, "
        f"subfolder={workflow_subfolder}, nodes={len(tasks)}, edges={len(edges)}"
    )

    try:
        try:
            memory_db.log_dag_run(run_id, crew_id, start_ts, status="running")
        except Exception as _e:
            logger.warning(f"[Harness] Could not persist DAG run record: {_e}")

        tasks_by_id, adj_out, adj_in, fallback_nodes = build_dag_adjacency(tasks, edges)

        state_container = state_container or WorkflowStateContainer()
        edge_signals: Dict[tuple, Optional[str]] = {}
        node_status: Dict[str, str] = {t["id"]: "idle" for t in tasks}
        node_results: Dict[str, str] = {}
        loop_counters: Dict[Tuple[str, str], int] = {}
        fallback_activated: set = set()
        lock = threading.Lock()
        done_event = threading.Event()
        executor = concurrent.futures.ThreadPoolExecutor(max_workers=5)

        state_container = restore_or_reset_dag_state(
            crew_id=crew_id,
            run_id=run_id,
            is_resume=is_resume,
            tasks=tasks,
            tasks_by_id=tasks_by_id,
            adj_out=adj_out,
            state_container=state_container,
            node_status=node_status,
            node_results=node_results,
            edge_signals=edge_signals,
        )

        def check_finished():
            terminal_states = {"done", "error", "skipped", "aborted"}

            non_fallback = [t["id"] for t in tasks if t["id"] not in fallback_nodes or t["id"] in fallback_activated]
            if all(node_status.get(nid) in terminal_states for nid in non_fallback):
                if not any(node_status.get(nid) in ("running", "waiting_approval") for nid in non_fallback):
                    for fn in fallback_nodes:
                        if fn not in fallback_activated and node_status.get(fn) == "idle":
                            node_status[fn] = "skipped"
                            try:
                                memory_db.update_workflow_node_status(
                                    crew_id, fn, "skipped", "Skipped: workflow completed without loop escalation", run_id=run_id
                                )
                            except Exception as _exc:
                                logger.debug(f"Suppressed exception in dag_scheduler.py: {_exc}")

            if all(s in terminal_states for s in node_status.values()):
                done_event.set()
                return

            if any(s == "waiting_approval" for s in node_status.values()):
                if not any(s == "running" for s in node_status.values()):
                    can_any_start = False
                    for t in tasks:
                        if node_status[t["id"]] == "idle":
                            inc = [i for i in adj_in.get(t["id"], []) if not i.get("is_loop")]
                            if not inc:
                                if t["id"] in fallback_nodes and t["id"] not in fallback_activated:
                                    continue
                                can_any_start = True
                                break
                            if all(edge_signals.get((i["from"], t["id"])) is not None for i in inc):
                                can_any_start = True
                                break
                    if not can_any_start:
                        done_event.set()

        def abort_descendants(tid: str):
            queue = [out["to"] for out in adj_out.get(tid, []) if not out.get("is_loop")]
            visited = set()
            aborted_updates = []
            while queue:
                nid = queue.pop(0)
                if nid in visited:
                    continue
                visited.add(nid)
                with lock:
                    if node_status.get(nid) != "idle":
                        continue
                    node_status[nid] = "aborted"
                    for out in adj_out.get(nid, []):
                        if not out.get("is_loop"):
                            edge_signals[(nid, out["to"])] = "ABORTED"
                            queue.append(out["to"])
                aborted_updates.append((nid, "aborted", f"Aborted: upstream node {tid} failed"))
                logger.warning(f"[Harness] Node {nid} ABORTED (ancestor {tid} failed)")
                publish_sse_safe(run_id, "node_status_change", {"node_id": nid, "status": "aborted", "reason": f"upstream node {tid} failed"})

            if aborted_updates:
                memory_db.batch_update_workflow_node_status(crew_id, aborted_updates, run_id=run_id)

        def try_start_nodes():
            if cancel_evt and cancel_evt.is_set():
                logger.info(f"[Harness] Cancel event set for crew={crew_id}. Aborting all idle nodes.")
                with lock:
                    for t in tasks:
                        tid = t["id"]
                        if node_status[tid] == "idle":
                            node_status[tid] = "aborted"
                            memory_db.update_workflow_node_status(crew_id, tid, "aborted", "Workflow cancelled by user", run_id=run_id)
                check_finished()
                return

            with lock:
                changed = True
                while changed:
                    changed = False
                    for t in tasks:
                        tid = t["id"]
                        if node_status[tid] != "idle":
                            continue

                        incoming = [inc for inc in adj_in.get(tid, []) if not inc.get("is_loop")]
                        if not incoming:
                            if tid in fallback_nodes and tid not in fallback_activated:
                                continue
                            node_status[tid] = "running"
                            executor.submit(run_single_task, t)
                            changed = True
                            continue

                        signals = [edge_signals.get((inc["from"], tid)) for inc in incoming]
                        if not all(s is not None for s in signals):
                            continue

                        if all(s in ("SKIPPED", "ABORTED") for s in signals):
                            node_status[tid] = "skipped"
                            memory_db.update_workflow_node_status(
                                crew_id, tid, "skipped", "Skipped: all upstream paths bypassed", run_id=run_id
                            )
                            logger.info(f"[Harness] Node {tid} SKIPPED (all upstreams skipped/aborted)")
                            publish_sse_safe(run_id, "node_status_change", {"node_id": tid, "status": "skipped", "reason": "all upstream paths bypassed"})
                            for out in adj_out.get(tid, []):
                                edge_signals[(tid, out["to"])] = "SKIPPED"
                            changed = True
                        else:
                            node_status[tid] = "running"
                            executor.submit(run_single_task, t)
                            changed = True

                check_finished()

        def _handle_approval_node(tid: str, task: dict, resolved_task: dict) -> Optional[str]:
            prompt_msg = resolved_task.get("prompt") or resolved_task.get("label") or ""
            logger.info(f"[Harness] HITL Approval Gate reached: node={tid} crew={crew_id} run={run_id}")

            try:
                with memory_db.connection_scope() as conn:
                    c = conn.cursor()
                    c.execute(
                        "SELECT decision, feedback FROM workflow_approvals WHERE crew_id = ? AND run_id = ? AND node_id = ?",
                        (crew_id, run_id, tid),
                    )
                    appr_row = c.fetchone()
                    if appr_row and appr_row[0] == "APPROVED":
                        return f"APPROVED: {appr_row[1]}" if appr_row[1] else "APPROVED"
            except Exception as appr_check_err:
                logger.debug(f"[Harness] Failed checking prior approval for node={tid}: {appr_check_err}")

            with lock:
                node_status[tid] = "waiting_approval"

            try:
                with memory_db.connection_scope() as conn:
                    c = conn.cursor()
                    c.execute(
                        "SELECT id FROM workflow_approvals WHERE crew_id = ? AND run_id = ? AND node_id = ?",
                        (crew_id, run_id, tid),
                    )
                    existing_appr = c.fetchone()
                    if existing_appr:
                        c.execute(
                            "UPDATE workflow_approvals SET status = 'pending', prompt_message = ? WHERE id = ?",
                            (prompt_msg, existing_appr[0]),
                        )
                    else:
                        c.execute(
                            "INSERT INTO workflow_approvals (id, run_id, crew_id, node_id, status, prompt_message, created_at) "
                            "VALUES (?, ?, ?, ?, 'pending', ?, CURRENT_TIMESTAMP)",
                            (str(uuid.uuid4()), run_id, crew_id, tid, prompt_msg),
                        )
            except Exception as appr_db_err:
                logger.error(f"[Harness] Error writing workflow_approvals: {appr_db_err}")

            memory_db.update_workflow_node_status(crew_id, tid, "waiting_approval", prompt_msg, node_type="approval", run_id=run_id)
            publish_sse_safe(
                run_id,
                "node_status_change",
                {
                    "node_id": tid,
                    "status": "waiting_approval",
                    "node_type": "approval",
                    "prompt": prompt_msg,
                    "label": task.get("label", tid),
                },
            )
            try_start_nodes()
            return None

        def _execute_for_each_node(tid: str, t_type: str, resolved_task: dict, upstream_ctx: str) -> Tuple[Any, List[Dict[str, Any]]]:
            concurrency_limit = int(resolved_task.get("concurrency_limit") or resolved_task.get("max_concurrency") or 5)
            items_to_process = extract_for_each_items(
                resolved_task,
                state_container=state_container,
                upstream_ctx=upstream_ctx,
                node_results=node_results,
                adj_in=adj_in,
                run_workspace_dir=target_temp_dir,
            )
            logger.info(
                f"[Harness] For-Each node {tid}: processing {len(items_to_process)} items with concurrency_limit={concurrency_limit}"
            )
            publish_sse_safe(
                run_id,
                "batch_start",
                {"node_id": tid, "total_items": len(items_to_process), "concurrency_limit": concurrency_limit},
            )

            item_steps_lock = threading.Lock()
            last_db_push = [0.0]

            def _fmt_item_input(it: Any) -> str:
                if isinstance(it, dict):
                    if it.get("rel_path"):
                        return str(it["rel_path"])[:120]
                    return json.dumps(it, ensure_ascii=False)[:120]
                return str(it)[:120]

            item_steps_state: List[Dict[str, Any]] = [
                {"tool": f"item_{i + 1}", "input": _fmt_item_input(it), "output": "⏳ Chờ xử lý..."}
                for i, it in enumerate(items_to_process)
            ]
            if item_steps_state:
                try:
                    memory_db.update_workflow_node_status(
                        crew_id, tid, "running", None,
                        node_type=t_type, steps=json.dumps(item_steps_state, ensure_ascii=False), run_id=run_id,
                    )
                    last_db_push[0] = time.monotonic()
                except Exception as _exc:
                    logger.debug(f"Suppressed exception in dag_scheduler.py: {_exc}")

            def _update_item_progress(idx: int, step_label: str, status_text: str):
                steps_snapshot: Optional[str] = None
                with item_steps_lock:
                    if 0 <= idx < len(item_steps_state):
                        item_steps_state[idx]["tool"] = f"item_{idx + 1} · {step_label}"
                        item_steps_state[idx]["output"] = status_text
                    now = time.monotonic()
                    if step_label in ("done", "error", "cache", "retrying") or (now - last_db_push[0]) >= 0.4:
                        last_db_push[0] = now
                        steps_snapshot = json.dumps(item_steps_state, ensure_ascii=False)
                if steps_snapshot is not None:
                    try:
                        memory_db.update_workflow_node_status(
                            crew_id, tid, "running", None,
                            node_type=t_type, steps=steps_snapshot, run_id=run_id,
                        )
                    except Exception as _exc:
                        logger.debug(f"Suppressed exception in dag_scheduler.py: {_exc}")
                publish_sse_safe(
                    run_id,
                    "batch_item_step",
                    {"node_id": tid, "index": idx, "step": step_label, "status": status_text},
                )

            def _for_each_worker_indexed(idx: int, item: Any) -> Any:
                if cancel_evt and cancel_evt.is_set():
                    raise RuntimeError("Workflow execution was cancelled by user.")

                if resolved_task.get("sub_tasks"):
                    try:
                        res = _execute_subdag_for_item(
                            item=item,
                            item_idx=idx,
                            total_items=len(items_to_process),
                            parent_task=resolved_task,
                            crew_id=crew_id,
                            run_id=run_id,
                            parent_state=state_container,
                            cancel_evt=cancel_evt,
                            progress_cb=_update_item_progress,
                        )
                        _update_item_progress(idx, "done", "✓ Hoàn tất")
                        return res
                    except Exception as sub_err:
                        _update_item_progress(idx, "error", f"❌ Lỗi: {str(sub_err)[:160]}")
                        raise

                if callable(resolved_task.get("worker_func")):
                    _update_item_progress(idx, "worker", "⏳ Đang xử lý...")
                    try:
                        res = resolved_task["worker_func"](item)
                        _update_item_progress(idx, "done", "✓ Hoàn tất")
                        return res
                    except Exception as w_err:
                        _update_item_progress(idx, "error", f"❌ Lỗi: {str(w_err)[:160]}")
                        raise

                tool_name = resolved_task.get("toolName")
                if tool_name:
                    tool_func = next((t for t in AGENT_TOOLS if t.name == tool_name), None)
                    if not tool_func:
                        _update_item_progress(idx, "error", f"❌ Tool '{tool_name}' not found")
                        raise RuntimeError(f"Tool '{tool_name}' not found in AGENT_TOOLS.")
                    if tool_name == "read_file":
                        target_fp = item.get("path") or item.get("file_path") if isinstance(item, dict) else item
                        t_input: Any = {"file_path": str(target_fp)}
                    elif isinstance(item, dict):
                        t_input = dict(item)
                    elif isinstance(item, str) and item.strip().startswith("{"):
                        try:
                            t_input = json.loads(item)
                        except Exception:
                            t_input = item
                    elif tool_name == "web_search":
                        t_input = {"query": str(item)}
                    elif tool_name == "run_skill" and isinstance(item, str):
                        parts = item.strip().split(" ", 2)
                        t_input = {
                            "skill_name": parts[0] if len(parts) > 0 else "",
                            "action": parts[1] if len(parts) > 1 else "",
                            "action_args": parts[2] if len(parts) > 2 else "",
                        }
                    else:
                        t_input = item
                    _update_item_progress(idx, tool_name, f"⏳ {tool_name}...")
                    try:
                        res = tool_func.invoke(t_input)
                        _update_item_progress(idx, "done", "✓ Hoàn tất")
                        return res
                    except Exception as t_err:
                        _update_item_progress(idx, "error", f"❌ Lỗi: {str(t_err)[:160]}")
                        raise

                raw_prompt = resolved_task.get("item_prompt") or resolved_task.get("prompt") or ""
                if raw_prompt:
                    item_str = json.dumps(item, ensure_ascii=False) if isinstance(item, (dict, list)) else str(item)
                    templated_prompt = str(_resolve_item_placeholders(raw_prompt, item, state_container, item_idx=idx))
                    _update_item_progress(idx, "agent", "⏳ AI đang xử lý...")
                    try:
                        from src.agents.runner import execute_runner_with_fallbacks

                        node_prof = resolve_agent_profile_for_node(resolved_task)
                        dag_config = HarnessConfig(
                            surface=node_prof,
                            tools=get_tools_for_role(t_type, subfolder=crew_id),
                            max_iterations=int(resolved_task.get("max_iterations") or 4),
                            max_execution_time=int(resolved_task.get("max_execution_time") or 60),
                        )
                        prompt_tpl = ChatPromptTemplate.from_messages([
                            SystemMessage(content=f"You are a worker processing batch item: {item_str}"),
                            ("human", "{input}"),
                            ("placeholder", "{agent_scratchpad}"),
                        ])
                        res = execute_runner_with_fallbacks(
                            prompt=prompt_tpl,
                            config=dag_config,
                            input_text=f"{_('Execute:')} {templated_prompt}",
                            chat_history=[],
                            callbacks=[],
                            session_id=f"dag_{crew_id}_{tid}_{uuid.uuid4().hex[:6]}",
                            profile_name=node_prof,
                            is_async=False,
                        )
                        _update_item_progress(idx, "done", "✓ Hoàn tất")
                        return res.get("output", templated_prompt)
                    except Exception as agent_err:
                        logger.debug(f"[ForEach] LLM runner execution skipped/failed: {agent_err}")
                        if "{{item}}" in str(raw_prompt) or "{item}" in str(raw_prompt) or "{{item." in str(raw_prompt):
                            _update_item_progress(idx, "done", "✓ Hoàn tất")
                            return templated_prompt
                        _update_item_progress(idx, "error", f"❌ Lỗi: {str(agent_err)[:160]}")
                        raise

                _update_item_progress(idx, "done", "✓ Hoàn tất")
                return item

            fail_fast = bool(resolved_task.get("fail_fast", False))
            rate_limit_rpm = resolved_task.get("rate_limit_rpm")
            rate_limit_tpm = resolved_task.get("rate_limit_tpm")
            min_concurrency = int(resolved_task.get("min_concurrency", 1))
            item_max_retries = int(resolved_task.get("item_max_retries") or 0)
            item_backoff_factor = float(resolved_task.get("item_backoff_factor") or 2.0)
            raw_batch_size = int(resolved_task.get("batch_size") or 0)

            def _on_item_retry(idx: int, attempt: int, exc: Exception) -> None:
                _update_item_progress(
                    idx, "retrying", f"🔄 Thử lại ({attempt}/{item_max_retries}): {str(exc)[:100]}"
                )

            indexed_items = list(enumerate(items_to_process))
            if raw_batch_size > 0 and raw_batch_size < len(indexed_items):
                all_results: List[Any] = []
                total_waves = (len(indexed_items) + raw_batch_size - 1) // raw_batch_size
                for w_idx, start in enumerate(range(0, len(indexed_items), raw_batch_size), start=1):
                    if cancel_evt and cancel_evt.is_set():
                        raise RuntimeError("Workflow execution was cancelled by user.")
                    wave_slice = indexed_items[start : start + raw_batch_size]
                    publish_sse_safe(
                        run_id,
                        "batch_wave",
                        {"node_id": tid, "wave": w_idx, "total_waves": total_waves, "wave_size": len(wave_slice)},
                    )
                    wave_res = execute_for_each_fanout(
                        items=wave_slice,
                        worker_func=lambda pair: _for_each_worker_indexed(pair[0], pair[1]),
                        max_concurrency=concurrency_limit,
                        return_exceptions=(not fail_fast),
                        rate_limit_rpm=rate_limit_rpm,
                        rate_limit_tpm=rate_limit_tpm,
                        min_concurrency=min_concurrency,
                        limiter_name=f"for_each_{tid}",
                        item_max_retries=item_max_retries,
                        item_backoff_factor=item_backoff_factor,
                        on_item_retry=_on_item_retry,
                    )
                    all_results.extend(wave_res)
                return all_results, item_steps_state

            all_results = execute_for_each_fanout(
                items=indexed_items,
                worker_func=lambda pair: _for_each_worker_indexed(pair[0], pair[1]),
                max_concurrency=concurrency_limit,
                return_exceptions=(not fail_fast),
                rate_limit_rpm=rate_limit_rpm,
                rate_limit_tpm=rate_limit_tpm,
                min_concurrency=min_concurrency,
                limiter_name=f"for_each_{tid}",
                item_max_retries=item_max_retries,
                item_backoff_factor=item_backoff_factor,
                on_item_retry=_on_item_retry,
            )
            return all_results, item_steps_state

        def run_single_task(task: dict):
            task_token = execution_subfolder.set(workflow_subfolder)
            cancel_token = active_workflow_cancel_var.set(cancel_evt)
            tid = task["id"]
            t_type = task.get("type", "agent")
            start_time = time.monotonic()
            node_steps = "[]"

            if cancel_evt and cancel_evt.is_set():
                with lock:
                    node_status[tid] = "aborted"
                memory_db.update_workflow_node_status(crew_id, tid, "aborted", "Workflow cancelled by user", run_id=run_id)
                check_finished()
                active_workflow_cancel_var.reset(cancel_token)
                execution_subfolder.reset(task_token)
                return

            logger.info(f"[Harness] START node={tid} type={t_type} label='{task.get('label')}'")
            memory_db.update_workflow_node_status(crew_id, tid, "running", None, node_type=t_type, steps="[]", run_id=run_id)
            publish_sse_safe(run_id, "node_status_change", {"node_id": tid, "status": "running", "node_type": t_type, "label": task.get("label", tid)})

            def on_node_retry(attempt: int, delay: float, exc: Exception):
                max_r = int(task.get("max_retries") or 3)
                logger.warning(f"[Harness] DAG Node {tid} retrying ({attempt}/{max_r}) in {delay:.2f}s: {exc}")
                memory_db.update_workflow_node_status(
                    crew_id, tid, "retrying",
                    f"Lỗi tạm thời ({exc}). Đang thử lại lần {attempt}/{max_r} sau {delay:.1f}s...",
                    node_type=t_type, run_id=run_id,
                )
                publish_sse_safe(
                    run_id,
                    "node_status_change",
                    {"node_id": tid, "status": "retrying", "attempt": attempt, "max_retries": max_r, "delay": delay, "error": str(exc)},
                )

            try:
                resolved_task = resolve_task_placeholders(task, state_container)
                upstream_ctx = build_upstream_context(
                    tid, adj_in, node_results, tasks_by_id, is_output_node=(t_type == "output"), state_container=state_container
                )
                search_dirs = [target_temp_dir, wf_base_dir, runs_dir, os.path.join(project_root, "temp"), project_root]
                artifacts_data, output_art = _resolve_and_read_artifacts(resolved_task, search_dirs)
                artifact_prompt_block = format_artifact_handoff_prompt(artifacts_data, output_art) if (artifacts_data or output_art) else ""

                output_val: Any = "SUCCESS"

                if t_type == "input":
                    output_val = resolved_task.get("prompt", "")

                elif t_type == "approval":
                    approved_val = _handle_approval_node(tid, task, resolved_task)
                    if approved_val is None:
                        return
                    output_val = approved_val

                elif t_type == "router":
                    from src.api.llm import get_llm

                    cond_part = str(resolved_task.get("condition") or "").strip()
                    prompt_part = str(resolved_task.get("prompt") or "").strip()
                    if cond_part and prompt_part and cond_part != prompt_part:
                        condition = f"{cond_part}\n\n{prompt_part}"
                    else:
                        condition = cond_part or prompt_part
                    router_ctx = (
                        f"{artifact_prompt_block}\n\n{upstream_ctx}" if (artifact_prompt_block and upstream_ctx)
                        else (artifact_prompt_block or upstream_ctx)
                    )
                    router_res = _engine_attr("call_fast_router_llm", call_fast_router_llm)(
                        get_llm(0), str(condition), router_ctx, resolved_task.get("label", tid)
                    )
                    output_val = f"{router_res['decision']}: {router_res['reason']}"

                elif t_type == "tool":
                    tool_name = resolved_task.get("toolName", "")
                    tool_func = next((t for t in AGENT_TOOLS if t.name == tool_name), None)
                    if not tool_func:
                        raise RuntimeError(f"Tool '{tool_name}' not found in AGENT_TOOLS.")

                    invoke_input = resolve_tool_invoke_input(
                        tool_name, resolved_task, adj_in, tid, state_container, node_results, upstream_ctx, artifacts_data, tool_func
                    )

                    def _invoke_tool():
                        publish_sse_safe(run_id, "tool_start", {"node_id": tid, "tool": tool_name, "input": str(invoke_input)[:500]})
                        res = tool_func.invoke(invoke_input)
                        out_str = str(res)
                        is_tool_error = out_str.startswith("[Harness Error]") or (
                            "Exit Code:" in out_str and bool(re.search(r"Exit Code:\s*([1-9]\d*)", out_str))
                        )
                        publish_sse_safe(run_id, "tool_end", {"node_id": tid, "tool": tool_name, "output": out_str[:500], "is_error": is_tool_error})
                        if is_tool_error:
                            raise RuntimeError(f"Tool '{tool_name}' execution failed: {out_str}")
                        return res

                    output_val = execute_with_node_retry(_invoke_tool, max_retries=int(task.get("max_retries") or 3), on_retry=on_node_retry)

                elif t_type in ("for_each", "batch"):
                    output_val, final_item_steps = _execute_for_each_node(tid, t_type, resolved_task, upstream_ctx)
                    node_steps = json.dumps(final_item_steps, ensure_ascii=False)
                    if output_art:
                        dest_path = output_art if os.path.isabs(output_art) else os.path.join(target_temp_dir, output_art)
                        if not os.path.exists(dest_path):
                            try:
                                os.makedirs(os.path.dirname(os.path.abspath(dest_path)), exist_ok=True)
                                with open(dest_path, "w", encoding="utf-8") as f_out:
                                    f_out.write(
                                        json.dumps(output_val, ensure_ascii=False, indent=2)
                                        if isinstance(output_val, (dict, list))
                                        else str(output_val)
                                    )
                            except Exception as save_err:
                                logger.warning(f"[Harness] Could not persist for_each output artifact {dest_path}: {save_err}")

                else:
                    from src.agents.runner import execute_runner_with_fallbacks

                    node_prof, prompt_tpl, dag_config, prompt_text = build_agent_prompt_and_config(
                        crew_id, tid, t_type, task, resolved_task, artifact_prompt_block, upstream_ctx
                    )
                    cb_handler = LiveMonitoringCallbackHandler(crew_id, tid, t_type, memory_db, run_id)

                    def _on_wf_fallback(idx: int, err: Optional[Exception]):
                        if err is None:
                            logger.warning(f"[Harness] DAG Node {tid} switching to fallback LLM {idx}")
                        else:
                            logger.error(f"[Harness] DAG Node {tid} LLM config {idx} failed: {err}")

                    input_text_full = f"{_('Execute:')} {prompt_text}"
                    if artifact_prompt_block:
                        input_text_full = f"{input_text_full}\n\n{artifact_prompt_block}"

                    def _run_agent():
                        return execute_runner_with_fallbacks(
                            prompt=prompt_tpl,
                            config=dag_config,
                            input_text=input_text_full,
                            chat_history=[],
                            callbacks=[cb_handler],
                            session_id=f"dag_{crew_id}_{run_id}_{tid}_{uuid.uuid4().hex[:6]}",
                            profile_name=node_prof,
                            is_async=False,
                            on_fallback=_on_wf_fallback,
                        )

                    result = execute_with_node_retry(_run_agent, max_retries=int(task.get("max_retries") or 3), on_retry=on_node_retry)
                    output_val = result.get("output", "")
                    out_check = str(output_val).strip()
                    if out_check.startswith("⚠️ **[Đạt giới hạn lượt xử lý") or out_check == "Agent stopped due to max iterations.":
                        raise RuntimeError(f"Node '{tid}' exceeded iteration limit: {out_check[:300]}")

                    if output_art:
                        dest_path = output_art if os.path.isabs(output_art) else os.path.join(target_temp_dir, output_art)
                        if not os.path.exists(dest_path):
                            try:
                                os.makedirs(os.path.dirname(os.path.abspath(dest_path)), exist_ok=True)
                                with open(dest_path, "w", encoding="utf-8") as f_out:
                                    f_out.write(str(output_val))
                                logger.info(f"[Harness] Persisted output artifact deliverable to {dest_path}")
                            except Exception as save_err:
                                logger.warning(f"[Harness] Could not auto-persist output artifact {dest_path}: {save_err}")

                    try:
                        raw_steps = result.get("intermediate_steps") or []
                        captured_steps = [
                            {
                                "tool": str((getattr(action, "tool", None) or (action.get("tool") if isinstance(action, dict) else None)) or "unknown"),
                                "input": str((getattr(action, "tool_input", None) or (action.get("tool_input") if isinstance(action, dict) else None)) or "")[:500],
                                "output": str(observation or "")[:500],
                            }
                            for action, observation in raw_steps
                        ]
                        node_steps = json.dumps(captured_steps, ensure_ascii=False)
                    except Exception:
                        node_steps = json.dumps(cb_handler.steps, ensure_ascii=False)

                if cancel_evt and cancel_evt.is_set():
                    with lock:
                        node_status[tid] = "aborted"
                    check_finished()
                    return

                duration_ms = int((time.monotonic() - start_time) * 1000)
                formatted_output = json.dumps(output_val, ensure_ascii=False) if isinstance(output_val, (dict, list)) else str(output_val)
                logger.info(f"[Harness] DONE  node={tid} duration={duration_ms}ms output_len={len(formatted_output)}")

                memory_db.update_workflow_node_status(
                    crew_id, tid, "done", formatted_output,
                    node_type=t_type, duration_ms=duration_ms, steps=node_steps, run_id=run_id,
                )
                try:
                    memory_db.log_dag_node(run_id, tid, "done", formatted_output[:2000], duration_ms)
                except Exception as _exc:
                    logger.debug(f"Suppressed exception in dag_scheduler.py: {_exc}")

                publish_sse_safe(
                    run_id,
                    "node_status_change",
                    {"node_id": tid, "status": "done", "duration_ms": duration_ms, "output": formatted_output[:1000]},
                )

                with lock:
                    node_status[tid] = "done"
                    node_results[tid] = formatted_output
                    state_container.set_node_output(tid, output_val)

                    try:
                        from .daemon import save_checkpoint

                        save_checkpoint(
                            run_id=run_id,
                            crew_id=crew_id,
                            node_id=tid,
                            state=state_container.to_dict() if hasattr(state_container, "to_dict") else state_container,
                            node_results=dict(node_results),
                        )
                    except Exception as chk_err:
                        logger.warning(f"[Harness] Could not save checkpoint for node {tid}: {chk_err}")

                    if t_type == "router":
                        edge_signals.update(
                            evaluate_router_branches(
                                selected_branch=str(output_val),
                                outgoing_edges=adj_out.get(tid, []),
                                router_id=tid,
                            )
                        )
                    else:
                        for out in adj_out.get(tid, []):
                            edge_signals[(tid, out["to"])] = "RESULT"

                    handle_loop_edges_and_breaker(
                        crew_id=crew_id,
                        run_id=run_id,
                        tid=tid,
                        output_val=output_val,
                        adj_out=adj_out,
                        tasks_by_id=tasks_by_id,
                        edge_signals=edge_signals,
                        node_status=node_status,
                        node_results=node_results,
                        state_container=state_container,
                        loop_counters=loop_counters,
                        fallback_activated=fallback_activated,
                    )

            except BaseException as e:
                duration_ms = int((time.monotonic() - start_time) * 1000)
                logger.error(f"[Harness] ERROR node={tid} duration={duration_ms}ms error={e}")

                memory_db.update_workflow_node_status(
                    crew_id, tid, "error", str(e), node_type=t_type, duration_ms=duration_ms, run_id=run_id
                )
                try:
                    memory_db.log_dag_node(run_id, tid, "error", str(e)[:2000], duration_ms)
                except Exception as _exc:
                    logger.debug(f"Suppressed exception in dag_scheduler.py: {_exc}")

                publish_sse_safe(
                    run_id,
                    "node_status_change",
                    {"node_id": tid, "status": "error", "duration_ms": duration_ms, "error": str(e)},
                )

                with lock:
                    node_status[tid] = "error"
                abort_descendants(tid)
                check_finished()
                return
            finally:
                active_workflow_cancel_var.reset(cancel_token)
                execution_subfolder.reset(task_token)

            try_start_nodes()

        if not tasks:
            done_event.set()
        else:
            try_start_nodes()

        base_timeout = int(os.getenv("WORKFLOW_TIMEOUT_SECONDS", "1800"))
        task_wf_timeouts = [
            int(t.get("workflow_timeout_seconds"))
            for t in tasks
            if t.get("workflow_timeout_seconds") is not None
        ]
        if task_wf_timeouts:
            base_timeout = max(base_timeout, max(task_wf_timeouts))
        max_total_timeout = max(base_timeout, int(os.getenv("WORKFLOW_MAX_TIMEOUT_SECONDS", "14400")))
        inactivity_grace = int(os.getenv("WORKFLOW_INACTIVITY_GRACE_SECONDS", "600"))

        completed = _wait_with_activity_extension(
            done_event=done_event,
            target_temp_dir=target_temp_dir,
            base_timeout=base_timeout,
            max_total_timeout=max_total_timeout,
            inactivity_grace=inactivity_grace,
            crew_id=crew_id,
        )
        if not completed:
            logger.error(f"[Harness] Global workflow timeout reached (base={base_timeout}s, max={max_total_timeout}s) for crew={crew_id}. Terminating remaining nodes.")
            if cancel_evt:
                cancel_evt.set()
            with lock:
                for t in tasks:
                    tid = t["id"]
                    if node_status[tid] in ("idle", "running"):
                        node_status[tid] = "aborted"
                        memory_db.update_workflow_node_status(
                            crew_id, tid, "aborted", "Timeout: Exceeded maximum workflow execution time", run_id=run_id
                        )
            done_event.set()

        executor.shutdown(wait=False)

        final_status = "done"
        if any(s in ("error", "aborted") for s in node_status.values()):
            final_status = "error"
        elif any(s == "waiting_approval" for s in node_status.values()):
            final_status = "waiting_approval"

        try:
            memory_db.update_cron_run_status(run_id, final_status)
        except Exception as _exc:
            logger.debug(f"Suppressed exception in dag_scheduler.py: {_exc}")

        if final_status != "waiting_approval":
            publish_sse_safe(run_id, "workflow_finished", {"crew_id": crew_id, "run_id": run_id, "status": final_status})

        if kanban_task_id is not None:
            try:
                k_status = "done" if final_status == "done" else "blocked"
                memory_db.update_task_status(kanban_task_id, k_status)
                if final_status == "done":
                    memory_db.add_message("kanban_sys", "assistant", f"Task {kanban_task_id} completed successfully via Workflow {crew_id}.")
            except Exception as e:
                logger.error(f"Failed to update kanban task {kanban_task_id} after workflow completion: {e}")

    finally:
        execution_subfolder.reset(token)

    return state_container
