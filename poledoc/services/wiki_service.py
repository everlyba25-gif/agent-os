import logging
import os
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from poledoc.models import WikiPage, Project, DocumentChunk, Node, Edge
from poledoc.services.okf_bundle_service import okf_bundle_service

logger = logging.getLogger("poledoc.wiki")

WIKI_BASE_DIR = os.path.join(os.getcwd(), "wiki")


class WikiService:
    def _get_wiki_dir(self, project_id: int) -> str:
        return os.path.join(WIKI_BASE_DIR, str(project_id))

    async def initialize_wiki(self, project_id: int, db: Session) -> None:
        wiki_dir = self._get_wiki_dir(project_id)
        os.makedirs(wiki_dir, exist_ok=True)

        existing = db.query(WikiPage).filter(
            WikiPage.project_id == project_id,
            WikiPage.title == "index.md",
        ).first()
        if not existing:
            index_content = (
                "# Wiki Index\n\n"
                "Welcome to the project wiki. "
                "This knowledge base is built from ingested documents and LLM-generated summaries.\n\n"
                "## Quick Links\n"
                "- [[log.md|Activity Log]]\n"
            )
            await self.save_wiki_page(project_id, "index.md", index_content, db)

        existing_log = db.query(WikiPage).filter(
            WikiPage.project_id == project_id,
            WikiPage.title == "log.md",
        ).first()
        if not existing_log:
            log_content = "# Activity Log\n\n"
            await self.save_wiki_page(project_id, "log.md", log_content, db)

    async def save_wiki_page(
        self,
        project_id: int,
        title: str,
        content: str,
        db: Session,
    ) -> WikiPage:
        wiki_dir = self._get_wiki_dir(project_id)
        os.makedirs(wiki_dir, exist_ok=True)

        safe_filename = title.replace("/", "_").replace("\\", "_")
        if not safe_filename.endswith(".md"):
            safe_filename += ".md"
        filepath = os.path.join(wiki_dir, safe_filename)

        is_system_page = safe_filename.lower() in ["index.md", "log.md"]
        if not is_system_page:
            fm, body = okf_bundle_service.parse_okf_markdown(content)
            if not fm or "type" not in fm:
                clean_title = os.path.splitext(title)[0]
                p_type = "Summary" if "summary" in clean_title.lower() else "Concept"
                page_fm = {
                    "type": p_type,
                    "title": clean_title,
                    "status": "active",
                    "trust": "generated",
                }
                content = okf_bundle_service.serialize_okf_markdown(page_fm, body or content)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

        existing = db.query(WikiPage).filter(
            WikiPage.project_id == project_id,
            WikiPage.title == title,
        ).first()

        if existing:
            existing.content = content
            existing.filepath = filepath
            existing.updated_at = datetime.now(timezone.utc)
            db.commit()
            db.refresh(existing)
            return existing
        else:
            page = WikiPage(
                project_id=project_id,
                title=title,
                filepath=filepath,
                content=content,
            )
            db.add(page)
            db.commit()
            db.refresh(page)
            return page

    def get_wiki_page(
        self,
        project_id: int,
        title: str,
        db: Session,
    ) -> Optional[WikiPage]:
        return (
            db.query(WikiPage)
            .filter(WikiPage.project_id == project_id, WikiPage.title == title)
            .first()
        )

    async def list_wiki_pages(self, project_id: int, db: Session) -> List[WikiPage]:
        return (
            db.query(WikiPage)
            .filter(WikiPage.project_id == project_id)
            .all()
        )

    async def update_wiki_on_ingestion(
        self,
        project_id: int,
        doc_name: str,
        full_text: str,
        db: Session,
    ) -> None:
        import json
        from poledoc.services.llm import llm_service

        wiki_dir = self._get_wiki_dir(project_id)
        os.makedirs(wiki_dir, exist_ok=True)

        text_preview = full_text[:6000] if full_text else ""

        prompt = (
            f"Tài liệu học tập '{doc_name}' vừa được nạp vào hệ thống.\n\n"
            f"Nội dung tài liệu:\n{text_preview}\n\n"
            "Hãy phân tích và chia nhỏ tài liệu này thành các khái niệm học thuật (Concepts) chính (tối đa 5 khái niệm).\n"
            "Với mỗi khái niệm, hãy viết một bài Wiki Markdown độc lập và chi tiết bao gồm:\n"
            "1. Tên Khái niệm (làm tiêu đề bài viết).\n"
            "2. Định nghĩa chi tiết.\n"
            "3. Công thức Toán học/Kỹ thuật (sử dụng định dạng LaTeX $...$ hoặc $$...$$).\n"
            "4. Ví dụ minh họa học tập thực tế.\n\n"
            "Trả về kết quả dưới dạng JSON array có cấu trúc chính xác như sau:\n"
            "[\n"
            "  {\n"
            "    \"title\": \"Tên khái niệm\",\n"
            "    \"content\": \"Nội dung chi tiết viết bằng Markdown...\"\n"
            "  }\n"
            "]\n"
            "Chỉ trả về JSON thô, không viết dấu nháy ngược hay chữ json."
        )

        success = False
        try:
            res = await llm_service.generate_text(prompt)
            if res:
                clean_json = res.replace("```json", "").replace("```", "").strip()
                concepts = json.loads(clean_json)
                if isinstance(concepts, list):
                    for c in concepts:
                        title = c.get("title", "").strip()
                        content = c.get("content", "").strip()
                        if title and content:
                            concept_fm = {
                                "type": "Concept",
                                "title": title,
                                "status": "active",
                                "trust": "generated",
                                "sources": [{"document_name": doc_name}],
                            }
                            formatted_content = okf_bundle_service.serialize_okf_markdown(concept_fm, content)
                            await self.save_wiki_page(project_id, title, formatted_content, db)
                            
                            index_page = self.get_wiki_page(project_id, "index.md", db)
                            if index_page:
                                link_line = f"- [[{title}]]\n"
                                if link_line not in index_page.content:
                                    new_index = index_page.content + link_line
                                    await self.save_wiki_page(project_id, "index.md", new_index, db)
                    success = True
        except Exception as e:
            logger.warning(f"Failed to extract multi-concepts wiki from document: {e}")

        if not success:
            # Fallback to single doc summary
            fallback_prompt = (
                f"A document titled '{doc_name}' has been ingested.\n\n"
                f"Content:\n{text_preview[:4000]}\n\n"
                "Please generate a concise wiki summary (Markdown). Include key formulas, definitions and [[wikilinks]] for important terms."
            )
            summary = ""
            try:
                summary = await llm_service.generate_text(fallback_prompt)
                if summary:
                    summary = summary.strip()
            except Exception as e:
                summary = f"# {doc_name}\n\nContent ingested but summary generation failed."
            safe_title = os.path.splitext(doc_name)[0].replace("_", " ").strip()
            summary_fm = {
                "type": "Summary",
                "title": f"Summary of {safe_title}",
                "status": "active",
                "trust": "generated",
                "sources": [{"document_name": doc_name}],
            }
            formatted_summary = okf_bundle_service.serialize_okf_markdown(summary_fm, summary)
            await self.save_wiki_page(project_id, safe_title, formatted_summary, db)
            
            index_page = self.get_wiki_page(project_id, "index.md", db)
            if index_page:
                link_line = f"- [[{safe_title}]]\n"
                if link_line not in index_page.content:
                    new_index = index_page.content + link_line
                    await self.save_wiki_page(project_id, "index.md", new_index, db)

        log_page = self.get_wiki_page(project_id, "log.md", db)
        now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        log_entry = f"- **{now_str}** — Ingested `{doc_name}` → Wiki Concepts updated.\n"
        if log_page:
            new_content = log_page.content + log_entry
            await self.save_wiki_page(project_id, "log.md", new_content, db)

    async def lint_wiki(self, project_id: int, db: Session) -> str:
        from poledoc.services.llm import llm_service

        pages = await self.list_wiki_pages(project_id, db)
        if not pages:
            return "Wiki is empty. Nothing to lint."

        combined = "\n\n---\n\n".join(
            f"# {p.title}\n{p.content[:2000]}" for p in pages
        )
        prompt = (
            "You are a wiki auditor. Review this project wiki and provide:\n"
            "1. Missing or broken [[wikilinks]]\n"
            "2. Contradictions between pages\n"
            "3. Outdated information\n"
            "4. Suggestions for improvement\n\n"
            f"WIKI CONTENT:\n{combined[:8000]}"
        )
        try:
            audit = await llm_service.generate_text(prompt)
            return audit.strip() if audit else "Lint completed. No issues found."
        except Exception as e:
            return f"Lint failed: {e}"


wiki_service = WikiService()
