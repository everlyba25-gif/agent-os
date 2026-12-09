import json
import logging
from typing import AsyncGenerator, Dict, Any, List, Optional
from sqlalchemy.orm import Session

from poledoc.models import Project, Node, Edge, DocumentChunk
from poledoc.services.llm import llm_service

logger = logging.getLogger("poledoc.agentic")

MAX_ITERATIONS = 30
MAX_HISTORY_TOKENS = 8000

REACT_SYSTEM_PROMPT = (
    "You are a document analysis assistant with access to tools. "
    "You must think step by step and use tools to answer the user's question.\n\n"
    "Format your response as:\n"
    "Thought: <your reasoning>\n"
    "Action: <tool_name>\n"
    "Action Input: <JSON arguments>\n"
    "Observation: <tool result>\n"
    "... (repeat Thought/Action/Observation as needed)\n"
    "Thought: I now have enough information.\n"
    "Final Answer: <the complete answer>\n\n"
    "IMPORTANT: Always use tools to gather information. Do not guess."
)


def _truncate_history(messages: List[Dict[str, str]], max_tokens: int = MAX_HISTORY_TOKENS) -> List[Dict[str, str]]:
    total = sum(len(m.get("content", "")) for m in messages)
    if total <= max_tokens:
        return messages

    truncated = [messages[0]]
    remaining = messages[1:]
    total = len(truncated[0].get("content", ""))

    for m in reversed(remaining):
        content = m.get("content", "")
        if total + len(content) <= max_tokens:
            truncated.insert(1, m)
            total += len(content)
        else:
            allowed = max_tokens - total
            if allowed > 0:
                truncated.insert(1, {**m, "content": content[:allowed]})
            break

    return truncated


def _format_tool_descriptions() -> str:
    return (
        "Available tools:\n"
        "1. search(query: str) — Full-text search across documents\n"
        "2. read_chunk(chunk_id: int) — Read a specific chunk by ID\n"
        "3. query_entity(entity_name: str, at_time: str optional) — Look up an entity in the knowledge graph\n"
        "4. timeline(entity_type: str, relationship: str, from_date: str, to_date: str) — Get entity timeline\n"
        "5. compare_state(entity_name: str, time_a: str, time_b: str) — Compare entity state across times\n"
        "6. find_paths(entity_a: str, entity_b: str) — Find paths between two entities\n"
        "7. read_wiki(title: str) — Read a wiki page\n"
        "8. write_note(title: str, content: str) — Write a note/annotation\n"
        "9. list_wiki() — List all wiki pages\n"
        "10. extract_parameters(schema: dict, chunk_ids: list optional) — Extract structured data from chunks\n"
        "11. search_extract(query: str, schema: dict, max_chunks: int optional) — Search then extract\n"
        "12. exact_search(pattern: str, exact_phrase: bool, use_regex: bool) — Exact/regex search\n"
        "13. verify_fact(claim: str, source_ids: list optional, strict: bool) — Verify a claim\n"
        "14. compress_for_query(query: str, chunk_ids: list) — LLM compress chunks for a query\n"
        "15. aggregate(records: list, operations: list) — Aggregate data (sum, avg, min, max, count)\n"
        "16. compare_docs(group_a: list, group_b: list, fields: list, key_field: str) — Cross-doc comparison\n"
        "17. merge_results(result_groups: list, dedup_fields: list, priority_source: str) — Merge results\n"
    )


def _build_tool_call_schema() -> dict:
    return {
        "type": "object",
        "properties": {
            "thought": {"type": "string", "description": "Your step-by-step reasoning"},
            "action": {
                "type": "string",
                "enum": [
                    "search", "read_chunk", "query_entity", "timeline",
                    "compare_state", "find_paths", "read_wiki", "write_note",
                    "list_wiki", "extract_parameters", "search_extract",
                    "exact_search", "verify_fact", "compress_for_query",
                    "aggregate", "compare_docs", "merge_results", "final_answer",
                ],
            },
            "action_input": {"type": "object", "description": "Arguments for the tool"},
            "final_answer": {"type": "string", "description": "Final response to user (only when action is final_answer)"},
        },
        "required": ["thought", "action"],
    }


