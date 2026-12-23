import logging
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from src.sandbox.manager import sandbox_manager
from src.memory.db import memory_db
from src.api.common.exceptions import InternalServiceError

logger = logging.getLogger(__name__)

sandbox_router = APIRouter(prefix="/api/sandbox", tags=["Sandbox Agent Computers"])


class ReleaseTakeoverRequest(BaseModel):
    handover_note: Optional[str] = ""


class ExecuteCommandRequest(BaseModel):
    command: str
    timeout: Optional[int] = 30


@sandbox_router.get("/list")
async def list_sandboxes() -> Dict[str, Any]:
    """Lists all active agent sandboxes and their status."""
    sandboxes = memory_db.list_sandboxes()
    return {"sandboxes": sandboxes}


@sandbox_router.get("/{agent_id}/status")
async def get_sandbox_status(agent_id: str) -> Dict[str, Any]:
    """Retrieves status and metadata for a specific agent sandbox."""
    sbox = memory_db.get_sandbox(agent_id)
    if not sbox:
        # Auto-provision on demand
        sandbox_manager.ensure_sandbox(agent_id)
        sbox = memory_db.get_sandbox(agent_id)
    return {"sandbox": sbox}


@sandbox_router.post("/{agent_id}/takeover")
async def request_takeover(agent_id: str, operator_name: Optional[str] = "user") -> Dict[str, Any]:
    """Grants human control over the agent sandbox and pauses autonomous commands."""
    try:
        res = sandbox_manager.request_takeover(agent_id, user_id=operator_name or "user")
        return res
    except Exception as e:
        logger.error(f"Failed to takeover sandbox for {agent_id}: {e}")
        raise InternalServiceError("Failed to takeover sandbox")


@sandbox_router.post("/{agent_id}/release")
async def release_takeover(agent_id: str, payload: ReleaseTakeoverRequest) -> Dict[str, Any]:
    """Releases human control and resumes autonomous agent loop with handover note."""
    try:
        res = sandbox_manager.release_takeover(agent_id, handover_note=payload.handover_note or "")
        return res
    except Exception as e:
        logger.error(f"Failed to release sandbox for {agent_id}: {e}")
        raise InternalServiceError("Failed to release sandbox")


@sandbox_router.get("/{agent_id}/logs")
async def get_sandbox_logs(agent_id: str, limit: int = Query(50, ge=1, le=200)) -> Dict[str, Any]:
    """Retrieves audit trail events for the specified agent sandbox."""
    logs = memory_db.list_sandbox_audit_logs(agent_id, limit=limit)
    return {"logs": logs}


@sandbox_router.get("/{agent_id}/files")
async def list_sandbox_files(agent_id: str, subpath: Optional[str] = "") -> Dict[str, Any]:
    """Lists files inside the agent's sandbox safely."""
    try:
        files = sandbox_manager.list_files(agent_id, subpath=subpath or "")
        return {"files": files}
    except PermissionError as pe:
        raise HTTPException(status_code=403, detail=str(pe))
    except Exception as e:
        logger.error(f"Error listing sandbox files for {agent_id}: {e}")
        raise InternalServiceError("Failed to list sandbox files")


@sandbox_router.post("/{agent_id}/exec")
async def exec_sandbox_command(agent_id: str, payload: ExecuteCommandRequest) -> Dict[str, Any]:
    """
    Executes a command inside the agent's sandbox.
    Returns 409 Conflict immediately if a human operator currently holds takeover control
    (bot actions are refused rather than queued while a person is driving).
    """
    sbox = memory_db.get_sandbox(agent_id)
    if isinstance(sbox, dict):
        status = str(sbox.get("status") or "").lower()
        takeover_by = sbox.get("takeover_by") or sbox.get("human_operator")
        if status in ("takeover", "paused_takeover", "human_control") or bool(sbox.get("is_takeover")):
            raise HTTPException(
                status_code=409,
                detail=f"Sandbox '{agent_id}' is currently under human control"
                + (f" ({takeover_by})." if takeover_by else ".")
                + " Release control before running Bot commands.",
            )

    try:
        output = sandbox_manager.execute_command(
            agent_id=agent_id,
            command=payload.command,
            timeout=payload.timeout or 30
        )
        return {"output": output}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error executing command in sandbox for {agent_id}: {e}")
        raise InternalServiceError("Failed to execute sandbox command")
