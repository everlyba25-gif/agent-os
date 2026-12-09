"""Schemas and shared path/DB helpers for the Crews API router."""

from __future__ import annotations
import re
from fastapi import HTTPException
from pydantic import BaseModel

_ARTIFACT_TYPE_PATTERN = re.compile(r"^[a-zA-Z0-9_\-\.]+$")


def _validate_safe_artifact_type(artifact_type: str) -> str:
    if not _ARTIFACT_TYPE_PATTERN.match(artifact_type) or ".." in artifact_type or "/" in artifact_type or "\\" in artifact_type:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid artifact type '{artifact_type}': path traversal or illegal characters detected.",
        )
    return artifact_type


def _get_db():
    import src.memory.db as db_module
    return db_module.memory_db


class SynthesizeCrewPromptPayload(BaseModel):
    prompt: str
