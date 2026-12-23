"""
Deferred Tool Registry (`search_tools` / `call_found_tool`)
============================================================
When a Crew holds more than `threshold` tools (default 30), only core tools
plus `search_tools` and `call_found_tool` are sent up front. The model searches
by keyword or loads exact tools via `select:name1,name2`. Every invocation via
`call_found_tool` still passes through `ActionPolicyGateway` (fail-closed).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from src.safety.policy_gateway import ActionContext, PolicyDecision, evaluate_action

logger = logging.getLogger(__name__)

DEFAULT_DEFER_THRESHOLD = 30

CORE_TOOL_NAMES: Set[str] = {
    "read_file", "write_file", "list_files", "run_command", "shell",
    "search_web", "web_fetch", "ask_person", "message_bot",
    "manage_routine", "manage_skill", "create_goal", "list_goals",
    "search_tools", "call_found_tool",
}


@dataclass
class RegisteredTool:
    name: str
    description: str
    schema: Dict[str, Any] = field(default_factory=dict)
    app_id: str = "internal"
    handler: Optional[Callable[[Dict[str, Any]], Any]] = None
    mcp_destructive: bool = False
    is_core: bool = False


class DeferredToolRegistry:
    """Manages core vs deferred tool exposure and governed execution."""

    def __init__(self, threshold: int = DEFAULT_DEFER_THRESHOLD):
        self.threshold = threshold
        self._tools: Dict[str, RegisteredTool] = {}

    def register(self, tool: RegisteredTool) -> None:
        self._tools[tool.name] = tool

    def register_many(self, tools: List[RegisteredTool]) -> None:
        for t in tools:
            self.register(t)

    def should_defer(self) -> bool:
        return len(self._tools) > self.threshold

    def get_initial_tools(self) -> Tuple[List[Dict[str, Any]], List[str]]:
        """
        Returns (offered_tool_defs, deferred_tool_names).
        Below threshold, returns all tools directly. Above threshold, returns
        core tools plus `search_tools` and `call_found_tool`, deferring the rest.
        """
        if not self.should_defer():
            return (
                [
                    {"name": t.name, "description": t.description, "parameters": t.schema}
                    for t in self._tools.values()
                ],
                [],
            )

        offered: List[Dict[str, Any]] = []
        deferred: List[str] = []
        for t in self._tools.values():
            if t.is_core or t.name in CORE_TOOL_NAMES:
                offered.append({"name": t.name, "description": t.description, "parameters": t.schema})
            else:
                deferred.append(t.name)

        offered.append({
            "name": "search_tools",
            "description": (
                "Search deferred app/MCP tools by keyword, or load specific tools "
                "using 'select:tool_a,tool_b'."
            ),
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
        })
        offered.append({
            "name": "call_found_tool",
            "description": "Invoke a deferred tool by exact name after discovering it via search_tools.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "arguments": {"type": "object"},
                },
                "required": ["name", "arguments"],
            },
        })
        return offered, sorted(deferred)

    def search_tools(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Supports exact selection (`select:a,b`) or case-insensitive keyword match
        over tool name and description.
        """
        q = (query or "").strip()
        if not q:
            return []

        if q.lower().startswith("select:"):
            names = [n.strip() for n in q[7:].split(",") if n.strip()]
            results = []
            for name in names:
                t = self._tools.get(name)
                if t:
                    results.append({"name": t.name, "description": t.description, "parameters": t.schema})
            return results[:limit]

        tokens = [tok for tok in q.lower().split() if tok]
        scored: List[Tuple[int, RegisteredTool]] = []
        for t in self._tools.values():
            hay_name = t.name.lower()
            hay_desc = t.description.lower()
            score = 0
            for tok in tokens:
                if tok in hay_name:
                    score += 3
                if tok in hay_desc:
                    score += 1
            if score > 0:
                scored.append((score, t))

        scored.sort(key=lambda item: (-item[0], item[1].name))
        return [
            {"name": t.name, "description": t.description, "parameters": t.schema}
            for _, t in scored[:limit]
        ]

    def call_found_tool(
        self,
        name: str,
        arguments: Dict[str, Any],
        *,
        crew_id: Optional[str] = None,
        session_id: Optional[str] = None,
        bot_id: Optional[str] = None,
        initiator_kind: str = "person",
        approval_mode: str = "manual",
        ask_before: str = "risky",
        simulate_writes: bool = False,
        rules: Optional[List[Dict[str, Any]]] = None,
        tool_permissions: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Executes a tool through ActionPolicyGateway (deferred tools are NOT exempt)."""
        tool = self._tools.get(name)
        if not tool:
            return {"status": "error", "error": f"Unknown tool '{name}'."}

        decision: PolicyDecision = evaluate_action(
            ActionContext(
                tool_name=tool.name,
                args=arguments or {},
                app_id=tool.app_id,
                crew_id=crew_id,
                session_id=session_id,
                bot_id=bot_id,
                initiator_kind=initiator_kind,
                mcp_destructive=tool.mcp_destructive,
                approval_mode=approval_mode,
                ask_before=ask_before,
                simulate_writes=simulate_writes,
                rules=rules or [],
                tool_permissions=tool_permissions or [],
            )
        )
        if decision.outcome != "allow":
            return {
                "status": decision.outcome,
                "policy_decision": decision.to_dict(),
                "result": None,
            }

        if tool.handler is None:
            return {"status": "error", "error": f"Tool '{name}' has no registered handler."}
        return {"status": "ok", "policy_decision": decision.to_dict(), "result": tool.handler(arguments or {})}
