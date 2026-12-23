"""
Workflow Engine Facade — Backward-compatible public gateway.
Delegates execution to modular components:
  - dag_scheduler.py: DAG orchestration, lifecycle, and HITL approvals
  - node_runner.py: Router branching, cycle detection, and for-each Sub-DAG fan-out
  - artifact_handoff.py: Artifact resolution and run workspace management
  - concurrency.py: Rate limiting, adaptive concurrency, resource monitoring
"""

from __future__ import annotations

from src.agents.cancellation import active_workflow_cancels, signal_cancellation
from src.api.workflow_sse import workflow_broadcaster

from .artifact_handoff import _resolve_and_read_artifacts, prepare_run_workspace
from .context import build_upstream_context, resolve_task_placeholders, trim_context_text
from .concurrency import (
    AdaptiveConcurrencyController,
    CallMetrics,
    RateLimitConfig,
    SyncConcurrencyLimiter,
    SystemResourceMonitor,
    TokenBucket,
    create_controller_for_node,
    get_global_resource_monitor,
    start_global_resource_monitor,
    stop_global_resource_monitor,
)
from .dag_scheduler import (
    _execute_dag_workflow,
    dispatch_workflow_layer,
    process_approval_decision,
    restart_workflow_from_node,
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
    find_cycle_nodes,
    resolve_agent_profile_for_node,
)
from .prompts import (
    format_artifact_handoff_prompt,
    get_system_prompt_for_type,
    get_tools_for_role,
    parse_tool_arguments_with_llm,
)
from .retry import execute_with_node_retry
from .router import call_fast_router_llm
from .state import WorkflowStateContainer
from .validator import validate_workflow_dag, validate_workflow_graph

__all__ = [
    "active_workflow_cancels",
    "signal_cancellation",
    "workflow_broadcaster",
    "WorkflowStateContainer",
    "validate_workflow_dag",
    "validate_workflow_graph",
    "build_upstream_context",
    "trim_context_text",
    "resolve_task_placeholders",
    "get_system_prompt_for_type",
    "get_tools_for_role",
    "parse_tool_arguments_with_llm",
    "format_artifact_handoff_prompt",
    "call_fast_router_llm",
    "execute_with_node_retry",
    "_resolve_and_read_artifacts",
    "prepare_run_workspace",
    "evaluate_router_branches",
    "resolve_agent_profile_for_node",
    "find_cycle_nodes",
    "_resolve_item_placeholders",
    "_execute_subdag_for_item",
    "execute_for_each_fanout",
    "extract_for_each_items",
    "stop_workflow_execution",
    "dispatch_workflow_layer",
    "resume_from_node",
    "restart_workflow_from_node",
    "process_approval_decision",
    "resume_after_approval",
    "_execute_dag_workflow",
    # Concurrency control
    "RateLimitConfig",
    "CallMetrics",
    "TokenBucket",
    "SystemResourceMonitor",
    "AdaptiveConcurrencyController",
    "SyncConcurrencyLimiter",
    "create_controller_for_node",
    "get_global_resource_monitor",
    "start_global_resource_monitor",
    "stop_global_resource_monitor",
]
