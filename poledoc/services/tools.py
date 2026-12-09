import json
import logging
import re
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_, func

from poledoc.models import Node, Edge, DocumentChunk

logger = logging.getLogger("poledoc.tools")

TOOL_DEFINITIONS = [
    {
        "name": "search",
        "description": "Full-text search across document chunks",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
            },
            "required": ["query"],
        },
    },
    {
        "name": "read_chunk",
        "description": "Read a specific chunk by its ID",
        "parameters": {
            "type": "object",
            "properties": {
                "chunk_id": {"type": "integer", "description": "Chunk ID"},
            },
            "required": ["chunk_id"],
        },
    },
    {
        "name": "query_entity",
        "description": "Look up an entity in the knowledge graph by name",
        "parameters": {
            "type": "object",
            "properties": {
                "entity_name": {"type": "string", "description": "Entity name"},
                "at_time": {"type": "string", "description": "Optional time filter"},
            },
            "required": ["entity_name"],
        },
    },
    {
        "name": "timeline",
        "description": "Get chronological timeline of entities matching a type and relationship",
        "parameters": {
            "type": "object",
            "properties": {
                "entity_type": {"type": "string", "description": "Entity type (People, Object, Location, Event, Law, Act)"},
                "relationship": {"type": "string", "description": "Relationship type filter"},
                "from_date": {"type": "string", "description": "Start date"},
                "to_date": {"type": "string", "description": "End date"},
            },
            "required": ["entity_type"],
        },
    },
    {
        "name": "compare_state",
        "description": "Compare entity details at two different times",
        "parameters": {
            "type": "object",
            "properties": {
                "entity_name": {"type": "string"},
                "time_a": {"type": "string"},
                "time_b": {"type": "string"},
            },
            "required": ["entity_name", "time_a", "time_b"],
        },
    },
    {
        "name": "find_paths",
        "description": "Find paths between two entities in the knowledge graph",
        "parameters": {
            "type": "object",
            "properties": {
                "entity_a": {"type": "string"},
                "entity_b": {"type": "string"},
            },
            "required": ["entity_a", "entity_b"],
        },
    },
    {
        "name": "read_wiki",
        "description": "Read a wiki page by title",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
            },
            "required": ["title"],
        },
    },
    {
        "name": "write_note",
        "description": "Write a note or annotation",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "content": {"type": "string"},
            },
            "required": ["title", "content"],
        },
    },
    {
        "name": "list_wiki",
        "description": "List all wiki pages",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "extract_parameters",
        "description": "Extract structured data from chunks using an LLM",
        "parameters": {
            "type": "object",
            "properties": {
                "schema": {"type": "object", "description": "JSON schema for extraction"},
                "chunk_ids": {"type": "array", "items": {"type": "integer"}, "description": "Optional chunk IDs to limit extraction scope"},
            },
            "required": ["schema"],
        },
    },
    {
        "name": "search_extract",
        "description": "Search then extract structured data from results",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "schema": {"type": "object"},
                "max_chunks": {"type": "integer", "default": 10},
            },
            "required": ["query", "schema"],
        },
    },
    {
        "name": "exact_search",
        "description": "Exact phrase or regex search",
        "parameters": {
            "type": "object",
            "properties": {
                "pattern": {"type": "string"},
                "exact_phrase": {"type": "boolean", "default": False},
                "use_regex": {"type": "boolean", "default": False},
            },
            "required": ["pattern"],
        },
    },
    {
        "name": "verify_fact",
        "description": "Verify a claim against source documents",
        "parameters": {
            "type": "object",
            "properties": {
                "claim": {"type": "string"},
                "source_ids": {"type": "array", "items": {"type": "integer"}},
                "strict": {"type": "boolean", "default": False},
            },
            "required": ["claim"],
        },
    },
    {
        "name": "compress_for_query",
        "description": "Compress chunk content relevant to a query",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "chunk_ids": {"type": "array", "items": {"type": "integer"}},
            },
            "required": ["query", "chunk_ids"],
        },
    },
    {
        "name": "aggregate",
        "description": "Aggregate records with operations (sum, avg, min, max, count, dedup, list)",
        "parameters": {
            "type": "object",
            "properties": {
                "records": {"type": "array", "items": {"type": "object"}},
                "operations": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "field": {"type": "string"},
                            "op": {"type": "string", "enum": ["sum", "avg", "min", "max", "count", "dedup", "list"]},
                        },
                    },
                },
            },
            "required": ["records", "operations"],
        },
    },
    {
        "name": "compare_docs",
        "description": "Compare entities across two document groups",
        "parameters": {
            "type": "object",
            "properties": {
                "group_a": {"type": "array", "items": {"type": "integer"}},
                "group_b": {"type": "array", "items": {"type": "integer"}},
                "fields": {"type": "array", "items": {"type": "string"}},
                "key_field": {"type": "string"},
            },
            "required": ["group_a", "group_b", "fields", "key_field"],
        },
    },
    {
        "name": "merge_results",
        "description": "Merge multiple result groups with deduplication",
        "parameters": {
            "type": "object",
            "properties": {
                "result_groups": {"type": "array", "items": {"type": "array"}},
                "dedup_fields": {"type": "array", "items": {"type": "string"}},
                "priority_source": {"type": "string"},
            },
            "required": ["result_groups", "dedup_fields"],
        },
    },
]

