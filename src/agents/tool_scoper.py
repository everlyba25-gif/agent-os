"""
Dynamic Tool Scoper Engine
===========================
Provides intelligent, domain-aware tool allocation for Agent OS.
Replaces the monolithic 28-tool dump with a minimal, sufficient toolset
(4 to 12 tools) tailored to the active profile policy, execution surface,
and user prompt intent.
"""

import re
import logging
from dataclasses import dataclass
from typing import List, Dict, Any, Optional, Set

from src.api.tools import (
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
    AGENT_TOOLS,
)

logger = logging.getLogger(__name__)

# Master tool mapping: name -> LangChain Tool
TOOL_REGISTRY: Dict[str, Any] = {
    "read_skill": read_skill,
    "skill_manage": skill_manage,
    "update_memory": update_memory,
    "memory": memory,
    "create_kanban_task": create_kanban_task,
    "request_clarification": request_clarification,
    "sandbox_execute": sandbox_execute,
    "create_cron_task": create_cron_task,
    "read_file": read_file,
    "write_file": write_file,
    "terminal": terminal,
    "image_generate": image_generate,
    "run_skill": run_skill,
    "web_search": web_search,
    "web_extract": web_extract,
    "run_workflow": run_workflow,
    "query_agent_documents": query_agent_documents,
    "git_create_branch_and_commit": git_create_branch_and_commit,
    "git_generate_pr_summary": git_generate_pr_summary,
    "laya_guardrail": laya_guardrail,
    "laya_classify": laya_classify,
    "laya_score_urgency": laya_score_urgency,
    "laya_condition_gate": laya_condition_gate,
    "review_space_page": review_space_page,
    "list_spaces": list_spaces,
    "list_space_pages": list_space_pages,
    "read_space_page": read_space_page,
    "edit_space_page": edit_space_page,
    "search_space_knowledge": search_space_knowledge,
    "merge_book_chapters": merge_book_chapters,
    "export_to_epub": export_to_epub,
}

# Domain Toolset Definitions
DOMAIN_TOOLSETS: Dict[str, List[str]] = {
    "core": [
        "read_skill",
        "run_skill",
        "update_memory",
        "memory",
    ],
    "writing": [
        "read_file",
        "write_file",
        "merge_book_chapters",
        "export_to_epub",
        "read_space_page",
        "edit_space_page",
        "review_space_page",
        "search_space_knowledge",
    ],
    "coding": [
        "read_file",
        "write_file",
        "terminal",
        "sandbox_execute",
        "git_create_branch_and_commit",
        "git_generate_pr_summary",
    ],
    "research": [
        "web_search",
        "web_extract",
        "query_agent_documents",
        "read_file",
        "write_file",
        "read_space_page",
        "search_space_knowledge",
    ],
    "operations": [
        "create_kanban_task",
        "create_cron_task",
        "run_workflow",
        "request_clarification",
        "laya_guardrail",
        "laya_classify",
        "laya_score_urgency",
        "laya_condition_gate",
    ],
    "general": [
        "web_search",
        "web_extract",
        "read_file",
        "write_file",
        "query_agent_documents",
        "search_space_knowledge",
        "image_generate",
        "create_kanban_task",
    ]
}


@dataclass
class ToolScopeResult:
    tools: List[Any]
    tool_names: List[str]
    domain: str
    estimated_token_savings: int


def get_domain_tool_names(domain: str) -> List[str]:
    """Returns tool names belonging to a domain."""
    return DOMAIN_TOOLSETS.get(domain, DOMAIN_TOOLSETS["general"])


def classify_message_intent(prompt: str) -> str:
    """
    Fast regex-based intent classifier to detect domain focus from user prompt.
    Returns: 'writing', 'coding', 'research', 'operations', or 'general'.
    """
    if not prompt or not isinstance(prompt, str):
        return "general"

    text = prompt.lower().strip()

    # 1. Coding / Git / Terminal intent
    coding_patterns = [
        r"\bgit\b", r"\bcommit\b", r"\bpull request\b", r"\bpr\b",
        r"\bterminal\b", r"\bbash\b", r"\bsh\b", r"\bcmd\b",
        r"\bpytest\b", r"\btest\b", r"\bcompile\b", r"\bdebug\b",
        r"\bsandbox\b", r"\bpython\b", r"\bjavascript\b", r"\btypescript\b",
        r"\bcode\b", r"\blập trình\b", r"\bsửa code\b", r"\bchạy lệnh\b",
        r"\bchạy script\b", r"\bkiểm tra code\b", r"\bfix bug\b"
    ]
    if any(re.search(pat, text) for pat in coding_patterns):
        return "coding"

    # 2. Writing / Space / Living Canvas / Novel intent
    writing_patterns = [
        r"\bviết\b", r"\bsoạn\b", r"\bsoạn thảo\b", r"\bchương\b", r"\bbài viết\b",
        r"\bbản nháp\b", r"\bdàn ý\b", r"\boutline\b", r"\btiểu thuyết\b",
        r"\bsách\b", r"\bbook\b", r"\bspace\b", r"\bliving space\b",
        r"\btrang tài liệu\b", r"\bcanvas\b", r"\bcontent\b", r"\bvăn bản\b"
    ]
    if any(re.search(pat, text) for pat in writing_patterns):
        return "writing"

    # 3. Operations / Kanban / Cron / Workflow intent
    ops_patterns = [
        r"\bkanban\b", r"\btask\b", r"\bnhiệm vụ\b", r"\bcron\b",
        r"\blịch biểu\b", r"\bworkflow\b", r"\bpipeline\b", r"\bquy trình\b",
        r"\blaya\b", r"\btrigger\b"
    ]
    if any(re.search(pat, text) for pat in ops_patterns):
        return "operations"

    # 4. Research / Web Search / Documents intent
    research_patterns = [
        r"\btìm kiếm\b", r"\bsearch\b", r"\btra cứu\b", r"\bcào\b",
        r"\bcrawl\b", r"\bextract\b", r"\brag\b", r"\btài liệu\b",
        r"\bnghiên cứu\b", r"\bxu hướng\b", r"\bthị trường\b", r"\bthống kê\b"
    ]
    if any(re.search(pat, text) for pat in research_patterns):
        return "research"

    return "general"


