"""
Agent OS tools package.

Re-exports the full set of LangChain tools available to the agent, plus the
shared ``parse_cron`` helper. The previously monolithic ``tools_legacy.py`` has
been split into focused modules: io_tools, web_tools, skill_tools,
kanban_tools, image_tools, workflow_tools.
"""

from src.api.tools.io_tools import (
    read_file,
    write_file,
    terminal,
    update_memory,
    memory,
    query_agent_documents,
    merge_book_chapters,
    export_to_epub,
)
from src.api.tools.web_tools import web_search, web_extract
from src.api.tools.skill_tools import read_skill, skill_manage, run_skill
from src.api.tools.kanban_tools import (
    create_kanban_task,
    create_cron_task,
    sandbox_execute,
    parse_cron,
    request_clarification,
)
from src.api.tools.image_tools import image_generate
from src.api.tools.workflow_tools import run_workflow
from src.api.tools.git_tools import git_create_branch_and_commit, git_generate_pr_summary
from src.api.tools.laya_tools import (
    laya_guardrail,
    laya_classify,
    laya_score_urgency,
    laya_condition_gate,
)
from src.api.tools.space_tools import (
    review_space_page,
    list_spaces,
    list_space_pages,
    read_space_page,
    edit_space_page,
    search_space_knowledge,
)

# List of tools passed to the LangChain agent.
AGENT_TOOLS = [
    read_skill,
    skill_manage,
    update_memory,
    memory,
    create_kanban_task,
    request_clarification,
    sandbox_execute,
    create_cron_task,
    read_file,
    write_file,
    terminal,
    image_generate,
    run_skill,
    web_search,
    web_extract,
    run_workflow,
    query_agent_documents,
    git_create_branch_and_commit,
    git_generate_pr_summary,
    laya_guardrail,
    laya_classify,
    laya_score_urgency,
    laya_condition_gate,
    review_space_page,
    list_spaces,
    list_space_pages,
    read_space_page,
    edit_space_page,
    search_space_knowledge,
    merge_book_chapters,
    export_to_epub,
]

# ─── Tool definitions cache ──────────────────────────────────────────────────
# Avoids repeated serialization of tool schemas on every LLM call.

_tool_definitions_cache = None  # type: list[dict] | None


def get_tool_definitions() -> list[dict]:
    """Return OpenAI-compatible tool definitions for all AGENT_TOOLS (cached)."""
    global _tool_definitions_cache
    if _tool_definitions_cache is None:
        _tool_definitions_cache = [
            t.get_input_schema().model_json_schema()
            if hasattr(t, "get_input_schema")
            else {"name": t.name, "description": t.description}
            for t in AGENT_TOOLS
        ]
    return _tool_definitions_cache


__all__ = [
    "read_file",
    "write_file",
    "terminal",
    "update_memory",
    "memory",
    "query_agent_documents",
    "web_search",
    "web_extract",
    "read_skill",
    "skill_manage",
    "run_skill",
    "create_kanban_task",
    "create_cron_task",
    "sandbox_execute",
    "image_generate",
    "run_workflow",
    "parse_cron",
    "git_create_branch_and_commit",
    "git_generate_pr_summary",
    "laya_guardrail",
    "laya_classify",
    "laya_score_urgency",
    "laya_condition_gate",
    "review_space_page",
    "list_spaces",
    "list_space_pages",
    "read_space_page",
    "edit_space_page",
    "search_space_knowledge",
    "merge_book_chapters",
    "export_to_epub",
    "AGENT_TOOLS",
    "get_tool_definitions",
]


