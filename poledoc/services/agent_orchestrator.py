import logging
import asyncio
import hashlib
from typing import List, Dict, Any
from sqlalchemy.orm import Session

from poledoc.models import Document, DocumentChunk, Node, Edge
from poledoc.services.ocr import ocr_service, sanitize_text

logger = logging.getLogger("poledoc.orchestrator")

POLE_EXTRACTION_SCHEMA = {
    "type": "object",
    "properties": {
        "nodes": {
            "type": "array",
            "description": "List of all entities discovered in the text.",
            "items": {
                "type": "object",
                "properties": {
                    "type": {
                        "type": "string",
                        "description": "Category or topic of the concept/entity (e.g. 'Toán học', 'Vật lý', 'Lập trình', 'Khái niệm', 'Sự kiện'). Define a short, precise classification dynamically.",
                    },
                    "name": {"type": "string", "description": "Name of the entity."},
                    "description": {
                        "type": "string",
                        "description": "Brief description max 500 chars.",
                    },
                    "properties": {
                        "type": "object",
                        "description": "Additional metadata like 'time', 'period', 'from', 'to', 'start', 'end', 'location', etc.",
                        "additionalProperties": True,
                    },
                },
                "required": ["type", "name"],
            },
        },
        "edges": {
            "type": "array",
            "description": "Relationships among discovered entities.",
            "items": {
                "type": "object",
                "properties": {
                    "source": {
                        "type": "string",
                        "description": "Name of the source entity (must match a node name exactly).",
                    },
                    "target": {
                        "type": "string",
                        "description": "Name of the target entity (must match a node name exactly).",
                    },
                    "type": {
                        "type": "string",
                        "description": "Relationship type like WORKS_AT, LOCATED_IN, PART_OF, HAS_PROPERTY, CITED_BY, etc. Use UPPER_SNAKE_CASE.",
                    },
                    "description": {
                        "type": "string",
                        "description": "Brief description of the relationship.",
                    },
                    "properties": {
                        "type": "object",
                        "description": "Additional metadata for the relationship.",
                        "additionalProperties": True,
                    },
                },
                "required": ["source", "target", "type"],
            },
        },
    },
    "required": ["nodes", "edges"],
}



