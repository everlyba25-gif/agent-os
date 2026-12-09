"""
StateGraph — Multi-Agent State Graph Orchestrator & Loop Engine
===============================================================
Manages execution graphs across AI Employees and Human nodes.
Supports:
  1. Sequential & Parallel Transitions
  2. Conditional Edges (e.g. PASS -> Proceed, FAIL -> Loop to Coder)
  3. Loop Circuit Breakers (max_loops limit -> Escalate to Human)
  4. Human Checkpoints & Human Tasks (Suspend & Resume)
  5. Intermediate Artifact Passing & User Refinement Injection
"""

import os
import json
import time
import logging
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path

from src.memory.db import memory_db
from src.agents.employee_manager import employee_manager
from src.api.llm import get_llm
from src.agents.harness import create_harnessed_executor
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

logger = logging.getLogger(__name__)


class GraphExecutionState:
    """Encapsulates the runtime state of a graph execution session."""

    def __init__(self, project_id: int, graph_def: Dict[str, Any], initial_inputs: Optional[Dict[str, Any]] = None):
        self.project_id = project_id
        self.graph_def = graph_def
        self.nodes = {n["id"]: n for n in graph_def.get("nodes", [])}
        self.edges = graph_def.get("edges", [])
        self.state_vars: Dict[str, Any] = initial_inputs or {}
        self.node_status: Dict[str, str] = {n_id: "PENDING" for n_id in self.nodes}
        self.node_outputs: Dict[str, Any] = {}
        self.loop_counters: Dict[str, int] = {}  # edge_key -> count
        self.current_node_id: Optional[str] = None
        self.is_suspended: bool = False
        self.suspend_reason: Optional[str] = None
        self.error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_id": self.project_id,
            "state_vars": self.state_vars,
            "node_status": self.node_status,
            "node_outputs": self.node_outputs,
            "loop_counters": self.loop_counters,
            "current_node_id": self.current_node_id,
            "is_suspended": self.is_suspended,
            "suspend_reason": self.suspend_reason,
            "error": self.error,
        }

    @classmethod
    def from_dict(cls, project_id: int, graph_def: Dict[str, Any], data: Dict[str, Any]) -> "GraphExecutionState":
        inst = cls(project_id, graph_def)
        inst.state_vars = data.get("state_vars", {})
        inst.node_status = data.get("node_status", {})
        inst.node_outputs = data.get("node_outputs", {})
        inst.loop_counters = data.get("loop_counters", {})
        inst.current_node_id = data.get("current_node_id")
        inst.is_suspended = data.get("is_suspended", False)
        inst.suspend_reason = data.get("suspend_reason")
        inst.error = data.get("error")
        return inst


