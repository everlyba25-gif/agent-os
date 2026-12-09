"""
Patterns Router — API Endpoints for Collaboration Patterns & Workflow Blueprints
==================================================================================
Manages creation, retrieval, and project deployment of multi-agent collaboration patterns.
"""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
import json
import logging

from src.memory.db import memory_db

logger = logging.getLogger(__name__)

patterns_router = APIRouter(prefix="/patterns", tags=["patterns"])


class PatternPayload(BaseModel):
    id: str
    name: str
    description: Optional[str] = ""
    category: Optional[str] = "Development"
    graph_definition: Dict[str, Any] = Field(default_factory=dict)


class ApplyPatternPayload(BaseModel):
    project_id: int
    phase_name: Optional[str] = None


@patterns_router.get("")
async def list_patterns():
    """List all available collaboration patterns."""
    try:
        patterns = memory_db.get_patterns()
        for p in patterns:
            if isinstance(p.get("graph_definition_json"), str):
                try:
                    p["graph_definition"] = json.loads(p["graph_definition_json"])
                except Exception:
                    p["graph_definition"] = {}
        return {"patterns": patterns}
    except Exception as e:
        logger.exception("Failed to list patterns")
        raise HTTPException(status_code=500, detail=str(e))


@patterns_router.get("/{pattern_id}")
async def get_pattern(pattern_id: str):
    """Retrieve details for a single pattern."""
    pat = memory_db.get_pattern(pattern_id)
    if not pat:
        raise HTTPException(status_code=404, detail="Pattern not found")
    if isinstance(pat.get("graph_definition_json"), str):
        try:
            pat["graph_definition"] = json.loads(pat["graph_definition_json"])
        except Exception:
            pat["graph_definition"] = {}
    return {"pattern": pat}


@patterns_router.post("")
async def create_or_update_pattern(payload: PatternPayload):
    """Create or update a collaboration pattern with topological graph validation."""
    from src.agents.autonomy import validate_collaboration_graph
    
    if payload.graph_definition:
        is_valid, err = validate_collaboration_graph(payload.graph_definition)
        if not is_valid:
            raise HTTPException(status_code=400, detail=f"Invalid graph topology: {err}")

    try:
        data = {
            "id": payload.id,
            "name": payload.name,
            "description": payload.description,
            "category": payload.category,
            "graph_definition": payload.graph_definition
        }
        saved = memory_db.save_pattern(data)
        if isinstance(saved.get("graph_definition_json"), str):
            try:
                saved["graph_definition"] = json.loads(saved["graph_definition_json"])
            except Exception:
                saved["graph_definition"] = {}
        return {"status": "success", "pattern": saved}
    except Exception as e:
        logger.exception("Failed to save pattern")
        raise HTTPException(status_code=500, detail=str(e))


@patterns_router.put("/{pattern_id}")
async def update_pattern_api(pattern_id: str, payload: PatternPayload):
    """Updates an existing collaboration pattern."""
    payload.id = pattern_id
    return await create_or_update_pattern(payload)


@patterns_router.get("/{pattern_id}/export")
async def export_pattern_api(pattern_id: str):
    """Exports a pattern definition as JSON."""
    from src.agents.autonomy import export_pattern_to_json
    pat = memory_db.get_pattern(pattern_id)
    if not pat:
        raise HTTPException(status_code=404, detail="Pattern not found")
    if isinstance(pat.get("graph_definition_json"), str):
        try:
            pat["graph_definition"] = json.loads(pat["graph_definition_json"])
        except Exception:
            pat["graph_definition"] = {}
    return {"status": "success", "json": export_pattern_to_json(pat)}


@patterns_router.post("/import")
async def import_pattern_api(body: dict):
    """Imports a pattern from JSON payload."""
    from src.agents.autonomy import import_pattern_from_json
    json_str = body.get("json") or json.dumps(body)
    try:
        imported = import_pattern_from_json(json_str)
        saved = memory_db.save_pattern(imported)
        return {"status": "success", "pattern": saved}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@patterns_router.delete("/{pattern_id}")
async def delete_pattern(pattern_id: str):
    """Delete a collaboration pattern."""
    deleted = memory_db.delete_pattern(pattern_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Pattern not found or deletion failed")
    return {"status": "success", "deleted_id": pattern_id}


@patterns_router.post("/{pattern_id}/apply-to-project")
async def apply_pattern_to_project(pattern_id: str, payload: ApplyPatternPayload):
    """
    Applies a Collaboration Pattern to a Project by:
    1. Creating a new Project Phase.
    2. Spawning all defined Nodes as Kanban tasks with proper assignees,
       dependencies (blocked_by), and input/output contracts.
    """
    pat = memory_db.get_pattern(pattern_id)
    if not pat:
        raise HTTPException(status_code=404, detail="Pattern not found")

    try:
        graph_def = json.loads(pat.get("graph_definition_json") or "{}")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid pattern graph definition")

    nodes = graph_def.get("nodes", [])
    edges = graph_def.get("edges", [])
    if not nodes:
        raise HTTPException(status_code=400, detail="Pattern has no nodes defined")

    project_id = payload.project_id
    phase_name = payload.phase_name or f"Phase: {pat.get('name')}"

    # 1. Create new project phase
    phase = memory_db.create_project_phase(
        project_id=project_id,
        name=phase_name,
        description=pat.get("description", ""),
        order_index=1
    )
    phase_id = phase["id"]

    from src.api.kanban_router import instantiate_pattern_tasks

    created_tasks = instantiate_pattern_tasks(
        project_id=project_id,
        phase_id=phase_id,
        feature_id=None,
        feature_name=pat.get("name", "Pattern"),
        pattern_graph_def=graph_def
    )

    return {
        "status": "success",
        "phase": phase,
        "tasks_created_count": len(created_tasks),
        "tasks": created_tasks
    }

