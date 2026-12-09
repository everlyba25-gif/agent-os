from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from src.memory.db import memory_db

mcp_router = APIRouter()

class McpServerCreate(BaseModel):
    name: str
    command: str
    args: Optional[str] = ""
    env_vars: Optional[str] = ""

class McpServerStatusUpdate(BaseModel):
    status: str

@mcp_router.get("/mcp")
async def get_mcp_servers():
    try:
        servers = memory_db.get_all_mcp_servers()
        return {"servers": servers}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@mcp_router.post("/mcp")
async def add_mcp_server(server: McpServerCreate):
    try:
        server_id = memory_db.add_mcp_server(
            name=server.name,
            command=server.command,
            args=server.args,
            env_vars=server.env_vars
        )
        return {"status": "ok", "id": server_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@mcp_router.put("/mcp/{server_id}/status")
async def update_mcp_status(server_id: int, req: McpServerStatusUpdate):
    try:
        memory_db.update_mcp_server_status(server_id, req.status)
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@mcp_router.delete("/mcp/{server_id}")
async def delete_mcp_server(server_id: int):
    try:
        memory_db.delete_mcp_server(server_id)
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