def scope_agent_tools(
    profile_name: Optional[str] = None,
    toolset_policy: Optional[List[str]] = None,
    surface: str = "chat",
    user_prompt: str = "",
    session_id: Optional[str] = None,
    session_space_id: Optional[str] = None,
) -> ToolScopeResult:
    """
    Intelligently resolves the minimal, sufficient toolset for an agent execution turn.
    
    Resolution Order:
    1. Explicit `toolset_policy` (custom policy defined on Agent entity).
    2. Specific execution surface (e.g., 'canvas' -> writing, 'kanban_coder' -> coding, etc.).
    3. Profile Name mapping (e.g. 'book-writer' -> writing, 'coder' -> coding).
    4. Prompt intent classification ('writing', 'coding', 'research', 'operations').
    5. Fallback to balanced 'general' toolset.
    """
    core_tool_names = DOMAIN_TOOLSETS["core"]
    selected_names: Set[str] = set(core_tool_names)
    domain_label = "general"

    # Resolve space_id if session_id is provided and session_space_id is not directly passed
    if not session_space_id and session_id:
        try:
            from src.memory.db import memory_db
            sess_meta = memory_db.get_session(session_id)
            if sess_meta and sess_meta.get("space_id"):
                session_space_id = sess_meta["space_id"]
        except Exception as _exc:
            logger.debug(f"Suppressed exception in tool_scoper.py: {_exc}")

    # 1. Explicit toolset policy
    if toolset_policy and isinstance(toolset_policy, list) and len(toolset_policy) > 0:
        for t_name in toolset_policy:
            clean_name = str(t_name).strip()
            if clean_name in TOOL_REGISTRY:
                selected_names.add(clean_name)
        domain_label = "custom_policy"

    # 2. Specific surface
    elif surface == "canvas":
        selected_names.update(DOMAIN_TOOLSETS["writing"])
        domain_label = "writing"
    elif surface == "kanban_coder":
        selected_names.update(DOMAIN_TOOLSETS["coding"])
        domain_label = "coding"
    elif surface == "kanban_researcher":
        selected_names.update(DOMAIN_TOOLSETS["research"])
        domain_label = "research"
    elif surface == "cron":
        selected_names.update([
            "read_file", "write_file", "terminal", "image_generate",
            "web_search", "web_extract", "sandbox_execute"
        ])
        domain_label = "cron"

    # 3. Profile name mapping (supports all agent profiles and role keywords)
    elif profile_name and str(profile_name).lower() != "default":
        p_lower = str(profile_name).lower()
        if any(k in p_lower for k in ["writer", "author", "copywriter", "book", "novel"]):
            selected_names = {
                "read_file", "write_file", "web_search", "read_skill",
                "memory", "search_space_knowledge",
                "merge_book_chapters", "export_to_epub",
            }
            if session_space_id:
                selected_names.update([
                    "review_space_page", "list_spaces",
                    "read_space_page", "edit_space_page", "list_space_pages"
                ])
            domain_label = "writing"
        elif any(k in p_lower for k in ["coder", "programmer", "developer", "dev", "tech lead", "architect", "engineer", "qa", "security"]):
            selected_names.update(DOMAIN_TOOLSETS["coding"])
            domain_label = "coding"
        elif any(k in p_lower for k in ["researcher", "analyst", "auditor", "seo", "intel"]):
            selected_names.update(DOMAIN_TOOLSETS["research"])
            domain_label = "research"
        elif any(k in p_lower for k in ["pm", "product", "lead", "manager", "coordinator", "assistant", "accountant", "sales", "sparring"]):
            selected_names.update(DOMAIN_TOOLSETS["operations"])
            domain_label = "operations"
        else:
            intent = classify_message_intent(user_prompt)
            domain_label = intent
            selected_names.update(DOMAIN_TOOLSETS.get(intent, DOMAIN_TOOLSETS["general"]))
    else:
        intent = classify_message_intent(user_prompt)
        domain_label = intent
        selected_names.update(DOMAIN_TOOLSETS.get(intent, DOMAIN_TOOLSETS["general"]))

    # If pure session (no space_id), ensure direct page mutation tools (edit/read without context)
    # are stripped, keeping search_space_knowledge and review_space_page
    if not session_space_id and surface != "canvas":
        selected_names.difference_update({
            "read_space_page",
            "edit_space_page",
            "list_space_pages",
        })

    # Resolve tool objects
    resolved_tools = []
    final_tool_names = []
    for name in selected_names:
        if name in TOOL_REGISTRY:
            resolved_tools.append(TOOL_REGISTRY[name])
            final_tool_names.append(name)

    # Estimate token savings compared to dumping all 28 tools (~3,500 tokens)
    # Average tool definition is ~125 tokens
    total_tools_count = len(AGENT_TOOLS)
    saved_tools = max(0, total_tools_count - len(resolved_tools))
    estimated_savings = saved_tools * 125

    return ToolScopeResult(
        tools=resolved_tools,
        tool_names=final_tool_names,
        domain=domain_label,
        estimated_token_savings=estimated_savings
    )
