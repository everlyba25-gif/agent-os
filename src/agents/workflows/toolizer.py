"""
Workflow Toolizer for Unified Workflow Studio.
Converts any DAG workflow into an executable AI Agent Tool (OpenAI Function Calling schema).
"""

from __future__ import annotations
import re
import json
import logging
from typing import List, Dict, Any, Optional

from langchain_core.tools import StructuredTool
from pydantic import create_model, Field

from src.api.tools import AGENT_TOOLS

logger = logging.getLogger(__name__)


def extract_workflow_parameters(tasks: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """Extracts all dynamic placeholders {{var*}} and {{var|default}} from tasks."""
    params: Dict[str, Dict[str, Any]] = {}

    regex = r"\{\{([^}]+)\}\}"
    for t in tasks:
        prompt_text = t.get("prompt") or ""
        matches = re.findall(regex, prompt_text)
        for m in matches:
            raw = m.strip()
            parts = [s.strip() for s in raw.split("|", 1)]
            name_part = parts[0]
            default_val = parts[1] if len(parts) > 1 else None

            is_required = False
            if name_part.endswith("*"):
                is_required = True
                name_part = name_part[:-1].strip()

            # Ignore internal DAG runtime placeholders (for_each item, node/variable references)
            is_internal = (
                name_part in ("item", "item_index")
                or name_part.startswith(("item.", "nodes.", "variables.", "vars."))
            )
            if name_part and not is_internal and name_part not in params:
                param_type = "string"
                if re.search(r"num|count|limit|retries|delay|timeout|tokens", name_part, re.I) or (default_val and default_val.isdigit()):
                    param_type = "number"
                elif re.search(r"is_|has_|flag|enable|disable", name_part, re.I):
                    param_type = "boolean"

                params[name_part] = {
                    "type": param_type,
                    "required": is_required,
                    "default": default_val,
                    "description": f"Workflow variable: {name_part}",
                }

    return params


def generate_workflow_tool_schema(crew_id: str, name: str, tasks: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Builds OpenAI Function Calling Schema for this workflow."""
    clean_id = re.sub(r"[^a-zA-Z0-9_]", "_", crew_id).strip("_").lower()
    tool_name = f"run_workflow_{clean_id}"

    params = extract_workflow_parameters(tasks)
    properties: Dict[str, Any] = {}
    required: List[str] = []

    for pname, pinfo in params.items():
        prop_def: Dict[str, Any] = {
            "type": pinfo["type"],
            "description": pinfo["description"],
        }
        if pinfo.get("default") is not None:
            prop_def["default"] = pinfo["default"]
        properties[pname] = prop_def

        if pinfo.get("required"):
            required.append(pname)

    schema = {
        "name": tool_name,
        "description": f"Chạy quy trình workflow '{name}' ({crew_id}). Tự động thực thi các bước theo DAG.",
        "parameters": {
            "type": "object",
            "properties": properties,
            "required": required,
        },
    }
    return schema


def publish_workflow_as_tool(
    crew_id: str,
    name: str,
    tasks: List[Dict[str, Any]],
    edges: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Packages and registers a workflow as an executable tool in AGENT_TOOLS."""
    schema = generate_workflow_tool_schema(crew_id, name, tasks)
    tool_name = schema["name"]

    def _execute_workflow_tool(**kwargs) -> str:
        from src.agents.workflows.engine import dispatch_workflow_layer
        import uuid
        # Tiền tố 'chat_' đánh dấu run được kích hoạt từ Chatbot "Default", không hiển thị vào recents của Workflows
        run_id = f"chat_{uuid.uuid4().hex[:12]}"
        logger.info(f"[Toolizer] Invoking workflow '{crew_id}' as tool '{tool_name}' with vars: {kwargs}")
        
        # Inject tool arguments into input variables
        from src.api.tools.workflow_tools import resolve_workflow_vars
        adapted_tasks = []
        for t in tasks:
            t_copy = dict(t)
            if "prompt" in t_copy and isinstance(t_copy["prompt"], str):
                t_copy["prompt"] = resolve_workflow_vars(t_copy["prompt"], kwargs)
            adapted_tasks.append(t_copy)

        dispatch_workflow_layer(crew_id, adapted_tasks, edges, run_id=run_id)
        return json.dumps({
            "status": "dispatched",
            "crew_id": crew_id,
            "run_id": run_id,
            "message": f"Quy trình '{name}' đã được khởi chạy với mã {run_id}."
        }, ensure_ascii=False)

    # Register StructuredTool into AGENT_TOOLS list
    tool_instance = StructuredTool.from_function(
        func=_execute_workflow_tool,
        name=tool_name,
        description=schema["description"],
    )

    replaced = False
    for i, t in enumerate(AGENT_TOOLS):
        if getattr(t, "name", None) == tool_name:
            AGENT_TOOLS[i] = tool_instance
            replaced = True
            break
    if not replaced:
        AGENT_TOOLS.append(tool_instance)

    logger.info(f"[Toolizer] Registered dynamic workflow tool: {tool_name}")

    return {
        "status": "published",
        "tool_name": tool_name,
        "schema": schema,
    }
