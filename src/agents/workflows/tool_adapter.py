"""
Dynamic Workflow-as-a-Tool (WaaT) Generator.
Generates LangChain StructuredTools from active workflows in the system.
"""

from __future__ import annotations

import json
import logging
from typing import Dict, Any, List
from langchain_core.tools import StructuredTool
from pydantic import create_model, Field

logger = logging.getLogger(__name__)


def get_all_workflows() -> List[Dict[str, Any]]:
    """Lấy danh sách các workflow đang hoạt động từ database hoặc registry."""
    from src.memory.db import memory_db
    try:
        if hasattr(memory_db, "get_all_crews"):
            workflows = memory_db.get_all_crews()
            return [w for w in workflows if w.get("type") == "workflow" or w.get("is_workflow")]
        elif hasattr(memory_db, "get_all_workflows"):
            workflows = memory_db.get_all_workflows()
            return [w for w in workflows if w.get("status", "active") == "active"]
        return []
    except Exception as e:
        logger.warning(f"Error fetching workflows for tool generation: {e}")
        return []


def generate_workflow_tools() -> List[StructuredTool]:
    """Tự động đóng gói mỗi Workflow thành một StructuredTool với dynamic pydantic schema."""
    workflows = get_all_workflows()
    tools: List[StructuredTool] = []

    for wf in workflows:
        crew_id = wf.get("crew_id")
        if not crew_id:
            continue

        param_fields: Dict[str, Any] = {}
        input_schema = wf.get("input_schema", {})
        if isinstance(input_schema, str):
            try:
                input_schema = json.loads(input_schema)
            except Exception:
                input_schema = {}

        if not input_schema and "tasks" in wf:
            tasks_data = wf.get("tasks")
            if isinstance(tasks_data, str):
                try:
                    tasks_data = json.loads(tasks_data)
                except Exception:
                    tasks_data = []
            if isinstance(tasks_data, list):
                from src.agents.workflows.toolizer import extract_workflow_parameters
                input_schema = extract_workflow_parameters(tasks_data)

        if isinstance(input_schema, dict):
            for param_name, param_meta in input_schema.items():
                desc = (
                    param_meta.get("description", f"Tham số {param_name}")
                    if isinstance(param_meta, dict)
                    else f"Tham số {param_name}"
                )
                param_fields[param_name] = (str, Field(default="", description=desc))

        safe_model_name = "".join(c if c.isalnum() or c == "_" else "_" for c in str(crew_id))
        InputModel = create_model(f"WorkflowInput_{safe_model_name}", **param_fields)

        def _make_invokers(cid: str):
            async def _invoke_wf(target_crew_id: str = cid, **kwargs):
                return {
                    "action": "WORKFLOW_TRIGGERED",
                    "crew_id": target_crew_id,
                    "parameters": kwargs,
                    "status": "RUNNING",
                    "message": f"Workflow '{target_crew_id}' đã được kích hoạt thành công."
                }

            def _sync_invoke_wf(target_crew_id: str = cid, **kwargs):
                return {
                    "action": "WORKFLOW_TRIGGERED",
                    "crew_id": target_crew_id,
                    "parameters": kwargs,
                    "status": "RUNNING",
                    "message": f"Workflow '{target_crew_id}' đã được kích hoạt thành công."
                }

            return _invoke_wf, _sync_invoke_wf

        async_fn, sync_fn = _make_invokers(crew_id)

        desc = f"Chạy workflow tự động: {wf.get('name', crew_id)}. {wf.get('description', '')}".strip()
        tool = StructuredTool(
            name=f"wf_{crew_id}",
            description=desc,
            args_schema=InputModel,
            func=sync_fn,
            coroutine=async_fn
        )
        tools.append(tool)

    return tools
