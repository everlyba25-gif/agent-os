"""
Bot Template Schema
Defines the 4-pillar blueprint for standard enterprise bot templates.
"""

from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class BotRoutineDef(BaseModel):
    id: str
    title: str
    description: str
    cron_expression: Optional[str] = "0 8 * * 1-5"  # default 8:00 AM weekdays
    deliver_to: Optional[str] = "Local"
    default_enabled: Optional[bool] = True


class BotTemplate(BaseModel):
    id: str
    name: str
    avatar: str = "🤖"
    role_title: str
    department: str = "Operations"  # Management, Research, Content, Sales, Engineering, Design, People, Finance, Operations
    pack: Optional[str] = "business"  # engineering, research, content, business, personal
    tagline: str
    deprecated: Optional[bool] = False
    subsumed_by: Optional[str] = None
    
    # Pillar 1: Memories & Strict Boundaries
    role_summary: str
    responsibilities: List[str] = Field(default_factory=list)
    non_goals: List[str] = Field(default_factory=list)
    working_state_files: List[str] = Field(default_factory=list)
    user_prefs_schema: Dict[str, Any] = Field(default_factory=dict)
    soul_markdown: Optional[str] = ""

    # Pillar 2: Skills & SOPs
    allowed_skills: List[str] = Field(default_factory=list)

    # Pillar 3: Routines & Triggers
    routines: List[BotRoutineDef] = Field(default_factory=list)

    # Pillar 4: Integrations & Governance
    allowed_tools: List[str] = Field(default_factory=lambda: ["read_file", "write_file", "memory"])
    execution_mode: str = "SANDBOX_WRITE"
    llm_provider: str = "OpenRouter"
    model: str = "deepseek/deepseek-v4-flash"
    fallback_model: str = ""
    temperature: float = 0.2
    max_iterations: int = 10
    token_budget_per_task: int = 50000
    require_human_approval: bool = False
