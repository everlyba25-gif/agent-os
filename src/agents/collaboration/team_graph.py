from __future__ import annotations
from enum import Enum
from typing import Dict, Any, Optional, Tuple
from pydantic import BaseModel, Field

class CollaborationStage(str, Enum):
    INITIAL = "INITIAL"
    PLANNING = "PLANNING"
    WORKING = "WORKING"
    PEER_REVIEW = "PEER_REVIEW"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    ESCALATED = "ESCALATED"

class TeamExecutionState(BaseModel):
    goal: str
    stage: CollaborationStage = CollaborationStage.INITIAL
    shared_state: Dict[str, Any] = Field(default_factory=dict)
    review_loop_count: int = 0
    is_gated: bool = False
    approval_id: Optional[str] = None
    error: Optional[str] = None

class TeamCollaborationGraph:
    """State graph engine managing the deterministic team collaboration cycle."""

    def __init__(
        self,
        crew_id: str,
        lead_agent_id: str,
        worker_agent_id: str,
        reviewer_agent_id: str,
        max_review_loops: int = 3
    ):
        self.crew_id = crew_id
        self.lead_agent_id = lead_agent_id
        self.worker_agent_id = worker_agent_id
        self.reviewer_agent_id = reviewer_agent_id
        self.max_review_loops = max_review_loops

    def transition(
        self,
        state: TeamExecutionState,
        action: str,
        data: Optional[Dict[str, Any]] = None
    ) -> Tuple[CollaborationStage, TeamExecutionState]:
        data = data or {}
        state.shared_state.update(data)

        if state.stage == CollaborationStage.INITIAL:
            state.stage = CollaborationStage.PLANNING
            return state.stage, state

        if state.stage == CollaborationStage.PLANNING:
            if action == "PLAN_APPROVED":
                state.stage = CollaborationStage.WORKING
            elif action == "PLAN_FAILED":
                state.stage = CollaborationStage.FAILED
            return state.stage, state

        if state.stage == CollaborationStage.WORKING:
            if action == "SUBMIT_FOR_REVIEW":
                state.stage = CollaborationStage.PEER_REVIEW
            elif action == "BLOCKER":
                state.stage = CollaborationStage.ESCALATED
            return state.stage, state

        if state.stage == CollaborationStage.PEER_REVIEW:
            if action == "REVIEW_PASSED":
                state.stage = CollaborationStage.AWAITING_APPROVAL
                state.is_gated = True
            elif action == "REVIEW_FAILED":
                state.review_loop_count += 1
                if state.review_loop_count >= self.max_review_loops:
                    state.stage = CollaborationStage.ESCALATED
                    state.error = f"Exceeded max review loops ({self.max_review_loops}). Escalating to human."
                else:
                    state.stage = CollaborationStage.WORKING
            return state.stage, state

        if state.stage == CollaborationStage.AWAITING_APPROVAL:
            if action == "USER_APPROVED":
                state.is_gated = False
                state.stage = CollaborationStage.COMPLETED
            elif action == "USER_REJECTED":
                state.is_gated = False
                state.stage = CollaborationStage.WORKING
            return state.stage, state

        return state.stage, state