class MultiAgentStateGraph:
    """
    Executes a multi-agent collaboration graph with state retention and human oversight.
    """

    def __init__(self, project_id: int, graph_def: Dict[str, Any]):
        self.project_id = project_id
        self.graph_def = graph_def
        self.nodes = {n["id"]: n for n in graph_def.get("nodes", [])}
        self.edges = graph_def.get("edges", [])

    def get_initial_node_id(self) -> Optional[str]:
        """Find nodes with no incoming edges or the first defined node."""
        target_nodes = {e["to"] for e in self.edges}
        for n_id in self.nodes:
            if n_id not in target_nodes:
                return n_id
        if self.nodes:
            return next(iter(self.nodes))
        return None

    def execute_node(self, node_id: str, state: GraphExecutionState) -> Tuple[str, Any]:
        """
        Executes a single node in the graph.
        Returns (status, output).
        Status can be: 'SUCCESS', 'SUSPENDED_FOR_HUMAN', 'FAILED', 'ESCALATED'.
        """
        node = self.nodes.get(node_id)
        if not node:
            return "FAILED", f"Node {node_id} not found in graph definition"

        assignee_id = node.get("assignee_id", "emp_lead_pm")
        is_human = node.get("is_human", False) or assignee_id == "emp_human" or node.get("type") == "HUMAN_CHECKPOINT"
        task_title = node.get("title", f"Step {node_id}")
        instruction = node.get("instruction", "")

        # Handle Human Node -> Suspend graph execution for user interaction
        if is_human:
            logger.info(f"[StateGraph] Node {node_id} is a Human Task/Checkpoint. Suspending graph.")
            state.node_status[node_id] = "WAITING_FOR_HUMAN"
            state.is_suspended = True
            state.suspend_reason = f"Human action required on step: {task_title}"

            # Trigger approval notification across Telegram/Zalo channels
            try:
                from src.utils.notifications import notify_approval_request
                project_name = f"Project {self.project_id}"
                notify_approval_request(
                    task_id=int(node_id) if node_id.isdigit() else 0,
                    project_name=project_name,
                    task_title=task_title,
                    assignee_name="Human / Founder",
                    instruction=instruction,
                    artifact_preview=state.state_vars.get(node.get("input_artifact", ""), "")
                )
            except Exception as e:
                logger.warning(f"[StateGraph] Could not send approval notification: {e}")

            return "SUSPENDED_FOR_HUMAN", {
                "message": "Graph paused for human intervention",
                "instruction": instruction,
                "node_id": node_id
            }

        # Handle AI Employee Node
        emp = employee_manager.get_employee(assignee_id)
        if not emp:
            emp = employee_manager.get_employee("emp_lead_pm") or {}

        # Resolve upstream artifacts & user refined inputs
        input_artifact_name = node.get("input_artifact")
        upstream_content = ""
        if input_artifact_name and input_artifact_name in state.state_vars:
            upstream_content = state.state_vars[input_artifact_name]

        # Prepare execution sandbox folder
        project_root = Path(__file__).resolve().parent.parent.parent
        subfolder_rel = f"kanban/project_{self.project_id}/node_{node_id}"
        workspace_dir = project_root / "temp" / subfolder_rel
        workspace_dir.mkdir(parents=True, exist_ok=True)

        # Build prompt & context
        task_context = {
            "project_name": f"Project {self.project_id}",
            "task_id": node_id,
            "task_title": task_title,
            "upstream_artifacts": {input_artifact_name: upstream_content} if upstream_content else {},
            "user_feedback": state.state_vars.get(f"{node_id}_feedback")
        }

        system_prompt = employee_manager.build_system_prompt(emp, task_context)
        tools = employee_manager.resolve_tools_for_employee(emp, subfolder_context=f"kanban_{self.project_id}")
        harness_cfg = employee_manager.create_harness_config(emp, subfolder_path=subfolder_rel)

        # Initialize LLM
        try:
            llm = get_llm(0)
            prompt = ChatPromptTemplate.from_messages([
                SystemMessage(content=system_prompt),
                ("human", "{input}"),
                ("placeholder", "{agent_scratchpad}"),
            ])
            executor = create_harnessed_executor(
                llm=llm,
                prompt=prompt,
                config=harness_cfg,
                profile_name=emp.get("name", "default")
            )

            user_prompt = f"### Task Directive:\n{instruction}\n\n"
            if upstream_content:
                user_prompt += f"### Upstream Input Content:\n{upstream_content}\n\n"
            if task_context.get("user_feedback"):
                user_prompt += f"### User Corrections to Apply:\n{task_context.get('user_feedback')}\n\n"
            user_prompt += "Please execute this task thoroughly and output your complete deliverable."

            logger.info(f"[StateGraph] Running AI Employee {emp.get('name')} on node {node_id}")
            result = executor.invoke({"input": user_prompt})
            output_text = result.get("output", "")

            # Save output artifact to designated file if specified
            output_artifact_name = node.get("output_artifact")
            if output_artifact_name:
                out_path = workspace_dir / output_artifact_name
                with open(out_path, "w", encoding="utf-8") as f:
                    f.write(output_text)
                state.state_vars[output_artifact_name] = output_text
                state.state_vars[f"{node_id}_output_path"] = str(out_path)

            state.node_status[node_id] = "DONE"
            state.node_outputs[node_id] = output_text
            return "SUCCESS", output_text

        except Exception as e:
            logger.error(f"[StateGraph] Error executing node {node_id}: {e}", exc_info=True)
            state.node_status[node_id] = "FAILED"
            state.error = str(e)
            return "FAILED", str(e)

    def find_next_node(self, current_node_id: str, last_output: Any, state: GraphExecutionState) -> Optional[str]:
        """
        Determines the next node to transition to based on edge rules and loop limits.
        """
        relevant_edges = [e for e in self.edges if e.get("from") == current_node_id]
        if not relevant_edges:
            return None

        # Check conditional routing
        for edge in relevant_edges:
            condition = edge.get("condition", "ON_SUCCESS")
            to_node = edge.get("to")
            edge_key = f"{current_node_id}->{to_node}"

            if condition == "ON_SUCCESS" or condition == "ALWAYS":
                return to_node

            elif condition == "ON_USER_APPROVAL":
                # Only proceeds if approved
                return to_node

            elif condition == "ON_QA_FAIL":
                # Evaluate QA verdict using Laya System 1 semantic classification
                is_failed = False
                if isinstance(last_output, str) and last_output.strip():
                    try:
                        from src.agents.laya_engine import get_laya_engine
                        from src.agents.laya_config import laya_config
                        engine = get_laya_engine()
                        qa_verdict = engine.classify_intent(
                            text=last_output[:laya_config.max_input_chars],
                            candidates={
                                "PASS": "All tests passed, criteria satisfied, approved, no critical defects",
                                "FAIL": "Tests failed, syntax or runtime errors, bugs found, rework requested"
                            },
                            question_instruction="Did the QA review result in a PASS or a FAIL?",
                            min_confidence=laya_config.confidence_qa_min
                        )
                        is_failed = (qa_verdict.get("choice") == "FAIL")
                    except Exception as e:
                        logger.warning(f"[StateGraph] Laya QA verdict fallback: {e}")
                        lower_out = last_output.lower()
                        is_failed = ("fail" in lower_out or "không đạt" in lower_out or "rework" in lower_out)

                if is_failed:
                    current_loops = state.loop_counters.get(edge_key, 0) + 1
                    max_loops = int(edge.get("max_loops", 3))
                    state.loop_counters[edge_key] = current_loops

                    if current_loops > max_loops:
                        logger.warning(f"[StateGraph] Edge {edge_key} exceeded max_loops ({max_loops}). Triggering fallback.")
                        fallback = edge.get("fallback", "ESCALATE_TO_HUMAN")
                        if fallback == "ESCALATE_TO_HUMAN":
                            state.is_suspended = True
                            state.suspend_reason = f"Loop limit reached between {current_node_id} and {to_node}. Escalating to human."
                            try:
                                from src.utils.notifications import notify_approval_request
                                notify_approval_request(
                                    task_id=0,
                                    project_name=f"Project {self.project_id}",
                                    task_title=f"QA Loop Overflow: {current_node_id} ➔ {to_node}",
                                    assignee_name="Human Oversight",
                                    instruction=f"Vòng lặp phản biện đã đạt giới hạn ({max_loops} lần). Cần Con người vào đánh giá và chỉ đạo hướng giải quyết.",
                                    artifact_preview=str(last_output)
                                )
                            except Exception as e:
                                logger.warning(f"[StateGraph] Error sending escalation notification: {e}")
                            return None
                    else:
                        logger.info(f"[StateGraph] QA Failed. Looping back ({current_loops}/{max_loops}) to {to_node}")
                        return to_node

        # Fallback to the first available target node
        return relevant_edges[0].get("to")

    def run(self, start_node_id: Optional[str] = None, initial_state: Optional[GraphExecutionState] = None) -> GraphExecutionState:
        """
        Runs the graph execution loop until completion or suspension (Human Checkpoint).
        """
        state = initial_state or GraphExecutionState(self.project_id, self.graph_def)
        current_node_id = start_node_id or state.current_node_id or self.get_initial_node_id()

        while current_node_id and not state.is_suspended:
            state.current_node_id = current_node_id
            status, output = self.execute_node(current_node_id, state)

            if status == "SUSPENDED_FOR_HUMAN":
                break
            elif status == "FAILED":
                break

            # Find next step
            next_node_id = self.find_next_node(current_node_id, output, state)
            current_node_id = next_node_id

        return state

    def resume_with_user_input(
        self,
        node_id: str,
        refined_content: str,
        state: GraphExecutionState,
        feedback: Optional[str] = None
    ) -> GraphExecutionState:
        """
        Resumes a suspended graph with user-refined output/artifacts.
        """
        node = self.nodes.get(node_id)
        if not node:
            state.error = f"Node {node_id} not found"
            return state

        output_artifact_name = node.get("output_artifact", f"{node_id}_refined_output.md")
        state.state_vars[output_artifact_name] = refined_content
        if feedback:
            state.state_vars[f"{node_id}_feedback"] = feedback

        state.node_status[node_id] = "DONE"
        state.node_outputs[node_id] = refined_content
        state.is_suspended = False
        state.suspend_reason = None

        # Determine next node and continue running
        next_node_id = self.find_next_node(node_id, refined_content, state)
        return self.run(start_node_id=next_node_id, initial_state=state)
