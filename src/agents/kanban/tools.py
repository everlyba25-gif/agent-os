from __future__ import annotations
from typing import List, Any
from src.agents.harness import (
    kanban_write_file,
    kanban_terminal,
    get_write_file_tool,
    get_terminal_tool,
)


def resolve_kanban_tool(tool_name: str) -> Any:
    """
    Resolve the appropriate tool for Kanban context.
    Maps file/terminal operations to their path-enforcing Kanban equivalents.
    """
    from src.api.tools import AGENT_TOOLS

    tool_mapping = {
        'write_file': get_write_file_tool(),
        'terminal': get_terminal_tool(),
    }

    for tool in AGENT_TOOLS:
        if tool.name == tool_name:
            if tool.name in tool_mapping:
                return tool_mapping[tool.name]
            return tool

    return None


def get_kanban_tools() -> List[Any]:
    """Get the standard toolset for Kanban agent execution."""
    from src.api.tools import (
        read_skill, update_memory, memory, read_file,
        web_search, web_extract, run_skill, sandbox_execute
    )
    return [
        read_skill, update_memory, memory, read_file,
        kanban_write_file, kanban_terminal,
        web_search, web_extract, run_skill, sandbox_execute
    ]
