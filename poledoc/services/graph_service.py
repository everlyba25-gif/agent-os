import logging
import re
from typing import List, Optional, Dict, Any, Tuple, Set
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, func, text
import numpy as np

from poledoc.models import Node, Edge, DocumentChunk, EntitySynonym
from poledoc.services.ocr import sanitize_text

logger = logging.getLogger("poledoc.graph")

def levenshtein_distance(s1: str, s2: str) -> int:
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)
    if len(s2) == 0:
        return len(s1)
    prev = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        cur = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = prev[j + 1] + 1
            deletions = cur[j] + 1
            substitutions = prev[j] + (c1 != c2)
            cur.append(min(insertions, deletions, substitutions))
        prev = cur
    return prev[-1]


def string_similarity(s1: str, s2: str) -> float:
    if not s1 or not s2:
        return 0.0
    max_len = max(len(s1), len(s2))
    if max_len == 0:
        return 1.0
    dist = levenshtein_distance(s1.lower(), s2.lower())
    return 1.0 - (dist / max_len)


def _blocking_key(name: str, node_type: str) -> str:
    normalized = re.sub(r'[^a-zA-Z0-9]', '', name).lower()[:3]
    return normalized


def _extract_acronyms(name: str) -> List[str]:
    parts = re.split(r'[\s\-/]+', name)
    acronyms = set()
    acronym = ''.join(p[0].upper() for p in parts if p and p[0].isalpha())
    if len(acronym) >= 2 and len(acronym) <= 8:
        acronyms.add(acronym)
    for p in parts:
        clean = re.sub(r'[^A-Za-z]', '', p)
        if clean.isupper() and len(clean) >= 2 and len(clean) <= 6:
            acronyms.add(clean)
    return list(acronyms)


