"""
src/spaces/indexer.py - Bidirectional Knowledge Indexer for Living Spaces (Pillar 1)
Semantic chunking, pgvector embedding in PostgreSQL, with SQLite fallback.
"""

import re
import logging
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger("agentos.spaces.indexer")


class SpacePageIndexer:
    """Indexes living space pages into PostgreSQL pgvector and SQLite cache."""

    def __init__(self):
        pass

    def split_markdown_chunks(self, content: str, title: str = "", space_name: str = "") -> List[Dict[str, Any]]:
        """
        Splits markdown text into semantic chunks based on headers (#, ##, ###)
        or paragraphs, annotating each chunk with its breadcrumb path.
        """
        if not content or not content.strip():
            return []

        lines = content.split("\n")
        chunks = []
        current_header_path = []
        current_chunk_lines = []
        header_regex = re.compile(r"^(#{1,4})\s+(.+)$")

        def flush_current(h_path: List[str]):
            text_block = "\n".join(current_chunk_lines).strip()
            if text_block:
                path_str = " > ".join(h_path) if h_path else (title or "Nội dung chính")
                formatted_content = f"[Space: {space_name or 'Chung'} | Trang: {title} | Mục: {path_str}]\n{text_block}"
                chunks.append({
                    "header_path": path_str,
                    "content": formatted_content,
                    "raw_text": text_block,
                })
            current_chunk_lines.clear()

        for line in lines:
            match = header_regex.match(line)
            if match:
                # Flush previous accumulated text
                if current_chunk_lines:
                    flush_current(current_header_path)

                level = len(match.group(1))
                h_title = match.group(2).strip()

                # Adjust header path stack based on level
                if level == 1:
                    current_header_path = [h_title]
                elif level == 2:
                    current_header_path = current_header_path[:1] + [h_title]
                elif level == 3:
                    current_header_path = current_header_path[:2] + [h_title]
                else:
                    current_header_path = current_header_path[:3] + [h_title]

                current_chunk_lines.append(line)
            else:
                current_chunk_lines.append(line)
                # If chunk is getting too large (> 1500 chars), flush on paragraph boundary
                if len("\n".join(current_chunk_lines)) > 1500 and not line.strip():
                    flush_current(current_header_path)

        flush_current(current_header_path)

        # Fallback if no chunks generated
        if not chunks and content.strip():
            chunks.append({
                "header_path": title or "Nội dung",
                "content": f"[Space: {space_name or 'Chung'} | Trang: {title}]\n{content.strip()}",
                "raw_text": content.strip(),
            })

        return chunks

    async def _get_embedding_safe(self, text: str) -> Optional[List[float]]:
        """Attempts to generate text embedding via poledoc llm_service with timeout."""
        try:
            from poledoc.services.llm import llm_service
            return await asyncio.wait_for(llm_service.get_embedding(text), timeout=3.5)
        except Exception as e:
            logger.debug(f"Embedding generation skipped/failed: {e}")
            return None

    async def index_page(self, page_id: str, space_id: Optional[str] = None) -> int:
        """
        Indexes a page: chunks it, generates embeddings, and saves to PostgreSQL (and SQLite).
        Returns the number of chunks indexed.
        """
        try:
            from src.spaces.service import spaces_service
            page = spaces_service.get_page(page_id)
        except Exception as e:
            logger.warning(f"Could not load page '{page_id}' for indexing: {e}")
            return 0

        target_space_id = space_id or page.get("space_id", "")
        space_name = ""
        try:
            from src.spaces.service import spaces_service
            space = spaces_service.get_space(target_space_id)
            space_name = space.get("name", "")
        except Exception as err:
            logger.debug(f"[SpaceIndexer] Could not resolve space name for '{target_space_id}': {err}")

        title = page.get("title", "Không đề")
        content = page.get("content", "")

        chunks = self.split_markdown_chunks(content, title=title, space_name=space_name)
        if not chunks:
            return 0

        # 1. Update SQLite cache
        from src.memory.db import memory_db
        memory_db.delete_chunks_by_page(page_id)
        for idx, chunk in enumerate(chunks):
            cid = f"{page_id}_{idx}"
            memory_db.upsert_space_chunk(
                chunk_id=cid,
                page_id=page_id,
                space_id=target_space_id,
                chunk_index=idx,
                title=title,
                content=chunk["content"],
                header_path=chunk["header_path"]
            )

        # 2. Update PostgreSQL pgvector
        try:
            from poledoc.session import SessionLocal
            from poledoc.models import SpacePageChunk

            db = SessionLocal()
            try:
                # Remove existing chunks for this page
                db.query(SpacePageChunk).filter(SpacePageChunk.page_id == page_id).delete()

                for idx, chunk in enumerate(chunks):
                    cid = f"{page_id}_{idx}"
                    emb = await self._get_embedding_safe(chunk["content"])

                    sp_chunk = SpacePageChunk(
                        id=cid,
                        page_id=page_id,
                        space_id=target_space_id,
                        chunk_index=idx,
                        title=title,
                        content=chunk["content"],
                        header_path=chunk["header_path"],
                        embedding=emb,
                        created_at=datetime.utcnow()
                    )
                    db.add(sp_chunk)

                db.commit()
                logger.info(f"Indexed {len(chunks)} chunks for page '{page_id}' into PostgreSQL pgvector.")
            finally:
                db.close()
        except Exception as pg_err:
            logger.warning(f"PostgreSQL pgvector indexing deferred/unavailable: {pg_err}. SQLite cache is active.")

        return len(chunks)

    async def delete_page_index(self, page_id: str) -> bool:
        """Removes all indexed chunks for a page from PostgreSQL and SQLite."""
        # 1. Delete SQLite chunks
        from src.memory.db import memory_db
        memory_db.delete_chunks_by_page(page_id)

        # 2. Delete PostgreSQL chunks
        try:
            from poledoc.session import SessionLocal
            from poledoc.models import SpacePageChunk
            db = SessionLocal()
            try:
                db.query(SpacePageChunk).filter(SpacePageChunk.page_id == page_id).delete()
                db.commit()
            finally:
                db.close()
        except Exception as e:
            logger.debug(f"PostgreSQL chunk deletion skipped: {e}")

        return True

    async def search_space_knowledge(self, query: str, space_id: Optional[str] = None, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Hybrid vector and lexical retrieval over Living Space knowledge base.
        Queries PostgreSQL pgvector first, falls back to SQLite keyword search.
        """
        results = []

        # 1. Attempt PostgreSQL vector search
        try:
            emb = await self._get_embedding_safe(query)
            if emb:
                from poledoc.session import SessionLocal
                from poledoc.models import SpacePageChunk

                db = SessionLocal()
                try:
                    q = db.query(SpacePageChunk).filter(SpacePageChunk.embedding != None)
                    if space_id:
                        q = q.filter(SpacePageChunk.space_id == space_id)

                    matches = (
                        q.order_by(SpacePageChunk.embedding.cosine_distance(emb))
                        .limit(top_k)
                        .all()
                    )
                    for m in matches:
                        results.append({
                            "chunk_id": m.id,
                            "page_id": m.page_id,
                            "space_id": m.space_id,
                            "title": m.title,
                            "header_path": m.header_path,
                            "content": m.content,
                            "source": "pgvector"
                        })
                finally:
                    db.close()
        except Exception as pg_err:
            logger.debug(f"pgvector search deferred/failed: {pg_err}")

        # 2. Fallback to SQLite lexical search if pgvector returned nothing
        if not results:
            from src.memory.db import memory_db
            sqlite_matches = memory_db.search_space_chunks_sqlite(query=query, space_id=space_id, top_k=top_k)
            for sm in sqlite_matches:
                results.append({
                    "chunk_id": sm["id"],
                    "page_id": sm["page_id"],
                    "space_id": sm["space_id"],
                    "title": sm.get("title", ""),
                    "header_path": sm.get("header_path", ""),
                    "content": sm.get("content", ""),
                    "source": "sqlite_lexical"
                })

        return results


space_indexer = SpacePageIndexer()
