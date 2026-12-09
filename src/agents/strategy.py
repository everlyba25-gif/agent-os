"""
Execution Strategy Module
=========================
Defines domain strategy abstraction to separate domain-specific heuristics
(e.g., Book Writer chapter numbering) from core agent execution runtime.
"""

from abc import ABC, abstractmethod
from typing import Dict


class ExecutionStrategy(ABC):
    """Abstract interface for session resumption prompt synthesis and goal alignment."""

    @abstractmethod
    def build_resumption_prompt(self, session_id: str, base_message: str) -> str:
        """Constructs continuation prompt tailored to the agent profile's workflow."""
        pass


class DefaultExecutionStrategy(ExecutionStrategy):
    """Default general-purpose execution strategy for developer, researcher, and general agents."""

    def build_resumption_prompt(self, session_id: str, base_message: str) -> str:
        files_in_session = []
        if session_id:
            try:
                from src.agents.profiles.book_writer_strategy import get_session_workspace_files
                files_in_session = get_session_workspace_files(session_id)
            except Exception:
                pass

        if files_in_session:
            files_str = "\n".join([f"- `{f}`" for f in files_in_session[:15]])
            if len(files_in_session) > 15:
                files_str += f"\n- ... và {len(files_in_session) - 15} tệp khác"
            return (
                f"{base_message}\n\n"
                f"[TASK RESUMPTION CONTROLLER]\n"
                f"📍 SESSION WORKSPACE FILES DETECTED ({len(files_in_session)}):\n"
                f"{files_str}\n\n"
                f"🎯 DIRECTIVE: Review the completed work and files above, identify the next uncompleted task or step in your plan, "
                f"and IMMEDIATELY invoke appropriate tools (write_file, terminal, sandbox_execute, run_skill, web_search, etc.) to continue execution.\n"
                f"⚠️ STRICT DIRECTIVE: Do not output conversational promises like 'Tôi sẽ...' without taking action."
            )
        else:
            return (
                f"{base_message}\n\n"
                f"[TASK RESUMPTION CONTROLLER]\n"
                f"🎯 DIRECTIVE: Review previous steps, identify the next uncompleted task in your plan, "
                f"and immediately invoke appropriate tools to make progress. Do not output promises without taking action."
            )


_STRATEGY_REGISTRY: Dict[str, ExecutionStrategy] = {}


def register_strategy(profile_name: str, strategy: ExecutionStrategy):
    _STRATEGY_REGISTRY[profile_name.lower()] = strategy


def get_strategy_for_profile(profile_name: str) -> ExecutionStrategy:
    """Returns the registered execution strategy for the given agent profile, falling back to default."""
    if not profile_name:
        return DefaultExecutionStrategy()

    clean_name = profile_name.lower().strip()
    if clean_name in _STRATEGY_REGISTRY:
        return _STRATEGY_REGISTRY[clean_name]

    # Lazy-register BookWriterStrategy when requested (supports all novel & book writing keywords)
    if any(k in clean_name for k in ["book-writer", "book_writer", "novel-writer", "novel", "tiểu thuyết", "truyện"]):
        from src.agents.profiles.book_writer_strategy import BookWriterStrategy
        strategy = BookWriterStrategy()
        register_strategy(clean_name, strategy)
        return strategy

    return DefaultExecutionStrategy()