class GraphService:
    def add_node(
        self,
        project_id: int,
        node_type: str,
        name: str,
        description: str = "",
        properties: Optional[dict] = None,
        source_chunk_id: Optional[int] = None,
        session: Optional[Session] = None,
    ) -> Node:
        close_db = False
        if session is None:
            from poledoc.session import SessionLocal
            session = SessionLocal()
            close_db = True

        try:
            existing = (
                session.query(Node)
                .filter(
                    Node.project_id == project_id,
                    Node.name == name,
                )
                .first()
            )
            if existing:
                if description and not existing.description:
                    existing.description = description[:500]
                if properties:
                    merged = dict(existing.properties or {})
                    merged.update(properties)
                    existing.properties = merged
                session.commit()
                session.refresh(existing)
                return existing

            node = Node(
                project_id=project_id,
                type=node_type,
                name=name,
                description=description[:500] if description else "",
                properties=properties or {},
                source_chunk_id=source_chunk_id,
            )
            session.add(node)
            session.commit()
            session.refresh(node)
            return node
        finally:
            if close_db:
                session.close()

    def add_edge(
        self,
        project_id: int,
        source_node_id: int,
        target_node_id: int,
        edge_type: str,
        description: str = "",
        properties: Optional[dict] = None,
        source_chunk_id: Optional[int] = None,
        session: Optional[Session] = None,
    ) -> Edge:
        close_db = False
        if session is None:
            from poledoc.session import SessionLocal
            session = SessionLocal()
            close_db = True

        try:
            existing = (
                session.query(Edge)
                .filter(
                    Edge.project_id == project_id,
                    Edge.source_node_id == source_node_id,
                    Edge.target_node_id == target_node_id,
                    Edge.type == edge_type,
                )
                .first()
            )
            if existing:
                if description and not existing.description:
                    existing.description = description[:500]
                if properties:
                    merged = dict(existing.properties or {})
                    merged.update(properties)
                    existing.properties = merged
                session.commit()
                session.refresh(existing)
                return existing

            edge = Edge(
                project_id=project_id,
                source_node_id=source_node_id,
                target_node_id=target_node_id,
                type=edge_type,
                description=description[:500] if description else "",
                properties=properties or {},
                source_chunk_id=source_chunk_id,
            )
            session.add(edge)
            session.commit()
            session.refresh(edge)
            return edge
        finally:
            if close_db:
                session.close()

    def _get_synonyms(self, project_id: int, session: Session) -> Dict[str, Set[str]]:
        rows = session.query(EntitySynonym).filter(
            EntitySynonym.project_id == project_id
        ).all()
        synonym_map: Dict[str, Set[str]] = {}
        for r in rows:
            key = f"{r.node_type}:{r.name_a.lower()}"
            synonym_map.setdefault(key, set()).add(r.name_b.lower())
            key = f"{r.node_type}:{r.name_b.lower()}"
            synonym_map.setdefault(key, set()).add(r.name_a.lower())
        return synonym_map

    def _check_synonym(self, name1: str, name2: str, ntype: str, synonym_map: Dict[str, Set[str]]) -> bool:
        if name1.lower() == name2.lower():
            return True
        key1 = f"{ntype}:{name1.lower()}"
        key2 = f"{ntype}:{name2.lower()}"
        return (
            name2.lower() in synonym_map.get(key1, set())
            or name1.lower() in synonym_map.get(key2, set())
        )

    def _extract_time_ranges(self, node: Node) -> List[Tuple]:
        ranges = []
        props = node.properties or {}
        for field in ["time", "period", "date", "from", "to", "start", "end"]:
            val = props.get(field)
            if isinstance(val, str):
                ranges.append((val, val))
            elif isinstance(val, list) and len(val) == 2:
                ranges.append((val[0], val[1]))
        return ranges

    def _ranges_overlap(self, r1: Tuple, r2: Tuple) -> bool:
        return r1[0] <= r2[1] and r2[0] <= r1[1]

    def _has_temporal_conflict(self, n1: Node, n2: Node) -> bool:
        r1 = self._extract_time_ranges(n1)
        r2 = self._extract_time_ranges(n2)
        if not r1 or not r2:
            return False
        for a in r1:
            for b in r2:
                if self._ranges_overlap(a, b):
                    return False
        return True

    def _build_llm_merge_prompt(self, candidates: List[Tuple[Node, Node, float]]) -> str:
        lines = []
        for n1, n2, sim in candidates:
            lines.append(
                f"Entity A (type={n1.type}, name={n1.name}, desc={n1.description or 'N/A'}, props={n1.properties})\n"
                f"Entity B (type={n2.type}, name={n2.name}, desc={n2.description or 'N/A'}, props={n2.properties})\n"
                f"Similarity: {sim:.2f}\n"
            )
        prompt = (
            "You are an entity resolution expert. For each pair below, determine if they refer to the same real-world entity.\n"
            "Consider name similarity, type match, description overlap, and properties.\n"
            "Respond with a JSON object: {\"pairs\": [{\"index\": 0, \"merge\": true/false, \"reason\": \"...\"}, ...]}\n\n"
        )
        prompt += "\n---\n".join(lines)
        return prompt

    async def _llm_batch_merge_decisions(
        self,
        candidates: List[Tuple[Node, Node, float]],
        llm_service_instance,
    ) -> Dict[int, bool]:
        if not candidates:
            return {}
        prompt = self._build_llm_merge_prompt(candidates)
        schema = {
            "type": "object",
            "properties": {
                "pairs": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "index": {"type": "integer"},
                            "merge": {"type": "boolean"},
                            "reason": {"type": "string"},
                        },
                        "required": ["index", "merge", "reason"],
                    },
                }
            },
            "required": ["pairs"],
        }
        try:
            result = await llm_service_instance.generate_structured_output(prompt, schema)
            decisions = {}
            for pair in result.get("pairs", []):
                idx = pair.get("index")
                if idx is not None:
                    decisions[idx] = pair.get("merge", False)
            return decisions
        except Exception as e:
            logger.error(f"LLM merge decisions failed: {e}")
            return {}

    def _merge_two_nodes(
        self,
        master: Node,
        duplicate: Node,
        project_id: int,
        session: Session,
        merged_set: Set[int],
    ) -> None:
        if duplicate.id in merged_set or duplicate.id == master.id:
            return
        merged_set.add(duplicate.id)
        merged_set.add(master.id)

        if duplicate.description and not master.description:
            master.description = duplicate.description[:500]
        master_props = dict(master.properties or {})
        dup_props = dict(duplicate.properties or {})
        for k, v in dup_props.items():
            if k not in master_props:
                master_props[k] = v
        master.properties = master_props

        dup_edges_out = (
            session.query(Edge)
            .filter(Edge.source_node_id == duplicate.id)
            .all()
        )
        for e in dup_edges_out:
            existing = (
                session.query(Edge)
                .filter(
                    Edge.project_id == project_id,
                    Edge.source_node_id == master.id,
                    Edge.target_node_id == e.target_node_id,
                    Edge.type == e.type,
                )
                .first()
            )
            if not existing:
                e.source_node_id = master.id
            else:
                session.delete(e)

        dup_edges_in = (
            session.query(Edge)
            .filter(Edge.target_node_id == duplicate.id)
            .all()
        )
        for e in dup_edges_in:
            existing = (
                session.query(Edge)
                .filter(
                    Edge.project_id == project_id,
                    Edge.source_node_id == e.source_node_id,
                    Edge.target_node_id == master.id,
                    Edge.type == e.type,
                )
                .first()
            )
            if not existing:
                e.target_node_id = master.id
            else:
                session.delete(e)

        session.delete(duplicate)
        session.commit()

    async def resolve_entities(self, project_id: int, session: Optional[Session] = None) -> int:
        close_db = False
        if session is None:
            from poledoc.session import SessionLocal
            session = SessionLocal()
            close_db = True

        try:
            from poledoc.services.llm import llm_service

            total_merged = 0
            synonym_map = self._get_synonyms(project_id, session)

            nodes = (
                session.query(Node)
                .filter(Node.project_id == project_id)
                .all()
            )

            merged_set: Set[int] = set()
            blocking_groups: Dict[str, List[Node]] = {}
            for n in nodes:
                bk = _blocking_key(n.name, n.type)
                blocking_groups.setdefault(bk, []).append(n)

            llm_candidates: List[Tuple[Node, Node, float]] = []

            for bk, bg in blocking_groups.items():
                if len(bg) < 2:
                    continue
                for i in range(len(bg)):
                    for j in range(i + 1, len(bg)):
                        n1, n2 = bg[i], bg[j]
                        if n1.id in merged_set or n2.id in merged_set:
                            continue
                        exact = n1.name.lower() == n2.name.lower()
                        syn = self._check_synonym(n1.name, n2.name, n1.type, synonym_map)
                        lev_sim = string_similarity(n1.name, n2.name)
                        lev_pass = lev_sim > 0.80

                        if exact or syn:
                            merged_set.add(n1.id)
                            merged_set.add(n2.id)
                            self._merge_two_nodes(n1, n2, project_id, session, merged_set)
                            total_merged += 1
                        elif lev_pass:
                            llm_candidates.append((n1, n2, lev_sim))

            if llm_candidates:
                decisions = await self._llm_batch_merge_decisions(llm_candidates, llm_service)
                for idx, should_merge in decisions.items():
                    if should_merge and idx < len(llm_candidates):
                        n1, n2, _ = llm_candidates[idx]
                        if n1.id not in merged_set and n2.id not in merged_set:
                            self._merge_two_nodes(n1, n2, project_id, session, merged_set)
                            total_merged += 1

            logger.info(f"Entity resolution complete. Merged {total_merged} entities.")
            return total_merged
        finally:
            if close_db:
                session.close()

    def add_synonym(
        self,
        project_id: int,
        node_type: str,
        name_a: str,
        name_b: str,
        session: Optional[Session] = None,
    ) -> EntitySynonym:
        close_db = False
        if session is None:
            from poledoc.session import SessionLocal
            session = SessionLocal()
            close_db = True

        try:
            existing = (
                session.query(EntitySynonym)
                .filter(
                    EntitySynonym.project_id == project_id,
                    EntitySynonym.node_type == node_type,
                    EntitySynonym.name_a == name_a,
                    EntitySynonym.name_b == name_b,
                )
                .first()
            )
            if existing:
                return existing
            syn = EntitySynonym(
                project_id=project_id,
                node_type=node_type,
                name_a=name_a,
                name_b=name_b,
            )
            session.add(syn)
            session.commit()
            session.refresh(syn)
            return syn
        finally:
            if close_db:
                session.close()

    def remove_synonym(self, synonym_id: int, session: Optional[Session] = None) -> bool:
        close_db = False
        if session is None:
            from poledoc.session import SessionLocal
            session = SessionLocal()
            close_db = True

        try:
            syn = session.query(EntitySynonym).filter(EntitySynonym.id == synonym_id).first()
            if not syn:
                return False
            session.delete(syn)
            session.commit()
            return True
        finally:
            if close_db:
                session.close()

    def get_project_graph(
        self,
        project_id: int,
        session: Optional[Session] = None,
    ) -> Dict[str, Any]:
        close_db = False
        if session is None:
            from poledoc.session import SessionLocal
            session = SessionLocal()
            close_db = True

        try:
            nodes = (
                session.query(Node)
                .filter(Node.project_id == project_id)
                .all()
            )
            edges = (
                session.query(Edge)
                .filter(Edge.project_id == project_id)
                .all()
            )

            node_type_colors = {
                "People": "#FF6B6B",
                "Object": "#4ECDC4",
                "Location": "#45B7D1",
                "Event": "#FFA07A",
                "Law": "#98D8C8",
                "Act": "#DDA0DD",
                "Concept": "#818CF8",
                "Formula": "#34D399",
                "Theorem_Rule": "#FBBF24",
                "Definition": "#F472B6",
                "Application": "#60A5FA",
            }

            result_nodes = []
            for n in nodes:
                result_nodes.append({
                    "id": n.id,
                    "label": n.name,
                    "type": n.type,
                    "description": n.description or "",
                    "properties": n.properties or {},
                    "color": node_type_colors.get(n.type, "#888888"),
                    "size": 20,
                })

            result_edges = []
            for e in edges:
                result_edges.append({
                    "id": e.id,
                    "from": e.source_node_id,
                    "to": e.target_node_id,
                    "label": e.type,
                    "arrows": "to",
                    "description": e.description or "",
                })

            return {"nodes": result_nodes, "edges": result_edges}
        finally:
            if close_db:
                session.close()

    def find_paths(
        self,
        project_id: int,
        source_node_id: int,
        target_node_id: int,
        session: Optional[Session] = None,
        max_depth: int = 3,
    ) -> Dict[str, Any]:
        close_db = False
        if session is None:
            from poledoc.session import SessionLocal
            session = SessionLocal()
            close_db = True

        try:
            cte = (
                text(
                    f"""
                    WITH RECURSIVE path_cte AS (
                        SELECT
                            id, source_node_id, target_node_id, type, description,
                            1 AS depth,
                            ARRAY[source_node_id, target_node_id] AS visited_nodes,
                            ARRAY[id] AS path_edges,
                            ARRAY[CAST(source_node_id AS VARCHAR(20)), CAST(target_node_id AS VARCHAR(20))] AS node_names
                        FROM edges
                        WHERE project_id = :project_id AND source_node_id = :source_id
                        UNION
                        SELECT
                            e.id, e.source_node_id, e.target_node_id, e.type, e.description,
                            p.depth + 1,
                            p.visited_nodes || e.target_node_id,
                            p.path_edges || e.id,
                            p.node_names || CAST(e.target_node_id AS VARCHAR(20))
                        FROM edges e
                        INNER JOIN path_cte p ON e.source_node_id = p.target_node_id
                        WHERE e.project_id = :project_id
                          AND p.depth < :max_depth
                          AND NOT (e.target_node_id = ANY(p.visited_nodes))
                    )
                    SELECT * FROM path_cte WHERE target_node_id = :target_id
                    ORDER BY depth
                    LIMIT 10
                    """
                )
            )

            result = session.execute(
                cte,
                {
                    "project_id": project_id,
                    "source_id": source_node_id,
                    "target_id": target_node_id,
                    "max_depth": max_depth,
                },
            )
            paths = []
            for row in result:
                paths.append({
                    "depth": row.depth,
                    "source_node_id": row.source_node_id,
                    "target_node_id": row.target_node_id,
                    "edge_type": row.type,
                    "description": row.description or "",
                    "path_edges": list(row.path_edges),
                    "visited_nodes": list(row.visited_nodes),
                })

            return {"paths": paths, "total_paths": len(paths)}
        finally:
            if close_db:
                session.close()


graph_service = GraphService()
