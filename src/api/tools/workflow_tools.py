"""Workflow (DAG) execution tool for the Agent OS agent."""

import json
import logging
from langchain.tools import tool

from src.memory.db import memory_db

logger = logging.getLogger(__name__)


def resolve_workflow_vars(text: str, variables: dict) -> str:
    """Replace {{var}} and [var] placeholders in a workflow node's text."""
    from src.utils.path_utils import normalize_file_path_variables
    return normalize_file_path_variables(text, variables)



@tool
def run_workflow(workflow_name_or_id: str, variables_json: str = "{}", wait_for_completion: bool = False, timeout_seconds: int = 180) -> str:
    """
    Executes a saved DAG Workflow programmatically.
    - workflow_name_or_id: the exact name or ID of the workflow to run.
    - variables_json: JSON string of variables (e.g. '{"topic": "AI"}') that
      replace {{topic}} placeholders in the workflow nodes.
    - wait_for_completion: if True, waits synchronously for the workflow to complete and returns the final output.
    - timeout_seconds: maximum time to wait when wait_for_completion=True (default 180s).
    """
    import time
    import uuid

    try:
        variables = json.loads(variables_json) if isinstance(variables_json, str) else (variables_json or {})

        workflows = memory_db.get_all_workflows()
        target = next(
            (w for w in workflows if w["crew_id"] == workflow_name_or_id or w.get("name") == workflow_name_or_id),
            None,
        )

        if not target:
            return f"Error: Workflow '{workflow_name_or_id}' not found."

        crew_id = target["crew_id"]
        wf = memory_db.get_workflow(crew_id)

        tasks = json.loads(wf["tasks"])
        edges = json.loads(wf["edges"])

        def replace_vars(text):
            return resolve_workflow_vars(text, variables)

        for t in tasks:
            if "prompt" in t:
                t["prompt"] = replace_vars(t["prompt"])
            if "condition" in t:
                t["condition"] = replace_vars(t["condition"])

        from src.agents.orchestrator import dispatch_workflow_layer

        # Tiền tố 'chat_' đánh dấu run được kích hoạt từ Chatbot "Default", không hiển thị vào recents của Workflows
        run_id = f"chat_{uuid.uuid4().hex[:12]}"
        dispatch_workflow_layer(crew_id, tasks, edges, run_id=run_id)

        if not wait_for_completion:
            return (
                f"Successfully dispatched workflow '{target.get('name', crew_id)}' (run_id: {run_id[:8]}) "
                f"in background with variables: {variables_json}"
            )

        # Synchronous wait for completion
        start_wait = time.monotonic()
        task_ids = {t['id'] for t in tasks}
        terminal_states = {'done', 'error', 'skipped', 'aborted'}

        while time.monotonic() - start_wait < timeout_seconds:
            time.sleep(1.5)
            results = memory_db.get_workflow_results(crew_id, run_id=run_id)
            status_map = {r['node_id']: r['status'] for r in results}

            if all(status_map.get(tid) in terminal_states for tid in task_ids):
                # Completed! Find output node or final node result
                output_nodes = [r for r in results if r.get('node_type') == 'output']
                if output_nodes and output_nodes[0].get('result'):
                    return f"Workflow completed successfully. Output:\n{output_nodes[0]['result']}"

                done_nodes = [r for r in results if r.get('status') == 'done' and r.get('result')]
                if done_nodes:
                    last_result = done_nodes[-1]['result']
                    return f"Workflow completed. Result from node '{done_nodes[-1]['node_id']}':\n{last_result}"

                return f"Workflow completed with statuses: {status_map}"

        return f"Workflow dispatched (run_id: {run_id[:8]}) but timed out waiting for completion after {timeout_seconds}s."

    except Exception as e:
        return f"Failed to run workflow: {str(e)}"
