import inspect
import json
import logging
import re
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel, Field

from src.api.llm import get_llm
from src.api.workflow_sse import workflow_broadcaster
from src.memory.db import memory_db
from src.services.workflow_artifacts import (
    collect_dubbing_info,
    collect_live_batch_progress,
    collect_run_artifacts,
    collect_workflow_runs_history,
    delete_workflow_json_file,
    render_document_preview_html,
    sync_workflow_to_json_file,
)

logger = logging.getLogger(__name__)


class WorkflowGenerateRequest(BaseModel):
    description: str


workflow_router = APIRouter(prefix="/api/workflows", tags=["Workflows"])


class WorkflowTask(BaseModel):
    id: str
    type: Optional[str] = "agent"
    label: str
    prompt: str = ""
    toolName: Optional[str] = None
    condition: Optional[str] = None
    x: float
    y: float
    assignee_id: Optional[str] = None
    # Concurrency & Rate Limiting config (for for_each / batch nodes)
    concurrency_limit: Optional[int] = None
    rate_limit_rpm: Optional[int] = None
    rate_limit_tpm: Optional[int] = None
    min_concurrency: Optional[int] = None


class WorkflowEdge(BaseModel):
    from_node: str = Field(alias="from")
    to_node: str = Field(alias="to")
    label: Optional[str] = None


class WorkflowSaveRequest(BaseModel):
    name: Optional[str] = None
    tasks: List[Dict[str, Any]]
    edges: List[Dict[str, Any]]
    variables: Optional[Dict[str, str]] = None


class WorkflowGenerateDAGRequest(BaseModel):
    prompt: str
    domain: Optional[str] = None
    auto_save: Optional[bool] = True


class WorkflowCoEditRequest(BaseModel):
    instruction: str
    tasks: Optional[List[Dict[str, Any]]] = None
    edges: Optional[List[Dict[str, Any]]] = None


class WorkflowRetryNodeRequest(BaseModel):
    node_id: str
    override_prompt: Optional[str] = None
    variables: Optional[Dict[str, str]] = None


class WorkflowResumeRequest(BaseModel):
    from_node_id: Optional[str] = None
    node_id: Optional[str] = None
    override_prompt: Optional[str] = None
    variables: Optional[Dict[str, str]] = None


class ApprovalDecisionRequest(BaseModel):
    node_id: str
    decision: str  # 'APPROVED' | 'REJECTED'
    feedback: Optional[str] = None


class WorkflowScheduleRequest(BaseModel):
    trigger_type: str = "schedule"
    cron_expression: Optional[str] = "0 8 * * *"
    schedule_kind: str = "cron"
    schedule_interval_minutes: Optional[int] = None
    schedule_status: str = "active"
    deliver_to: str = "local"
    delivery_target: Optional[str] = None


class WorkflowScheduleToggleRequest(BaseModel):
    status: str  # 'active' or 'paused'