class AgenticEngine:
    def __init__(self, project_id: int, db: Session):
        self.project_id = project_id
        self.db = db

        from poledoc.services.tools import ToolRegistry
        from poledoc.services.query_engine import query_engine
        from poledoc.services.graph_service import graph_service
        from poledoc.services.wiki_service import wiki_service

        self.tools = ToolRegistry(
            project_id=project_id,
            session=db,
            query_engine=query_engine,
            graph_service=graph_service,
            wiki_service=wiki_service,
        )

    async def _execute_tool(self, tool_name: str, args: Dict[str, Any]) -> str:
        tool_map = {
            "search": self.tools.search,
            "read_chunk": lambda **kw: self.tools.read_chunk(kw.get("chunk_id")),
            "query_entity": lambda **kw: self.tools.query_entity(
                kw.get("entity_name"), kw.get("at_time")
            ),
            "timeline": lambda **kw: self.tools.timeline(
                kw.get("entity_type"), kw.get("relationship"),
                kw.get("from_date"), kw.get("to_date"),
            ),
            "compare_state": lambda **kw: self.tools.compare_state(
                kw.get("entity_name"), kw.get("time_a"), kw.get("time_b"),
            ),
            "find_paths": lambda **kw: self.tools.find_paths(
                kw.get("entity_a"), kw.get("entity_b"),
            ),
            "read_wiki": lambda **kw: self.tools.read_wiki(kw.get("title")),
            "write_note": lambda **kw: self.tools.write_note(
                kw.get("title"), kw.get("content"),
            ),
            "list_wiki": lambda **kw: self.tools.list_wiki(),
            "exact_search": lambda **kw: self.tools.exact_search(
                kw.get("pattern"), kw.get("exact_phrase", False), kw.get("use_regex", False),
            ),
            "aggregate": lambda **kw: self.tools.aggregate(
                kw.get("records"), kw.get("operations"),
            ),
        }

        handler = tool_map.get(tool_name)
        if handler is None:
            if tool_name == "extract_parameters":
                result = await self.tools.extract_parameters(
                    args.get("schema"), args.get("chunk_ids"),
                )
            elif tool_name == "search_extract":
                result = await self.tools.search_extract(
                    args.get("query"), args.get("schema"), args.get("max_chunks", 10),
                )
            elif tool_name == "verify_fact":
                result = await self.tools.verify_fact(
                    args.get("claim"), args.get("source_ids"), args.get("strict", False),
                )
            elif tool_name == "compress_for_query":
                result = await self.tools.compress_for_query(
                    args.get("query"), args.get("chunk_ids"),
                )
            elif tool_name == "compare_docs":
                result = await self.tools.compare_docs(
                    args.get("group_a"), args.get("group_b"),
                    args.get("fields"), args.get("key_field"),
                )
            elif tool_name == "merge_results":
                result = await self.tools.merge_results(
                    args.get("result_groups"), args.get("dedup_fields"), args.get("priority_source"),
                )
            else:
                return f"Unknown tool: {tool_name}"
            return str(result)

        result = handler(**args)
        if hasattr(result, '__await__'):
            result = await result
        return str(result)

    async def run(self, user_query: str) -> AsyncGenerator[str, None]:
        yield json.dumps({"type": "start", "query": user_query}) + "\n"

        messages = [
            {"role": "system", "content": REACT_SYSTEM_PROMPT + "\n\n" + _format_tool_descriptions()},
            {"role": "user", "content": user_query},
        ]

        iteration = 0
        while iteration < MAX_ITERATIONS:
            iteration += 1
            truncated = _truncate_history(messages)

            combined = "\n".join(f"{m['role']}: {m['content']}" for m in truncated)

            schema = _build_tool_call_schema()
            schema_str = json.dumps(schema)

            try:
                step = await llm_service.generate_structured_output(
                    combined,
                    schema,
                    system_instruction=(
                        "You are a ReAct agent. Always respond with JSON matching the schema. "
                        "Set action to 'final_answer' when you have enough information to answer."
                    ),
                )
            except Exception as e:
                logger.error(f"LLM call failed at iteration {iteration}: {e}")
                yield json.dumps({"type": "error", "message": str(e)}) + "\n"
                break

            thought = step.get("thought", "")
            action = step.get("action", "")
            action_input = step.get("action_input", {})
            final_answer = step.get("final_answer", "")

            yield json.dumps({
                "type": "step",
                "iteration": iteration,
                "thought": thought,
                "action": action,
                "action_input": action_input,
            }) + "\n"

            if action == "final_answer" or final_answer:
                yield json.dumps({
                    "type": "final",
                    "answer": final_answer or "I have completed the analysis.",
                    "iterations": iteration,
                }) + "\n"
                return

            try:
                observation = await self._execute_tool(action, action_input)
            except Exception as e:
                observation = f"Tool execution error: {e}"

            yield json.dumps({
                "type": "observation",
                "observation": observation[:2000],
            }) + "\n"

            messages.append({
                "role": "assistant",
                "content": f"Thought: {thought}\nAction: {action}\nAction Input: {json.dumps(action_input)}",
            })
            messages.append({
                "role": "system",
                "content": f"Observation: {observation[:2000]}",
            })

        yield json.dumps({
            "type": "final",
            "answer": "I reached the maximum number of iterations without a final answer. "
                       "Please try a more specific query.",
            "iterations": iteration,
        }) + "\n"
