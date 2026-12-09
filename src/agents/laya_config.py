"""
Configuration module for Laya System 1 Decision Engine.
Centralizes thresholds, limits, model names, and path resolution.
"""

from __future__ import annotations
import os
import sys
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


def resolve_laya_path() -> str | None:
    """
    Finds the in-project or upstream Laya repository path securely.
    Prioritizes in-project packages/laya, then environment variable.
    """
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
    in_project_laya = os.path.join(project_root, "packages", "laya")

    candidates = [
        in_project_laya,
        os.getenv("LAYA_REPO_PATH"),
        os.path.expanduser("~/laya"),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../../laya")),
    ]
    for path in candidates:
        if path and os.path.isdir(path) and os.path.exists(os.path.join(path, "laya")):
            return os.path.abspath(path)
    return None


@dataclass(frozen=True)
class LayaConfig:
    # Model configuration
    model_name: str = os.getenv("LAYA_MODEL_NAME", "multilingual")
    
    # Confidence thresholds
    confidence_default_min: float = 0.70
    confidence_triage_min: float = 0.65
    confidence_router_min: float = 0.75
    confidence_qa_min: float = 0.65

    # Input character limits
    max_input_chars: int = 4000
    max_urgency_chars: int = 2000

    # Security & Fail-safe defaults (Fail-Closed)
    fail_closed_decision: str = "NO"
    default_fallback_agent: str = "emp_developer"
    default_fallback_urgency: str = "medium"


# Initialize and add to sys.path if needed
LAYA_RESOLVED_PATH = resolve_laya_path()
if LAYA_RESOLVED_PATH and LAYA_RESOLVED_PATH not in sys.path:
    sys.path.insert(0, LAYA_RESOLVED_PATH)
    logger.info(f"[LayaConfig] Injected Laya repository to sys.path: {LAYA_RESOLVED_PATH}")

laya_config = LayaConfig()
