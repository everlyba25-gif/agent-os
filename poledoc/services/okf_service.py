import io
import os
import re
import json
import zipfile
import logging
import datetime
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from poledoc.models import Project, Node, Edge, EntitySynonym, DocumentChunk, Document
from poledoc.services.okf_bundle_service import okf_bundle_service

logger = logging.getLogger("poledoc.okf")


def sanitize_node_filename(name: str) -> str:
    clean = re.sub(r'[^a-zA-Z0-9_\-]', '_', str(name)).strip('_')
    return clean or "node"


class OKFService:
    """Service to export and import Knowledge Graphs according to the Open Knowledge Format (OKF) specification.
    
    OKF standardizes graph entities (Nodes), relationships (Edges), metadata (Properties),
    and Grounding Provenance (links back to Document Chunks / Page numbers).
    """

    def export_project_okf(self, project_id: int, session: Session) -> Dict[str, Any]:
        """Export all Nodes, Edges, and Synonyms for a given project into OKF 1.0 JSON format."""
        project = session.query(Project).filter(Project.id == project_id).first()
        if not project:
            raise ValueError(f"Project with ID {project_id} not found.")

        # 1. Fetch chunks & documents mapping for provenance
        chunks = (
            session.query(DocumentChunk)
            .join(Document)
            .filter(Document.project_id == project_id)
            .all()
        )
        chunk_map = {c.id: c for c in chunks}
        doc_map = {c.document.id: c.document.name for c in chunks if c.document}

        # 2. Fetch Nodes
        nodes_db = session.query(Node).filter(Node.project_id == project_id).all()
        node_id_to_name = {n.id: n.name for n in nodes_db}
        nodes_list: List[Dict[str, Any]] = []

        for n in nodes_db:
            provenance = None
            if n.source_chunk_id and n.source_chunk_id in chunk_map:
                c = chunk_map[n.source_chunk_id]
                provenance = {
                    "chunk_id": c.id,
                    "document_id": c.document_id,
                    "document_name": doc_map.get(c.document_id, ""),
                    "page_number": c.page_number,
                }

            nodes_list.append({
                "id": str(n.id),
                "name": n.name,
                "type": n.type,
                "description": n.description or "",
                "properties": n.properties or {},
                "provenance": provenance,
                "created_at": n.created_at.isoformat() if n.created_at else None,
            })

        # 3. Fetch Edges
        edges_db = session.query(Edge).filter(Edge.project_id == project_id).all()
        edges_list: List[Dict[str, Any]] = []

        for e in edges_db:
            source_name = node_id_to_name.get(e.source_node_id, f"node_{e.source_node_id}")
            target_name = node_id_to_name.get(e.target_node_id, f"node_{e.target_node_id}")

            provenance = None
            if e.source_chunk_id and e.source_chunk_id in chunk_map:
                c = chunk_map[e.source_chunk_id]
                provenance = {
                    "chunk_id": c.id,
                    "document_id": c.document_id,
                    "document_name": doc_map.get(c.document_id, ""),
                    "page_number": c.page_number,
                }

            edges_list.append({
                "id": str(e.id),
                "source": source_name,
                "target": target_name,
                "source_id": str(e.source_node_id),
                "target_id": str(e.target_node_id),
                "type": e.type,
                "description": e.description or "",
                "properties": e.properties or {},
                "provenance": provenance,
                "created_at": e.created_at.isoformat() if e.created_at else None,
            })

        # 4. Fetch Synonyms
        synonyms_db = session.query(EntitySynonym).filter(EntitySynonym.project_id == project_id).all()
        synonyms_list = [
            {
                "node_type": s.node_type,
                "name_a": s.name_a,
                "name_b": s.name_b,
                "created_at": s.created_at.isoformat() if s.created_at else None,
            }
            for s in synonyms_db
        ]

        return {
            "format": "OpenKnowledgeFormat/1.0",
            "version": "1.0.0",
            "metadata": {
                "project_id": project.id,
                "project_name": project.name,
                "project_description": project.description or "",
                "exported_at": datetime.datetime.utcnow().isoformat() + "Z",
                "node_count": len(nodes_list),
                "edge_count": len(edges_list),
                "synonym_count": len(synonyms_list),
            },
            "nodes": nodes_list,
            "edges": edges_list,
            "synonyms": synonyms_list,
        }

    def import_project_okf(self, project_id: int, okf_data: Dict[str, Any], session: Session) -> Dict[str, Any]:
        """Import OKF 1.0 JSON format into the specified project."""
        project = session.query(Project).filter(Project.id == project_id).first()
        if not project:
            raise ValueError(f"Project with ID {project_id} not found.")

        if not isinstance(okf_data, dict):
            raise ValueError("Invalid OKF payload: must be a JSON object.")

        nodes_data = okf_data.get("nodes", [])
        edges_data = okf_data.get("edges", [])
        synonyms_data = okf_data.get("synonyms", [])

        nodes_imported = 0
        edges_imported = 0
        synonyms_imported = 0

        name_to_node: Dict[str, Node] = {}

        # 1. Import Nodes
        for n_item in nodes_data:
            if not isinstance(n_item, dict) or "name" not in n_item or "type" not in n_item:
                continue

            name = n_item["name"].strip()
            node_type = n_item["type"].strip()
            description = n_item.get("description", "")
            properties = n_item.get("properties", {})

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
                name_to_node[name] = existing
            else:
                new_node = Node(
                    project_id=project_id,
                    type=node_type,
                    name=name,
                    description=description[:500] if description else "",
                    properties=properties or {},
                )
                session.add(new_node)
                session.flush()
                name_to_node[name] = new_node
                nodes_imported += 1

        session.commit()

        # Refresh map with all project nodes
        all_nodes = session.query(Node).filter(Node.project_id == project_id).all()
        for nd in all_nodes:
            name_to_node[nd.name] = nd

        # 2. Import Edges
        for e_item in edges_data:
            if not isinstance(e_item, dict):
                continue
            src_name = e_item.get("source")
            tgt_name = e_item.get("target")
            edge_type = e_item.get("type", "RELATED_TO")
            desc = e_item.get("description", "")
            props = e_item.get("properties", {})

            src_node = name_to_node.get(src_name)
            tgt_node = name_to_node.get(tgt_name)

            if not src_node or not tgt_node:
                continue

            existing_edge = (
                session.query(Edge)
                .filter(
                    Edge.project_id == project_id,
                    Edge.source_node_id == src_node.id,
                    Edge.target_node_id == tgt_node.id,
                    Edge.type == edge_type,
                )
                .first()
            )
            if not existing_edge:
                new_edge = Edge(
                    project_id=project_id,
                    source_node_id=src_node.id,
                    target_node_id=tgt_node.id,
                    type=edge_type,
                    description=desc[:500] if desc else "",
                    properties=props or {},
                )
                session.add(new_edge)
                edges_imported += 1

        # 3. Import Synonyms
        for s_item in synonyms_data:
            if not isinstance(s_item, dict):
                continue
            ntype = s_item.get("node_type", "general")
            na = s_item.get("name_a", "").strip()
            nb = s_item.get("name_b", "").strip()
            if not na or not nb:
                continue

            existing_syn = (
                session.query(EntitySynonym)
                .filter(
                    EntitySynonym.project_id == project_id,
                    EntitySynonym.name_a == na,
                    EntitySynonym.name_b == nb,
                )
                .first()
            )
            if not existing_syn:
                new_syn = EntitySynonym(
                    project_id=project_id,
                    node_type=ntype,
                    name_a=na,
                    name_b=nb,
                )
                session.add(new_syn)
                synonyms_imported += 1

        session.commit()

        return {
            "success": True,
            "project_id": project_id,
            "nodes_imported": nodes_imported,
            "edges_imported": edges_imported,
            "synonyms_imported": synonyms_imported,
        }

    def export_project_okf_bundle_zip(self, project_id: int, session: Session) -> bytes:
        """Export project as a Google Open Knowledge Format (OKF v0.2) compliant ZIP bundle."""
        project = session.query(Project).filter(Project.id == project_id).first()
        if not project:
            raise ValueError(f"Project with ID {project_id} not found.")

        chunks = (
            session.query(DocumentChunk)
            .join(Document)
            .filter(Document.project_id == project_id)
            .all()
        )
        chunk_map = {c.id: c for c in chunks}
        doc_map = {c.document.id: c.document.name for c in chunks if c.document}

        nodes_db = session.query(Node).filter(Node.project_id == project_id).all()
        edges_db = session.query(Edge).filter(Edge.project_id == project_id).all()
        synonyms_db = session.query(EntitySynonym).filter(EntitySynonym.project_id == project_id).all()

        node_map = {n.id: n for n in nodes_db}

        # Build edge mappings from source node
        edges_by_source: Dict[int, List[Edge]] = {}
        for e in edges_db:
            edges_by_source.setdefault(e.source_node_id, []).append(e)

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            # 1. catalog.json
            catalog = {
                "format": "OpenKnowledgeFormat/0.2",
                "version": "0.2.0",
                "project_id": project.id,
                "project_name": project.name,
                "project_description": project.description or "",
                "exported_at": datetime.datetime.utcnow().isoformat() + "Z",
                "node_count": len(nodes_db),
                "edge_count": len(edges_db),
                "synonym_count": len(synonyms_db),
            }
            zf.writestr("catalog.json", json.dumps(catalog, ensure_ascii=False, indent=2))

            # 2. README.md
            readme = f"# {project.name}\n\n{project.description or 'Open Knowledge Format Bundle'}\n"
            zf.writestr("README.md", readme)

            # 3. Nodes as Markdown files with YAML frontmatter
            written_files = set()
            for node in nodes_db:
                safe_name = sanitize_node_filename(node.name)
                dest_path = f"concepts/{safe_name}.md"
                if dest_path in written_files:
                    continue
                written_files.add(dest_path)

                sources = []
                if node.source_chunk_id and node.source_chunk_id in chunk_map:
                    c = chunk_map[node.source_chunk_id]
                    sources.append({
                        "chunk_id": c.id,
                        "document_id": c.document_id,
                        "document_name": doc_map.get(c.document_id, ""),
                        "page": c.page_number or 1,
                    })

                relationships = []
                node_edges = edges_by_source.get(node.id, [])
                if node_edges:
                    for e in node_edges:
                        tgt_node = node_map.get(e.target_node_id)
                        tgt_name = tgt_node.name if tgt_node else f"Node {e.target_node_id}"
                        relationships.append({
                            "type": e.type,
                            "target": tgt_name,
                            "description": e.description or "",
                        })

                frontmatter = {
                    "type": node.type or "Concept",
                    "title": node.name,
                    "description": node.description or "",
                    "properties": node.properties or {},
                    "relationships": relationships,
                    "status": "verified",
                    "trust": "generated",
                    "sources": sources,
                }

                # Body markdown
                body_lines = [
                    f"# {node.name}\n",
                    node.description or "",
                ]

                # Outgoing edges as relationships in body
                if node_edges:
                    body_lines.append("\n## Quan hệ liên kết")
                    for e in node_edges:
                        tgt_node = node_map.get(e.target_node_id)
                        tgt_name = tgt_node.name if tgt_node else f"Node {e.target_node_id}"
                        tgt_file = sanitize_node_filename(tgt_name) + ".md"
                        desc = f" - {e.description}" if e.description else ""
                        body_lines.append(f"- **{e.type}**: [{tgt_name}]({tgt_file}){desc}")

                body_text = "\n".join(body_lines)
                file_text = okf_bundle_service.serialize_okf_markdown(frontmatter, body_text)
                zf.writestr(dest_path, file_text)

            # 4. synonyms.json
            if synonyms_db:
                synonyms_list = [
                    {
                        "node_type": s.node_type,
                        "name_a": s.name_a,
                        "name_b": s.name_b,
                    }
                    for s in synonyms_db
                ]
                zf.writestr("synonyms.json", json.dumps(synonyms_list, ensure_ascii=False, indent=2))

        return buf.getvalue()

    def import_project_okf_bundle_zip(self, project_id: int, zip_bytes: bytes, session: Session) -> Dict[str, Any]:
        """Import OKF v0.2 ZIP bundle into a project."""
        project = session.query(Project).filter(Project.id == project_id).first()
        if not project:
            raise ValueError(f"Project with ID {project_id} not found.")

        nodes_imported = 0
        edges_imported = 0
        synonyms_imported = 0

        name_to_node: Dict[str, Node] = {}
        pending_edges: List[Dict[str, Any]] = []

        with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
            namelist = zf.namelist()

            # 1. Parse all Markdown files (excluding README.md)
            md_files = [n for n in namelist if n.endswith(".md") and not n.lower().endswith("readme.md")]

            for md_path in md_files:
                content = zf.read(md_path).decode("utf-8", errors="replace")
                fm, body = okf_bundle_service.parse_okf_markdown(content)
                name = fm.get("title")
                if not name:
                    # Fallback to heading
                    match = re.search(r"^#\s+(.+)$", body, re.MULTILINE)
                    name = match.group(1).strip() if match else os.path.splitext(os.path.basename(md_path))[0]

                node_type = fm.get("type", "Concept")
                description = fm.get("description", "")
                properties = fm.get("properties", {})

                existing = session.query(Node).filter(Node.project_id == project_id, Node.name == name).first()
                if existing:
                    if description and not existing.description:
                        existing.description = description[:500]
                    if properties:
                        merged = dict(existing.properties or {})
                        merged.update(properties)
                        existing.properties = merged
                    name_to_node[name] = existing
                else:
                    new_node = Node(
                        project_id=project_id,
                        type=node_type,
                        name=name,
                        description=description[:500] if description else "",
                        properties=properties or {},
                    )
                    session.add(new_node)
                    session.flush()
                    name_to_node[name] = new_node
                    nodes_imported += 1

                # Parse relationships from frontmatter
                for r in fm.get("relationships", []):
                    if isinstance(r, dict) and "type" in r and "target" in r:
                        pending_edges.append({
                            "source": name,
                            "target": r["target"].strip(),
                            "type": r["type"].strip(),
                            "description": r.get("description", ""),
                        })

                # Parse relationships from body links:
                # - **RELATION_TYPE**: [Target Name](path.md)
                for line in body.splitlines():
                    edge_match = re.search(r"-\s*\*\*([^\*]+)\*\*:\s*\[(.*?)\]", line)
                    if edge_match:
                        edge_type = edge_match.group(1).strip()
                        target_name = edge_match.group(2).strip()
                        pending_edges.append({
                            "source": name,
                            "target": target_name,
                            "type": edge_type,
                            "description": "",
                        })

            # Refresh name_to_node with all project nodes
            all_project_nodes = session.query(Node).filter(Node.project_id == project_id).all()
            for nd in all_project_nodes:
                name_to_node[nd.name] = nd

            # 2. Add edges (deduplicated by source, target, type)
            seen_edges = set()
            for pe in pending_edges:
                edge_key = (pe["source"], pe["target"], pe["type"])
                if edge_key in seen_edges:
                    continue
                seen_edges.add(edge_key)

                src_node = name_to_node.get(pe["source"])
                tgt_node = name_to_node.get(pe["target"])
                if src_node and tgt_node:
                    existing_edge = session.query(Edge).filter(
                        Edge.project_id == project_id,
                        Edge.source_node_id == src_node.id,
                        Edge.target_node_id == tgt_node.id,
                        Edge.type == pe["type"],
                    ).first()
                    if not existing_edge:
                        new_edge = Edge(
                            project_id=project_id,
                            source_node_id=src_node.id,
                            target_node_id=tgt_node.id,
                            type=pe["type"],
                            description=pe.get("description", "")[:500],
                            properties={},
                        )
                        session.add(new_edge)
                        session.flush()
                        edges_imported += 1

            # 3. Parse synonyms.json if present
            if "synonyms.json" in namelist:
                try:
                    syn_data = json.loads(zf.read("synonyms.json").decode("utf-8"))
                    if isinstance(syn_data, list):
                        for s_item in syn_data:
                            if isinstance(s_item, dict):
                                na = s_item.get("name_a", "").strip()
                                nb = s_item.get("name_b", "").strip()
                                ntype = s_item.get("node_type", "general")
                                if na and nb:
                                    existing_syn = session.query(EntitySynonym).filter(
                                        EntitySynonym.project_id == project_id,
                                        EntitySynonym.name_a == na,
                                        EntitySynonym.name_b == nb,
                                    ).first()
                                    if not existing_syn:
                                        new_syn = EntitySynonym(
                                            project_id=project_id,
                                            node_type=ntype,
                                            name_a=na,
                                            name_b=nb,
                                        )
                                        session.add(new_syn)
                                        synonyms_imported += 1
                except Exception as syn_err:
                    logger.warning(f"Error importing synonyms from zip: {syn_err}")

            session.commit()

        return {
            "success": True,
            "project_id": project_id,
            "nodes_imported": nodes_imported,
            "edges_imported": edges_imported,
            "synonyms_imported": synonyms_imported,
        }


okf_service = OKFService()