class IngestionOrchestrator:
    def _validate_extraction(self, extraction: Dict[str, Any], chunk_text: str) -> None:
        if not isinstance(extraction, dict):
            return
        
        import re
        import unicodedata
        def normalize(name: Any) -> str:
            if name is None:
                return ""
            name_str = str(name).strip()
            
            # Strip common type prefixes
            for prefix in ["person_", "concept_", "definition_", "formula_", "theorem_rule_", "object_", "node_", "edge_"]:
                if name_str.lower().startswith(prefix):
                    name_str = name_str[len(prefix):]
                    break
                    
            name_str = re.sub(r'\(.*?\)', '', name_str)
            name_str = re.sub(r'\[.*?\]', '', name_str)
            # Strip Vietnamese accents
            name_str = ''.join(c for c in unicodedata.normalize('NFD', name_str)
                               if unicodedata.category(c) != 'Mn')
            return "".join(c.lower() for c in name_str if c.isalnum())

        nodes_list = extraction.get("nodes", [])
        node_names = {}
        for n in nodes_list:
            if isinstance(n, dict) and "name" in n:
                node_names[n["name"]] = normalize(n["name"])

        for edge in extraction.get("edges", []):
            if not isinstance(edge, dict):
                continue
                
            if "type" not in edge and "relationship" in edge:
                edge["type"] = edge["relationship"]
            if "type" not in edge or not edge["type"]:
                edge["type"] = "RELATED_TO"
            
            src = edge.get("source")
            tgt = edge.get("target")
            
            if src and src not in node_names:
                norm_src = normalize(src)
                best_match = None
                for real_name, norm_real in node_names.items():
                    if norm_src == norm_real or norm_src in norm_real or norm_real in norm_src:
                        best_match = real_name
                        break
                if best_match:
                    edge["source"] = best_match
                else:
                    logger.warning(f"Edge source '{src}' not found in nodes. Skipping.")
                    edge["source"] = None
                    
            if tgt and tgt not in node_names:
                norm_tgt = normalize(tgt)
                best_match = None
                for real_name, norm_real in node_names.items():
                    if norm_tgt == norm_real or norm_tgt in norm_real or norm_real in norm_tgt:
                        best_match = real_name
                        break
                if best_match:
                    edge["target"] = best_match
                else:
                    logger.warning(f"Edge target '{tgt}' not found in nodes. Skipping.")
                    edge["target"] = None

    def _extraction_cache_key(self, text: str) -> str:
        return hashlib.md5(text.encode()).hexdigest()

    async def process_document(self, document_id: int, session: Session) -> None:
        from poledoc.services.llm import llm_service
        from poledoc.services.graph_service import graph_service
        from poledoc.services.page_index_service import page_index_service
        from poledoc.services.wiki_service import wiki_service

        document = session.query(Document).filter(Document.id == document_id).first()
        if not document:
            logger.error(f"Document {document_id} not found.")
            return

        logger.info(f"Starting ingestion pipeline for Document {document_id} ({document.name})...")
        document.status = "ocr_processing"
        session.commit()

        try:
            pages = await ocr_service.extract_text_from_file(document.file_path)
            full_text = "\n\n".join(p.get("text", "") for p in pages)
            document.content = full_text
            document.status = "extracting"
            session.commit()

            extracted_text_pages = [p for p in pages if p.get("text", "").strip()]

            # 1. Fast Batch Chunking for instant Lexical / BM25 search
            chunk_size = 1500
            chunk_overlap = 250
            chunks = []
            for page_data in extracted_text_pages:
                text = page_data.get("text", "")
                page_num = page_data.get("page", 1)
                start = 0
                while start < len(text):
                    end = start + chunk_size
                    chunk_text = text[start:end]
                    chunks.append({
                        "text": chunk_text,
                        "page": page_num,
                        "chunk_index": len(chunks),
                    })
                    start = end - chunk_overlap

            for c in chunks:
                chunk = DocumentChunk(
                    document_id=document_id,
                    chunk_index=c["chunk_index"],
                    content=sanitize_text(c["text"]),
                    page_number=c["page"],
                )
                session.add(chunk)
            session.commit()

            # 2. Document-level Key Entities & Graph Extraction (1-Shot Call instead of per-chunk loop)
            try:
                summary_sample = full_text[:8000] if full_text else ""
                if summary_sample.strip():
                    is_tabular = document.name.lower().endswith(('.csv', '.tsv', '.xlsx', '.xls', '.json'))
                    if is_tabular:
                        extract_prompt = (
                            f"Analyze this structured data file '{document.name}'.\n"
                            f"Sample content:\n{summary_sample[:4000]}\n\n"
                            "Extract key data dimensions, metric entities, table columns, and categorical classifications."
                        )
                    else:
                        extract_prompt = (
                            f"Extract key academic, educational concepts, entities, and relationships from document '{document.name}':\n\n"
                            f"{summary_sample[:4000]}"
                        )

                    extraction = await llm_service.generate_structured_output(
                        extract_prompt,
                        POLE_EXTRACTION_SCHEMA,
                        system_instruction=(
                            "You are an AI Document Knowledge Assistant. Extract key concepts, entities, "
                            "and their relationships from the text. Return exact JSON keys 'nodes' and 'edges'."
                        ),
                    )

                    if isinstance(extraction, dict):
                        name_to_node: Dict[str, Node] = {}
                        first_chunk = session.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).first()
                        first_chunk_id = first_chunk.id if first_chunk else None

                        for nd in extraction.get("nodes", []):
                            if not isinstance(nd, dict) or "type" not in nd or "name" not in nd:
                                continue
                            node = graph_service.add_node(
                                project_id=document.project_id,
                                node_type=nd["type"],
                                name=nd["name"],
                                description=nd.get("description", ""),
                                properties=nd.get("properties", {}),
                                source_chunk_id=first_chunk_id,
                                session=session,
                            )
                            name_to_node[nd["name"]] = node

                        for ed in extraction.get("edges", []):
                            if not isinstance(ed, dict) or "type" not in ed or "source" not in ed or "target" not in ed:
                                continue
                            source_node = name_to_node.get(ed.get("source"))
                            target_node = name_to_node.get(ed.get("target"))
                            if source_node and target_node:
                                graph_service.add_edge(
                                    project_id=document.project_id,
                                    source_node_id=source_node.id,
                                    target_node_id=target_node.id,
                                    edge_type=ed["type"],
                                    description=ed.get("description", ""),
                                    properties=ed.get("properties", {}),
                                    source_chunk_id=first_chunk_id,
                                    session=session,
                                )
            except Exception as e:
                logger.warning(f"Document-level entity extraction non-blocking error: {e}")

            # 3. Build Page Index
            try:
                await page_index_service.build_page_index(document_id, pages, session)
            except Exception as e:
                logger.error(f"Page index build failed: {e}")

            # 4. Resolve Entities
            try:
                merged = await graph_service.resolve_entities(document.project_id, session)
                logger.info(f"Entity resolution merged {merged} entities.")
            except Exception as e:
                logger.error(f"Entity resolution failed: {e}")

            # 5. Initialize and Compile LLM Wiki Pages
            try:
                await wiki_service.initialize_wiki(document.project_id, session)
                await wiki_service.update_wiki_on_ingestion(
                    document.project_id, document.name, full_text, session
                )
            except Exception as e:
                logger.error(f"Wiki update failed: {e}")

            document.status = "completed"
            document.error_message = None
            session.commit()
            logger.info(f"Document {document_id} ingestion completed successfully.")

        except Exception as e:
            document.status = "failed"
            document.error_message = str(e)[:500]
            session.commit()
            logger.error(f"Document {document_id} ingestion failed: {e}")


orchestrator = IngestionOrchestrator()