TOOL_MAP = {t["name"]: t for t in TOOL_DEFINITIONS}


class ToolRegistry:
    def __init__(self, project_id: int, session: Session, query_engine=None, graph_service=None, wiki_service=None):
        self.project_id = project_id
        self.session = session
        self.query_engine = query_engine
        self.graph_service = graph_service
        self.wiki_service = wiki_service

    def _llm(self):
        from poledoc.services.llm import llm_service
        return llm_service

    # --- Core search tools ---

    async def search(self, query: str) -> List[Dict[str, Any]]:
        if self.query_engine:
            return self.query_engine._keyword_search(self.project_id, query, self.session, top_k=10)
        return []

    def read_chunk(self, chunk_id: int) -> Optional[Dict[str, Any]]:
        chunk = self.session.query(DocumentChunk).filter(DocumentChunk.id == chunk_id).first()
        if not chunk:
            return None
        return {
            "id": chunk.id,
            "document_id": chunk.document_id,
            "content": chunk.content,
            "page_number": chunk.page_number,
        }

    # --- Entity tools ---

    def _edge_active_at(self, edge: Edge, at_time: Optional[str] = None) -> bool:
        if not at_time:
            return True
        props = edge.properties or {}
        for field in ["time", "period", "date"]:
            val = props.get(field)
            if val and str(val) == at_time:
                return True
        return True

    def query_entity(self, entity_name: str, at_time: Optional[str] = None) -> Dict[str, Any]:
        nodes = (
            self.session.query(Node)
            .filter(Node.project_id == self.project_id, Node.name.ilike(f"%{entity_name}%"))
            .all()
        )
        if not nodes:
            return {"error": f"Entity '{entity_name}' not found"}

        results = []
        for node in nodes:
            edges_out = (
                self.session.query(Edge)
                .filter(Edge.source_node_id == node.id)
                .all()
            )
            edges_in = (
                self.session.query(Edge)
                .filter(Edge.target_node_id == node.id)
                .all()
            )

            active_edges_out = [e for e in edges_out if self._edge_active_at(e, at_time)]
            active_edges_in = [e for e in edges_in if self._edge_active_at(e, at_time)]

            results.append({
                "id": node.id,
                "type": node.type,
                "name": node.name,
                "description": node.description or "",
                "properties": node.properties or {},
                "relationships_out": [
                    {"type": e.type, "target": e.target_node_id, "description": e.description}
                    for e in active_edges_out[:10]
                ],
                "relationships_in": [
                    {"type": e.type, "source": e.source_node_id, "description": e.description}
                    for e in active_edges_in[:10]
                ],
            })

        return {"entities": results}

    def timeline(
        self,
        entity_type: str,
        relationship: Optional[str] = None,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        events = (
            self.session.query(Node)
            .filter(Node.project_id == self.project_id, Node.type == entity_type)
            .all()
        )

        timeline_events = []
        for ev in events:
            props = ev.properties or {}
            time_val = props.get("time") or props.get("period") or props.get("date") or ""
            timeline_events.append({
                "entity": ev.name,
                "time": str(time_val) if time_val else "unknown",
                "description": ev.description or "",
            })

        timeline_events.sort(key=lambda x: str(x["time"]))
        return {"events": timeline_events[:50]}

    def compare_state(self, entity_name: str, time_a: str, time_b: str) -> Dict[str, Any]:
        entity = (
            self.session.query(Node)
            .filter(Node.project_id == self.project_id, Node.name.ilike(f"%{entity_name}%"))
            .first()
        )
        if not entity:
            return {"error": f"Entity '{entity_name}' not found"}

        return {
            "entity": entity.name,
            "type": entity.type,
            "properties": entity.properties or {},
            "note": "Time-based property comparison requires granular temporal data in properties.",
        }

    def find_paths(self, entity_a: str, entity_b: str) -> Dict[str, Any]:
        if self.graph_service:
            node_a = (
                self.session.query(Node)
                .filter(Node.project_id == self.project_id, Node.name.ilike(f"%{entity_a}%"))
                .first()
            )
            node_b = (
                self.session.query(Node)
                .filter(Node.project_id == self.project_id, Node.name.ilike(f"%{entity_b}%"))
                .first()
            )
            if node_a and node_b:
                return self.graph_service.find_paths(self.project_id, node_a.id, node_b.id, self.session)
        return {"error": "Cannot find paths"}

    # --- Wiki tools ---

    def read_wiki(self, title: str) -> Optional[Dict[str, Any]]:
        if self.wiki_service:
            page = self.wiki_service.get_wiki_page(self.project_id, title, self.session)
            if page:
                return {"title": page.title, "content": page.content}
        return {"error": f"Wiki page '{title}' not found"}

    def write_note(self, title: str, content: str) -> Dict[str, Any]:
        return {"note": f"Note '{title}' saved (in-memory only)"}

    def list_wiki(self) -> List[Dict[str, Any]]:
        if self.wiki_service:
            import asyncio
            pages = asyncio.run(self.wiki_service.list_wiki_pages(self.project_id, self.session))
            return [{"title": p.title, "id": p.id} for p in pages]
        return []

    # --- Advanced extraction tools ---

    async def extract_parameters(self, schema: dict, chunk_ids: Optional[List[int]] = None) -> List[Dict[str, Any]]:
        llm = self._llm()
        query = self.session.query(DocumentChunk).filter(
            DocumentChunk.document_id.in_(
                self.session.query(DocumentChunk.document_id).filter(
                    DocumentChunk.project_id == self.project_id  # type: ignore
                )
            )
        )
        if chunk_ids:
            query = query.filter(DocumentChunk.id.in_(chunk_ids))
        chunks = query.limit(10).all()

        results = []
        for chunk in chunks:
            prompt = f"Extract structured data from this text according to the schema:\n\nSchema: {json.dumps(schema)}\n\nText: {chunk.content[:2000]}"
            try:
                extracted = await llm.generate_structured_output(prompt, schema)
                extracted["chunk_id"] = chunk.id
                results.append(extracted)
            except Exception as e:
                logger.warning(f"Extraction failed for chunk {chunk.id}: {e}")
        return results

    async def search_extract(self, query: str, schema: dict, max_chunks: int = 10) -> List[Dict[str, Any]]:
        search_results = await self.search(query)
        chunk_ids = [r["id"] for r in search_results[:max_chunks]]
        return await self.extract_parameters(schema, chunk_ids)

    # --- Exact search ---

    def exact_search(self, pattern: str, exact_phrase: bool = False, use_regex: bool = False) -> List[Dict[str, Any]]:
        if self.query_engine:
            return self.query_engine.exact_match_search(
                self.project_id, pattern, self.session, exact_phrase, use_regex
            )
        return []

    # --- Fact verification ---

    async def verify_fact(self, claim: str, source_ids: Optional[List[int]] = None, strict: bool = False) -> Dict[str, Any]:
        llm = self._llm()
        chunks = self.session.query(DocumentChunk)
        if source_ids:
            chunks = chunks.filter(DocumentChunk.id.in_(source_ids))
        else:
            chunks = chunks.filter(
                DocumentChunk.document_id.in_(
                    self.session.query(DocumentChunk.document_id)
                )
            )
        chunks = chunks.limit(10).all()

        context = "\n\n".join(f"[{c.id}] {c.content[:1000]}" for c in chunks)
        prompt = (
            f"Verify this claim against the provided context: \"{claim}\"\n\n"
            f"Context:\n{context}\n\n"
            f"Return JSON: {{\"verified\": true/false, \"confidence\": 0.0-1.0, \"evidence\": [\"chunk_id: quote\"], \"reasoning\": \"...\"}}"
        )
        schema = {
            "type": "object",
            "properties": {
                "verified": {"type": "boolean"},
                "confidence": {"type": "number"},
                "evidence": {"type": "array", "items": {"type": "string"}},
                "reasoning": {"type": "string"},
            },
            "required": ["verified", "confidence", "reasoning"],
        }
        try:
            return await llm.generate_structured_output(prompt, schema)
        except Exception as e:
            return {"verified": False, "confidence": 0.0, "reasoning": str(e), "evidence": []}

    # --- Compression ---

    async def compress_for_query(self, query: str, chunk_ids: List[int]) -> List[Dict[str, Any]]:
        llm = self._llm()
        chunks = self.session.query(DocumentChunk).filter(DocumentChunk.id.in_(chunk_ids)).all()
        results = []
        for chunk in chunks:
            prompt = (
                f"Summarize the following text in relation to this query: \"{query}\"\n\n"
                f"Text: {chunk.content[:2000]}"
            )
            try:
                summary = await llm.generate_text(prompt)
                results.append({"chunk_id": chunk.id, "summary": summary[:500]})
            except Exception as e:
                results.append({"chunk_id": chunk.id, "summary": chunk.content[:200]})
        return results

    # --- Aggregation ---

    def aggregate(self, records: List[Dict[str, Any]], operations: List[Dict[str, str]]) -> Dict[str, Any]:
        results = {}
        for op in operations:
            field = op.get("field")
            op_type = op.get("op")
            if not field or not op_type:
                continue

            values = [r.get(field) for r in records if r.get(field) is not None]
            if not values:
                results[field] = None
                continue

            numeric = [v for v in values if isinstance(v, (int, float))]
            if op_type == "sum":
                results[field] = sum(numeric) if numeric else None
            elif op_type == "avg":
                results[field] = sum(numeric) / len(numeric) if numeric else None
            elif op_type == "min":
                results[field] = min(values)
            elif op_type == "max":
                results[field] = max(values)
            elif op_type == "count":
                results[field] = len(values)
            elif op_type == "dedup":
                seen = set()
                deduped = []
                for v in values:
                    if str(v) not in seen:
                        seen.add(str(v))
                        deduped.append(v)
                results[field] = deduped
            elif op_type == "list":
                results[field] = values

        return results

    # --- Comparison ---

    async def compare_docs(
        self,
        group_a: List[int],
        group_b: List[int],
        fields: List[str],
        key_field: str,
    ) -> Dict[str, Any]:
        nodes_a = self.session.query(Node).filter(
            Node.project_id == self.project_id,
            Node.source_chunk_id.in_(group_a) if group_a else True,  # type: ignore
        ).all()
        nodes_b = self.session.query(Node).filter(
            Node.project_id == self.project_id,
            Node.source_chunk_id.in_(group_b) if group_b else True,  # type: ignore
        ).all()

        def extract(obj, field):
            parts = field.split(".")
            val = obj
            for p in parts:
                if isinstance(val, dict):
                    val = val.get(p)
                elif hasattr(val, p):
                    val = getattr(val, p)
                else:
                    return None
            return val

        rows_a = [
            {f: extract(n, f) for f in fields}
            for n in nodes_a
        ]
        rows_b = [
            {f: extract(n, f) for f in fields}
            for n in nodes_b
        ]

        return {
            "group_a_count": len(rows_a),
            "group_b_count": len(rows_b),
            "group_a": rows_a[:20],
            "group_b": rows_b[:20],
        }

    # --- Merge ---

    def merge_results(
        self,
        result_groups: List[List[Dict[str, Any]]],
        dedup_fields: List[str],
        priority_source: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        seen = set()
        merged = []
        for group in result_groups:
            for item in group:
                key_parts = []
                for f in dedup_fields:
                    val = item.get(f)
                    if val is not None:
                        key_parts.append(str(val))
                key = "|".join(key_parts) if key_parts else str(id(item))
                if key not in seen:
                    seen.add(key)
                    merged.append(item)
        return merged
