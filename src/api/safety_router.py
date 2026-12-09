from fastapi import APIRouter, HTTPException
from src.safety.checkpoint import rollback_checkpoint
import logging

logger = logging.getLogger(__name__)
safety_router = APIRouter(prefix="/safety", tags=["safety"])

@safety_router.post("/rollback")
async def trigger_rollback():
    try:
        result = rollback_checkpoint()
        if "Failed" in result:
            raise HTTPException(status_code=500, detail=result)
        return {"status": "ok", "message": result}
    except Exception as e:
        logger.error(f"Error triggering rollback: {e}")
        raise HTTPException(status_code=500, detail=str(e))
