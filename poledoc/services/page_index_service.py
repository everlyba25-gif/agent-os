import logging
import re
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from poledoc.models import DocumentStructure, Document

logger = logging.getLogger("poledoc.page_index")


class PageIndexService:
    async def build_page_index(
        self,
        document_id: int,
        pages: List[Dict[str, Any]],
        session: Session,
    ) -> List[DocumentStructure]:
        structures = []

        session.query(DocumentStructure).filter(
            DocumentStructure.document_id == document_id
        ).delete()
        session.commit()

        full_text = "\n\n".join(
            p.get("text", "") for p in pages if p.get("text", "").strip()
        )

        headings = self._detect_headings(full_text)
        if headings:
            parent_stack: list = []
            for h in headings:
                level = h["level"]
                while parent_stack and parent_stack[-1]["level"] >= level:
                    parent_stack.pop()
                parent_id = parent_stack[-1]["id"] if parent_stack else None

                title_text = h["title"][:255]
                struct = DocumentStructure(
                    document_id=document_id,
                    parent_id=parent_id,
                    title=title_text,
                    level=level,
                    page_number=h.get("page_number"),
                    content_preview=h.get("content_preview", "")[:500],
                )
                session.add(struct)
                session.flush()
                parent_stack.append({"id": struct.id, "level": level})
                structures.append(struct)
        else:
            logger.info(
                "No structural headings detected. Generating LLM-summarized page index..."
            )
            structures = await self._llm_generate_page_index(document_id, pages, session)

        session.commit()
        logger.info(f"Built {len(structures)} PageIndex entries for document {document_id}.")
        return structures

    def _detect_headings(self, text: str) -> List[Dict[str, Any]]:
        headings = []
        lines = text.split("\n")
        heading_pattern = re.compile(r'^(#{1,6})\s+(.+)$', re.MULTILINE)

        for match in heading_pattern.finditer(text):
            level = len(match.group(1))
            title = match.group(2).strip()
            headings.append({
                "level": level,
                "title": title,
                "page_number": None,
                "content_preview": "",
            })

        if not headings:
            alt_pattern = re.compile(
                r'^(?:([A-Z][^\n]{3,80})|(Chương|Điều|Mục|Phần)\s+\d+[\s.:]\s*.*)$',
                re.MULTILINE,
            )
            for match in alt_pattern.finditer(text):
                title = match.group(0).strip()
                if 3 <= len(title) <= 100:
                    headings.append({
                        "level": 2,
                        "title": title,
                        "page_number": None,
                        "content_preview": "",
                    })

        return headings

    async def _llm_generate_page_index(
        self,
        document_id: int,
        pages: List[Dict[str, Any]],
        session: Session,
    ) -> List[DocumentStructure]:
        from poledoc.services.llm import llm_service

        structures = []

        combined = "\n\n".join(
            f"[Page {p['page']}]\n{p['text'][:300]}"
            for p in pages
            if p.get("text", "").strip()
        )

        prompt = (
            "Based on the following document content, create a structured table of contents.\n\n"
            f"{combined[:6000]}\n\n"
            "Return a JSON object with a \"sections\" array, each containing:\n"
            "- \"title\": section title (max 255 chars)\n"
            "- \"level\": heading level (1=top, 2, 3)\n"
            "- \"page_number\": estimated page number\n"
            "- \"content_preview\": short summary (max 300 chars)\n"
        )

        schema = {
            "type": "object",
            "properties": {
                "sections": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string"},
                            "level": {"type": "integer"},
                            "page_number": {"type": "integer"},
                            "content_preview": {"type": "string"},
                        },
                        "required": ["title", "level"],
                    },
                }
            },
            "required": ["sections"],
        }

        try:
            result = await llm_service.generate_structured_output(prompt, schema)
            parent_stack: list = []
            for sec in result.get("sections", []):
                level = sec.get("level", 1)
                while parent_stack and parent_stack[-1]["level"] >= level:
                    parent_stack.pop()
                parent_id = parent_stack[-1]["id"] if parent_stack else None

                struct = DocumentStructure(
                    document_id=document_id,
                    parent_id=parent_id,
                    title=sec.get("title", "")[:255],
                    level=level,
                    page_number=sec.get("page_number"),
                    content_preview=(sec.get("content_preview") or "")[:500],
                )
                session.add(struct)
                session.flush()
                parent_stack.append({"id": struct.id, "level": level})
                structures.append(struct)
        except Exception as e:
            logger.error(f"LLM page index generation failed: {e}")
            fallback = DocumentStructure(
                document_id=document_id,
                parent_id=None,
                title="Full Document",
                level=1,
                page_number=None,
                content_preview="LLM-generated index failed; using flat structure.",
            )
            session.add(fallback)
            session.flush()
            structures.append(fallback)

        return structures

    def get_document_tree_context(
        self,
        document_id: int,
        session: Session,
    ) -> str:
        structures = (
            session.query(DocumentStructure)
            .filter(DocumentStructure.document_id == document_id)
            .order_by(DocumentStructure.id)
            .all()
        )
        if not structures:
            return ""

        lines = []
        id_to_node = {s.id: s for s in structures}
        for s in structures:
            indent = "  " * (s.level - 1) if s.level > 1 else ""
            page_info = f" (p.{s.page_number})" if s.page_number else ""
            lines.append(f"{indent}- {s.title}{page_info}")
        return "\n".join(lines)


page_index_service = PageIndexService()