_GENERATE_WORKFLOW_PROMPT = """You are an expert AI Architect. Your task is to design a complete multi-agent DAG workflow based on the user's description.
The workflow should consist of tasks (nodes) and edges (directed connections).

Available Node Types:
- "input": Relays initial user input or parameters. Prompt field should explain the input. No tools.
- "agent": Uses an LLM agent to analyze, compose, or make complex decisions. Prompt field is the instruction.
- "tool": Executes a single specific tool directly. Set "toolName" to one of:
  - "web_search": Search the web.
  - "web_extract": Extract webpage content.
  - "read_file": Read local file.
  - "write_file": Write content to a file (only path in temp/ allowed).
  - "terminal": Execute terminal commands.
  - "image_generate": Generate image.
  - "sandbox_execute": Execute code inside a safe sandbox.
  - "run_skill": Execute a skill.
- "router": Evaluates upstream outputs and returns YES or NO. Set "condition" field (not prompt).
- "output": Finalizes output and saves it or presents it to the user.

Edge specifications:
Connections between tasks: {{"from": "node_id", "to": "node_id", "label": "YES/NO/optional_label"}}.

You MUST output a valid JSON object matching the schema below. Do not wrap in markdown (do not use ```json ... ```) or add any extra conversational text. Just the raw JSON.

Schema:
{{
  "crew_id": "lowercase-slug-id-using-hyphens",
  "label": "Human Readable Title (with a relevant emoji)",
  "tasks": [
    {{
      "id": "n1",
      "type": "input",
      "label": "Node Label",
      "prompt": "Description/Prompt details",
      "toolName": "",
      "condition": "",
      "x": 100,
      "y": 300
    }}
  ],
  "edges": [
    {{
      "from": "n1",
      "to": "n2",
      "label": ""
    }}
  ]
}}

Guidelines:
1. Ensure to set smart x and y coordinates so the graph is visually readable on a grid canvas. x should increment from left to right (e.g. 100, 350, 600, 850, 1100), and y can vary based on parallel branches.
2. Mark required variables in prompt/condition by appending '*' to variable name, e.g. {{{{topic*}}}} or {{{{target_market*}}}}.
3. Optional variables should have default values without parentheses, e.g. {{{{level|intermediate}}}} or {{{{output_file|report.md}}}}. Output file variables MUST be ONLY filenames (e.g. report.md), NEVER include directory prefixes like temp/ or ./temp/.
4. Keep the workflow clean, logical, and practical. Write prompt descriptions in Vietnamese.

User Description:
"{description}"
"""


def _parse_json_list_field(raw: Any) -> list:
    return json.loads(raw) if isinstance(raw, str) else (raw or [])


def _reload_workflow_schedules_safe() -> None:
    from src.agents.crons.service import load_workflow_schedules

    try:
        load_workflow_schedules()
    except Exception as e:
        logger.warning(f"Error reloading workflow schedules: {e}")


