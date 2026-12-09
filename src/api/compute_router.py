"""
src/api/compute_router.py - FastAPI router for Compute Bridge and Permissions Management.
"""

from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from src.compute.bridge import compute_bridge
from src.memory.db import memory_db

compute_router = APIRouter(prefix="/api/compute", tags=["compute"])


class ComputePermissionsUpdate(BaseModel):
    enabled: Optional[bool] = True
    allow_browser: Optional[bool] = True
    allow_files: Optional[bool] = True
    allow_shell: Optional[bool] = False


class ComputeActionRequest(BaseModel):
    agent_id: str
    request: str
    call_id: Optional[str] = "standalone_compute"


@compute_router.get("/permissions/{agent_id}")
async def get_compute_permissions(agent_id: str):
    return memory_db.get_agent_compute_permissions(agent_id)


@compute_router.put("/permissions/{agent_id}")
async def update_compute_permissions(agent_id: str, req: ComputePermissionsUpdate):
    try:
        updated = memory_db.set_agent_compute_permissions(
            agent_id=agent_id,
            enabled=req.enabled if req.enabled is not None else True,
            allow_browser=req.allow_browser if req.allow_browser is not None else True,
            allow_files=req.allow_files if req.allow_files is not None else True,
            allow_shell=req.allow_shell if req.allow_shell is not None else False
        )
        return {"status": "ok", "permissions": updated}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@compute_router.post("/action")
async def execute_compute_action(req: ComputeActionRequest):
    try:
        output = await compute_bridge.execute_compute(
            call_id=req.call_id or "standalone_compute",
            agent_id=req.agent_id,
            request=req.request
        )
        return {"status": "ok", "result": output}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
