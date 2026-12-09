import logging
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from src.learning.engine import continuous_learning_engine

logger = logging.getLogger(__name__)

learning_router = APIRouter(prefix="/api/learning", tags=["Local Continuous Learning"])


class ApproveProposalRequest(BaseModel):
    review_note: Optional[str] = "Approved by operator"


class RejectProposalRequest(BaseModel):
    reason: Optional[str] = "Rejected by operator"


@learning_router.post("/reflect")
async def trigger_reflection(limit: int = Query(10, ge=1, le=50)) -> Dict[str, Any]:
    """Triggers local self-reflection to scan recent sessions and extract skill proposals."""
    try:
        proposals = continuous_learning_engine.scan_and_reflect(limit=limit)
        return {
            "success": True,
            "proposals_found": len(proposals),
            "proposals": proposals
        }
    except Exception as e:
        logger.error(f"Error during local reflection: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@learning_router.get("/proposals")
async def list_proposals(status: Optional[str] = Query(None)) -> Dict[str, Any]:
    """Lists learned skill proposals, optionally filtered by status ('PROPOSED', 'APPROVED', 'REJECTED')."""
    proposals = continuous_learning_engine.list_proposals(status=status)
    return {"proposals": proposals}


@learning_router.get("/proposals/{proposal_id}")
async def get_proposal(proposal_id: str) -> Dict[str, Any]:
    """Retrieves full details and draft content for a specific proposal."""
    from src.memory.db import memory_db
    proposal = memory_db.get_learned_skill_proposal(proposal_id)
    if not proposal:
        raise HTTPException(status_code=404, detail=f"Proposal '{proposal_id}' not found.")
    
    # Read draft file content if available
    draft_content = ""
    draft_path = proposal.get("draft_file_path")
    if draft_path and open:
        try:
            with open(draft_path, "r", encoding="utf-8") as f:
                draft_content = f.read()
        except Exception as _exc:
            logger.debug(f"Suppressed exception in learning_router.py: {_exc}")

    return {
        "proposal": proposal,
        "draft_content": draft_content
    }


@learning_router.post("/proposals/{proposal_id}/approve")
async def approve_proposal(proposal_id: str, payload: ApproveProposalRequest) -> Dict[str, Any]:
    """Approves and deploys a learned skill proposal into the active system skills."""
    try:
        res = continuous_learning_engine.approve_proposal(
            proposal_id=proposal_id,
            review_note=payload.review_note or "Approved by operator"
        )
        return res
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        logger.error(f"Error approving skill proposal {proposal_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@learning_router.post("/proposals/{proposal_id}/reject")
async def reject_proposal(proposal_id: str, payload: RejectProposalRequest) -> Dict[str, Any]:
    """Rejects a learned skill proposal and removes the draft file."""
    try:
        res = continuous_learning_engine.reject_proposal(
            proposal_id=proposal_id,
            reason=payload.reason or "Rejected by operator"
        )
        return res
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        logger.error(f"Error rejecting skill proposal {proposal_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
