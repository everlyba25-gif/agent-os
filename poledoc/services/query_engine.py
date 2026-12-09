import logging
import re
import json
from typing import List, Dict, Any, Optional, Tuple, AsyncGenerator, Set
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_, func, text
import asyncio

from poledoc.models import Node, Edge, DocumentChunk, Document, WikiPage, DocumentStructure, EntitySynonym
from poledoc.services.llm import llm_service
from poledoc.services.graph_service import graph_service

logger = logging.getLogger("poledoc.query_engine")

MAX_OUTLINE_MATCHES = 5


class QueryEngine:
    def exact_match_search(
        self,
        project_id: int,
        pattern: str,
        session: Session,
        exact_phrase: bool = False,
        use_regex: bool = False,
        top_k: int = 20,
    ) -> List[Dict[str, Any]]:
        documents = session.query(Document).filter(
            Document.project_id == project_id,
        ).all()
        doc_id_to_name = {d.id: d.name for d in documents}

        chunks = session.query(DocumentChunk).join(Document).filter(
            Document.project_id == project_id,
        )

        if use_regex:
            results = []
            for chunk in chunks:
                match = re.search(pattern, chunk.content, re.IGNORECASE)
                if match:
                    start = max(0, match.start() - 100)
                    end = min(len(chunk.content), match.end() + 100)
                    context = chunk.content[start:end]
                    results.append({
                        "chunk_id": chunk.id,
                        "document_id": chunk.document_id,
                        "document_name": doc_id_to_name.get(chunk.document_id, ""),
                        "page": chunk.page_number,
                        "context": context,
                        "match_text": match.group(),
                    })
                    if len(results) >= top_k:
                        break
            return results

        if exact_phrase:
            pattern_clause = DocumentChunk.content.ilike(f"%{pattern}%")
        else:
            terms = pattern.split()
            pattern_clause = or_(*[
                DocumentChunk.content.ilike(f"%{term}%") for term in terms
            ])

        chunks = chunks.filter(pattern_clause).limit(top_k).all()

        results = []
        for chunk in chunks:
            results.append({
                "chunk_id": chunk.id,
                "document_id": chunk.document_id,
                "document_name": doc_id_to_name.get(chunk.document_id, ""),
                "page": chunk.page_number,
                "content": chunk.content[:500],
            })
        return results

    async def _expand_query(self, query: str) -> List[str]:
        clean_q = query.strip()
        if not clean_q:
            return []
        prompt = (
            f"Analyze this user query: '{clean_q}'\n\n"
            "Return a JSON array of 5-10 search keywords, synonyms, bilingual translations (Vietnamese and English), and related terminology.\n"
            "For example, for 'tình hình doanh thu', return: [\"tình hình doanh thu\", \"doanh thu\", \"revenue\", \"sale\", \"sales\", \"financial\", \"income\", \"credit\", \"debit\"]\n\n"
            "Return ONLY a valid raw JSON array of strings without markdown quotes."
        )
        try:
            res = await llm_service.generate_text(prompt)
            if res:
                clean = res.replace("```json", "").replace("```", "").strip()
                terms = json.loads(clean)
                if isinstance(terms, list):
                    expanded = [str(t).strip() for t in terms if t]
                    if clean_q not in expanded:
                        expanded.insert(0, clean_q)
                    return expanded
        except Exception as e:
            logger.warning(f"Query expansion fallback: {e}")
        return [clean_q]

    def _keyword_search(
        self,
        project_id: int,
        query: str,
        session: Session,
        top_k: int = 20,
        document_ids: Optional[List[int]] = None,
        expanded_terms: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        # Gather all terms from query + expanded terms
        all_terms = [query]
        if expanded_terms:
            all_terms.extend(expanded_terms)

        words = set()
        for t in all_terms:
            cleaned = re.sub(r'[^\w\s]', ' ', str(t)).strip().lower()
            for w in cleaned.split():
                if len(w) >= 2:
                    words.add(w)

        base = session.query(DocumentChunk).join(Document).filter(
            Document.project_id == project_id,
        )

        if document_ids:
            base = base.filter(DocumentChunk.document_id.in_(document_ids))

        if not words:
            chunks = base.order_by(DocumentChunk.id).limit(top_k).all()
        else:
            rank = sum(
                DocumentChunk.content.ilike(f"%{w}%").cast(__import__('sqlalchemy').Integer)
                for w in list(words)[:20]
            )
            chunks = (
                base.filter(
                    or_(*[DocumentChunk.content.ilike(f"%{w}%") for w in list(words)[:20]])
                )
                .order_by(rank.desc())
                .limit(top_k)
                .all()
            )

        return [
            {
                "id": c.id,
                "document_id": c.document_id,
                "content": c.content,
                "page_number": c.page_number,
                "score": 1.0,
            }
            for c in chunks
        ]

    def _retrieve_document_schemas(
        self,
        project_id: int,
        session: Session,
        document_ids: Optional[List[int]] = None
    ) -> str:
        try:
            query = session.query(Document).filter(Document.project_id == project_id)
            if document_ids:
                query = query.filter(Document.id.in_(document_ids))
            docs = query.all()
            if not docs:
                return ""

            schema_lines = ["### TỔNG QUAN CẤU TRÚC VÀ LƯỢC ĐỒ TÀI LIỆU (DOCUMENT SCHEMAS):"]
            for d in docs:
                is_tabular = d.name.lower().endswith(('.csv', '.tsv', '.xlsx', '.xls', '.json'))
                if is_tabular and d.content:
                    lines = d.content.split('\n')
                    header = lines[0] if lines else ""
                    samples = "\n".join(lines[1:4]) if len(lines) > 1 else ""
                    schema_lines.append(
                        f"- **Tài liệu bảng**: `{d.name}` (ID: {d.id})\n"
                        f"  * **Các cột dữ liệu (Headers)**: `{header}`\n"
                        f"  * **Mẫu dữ liệu dòng đầu**:\n```\n{samples}\n```"
                    )
                else:
                    preview = (d.content[:300] + "...") if d.content else "Không có bản xem trước."
                    schema_lines.append(f"- **Tài liệu văn bản**: `{d.name}` (ID: {d.id})\n  * Tóm lược đầu trang: {preview}")
            return "\n\n".join(schema_lines)
        except Exception as e:
            logger.warning(f"Failed to retrieve document schemas: {e}")
            return ""

    def _compute_tabular_aggregates(
        self,
        project_id: int,
        session: Session,
        document_ids: Optional[List[int]] = None,
        query: str = ""
    ) -> str:
        try:
            import io
            import os
            import pandas as pd

            query_db = session.query(Document).filter(Document.project_id == project_id)
            if document_ids:
                query_db = query_db.filter(Document.id.in_(document_ids))
            docs = query_db.all()
            if not docs:
                return ""

            tabular_docs = [d for d in docs if d.name.lower().endswith(('.csv', '.tsv', '.xlsx', '.xls', '.json'))]
            if not tabular_docs:
                return ""

            report_sections = ["### BẢNG TÍNH TOÁN & THỐNG KÊ TOÀN DIỆN DỮ LIỆU BẢNG (100% DÒNG TỪ TẬP TIN GỐC):"]

            for doc in tabular_docs:
                df = None
                try:
                    if doc.file_path and os.path.exists(doc.file_path):
                        if doc.name.lower().endswith('.csv'):
                            df = pd.read_csv(doc.file_path)
                        elif doc.name.lower().endswith('.tsv'):
                            df = pd.read_csv(doc.file_path, sep='\t')
                        elif doc.name.lower().endswith(('.xlsx', '.xls')):
                            df = pd.read_excel(doc.file_path)
                        elif doc.name.lower().endswith('.json'):
                            df = pd.read_json(doc.file_path)
                    elif doc.content:
                        if doc.name.lower().endswith('.csv'):
                            df = pd.read_csv(io.StringIO(doc.content))
                        elif doc.name.lower().endswith('.tsv'):
                            df = pd.read_csv(io.StringIO(doc.content), sep='\t')
                except Exception as parse_e:
                    logger.warning(f"Could not parse tabular file {doc.name}: {parse_e}")
                    continue

                if df is None or df.empty:
                    continue

                total_rows, total_cols = df.shape
                lines = [f"#### 📄 Tập tin: `{doc.name}` (ID: {doc.id}) — Tổng cộng: **{total_rows} dòng**, **{total_cols} cột**"]
                
                # Clean column names (strip whitespace)
                df.columns = [str(c).strip() for c in df.columns]
                lines.append(f"- **Danh sách cột**: {', '.join([f'`{c}`' for c in df.columns])}")

                # Numeric summary across 100% of data
                num_cols = df.select_dtypes(include=['number']).columns.tolist()
                if num_cols:
                    lines.append("- **Tổng hợp tính toán 100% dòng dữ liệu số (Exact 100% Column Aggregates)**:")
                    stats_table = [
                        "| Cột số liệu | Tổng cộng (SUM) | Trung bình (AVG) | Lớn nhất (MAX) | Nhỏ nhất (MIN) |",
                        "| :--- | :--- | :--- | :--- | :--- |"
                    ]
                    for col in num_cols:
                        series = df[col].dropna()
                        if not series.empty:
                            total_sum = series.sum()
                            mean_val = series.mean()
                            max_val = series.max()
                            min_val = series.min()
                            stats_table.append(f"| **{col}** | {total_sum:,.2f} | {mean_val:,.2f} | {max_val:,.2f} | {min_val:,.2f} |")
                    lines.append("\n".join(stats_table))

                # Identify potential cost/revenue/category groupings
                cat_cols = df.select_dtypes(include=['object', 'string', 'category']).columns.tolist()
                if cat_cols and num_cols:
                    for cat in cat_cols[:2]:
                        if df[cat].nunique() <= 15:
                            lines.append(f"\n- **Tổng hợp phân bổ theo `{cat}` (Breakdown by {cat})**:")
                            target_num_cols = num_cols[:4]
                            grouped = df.groupby(cat)[target_num_cols].sum()
                            group_table = [
                                f"| {cat} | " + " | ".join(target_num_cols) + " |",
                                "| :--- | " + " | ".join([":---"] * len(target_num_cols)) + " |"
                            ]
                            for cat_val, row in grouped.iterrows():
                                vals_str = " | ".join([f"{row[c]:,.2f}" for c in target_num_cols])
                                group_table.append(f"| **{cat_val}** | {vals_str} |")
                            lines.append("\n".join(group_table))

                # Date analytics (time range, weekend counts)
                date_cols = [c for c in df.columns if 'date' in c.lower() or 'ngay' in c.lower() or 'time' in c.lower()]
                for date_col in date_cols[:2]:
                    try:
                        dt_series = pd.to_datetime(df[date_col], errors='coerce')
                        valid_dt = dt_series.dropna()
                        if not valid_dt.empty:
                            min_date = valid_dt.min().strftime('%Y-%m-%d')
                            max_date = valid_dt.max().strftime('%Y-%m-%d')
                            weekend_mask = valid_dt.dt.dayofweek >= 5
                            weekend_count = int(weekend_mask.sum())
                            lines.append(f"\n- **Phân tích thời gian (`{date_col}`)**: Từ ngày `{min_date}` đến `{max_date}`.")
                            if weekend_count > 0:
                                id_col = next((c for c in df.columns if 'id' in c.lower() or 'ma' in c.lower()), None)
                                sample_ids = df.loc[weekend_mask, id_col].head(10).tolist() if id_col else []
                                id_sample_str = f" (Danh sách mẫu Transaction ID: {', '.join(map(str, sample_ids))})" if sample_ids else ""
                                lines.append(f"  * Có **{weekend_count} giao dịch phát sinh vào ngày cuối tuần (Thứ Bảy / Chủ Nhật)**{id_sample_str}.")
                    except Exception:
                        pass

                # Check duplicates on date + amount
                if date_cols and num_cols:
                    for amt_col in [c for c in num_cols if 'amount' in c.lower() or 'expenditure' in c.lower() or 'revenue' in c.lower()][:1]:
                        dups = df[df.duplicated(subset=[date_cols[0], amt_col], keep=False)]
                        if not dups.empty:
                            lines.append(f"- **Kiểm tra trùng lặp theo (`{date_cols[0]}` + `{amt_col}`)**: Phát hiện {len(dups)} giao dịch có cùng ngày và cùng số tiền.")
                        else:
                            lines.append(f"- **Kiểm tra trùng lặp theo (`{date_cols[0]}` + `{amt_col}`)**: Không có giao dịch nào bị trùng lặp (0 giao dịch).")

                report_sections.append("\n".join(lines))

            if len(report_sections) > 1:
                return "\n\n".join(report_sections)
            return ""
        except Exception as e:
            logger.exception(f"Failed to compute tabular aggregates: {e}")
            return ""

    async def _vector_search(
        self,
        project_id: int,
        query: str,
        session: Session,
        top_k: int = 15,
        document_ids: Optional[List[int]] = None,
    ) -> List[Dict[str, Any]]:
        try:
            query_embedding = await llm_service.get_embedding(query)
            if not query_embedding:
                return []
            
            # Query db using pgvector
            base = session.query(DocumentChunk).join(Document).filter(
                Document.project_id == project_id,
                DocumentChunk.embedding != None,
            )
            
            if document_ids:
                base = base.filter(DocumentChunk.document_id.in_(document_ids))
                
            chunks = (
                base.order_by(DocumentChunk.embedding.cosine_distance(query_embedding))
                .limit(top_k)
                .all()
            )
            
            return [
                {
                    "id": c.id,
                    "document_id": c.document_id,
                    "content": c.content,
                    "page_number": c.page_number,
                    "score": 1.5,
                }
                for c in chunks
            ]
        except Exception as e:
            logger.error(f"Vector search failed: {e}")
            return []

    async def _graph_based_retrieval(
        self,
        project_id: int,
        query: str,
        session: Session,
        top_k: int = 20,
        document_ids: Optional[List[int]] = None,
    ) -> List[Dict[str, Any]]:
        entities = await self._extract_query_entities(query)
        if not entities:
            return []

        # Expand entities with known synonyms
        expanded_entities: Set[str] = set(entities)
        try:
            syn_rows = session.query(EntitySynonym).filter(
                EntitySynonym.project_id == project_id
            ).all()
            for syn in syn_rows:
                for ent in list(expanded_entities):
                    if ent.lower() in syn.name_a.lower():
                        expanded_entities.add(syn.name_b)
                    elif ent.lower() in syn.name_b.lower():
                        expanded_entities.add(syn.name_a)
        except Exception as syn_err:
            logger.warning(f"Failed to query synonyms: {syn_err}")

        matched_nodes: List[Node] = []
        for ent in expanded_entities:
            nodes = (
                session.query(Node)
                .filter(
                    Node.project_id == project_id,
                    Node.name.ilike(f"%{ent}%"),
                )
                .all()
            )
            matched_nodes.extend(nodes)

        if not matched_nodes:
            return []

        seen_ids: Set[int] = set()
        unique_nodes: List[Node] = []
        for n in matched_nodes:
            if n.id not in seen_ids:
                seen_ids.add(n.id)
                unique_nodes.append(n)

        node_ids = [n.id for n in unique_nodes]

        related_edges = (
            session.query(Edge)
            .filter(
                Edge.project_id == project_id,
                or_(Edge.source_node_id.in_(node_ids), Edge.target_node_id.in_(node_ids)),
            )
            .limit(50)
            .all()
        )

        related_chunk_ids: Set[int] = set()
        for n in unique_nodes:
            if n.source_chunk_id:
                related_chunk_ids.add(n.source_chunk_id)
        for e in related_edges:
            if e.source_chunk_id:
                related_chunk_ids.add(e.source_chunk_id)

        if not related_chunk_ids:
            return []

        chunks = (
            session.query(DocumentChunk)
            .filter(DocumentChunk.id.in_(related_chunk_ids))
            .limit(top_k)
            .all()
        )

        return [
            {
                "id": c.id,
                "document_id": c.document_id,
                "content": c.content,
                "page_number": c.page_number,
                "score": 2.0,
            }
            for c in chunks
        ]

    async def _multi_pass_routing(
        self,
        project_id: int,
        query: str,
        outlines: List[Dict[str, Any]],
        session: Session,
        pass1_ids: List[int],
    ) -> List[int]:
        prompt = (
            "Given this user query and a set of document section outlines, "
            "determine which sections are most relevant.\n\n"
            f"Query: {query}\n\nOutlines:\n"
        )
        for o in outlines[:50]:
            prompt += f"- [{o['id']}] {'  ' * (o.get('level', 1) - 1)}{o['title']}\n"

        prompt += "\nReturn a JSON object: {\"section_ids\": [list of relevant IDs]}"
        schema = {
            "type": "object",
            "properties": {
                "section_ids": {"type": "array", "items": {"type": "integer"}},
            },
            "required": ["section_ids"],
        }

        try:
            result = await llm_service.generate_structured_output(prompt, schema)
            return result.get("section_ids", [])
        except Exception as e:
            logger.warning(f"Multi-pass routing failed: {e}")
            return pass1_ids[:5]

    def _validate_citations(
        self,
        answer: str,
        retrieved_chunks: List[Dict[str, Any]],
    ) -> Tuple[str, List[str]]:
        citations: List[str] = []
        pattern = r'\[(?:[Cc]hunk:?\s*)?(\d+)\]'
        matches = re.findall(pattern, answer)
        valid_ids = {str(c["id"]) for c in retrieved_chunks}

        for m in matches:
            if m in valid_ids and m not in citations:
                citations.append(m)

        return answer, citations

    def _find_paths_between_entities(
        self,
        project_id: int,
        matched_nodes: List[Node],
        session: Session,
        max_depth: int = 3,
    ) -> Dict[str, Any]:
        if len(matched_nodes) < 2:
            return {"paths": []}

        all_paths = []
        for i in range(len(matched_nodes)):
            for j in range(i + 1, len(matched_nodes)):
                try:
                    result = graph_service.find_paths(
                        project_id,
                        matched_nodes[i].id,
                        matched_nodes[j].id,
                        session,
                        max_depth,
                    )
                    if result.get("paths"):
                        all_paths.extend(result["paths"])
                except Exception:
                    continue

        return {"paths": all_paths[:10], "total_paths": len(all_paths)}

    async def _extract_query_entities(self, query: str) -> List[str]:
        prompt = (
            f"From this query, extract key entity names (people, organizations, locations, events, laws, etc.):\n\n{query}\n\n"
            "Return a JSON object: {\"entities\": [\"entity1\", \"entity2\", ...]}"
        )
        schema = {
            "type": "object",
            "properties": {
                "entities": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["entities"],
        }

        try:
            result = await llm_service.generate_structured_output(prompt, schema)
            return result.get("entities", [])
        except Exception:
            return []

    CONTEXT_BUDGET_CHARS = 10000
    PREVIEW_HEAD_CHARS = 400
    PREVIEW_TAIL_CHARS = 200

    def _truncate_content(self, content: str, max_chars: int = 500) -> str:
        if len(content) <= max_chars:
            return content
        return (
            content[: self.PREVIEW_HEAD_CHARS]
            + "\n\n...[truncated]...\n\n"
            + content[-self.PREVIEW_TAIL_CHARS:]
        )

    async def _pack_context(
        self,
        chunks: List[Dict[str, Any]],
        budget: int = CONTEXT_BUDGET_CHARS,
        query: str = "",
    ) -> str:
        sections = []
        total = 0

        for c in chunks:
            if total >= budget:
                break
            content = c.get("content", "")
            if total + len(content) > budget:
                content = content[: budget - total]
            sections.append(
                f"[Chunk {c['id']}] (doc={c.get('document_id')}, page={c.get('page_number')}, score={c.get('score', 0):.1f})\n{content}"
            )
            total += len(content)

        return "\n\n---\n\n".join(sections)

    async def _retrieve_wiki_context_pages(
        self,
        project_id: int,
        query: str,
        session: Session,
        expanded_terms: Optional[List[str]] = None,
    ) -> List[WikiPage]:
        entities = await self._extract_query_entities(query)
        if expanded_terms:
            entities.extend(expanded_terms)

        if not entities:
            # Fallback: return top wiki pages for project
            return session.query(WikiPage).filter(WikiPage.project_id == project_id).limit(5).all()

        matched_pages = []
        for ent in entities:
            if len(ent.strip()) < 2:
                continue
            pages = (
                session.query(WikiPage)
                .filter(
                    WikiPage.project_id == project_id,
                    or_(
                        WikiPage.title.ilike(f"%{ent}%"),
                        WikiPage.content.ilike(f"%{ent}%"),
                    )
                )
                .limit(5)
                .all()
            )
            matched_pages.extend(pages)

        seen = set()
        unique = []
        for p in matched_pages:
            if p.id not in seen:
                seen.add(p.id)
                unique.append(p)
        return unique[:6]

    async def run_graph_rag_query(
        self,
        project_id: int,
        query: str,
        db: Session,
        document_ids: Optional[List[int]] = None,
    ) -> Dict[str, Any]:
        import time
        start = time.time()

        expanded_terms = await self._expand_query(query)
        keyword_chunks = self._keyword_search(project_id, query, db, top_k=25, document_ids=document_ids, expanded_terms=expanded_terms)
        graph_chunks = await self._graph_based_retrieval(project_id, query, db, top_k=10, document_ids=document_ids)
        vector_chunks = await self._vector_search(project_id, query, db, top_k=15, document_ids=document_ids)

        chunk_map = {}
        for c in keyword_chunks:
            cid = c["id"]
            chunk_map[cid] = dict(c)
            chunk_map[cid]["score"] = chunk_map[cid].get("score", 1.0)
            
        for c in graph_chunks:
            cid = c["id"]
            if cid in chunk_map:
                chunk_map[cid]["score"] += c.get("score", 2.0)
            else:
                chunk_map[cid] = dict(c)
                chunk_map[cid]["score"] = c.get("score", 2.0)
                
        for c in vector_chunks:
            cid = c["id"]
            if cid in chunk_map:
                chunk_map[cid]["score"] += c.get("score", 1.5)
            else:
                chunk_map[cid] = dict(c)
                chunk_map[cid]["score"] = c.get("score", 1.5)

        merged = list(chunk_map.values())
        merged.sort(key=lambda x: x.get("score", 1.0), reverse=True)
        top_chunks = merged[:20]

        wiki_pages = await self._retrieve_wiki_context_pages(project_id, query, db, expanded_terms=expanded_terms)
        doc_schemas = self._retrieve_document_schemas(project_id, db, document_ids=document_ids)
        tabular_aggregates = self._compute_tabular_aggregates(project_id, db, document_ids=document_ids, query=query)

        context_parts = []
        if tabular_aggregates:
            context_parts.append(tabular_aggregates)
        if doc_schemas:
            context_parts.append(doc_schemas)

        if wiki_pages:
            wiki_context = "\n\n".join(
                f"# {p.title}\n{p.content[:1500]}" for p in wiki_pages
            )
            context_parts.append(f"### KIẾN THỨC TỔNG HỢP WIKI:\n{wiki_context}")

        packed_chunks = await self._pack_context(top_chunks, query=query)
        if packed_chunks:
            context_parts.append(f"### TRÍCH ĐOẠN TÀI LIỆU CHI TIẾT (DOCUMENT CHUNKS):\n{packed_chunks}")

        context = "\n\n---\n\n".join(context_parts)

        prompt = (
            "You are a Multi-agent AI Document Assistant (Trợ lý tài liệu AI Multi-agent). Answer the query using the provided context accurately, naturally, and professionally in Vietnamese.\n"
            "MANDATORY LANGUAGE: VIETNAMESE ONLY. Never output internal English monologue, planning thoughts ('We need to find...'), or meta-commentary. Jump straight into the structured Vietnamese response (or requested JSON format).\n"
            "SCHEMA INTEGRITY & ANTI-HALLUCINATION: Carefully inspect actual columns in the dataset schema. If the user asks for criteria or columns NOT present in the data (e.g. 'chi phí tiếp khách', 'nhà cung cấp', 'ngày nghỉ lễ'), state clearly in Vietnamese that the dataset does not contain these columns. DO NOT fabricate unit conversions and DO NOT map existing columns arbitrarily.\n"
            "When answering questions about statistics, sums, averages, or totals (e.g. 'tổng chi phí', 'tổng doanh thu'), USE THE PRE-COMPUTED TABULAR AGGREGATES in the context which reflect 100% of data rows.\n"
            "If a table has multiple columns for a requested concept (e.g. both 'Expenditure' and 'Operating Expenses'), ALWAYS calculate, present, and compare BOTH columns in your answer with clear explanations.\n"
            "You MUST cite the source chunk using the exact format [chunk:id] when citing specific statements.\n\n"
            f"Context:\n{context}\n\n"
            f"Query: {query}\n\n"
            "Answer:"
        )

        answer = await llm_service.generate_text(prompt)
        answer, citations = self._validate_citations(answer, top_chunks)
        latency = (time.time() - start) * 1000

        return {
            "answer": answer,
            "citations": citations,
            "source_chunks": [
                {"id": c["id"], "content": self._truncate_content(c.get("content", ""))}
                for c in top_chunks[:5]
            ],
            "sources": [
                {"document_id": c.get("document_id"), "chunk_id": c["id"], "content": c.get("content", "")}
                for c in top_chunks
            ],
            "wiki_pages_used": [{"id": p.id, "title": p.title, "content": p.content} for p in wiki_pages] if wiki_pages else [],
            "latency_ms": round(latency, 1),
        }

    async def run_graph_rag_query_stream(
        self,
        project_id: int,
        query: str,
        db: Session,
        document_ids: Optional[List[int]] = None,
        profile: Optional[Any] = None,
    ) -> AsyncGenerator[str, None]:
        yield json.dumps({"type": "status", "message": "🧠 Đang phân tích ngữ nghĩa và mở rộng từ khóa..."}) + "\n"
        await asyncio.sleep(0.05)

        expanded_terms = await self._expand_query(query)
        logger.info(f"Expanded terms for query '{query}': {expanded_terms}")

        yield json.dumps({"type": "status", "message": f"🔍 Đang tra cứu toàn văn & dữ liệu nguồn ({len(expanded_terms)} từ khóa)..."}) + "\n"
        await asyncio.sleep(0.05)

        retrieval_mode = getattr(profile, "retrieval_mode", "hybrid") if profile else "hybrid"
        graph_top_k = 20 if retrieval_mode == "graph_heavy" else 10
        kw_top_k = 30 if retrieval_mode == "exact_focused" else 25

        keyword_chunks = self._keyword_search(project_id, query, db, top_k=kw_top_k, document_ids=document_ids, expanded_terms=expanded_terms)
        graph_chunks = await self._graph_based_retrieval(project_id, query, db, top_k=graph_top_k, document_ids=document_ids)
        vector_chunks = await self._vector_search(project_id, query, db, top_k=15, document_ids=document_ids)

        yield json.dumps({"type": "status", "message": "📖 Đang tra cứu bách khoa Wiki & cấu trúc dữ liệu..."}) + "\n"
        await asyncio.sleep(0.05)

        chunk_map = {}
        for c in keyword_chunks:
            cid = c["id"]
            chunk_map[cid] = dict(c)
            chunk_map[cid]["score"] = chunk_map[cid].get("score", 1.0)
            
        for c in graph_chunks:
            cid = c["id"]
            graph_weight = 3.0 if retrieval_mode == "graph_heavy" else 2.0
            if cid in chunk_map:
                chunk_map[cid]["score"] += c.get("score", graph_weight)
            else:
                chunk_map[cid] = dict(c)
                chunk_map[cid]["score"] = c.get("score", graph_weight)
                
        for c in vector_chunks:
            cid = c["id"]
            if cid in chunk_map:
                chunk_map[cid]["score"] += c.get("score", 1.5)
            else:
                chunk_map[cid] = dict(c)
                chunk_map[cid]["score"] = c.get("score", 1.5)

        merged = list(chunk_map.values())
        merged.sort(key=lambda x: x.get("score", 1.0), reverse=True)
        top_chunks = merged[:20]

        wiki_pages = await self._retrieve_wiki_context_pages(project_id, query, db, expanded_terms=expanded_terms)
        doc_schemas = self._retrieve_document_schemas(project_id, db, document_ids=document_ids)
        tabular_aggregates = self._compute_tabular_aggregates(project_id, db, document_ids=document_ids, query=query)

        context_parts = []
        if tabular_aggregates:
            context_parts.append(tabular_aggregates)

        if doc_schemas:
            context_parts.append(doc_schemas)

        if wiki_pages:
            wiki_context = "\n\n".join(
                f"# {p.title}\n{p.content[:1500]}" for p in wiki_pages
            )
            context_parts.append(f"### KIẾN THỨC TỔNG HỢP WIKI:\n{wiki_context}")

        packed_chunks = await self._pack_context(top_chunks, query=query)
        if packed_chunks:
            context_parts.append(f"### TRÍCH ĐOẠN DỮ LIỆU TÀI LIỆU (DOCUMENT CHUNKS):\n{packed_chunks}")

        context = "\n\n---\n\n".join(context_parts)

        yield json.dumps({"type": "status", "message": f"Tìm thấy {len(top_chunks)} phân đoạn và {len(wiki_pages)} trang Wiki liên quan."}) + "\n"
        yield json.dumps({"type": "status", "message": "✍️ Đang tổng hợp câu trả lời hoàn chỉnh..."}) + "\n"
        await asyncio.sleep(0.05)

        profile_soul = getattr(profile, "soul_prompt", "") if profile else ""
        profile_name = getattr(profile, "name", "Trợ lý Tài liệu") if profile else "Trợ lý Tài liệu"

        system_parts = []
        if profile_soul and profile_soul.strip():
            system_parts.append(f"## CORE AGENT DIRECTIVES & PERSONA (SOUL - {profile_name.upper()}):\n{profile_soul.strip()}")
        else:
            system_parts.append("You are a professional AI Business & Document Assistant.")

        system_parts.append(
            "Answer the query using the provided context accurately, naturally, and professionally in Vietnamese.\n\n"
            "CRITICAL WRITING & CITATION RULES:\n"
            "1. MANDATORY LANGUAGE: VIETNAMESE ONLY. Never output internal English thoughts, chain-of-thought monologues, or English planning commentary (such as 'We need to find...', 'Okay, let\'s tackle this query...', 'First, I\'ll check...'). Jump immediately into the structured Vietnamese response.\n"
            "2. SCHEMA REASONING & COMPREHENSIVE REPORTING: When the user asks to filter/flag transactions by multiple rules (or return JSON arrays):\n"
            "   - ALWAYS provide a clear, professional Vietnamese evaluation for EVERY rule.\n"
            "   - For rules that match data (e.g. weekend transactions on Saturday/Sunday, duplicate amounts, etc.), list the flagged Transaction IDs with specific reasons.\n"
            "   - For rules requiring columns NOT present in the schema (e.g. 'chi phí tiếp khách', 'nhà cung cấp'), clearly explain that the dataset does not contain these columns, rather than making up arbitrary assumptions.\n"
            "   - When JSON format is requested, provide the complete JSON block inside ```json with all flagged records and specific reasons, preceded and accompanied by your structured Vietnamese analysis.\n"
            "3. TABULAR CALCULATIONS: When answering questions about statistics, sums, averages, or totals (e.g. 'tổng chi phí', 'tổng doanh thu'), USE THE PRE-COMPUTED TABULAR AGGREGATES in the context which reflect 100% of the data rows accurately.\n"
            "4. MULTI-COLUMN AMBIGUITY: If a table has multiple columns for a requested concept (e.g. both 'Expenditure' and 'Operating Expenses'), ALWAYS calculate, present, and compare BOTH columns in your answer with clear explanations so the user has the complete picture.\n"
            "5. NEVER use internal technical jargon such as 'chunk', 'phân đoạn chunk', 'chunk tham chiếu', 'theo các chunk', 'ID chunk' anywhere in your response, explanations, table headers, or footnotes.\n"
            "6. Natural citations: Only attach [chunk:id] directly after specific factual numbers or statements (e.g., 'Doanh thu Customer 72 đạt 1.478,59 VNĐ [chunk:9810].'). The frontend will automatically convert [chunk:id] into clickable source badges [1], [2] for the user.\n"
            "7. In tables, do NOT add columns titled 'Chunk' or 'Chunk tham chiếu'. If needed, use clean titles like 'Nguồn trích dẫn' or simply place [chunk:id] next to the data values.\n"
            "8. NEVER write separate bullet points listing raw chunk IDs at the end.\n"
            "9. INTERACTIVE CHARTS & DIAGRAMS (Gemini Style):\n"
            "   - For data charts, revenue, monthly statistics, or comparisons, ALWAYS generate an interactive chart using ```chart with JSON format:\n"
            "     ```chart\n"
            "     {\n"
            "       \"type\": \"bar\",\n"
            "       \"title\": \"So sánh Doanh thu và Chi phí\",\n"
            "       \"xAxisKey\": \"danh_muc\",\n"
            "       \"data\": [\n"
            "         {\"danh_muc\": \"Kỳ 1\", \"doanh_thu\": 1817.31, \"chi_phi\": 1176.00}\n"
            "       ],\n"
            "       \"series\": [\n"
            "         {\"key\": \"doanh_thu\", \"name\": \"Doanh thu (VNĐ)\", \"color\": \"#0969da\"},\n"
            "         {\"key\": \"chi_phi\", \"name\": \"Chi phí (VNĐ)\", \"color\": \"#cf222e\"}\n"
            "       ]\n"
            "     }\n"
            "     ```\n"
            "   - For process workflows, system architectures, or mindmaps, use standard ```mermaid (e.g. flowchart TD, sequenceDiagram, mindmap).\n"
        )
        system = "\n\n".join(system_parts)

        prompt = f"Context:\n{context}\n\nQuery: {query}\n\nAnswer:"

        yield json.dumps({"type": "meta", "source_count": len(top_chunks), "wiki_count": len(wiki_pages)}) + "\n"

        full_answer = ""
        async for chunk in llm_service.generate_text_stream(prompt, system_instruction=system):
            full_answer += chunk
            yield json.dumps({"type": "chunk", "text": chunk}) + "\n"

        full_answer, citations = self._validate_citations(full_answer, top_chunks)

        yield json.dumps({
            "type": "done",
            "citations": citations,
            "sources": [
                {
                    "id": c["id"],
                    "document_name": c.get("document_name", "Tài liệu"),
                    "page_number": c.get("page_number"),
                    "content": c.get("content", "")
                }
                for c in top_chunks
            ],
        }) + "\n"


query_engine = QueryEngine()