def _resume_workflow_node_or_404(
    crew_id: str,
    run_id: str,
    node_id: str,
    override_prompt: Optional[str],
    variables: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    from src.agents.workflows.engine import resume_from_node
    from src.agents.workflows.lifecycle import UpstreamNodeError

    try:
        sig = inspect.signature(resume_from_node)
        if "variables" in sig.parameters:
            ok = resume_from_node(crew_id, run_id, node_id, override_prompt, variables=variables)
        else:
            ok = resume_from_node(crew_id, run_id, node_id, override_prompt)
    except UpstreamNodeError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if not ok:
        raise HTTPException(status_code=404, detail="Không thể khôi phục workflow từ node này.")
    return {"status": "resumed", "crew_id": crew_id, "run_id": run_id, "node_id": node_id}


@workflow_router.get("/")
def get_all_workflows():
    return {"workflows": memory_db.get_all_workflows()}


@workflow_router.post("/generate")
def generate_workflow_from_text(payload: WorkflowGenerateRequest):
    """
    Generates a complete multi-agent DAG workflow from a text description using LLM.
    Then auto-saves it to the database so it's immediately available to load/edit/run.
    """
    if not payload.description.strip():
        raise HTTPException(status_code=400, detail="Description cannot be empty")

    prompt = _GENERATE_WORKFLOW_PROMPT.format(description=payload.description)
    raw_text = ""
    try:
        llm = get_llm(index=0)
        response = llm.invoke(prompt)
        raw_text = response.content.strip()

        if raw_text.startswith("```"):
            raw_text = re.sub(r"^```(?:json)?\n", "", raw_text)
            raw_text = re.sub(r"\n```$", "", raw_text)
        raw_text = raw_text.strip()

        workflow_data = json.loads(raw_text)
        crew_id = workflow_data.get("crew_id") or f"ai-gen-{str(uuid.uuid4())[:8]}"
        label = workflow_data.get("label", "AI Generated Workflow")
        tasks = workflow_data.get("tasks", [])
        edges = workflow_data.get("edges", [])

        memory_db.save_workflow(
            crew_id=crew_id,
            tasks=json.dumps(tasks, ensure_ascii=False),
            edges=json.dumps(edges, ensure_ascii=False),
            name=label,
        )
        sync_workflow_to_json_file(crew_id, tasks, edges, label)

        return {
            "status": "success",
            "crewId": crew_id,
            "name": label,
            "tasks": tasks,
            "edges": edges,
        }

    except json.JSONDecodeError:
        raise HTTPException(
            status_code=500,
            detail=f"AI returned invalid JSON response. Please try again. Raw response was: {raw_text[:300]}",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating workflow: {str(e)}")


@workflow_router.post("/generate-dag")
def generate_workflow_dag(payload: WorkflowGenerateDAGRequest):
    """Compiles natural language prompt into a structured DAG with auto-layout coordinates."""
    from src.agents.workflows.compiler import compile_prompt_to_dag

    dag = compile_prompt_to_dag(payload.prompt, payload.domain)
    if payload.auto_save:
        memory_db.save_workflow(
            dag["crew_id"],
            json.dumps(dag["tasks"]),
            json.dumps(dag["edges"]),
            dag.get("name"),
        )
        sync_workflow_to_json_file(dag["crew_id"], dag["tasks"], dag["edges"], dag.get("name"))
    return dag


@workflow_router.get("/preview-document")
def preview_workflow_document(path: str):
    """Converts a .docx or .epub artifact under temp/ to HTML5 for in-browser preview."""
    try:
        html = render_document_preview_html(path)
        return HTMLResponse(content=html)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Preview conversion failed: {exc}")


@workflow_router.post("/{crew_id}/publish-skill")
def publish_workflow_skill(crew_id: str):
    """Packages a workflow as an AI agent tool and publishes it dynamically to AGENT_TOOLS."""
    wf = memory_db.get_workflow(crew_id)
    if not wf:
        raise HTTPException(status_code=404, detail=f"Workflow '{crew_id}' not found")

    tasks = _parse_json_list_field(wf.get("tasks"))
    edges = _parse_json_list_field(wf.get("edges"))
    name = wf.get("name") or crew_id

    from src.agents.workflows.toolizer import publish_workflow_as_tool

    return publish_workflow_as_tool(crew_id, name, tasks, edges)


@workflow_router.post("/{crew_id}/co-edit")
def coedit_workflow_endpoint(crew_id: str, payload: WorkflowCoEditRequest):
    """Co-edits an existing DAG workflow based on user prompt instruction."""
    tasks = payload.tasks
    edges = payload.edges
    if tasks is None or edges is None:
        wf = memory_db.get_workflow(crew_id)
        if not wf:
            raise HTTPException(status_code=404, detail=f"Workflow '{crew_id}' not found")
        tasks = _parse_json_list_field(wf.get("tasks"))
        edges = _parse_json_list_field(wf.get("edges"))

    from src.agents.workflows.compiler import coedit_workflow_dag

    return coedit_workflow_dag(payload.instruction, tasks, edges, crew_id=crew_id)


@workflow_router.get("/{crew_id}")
def get_workflow(crew_id: str):
    wf = memory_db.get_workflow(crew_id)
    if not wf:
        return {"crewId": crew_id, "name": "Untitled Workflow", "tasks": [], "edges": []}
    return {
        "crewId": wf["crew_id"],
        "name": wf.get("name", "Untitled Workflow"),
        "tasks": _parse_json_list_field(wf.get("tasks")),
        "edges": _parse_json_list_field(wf.get("edges")),
        "trigger_type": wf.get("trigger_type") or "manual",
        "cron_expression": wf.get("cron_expression"),
        "schedule_kind": wf.get("schedule_kind") or "cron",
        "schedule_interval_minutes": wf.get("schedule_interval_minutes"),
        "schedule_status": wf.get("schedule_status") or "paused",
        "next_run_at": wf.get("next_run_at"),
        "last_run_at": wf.get("last_run_at"),
        "deliver_to": wf.get("deliver_to") or "local",
        "delivery_target": wf.get("delivery_target"),
    }


@workflow_router.put("/{crew_id}")
def save_workflow(crew_id: str, payload: WorkflowSaveRequest):
    memory_db.save_workflow(crew_id, json.dumps(payload.tasks), json.dumps(payload.edges), payload.name)
    sync_workflow_to_json_file(crew_id, payload.tasks, payload.edges, payload.name, payload.variables)
    return {"status": "success"}


@workflow_router.delete("/{crew_id}")
def delete_workflow(crew_id: str):
    memory_db.delete_workflow(crew_id)
    delete_workflow_json_file(crew_id)
    return {"status": "deleted"}


@workflow_router.post("/{crew_id}/dispatch")
def dispatch_workflow(crew_id: str, payload: WorkflowSaveRequest):
    from src.agents.orchestrator import dispatch_workflow_layer
    from src.agents.workflows.preflight import run_workflow_preflight
    from src.api.tools.workflow_tools import resolve_workflow_vars

    tasks = payload.tasks
    vars_dict = payload.variables or {}
    for t in tasks:
        for field in ("prompt", "condition"):
            if isinstance(t.get(field), str):
                t[field] = resolve_workflow_vars(t[field], vars_dict)

    preflight = run_workflow_preflight(tasks)
    if not preflight["ok"]:
        raise HTTPException(status_code=503, detail="\n".join(preflight["errors"]))

    run_id = str(uuid.uuid4())
    if vars_dict:
        from src.agents.workflows.lifecycle import save_run_variables

        save_run_variables(crew_id, run_id, vars_dict)
    try:
        sig = inspect.signature(dispatch_workflow_layer)
        if "run_id" in sig.parameters or any(
            p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()
        ):
            dispatch_workflow_layer(crew_id, tasks, payload.edges, run_id=run_id)
        else:
            dispatch_workflow_layer(crew_id, tasks, payload.edges)
    except Exception as dispatch_err:
        logger.warning(f"Signature-based dispatch failed, using fallback: {dispatch_err}")
        dispatch_workflow_layer(crew_id, tasks, payload.edges)
    return {"status": "started", "run_id": run_id}


@workflow_router.get("/{crew_id}/results")
def get_workflow_results(crew_id: str, run_id: Optional[str] = None):
    results = memory_db.get_workflow_results(crew_id, run_id=run_id)
    for row in results:
        if row.get("status") == "running" and row.get("node_id") == "translate-batches":
            live_steps = collect_live_batch_progress(crew_id, run_id)
            if live_steps:
                row["steps"] = json.dumps(live_steps, ensure_ascii=False)
    return {"crewId": crew_id, "runId": run_id, "results": results}


@workflow_router.post("/{crew_id}/runs/{run_id}/retry-node")
def retry_failed_node(crew_id: str, run_id: str, payload: WorkflowRetryNodeRequest):
    return _resume_workflow_node_or_404(
        crew_id, run_id, payload.node_id, payload.override_prompt, payload.variables
    )


@workflow_router.post("/{crew_id}/runs/{run_id}/resume")
def resume_workflow_from_node(crew_id: str, run_id: str, payload: WorkflowResumeRequest):
    target_node = payload.from_node_id or payload.node_id
    if not target_node:
        raise HTTPException(status_code=400, detail="from_node_id hoặc node_id là bắt buộc.")
    return _resume_workflow_node_or_404(
        crew_id, run_id, target_node, payload.override_prompt, payload.variables
    )


@workflow_router.post("/{crew_id}/runs/{run_id}/approve")
def approve_workflow_node(crew_id: str, run_id: str, payload: ApprovalDecisionRequest):
    from src.agents.workflows.engine import resume_after_approval

    if not resume_after_approval(crew_id, run_id, payload.node_id, payload.decision, payload.feedback):
        raise HTTPException(status_code=400, detail="Không thể xử lý quyết định phê duyệt.")
    return {"status": "success", "decision": payload.decision}


@workflow_router.get("/{crew_id}/stream/{run_id}")
async def stream_workflow_execution(crew_id: str, run_id: str):
    queue = workflow_broadcaster.subscribe(run_id)

    async def event_generator():
        try:
            while True:
                msg = await queue.get()
                yield f"event: {msg['event']}\ndata: {json.dumps(msg['data'], ensure_ascii=False)}\n\n"
                if msg["event"] == "workflow_finished":
                    break
        finally:
            workflow_broadcaster.unsubscribe(run_id, queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@workflow_router.get("/{crew_id}/dubbing-info")
def get_dubbing_info(crew_id: str, run_id: Optional[str] = None):
    """Returns verified runtime artifacts for video dubbing preview."""
    return collect_dubbing_info(crew_id, run_id, memory_db)


@workflow_router.get("/{crew_id}/artifacts")
def get_workflow_run_artifacts(crew_id: str, run_id: Optional[str] = None):
    """Returns verified output deliverable files for a workflow run."""
    return collect_run_artifacts(crew_id, run_id)


@workflow_router.get("/{crew_id}/trace")
def get_workflow_trace(crew_id: str, run_id: Optional[str] = None):
    """Human-readable structured trace for observability."""
    results = memory_db.get_workflow_results(crew_id, run_id=run_id)
    icons = {"done": "✅", "error": "❌", "skipped": "⏭️", "aborted": "🚫", "running": "⏳"}
    trace_lines = []
    total_ms = 0
    for r in results:
        ms = r.get("duration_ms") or 0
        total_ms += ms
        trace_lines.append({
            "node_id": r["node_id"],
            "node_type": r.get("node_type", "unknown"),
            "status": r["status"],
            "duration_ms": ms,
            "icon": icons.get(r["status"], "❓"),
            "updated_at": r.get("updated_at", ""),
        })
    return {"crewId": crew_id, "total_duration_ms": total_ms, "nodes": trace_lines}


@workflow_router.post("/{crew_id}/stop")
@workflow_router.post("/stop/{crew_id}")
def stop_workflow(crew_id: str):
    """Stops and cancels an in-progress workflow execution."""
    from src.agents.orchestrator import stop_workflow_execution

    return {"status": "stopped", "crewId": crew_id, "success": stop_workflow_execution(crew_id)}


@workflow_router.post("/{crew_id}/schedule")
def configure_workflow_schedule(crew_id: str, payload: WorkflowScheduleRequest):
    if payload.trigger_type == "schedule":
        from src.agents.crons.trigger import parse_schedule_trigger

        try:
            parse_schedule_trigger({
                "schedule_kind": payload.schedule_kind,
                "cron_expression": payload.cron_expression,
                "schedule_interval_minutes": payload.schedule_interval_minutes,
            })
        except Exception as val_err:
            raise HTTPException(status_code=400, detail=f"Cấu hình lịch trình không hợp lệ: {val_err}")

    success = memory_db.automation_repo.update_workflow_schedule(
        crew_id=crew_id,
        trigger_type=payload.trigger_type,
        cron_expression=payload.cron_expression,
        schedule_status=payload.schedule_status,
        deliver_to=payload.deliver_to,
        delivery_target=payload.delivery_target,
        schedule_kind=payload.schedule_kind,
        schedule_interval_minutes=payload.schedule_interval_minutes,
    )
    if not success:
        raise HTTPException(status_code=404, detail="Workflow not found")

    _reload_workflow_schedules_safe()
    return {"status": "success", "crew_id": crew_id}


@workflow_router.post("/{crew_id}/schedule/toggle")
def toggle_workflow_schedule_status(crew_id: str, payload: WorkflowScheduleToggleRequest):
    if not memory_db.automation_repo.toggle_workflow_schedule(crew_id, payload.status):
        raise HTTPException(status_code=404, detail="Workflow not found")

    _reload_workflow_schedules_safe()
    return {"status": "success", "crew_id": crew_id, "schedule_status": payload.status}


@workflow_router.get("/{crew_id}/runs")
def get_workflow_runs(crew_id: str):
    """Returns historical execution runs for a workflow."""
    return {"runs": collect_workflow_runs_history(crew_id, memory_db)}
