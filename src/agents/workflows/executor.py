"""
WorkflowExecutor — Unified workflow/task execution engine.
Extracted from runner.py and orchestrator.py to break circular dependencies.
"""
from __future__ import annotations

import asyncio
import time
import logging
from typing import Any, Dict, List, Optional, Callable
from dataclasses import dataclass

from src.agents.workflows.shared import (
    AgentProfile,
    Task,
    Workflow,
    Artifact,
    ExecutionContext,
    ExecutionResult,
    AgentProfileType,
)
from src.agents.errors import WorkflowError, wrap_exception, is_retryable_error
from src.agents.harness import HarnessConfig, create_harnessed_executor, get_profile_tools
from src.memory.db import memory_db
from src.api.llm import get_llm

logger = logging.getLogger(__name__)


@dataclass
class ExecutorConfig:
    max_iterations: int = 25
    max_execution_time: int = 600
    auto_resume: bool = True
    max_auto_resumes: int = 3
    enable_checkpointing: bool = True
    enable_quality_gate: bool = True


class WorkflowExecutor:
    """Unified executor for chat, cron, kanban, and workflow tasks."""

    def __init__(
        self,
        config: Optional[ExecutorConfig] = None,
        llm_provider: Optional[Callable[[int], Any]] = None,
    ):
        self.config = config or ExecutorConfig()
        self.llm_provider = llm_provider or get_llm

    def execute_task(
        self,
        task: Task,
        context: Optional[ExecutionContext] = None,
        profile: Optional[AgentProfile] = None,
    ) -> ExecutionResult:
        return asyncio.run(self.execute_task_async(task, context, profile))

    async def execute_task_async(
        self,
        task: Task,
        context: Optional[ExecutionContext] = None,
        profile: Optional[AgentProfile] = None,
    ) -> ExecutionResult:
        context = context or ExecutionContext()
        profile = profile or self._resolve_profile(task.assigned_agent)

        tools = self._resolve_tools(profile, context)
        harness_config = self._create_harness_config(profile, context)

        llm = await self._get_llm_with_fallback()
        prompt = self._build_execution_prompt(task, context)

        executor = create_harnessed_executor(
            llm=llm,
            prompt=prompt,
            config=harness_config,
            profile_name=profile.name,
        )

        start_time = time.time()
        accumulated_outputs: List[str] = []
        auto_resume_count = 0

        try:
            while True:
                if hasattr(executor, 'ainvoke'):
                    result = await asyncio.wait_for(
                        executor.ainvoke({"input": task.description, "chat_history": []}),
                        timeout=self.config.max_execution_time,
                    )
                else:
                    result = await asyncio.wait_for(
                        asyncio.to_thread(executor.invoke, {"input": task.description, "chat_history": []}),
                        timeout=self.config.max_execution_time,
                    )

                output_text = result.get("output", "") or ""
                steps = result.get("intermediate_steps", [])

                if self.config.enable_checkpointing and context.session_id:
                    self._record_checkpoints(context.session_id, steps)

                artifacts = self._extract_artifacts(steps)
                if artifacts:
                    output_text = self._format_artifact_summary(artifacts)

                if self.config.enable_quality_gate and artifacts:
                    gate_result = self._run_quality_gate(task, artifacts)
                    if not gate_result.passed:
                        return ExecutionResult(success=False, error=f"Quality gate failed: {gate_result.details}", metadata={"gate_error": gate_result.error_type})

                accumulated_outputs.append(output_text)

                is_max_iterations = "Agent stopped due to max iterations" in output_text
                if (self.config.auto_resume and is_max_iterations and
                    auto_resume_count < self.config.max_auto_resumes):
                    auto_resume_count += 1
                    logger.info(f"Auto-resuming task {task.id} (attempt {auto_resume_count})")
                    continue
                break

        except asyncio.TimeoutError:
            return ExecutionResult(success=False, error=f"Task execution timed out after {self.config.max_execution_time}s")
        except Exception as e:
            logger.error(f"Task {task.id} failed: {e}", exc_info=True)
            return ExecutionResult(success=False, error=str(e))

        execution_time = time.time() - start_time
        return ExecutionResult(success=True, output="\n\n".join(accumulated_outputs), artifacts=artifacts, steps=steps, execution_time=execution_time)

    def _resolve_profile(self, agent_id: str) -> AgentProfile:
        return AgentProfile(name=agent_id, profile_type=AgentProfileType.WORKFLOW)

    def _resolve_tools(self, profile: AgentProfile, context: ExecutionContext) -> List[Any]:
        if profile.tools:
            return profile.tools
        return get_profile_tools(profile.name)

    def _create_harness_config(self, profile: AgentProfile, context: ExecutionContext) -> HarnessConfig:
        return HarnessConfig(
            tools=self._resolve_tools(profile, context),
            max_iterations=profile.max_iterations or self.config.max_iterations,
            max_execution_time=profile.max_execution_time or self.config.max_execution_time,
            surface=profile.profile_type.value,
        )

    async def _get_llm_with_fallback(self):
        from src.api.llm import FALLBACK_CONFIGS, is_provider_cooling_down, mark_provider_failed
        for idx in range(len(FALLBACK_CONFIGS) if FALLBACK_CONFIGS else 1):
            if FALLBACK_CONFIGS and is_provider_cooling_down(idx):
                continue
            try:
                return self.llm_provider(idx)
            except Exception as e:
                if FALLBACK_CONFIGS:
                    mark_provider_failed(idx, e)
                if idx == (len(FALLBACK_CONFIGS) - 1 if FALLBACK_CONFIGS else 0):
                    raise
        raise RuntimeError("All LLM providers are in cooldown or failed")

    def _build_execution_prompt(self, task: Task, context: ExecutionContext) -> str:
        prompt_parts = [f"### Task: {task.title}", f"### Description: {task.description}"]
        if context.upstream_artifacts:
            prompt_parts.append("### Upstream Artifacts:")
            for name, artifact in context.upstream_artifacts.items():
                prompt_parts.append(f"\n#### {name}:\n{artifact.content[:2000]}")
        prompt_parts.append("\nExecute this task thoroughly and output your complete deliverable.")
        return "\n".join(prompt_parts)

    def _record_checkpoints(self, session_id: str, steps: List[Any]) -> None:
        for idx, (action, obs) in enumerate(steps):
            tool_inp = getattr(action, "tool_input", {})
            file_p = tool_inp.get("file_path") if isinstance(tool_inp, dict) else None
            try:
                memory_db.record_session_checkpoint(
                    session_id=session_id,
                    turn_id=session_id,
                    step_index=idx + 1,
                    action_tool=getattr(action, "tool", "unknown"),
                    action_input=str(tool_inp),
                    observation=str(obs)[:1000],
                    file_path=file_p,
                )
            except Exception as e:
                logger.debug(f"Failed to record checkpoint: {e}")

    def _extract_artifacts(self, steps: List[Any]) -> List[Artifact]:
        artifacts = []
        for action, obs in steps:
            tool_name = getattr(action, "tool", "")
            if tool_name in ("write_file", "save_file", "sandboxed_write_file"):
                tool_inp = getattr(action, "tool_input", {})
                if isinstance(tool_inp, dict) and "file_path" in tool_inp:
                    artifacts.append(Artifact(name=tool_inp["file_path"], content=str(obs), path=tool_inp["file_path"]))
        return artifacts

    def _format_artifact_summary(self, artifacts: List[Artifact]) -> str:
        if not artifacts:
            return ""
        if len(artifacts) == 1:
            return f"Created artifact: {artifacts[0].name}"
        return f"Created {len(artifacts)} artifacts:\n" + "\n".join(f"- {a.name}" for a in artifacts)

    def _run_quality_gate(self, task: Task, artifacts: List[Artifact]):
        from src.safety.gatekeeper import GateResult
        return GateResult(passed=True, details="Auto-approved")


def execute_workflow_task(
    task: Task,
    context: Optional[ExecutionContext] = None,
    profile: Optional[AgentProfile] = None,
) -> ExecutionResult:
    executor = WorkflowExecutor()
    return executor.execute_task(task, context, profile)