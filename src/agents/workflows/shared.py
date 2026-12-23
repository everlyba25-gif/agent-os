"""
Shared Types for Workflow System
Breaks circular dependencies between workflow modules.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union
from pathlib import Path


class WorkflowStatus(str, Enum):
    """Workflow execution status."""
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class NodeStatus(str, Enum):
    """Individual node execution status."""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"
    WAITING_FOR_HUMAN = "waiting_for_human"


class AgentProfileType(str, Enum):
    """Types of agent profiles."""
    CHAT = "chat"
    CRON = "cron"
    WORKFLOW = "workflow"
    KANBAN = "kanban"
    KANBANCORP = "kanbancorp"
    BOOK_WRITER = "book_writer"
    DEFAULT = "default"


@dataclass
class AgentProfile:
    """Domain model for agent profile configuration."""
    name: str
    profile_type: AgentProfileType = AgentProfileType.DEFAULT
    provider: str = ""
    model: str = ""
    base_url: str = ""
    api_key: str = ""
    soul_content: str = ""
    llm_timeout: int = 60
    max_iterations: int = 25
    max_execution_time: int = 600
    auto_resume: bool = True
    max_auto_resumes: int = 3
    tools: List[str] = field(default_factory=list)
    is_active: bool = False
    is_chat_enabled: bool = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @property
    def is_builtin(self) -> bool:
        return self.name == "default"


@dataclass
class Task:
    """Domain model for Kanban/workflow task."""
    id: int
    title: str
    description: str = ""
    status: str = "todo"
    priority: int = 0
    assigned_agent: str = ""
    project_id: Optional[int] = None
    column_id: Optional[int] = None
    blocked_by_task_ids: List[int] = field(default_factory=list)
    output_artifact: str = ""
    workflow_inputs: str = ""
    retry_count: int = 0
    max_retry_loops: int = 3
    execution_id: Optional[str] = None
    locked_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @property
    def is_ready(self) -> bool:
        return self.status == "ready"

    @property
    def is_running(self) -> bool:
        return self.status == "running"

    @property
    def is_done(self) -> bool:
        return self.status == "done"

    @property
    def is_blocked(self) -> bool:
        return self.status == "blocked"

    @property
    def is_human_task(self) -> bool:
        return self.assigned_agent in ("emp_human", "human") or "human" in self.assigned_agent.lower()


@dataclass
class Workflow:
    """Domain model for workflow/DAG definition."""
    crew_id: str
    name: str = ""
    description: str = ""
    tasks: List[Dict[str, Any]] = field(default_factory=list)
    edges: List[Dict[str, Any]] = field(default_factory=list)
    status: WorkflowStatus = WorkflowStatus.PENDING
    trigger_type: str = "manual"
    cron_expression: Optional[str] = None
    schedule_status: str = "paused"
    deliver_to: str = "local"
    delivery_target: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    next_run_at: Optional[datetime] = None
    last_run_at: Optional[datetime] = None

    @property
    def is_scheduled(self) -> bool:
        return self.trigger_type == "schedule" and self.schedule_status == "active"

    @property
    def is_active(self) -> bool:
        return self.status in (WorkflowStatus.RUNNING, WorkflowStatus.PENDING)


@dataclass
class Artifact:
    """Domain model for workflow/kanban artifacts."""
    name: str
    content: str = ""
    path: Optional[Path] = None
    artifact_type: str = "file"
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def size(self) -> int:
        return len(self.content.encode("utf-8"))

    @property
    def extension(self) -> str:
        if self.path:
            return self.path.suffix
        return ""


@dataclass
class ExecutionContext:
    """Context passed during task/workflow execution."""
    session_id: Optional[str] = None
    profile_name: Optional[str] = None
    project_id: Optional[int] = None
    crew_id: Optional[str] = None
    workspace_path: Optional[Path] = None
    upstream_artifacts: Dict[str, Artifact] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExecutionResult:
    """Result of task/workflow execution."""
    success: bool
    output: str = ""
    error: Optional[str] = None
    artifacts: List[Artifact] = field(default_factory=list)
    steps: List[Dict[str, Any]] = field(default_factory=list)
    tokens_used: int = 0
    execution_time: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


# Type aliases for common patterns
TaskDict = Dict[str, Any]
WorkflowDict = Dict[str, Any]
ArtifactDict = Dict[str, Any]