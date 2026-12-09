import os
import re
import json
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any, Callable

from sqlalchemy.orm import Session
from poledoc.models import Document, DocumentChunk
from poledoc.services.llm import llm_service
from poledoc.services.document_extractor import document_extractor
from poledoc.services.okf_bundle_service import okf_bundle_service

logger = logging.getLogger("poledoc.openkb_engine")

WORKSPACE_ROOT = os.getenv("OPENKB_WORKSPACE_ROOT", "./data/openkb_workspaces")


class OpenKbEngine:
    """Open Knowledge Base (OpenKB) Flat-file Engine with POLE++ Knowledge Graph matching AILMS."""

    @classmethod
    def get_workspace_root(cls) -> str:
        return os.path.abspath(os.getenv("OPENKB_WORKSPACE_ROOT", WORKSPACE_ROOT))

    @classmethod
    def init_workspace(cls, project_id: Optional[int] = None) -> Dict[str, str]:
        """Initialize OpenKB workspace directory structure."""
        ws_name = f"project_{project_id}" if project_id else "global"
        root = cls.get_workspace_root()
        workspace_path = os.path.join(root, ws_name)

        raw_path = os.path.join(workspace_path, "raw")
        chunks_path = os.path.join(workspace_path, "chunks")
        parents_path = os.path.join(chunks_path, "parents")
        children_path = os.path.join(chunks_path, "children")
        wiki_path = os.path.join(workspace_path, "wiki")
        summaries_path = os.path.join(wiki_path, "summaries")
        concepts_path = os.path.join(wiki_path, "concepts")
        entities_path = os.path.join(wiki_path, "entities")

        # Create all necessary subdirectories
        for p in [raw_path, chunks_path, parents_path, children_path, wiki_path, summaries_path, concepts_path, entities_path]:
            os.makedirs(p, exist_ok=True)

        # Initialize index.md if absent
        index_path = os.path.join(wiki_path, "index.md")
        if not os.path.exists(index_path):
            with open(index_path, "w", encoding="utf-8") as f:
                f.write(
                    "# Wiki Index\n\n"
                    "Welcome to the knowledge base compiling your raw reference sources.\n\n"
                    "## Catalog\n"
                )

        # Initialize log.md if absent
        log_path = os.path.join(wiki_path, "log.md")
        if not os.path.exists(log_path):
            with open(log_path, "w", encoding="utf-8") as f:
                f.write("# Wiki Activity Log\n\nChronological operations log.\n")

        return {
            "workspacePath": workspace_path,
            "rawPath": raw_path,
            "chunksPath": chunks_path,
            "parentsPath": parents_path,
            "childrenPath": children_path,
            "wikiPath": wiki_path,
            "summariesPath": summaries_path,
            "conceptsPath": concepts_path,
            "entitiesPath": entities_path,
        }

    @staticmethod
    def sanitize_filename(name: str) -> str:
        """Sanitize a string to be used safely as a filename."""
        clean = re.sub(r'[^a-zA-Z0-9\s_-]', '', str(name)).strip()
        clean = re.sub(r'\s+', '_', clean)
        return clean or "document"

    @classmethod
    async def ingest_document(
        cls,
        document_id: int,
        session: Session,
        on_progress: Optional[Callable[[int, int, str], None]] = None
    ) -> Dict[str, Any]:
        """Compile document into the OpenKB flat-file wiki workspace with POLE++ extraction."""
        def emit(pct: int, message: str):
            if on_progress:
                try:
                    on_progress(pct, 100, message)
                except Exception:
                    pass

        emit(2, "Đang tải tài liệu từ cơ sở dữ liệu...")
        doc = session.query(Document).filter(Document.id == document_id).first()
        if not doc:
            raise ValueError(f"Document {document_id} not found")

        emit(5, f"Đã tải tài liệu: '{doc.name}'")

        # 1. Initialize Workspace
        ws = cls.init_workspace(doc.project_id)
        raw_path = ws["rawPath"]
        chunks_path = ws["chunksPath"]
        parents_path = ws["parentsPath"]
        children_path = ws["childrenPath"]
        wiki_path = ws["wikiPath"]

        # Extract content using unified document_extractor
        emit(8, "Đang trích xuất cấu trúc văn bản và bảng biểu...")
        full_text, pages_data = await document_extractor.extract_document(doc.file_path)
        if not full_text.strip():
            full_text = doc.content or ""

        doc.content = full_text
        session.commit()

        # Save physical raw representation
        sanitized_title = cls.sanitize_filename(doc.name)
        raw_file_path = os.path.join(raw_path, f"{sanitized_title}_{doc.id}.md")
        with open(raw_file_path, "w", encoding="utf-8") as f:
            f.write(f"# {doc.name}\n\n{full_text}")

        # 2. Intelligent Page-aware Parent-Child Chunking
        emit(12, "Đang phân tích cấu trúc trang và chia nhỏ tài liệu...")

        class ChunkItem:
            def __init__(self, page_number: Optional[int], text: str):
                self.page_number = page_number
                self.text = text

        parsed_chunks: List[ChunkItem] = []

        if pages_data:
            for p in pages_data:
                p_num = p.get("page", 1)
                p_text = (p.get("text") or "").strip()
                if not p_text:
                    continue
                if len(p_text) > 3500:
                    start = 0
                    while start < len(p_text):
                        parsed_chunks.append(ChunkItem(p_num, p_text[start:start + 3200]))
                        start += 3000
                else:
                    parsed_chunks.append(ChunkItem(p_num, p_text))
        else:
            # Fallback 1500 chars
            CHUNK_SIZE = 1500
            start = 0
            p_counter = 1
            while start < len(full_text):
                parsed_chunks.append(ChunkItem(p_counter, full_text[start:start + CHUNK_SIZE]))
                start += 1300
                p_counter += 1

        if not parsed_chunks and full_text.strip():
            parsed_chunks.append(ChunkItem(1, full_text.strip()))

        # Save chunks into DB table DocumentChunk
        try:
            session.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).delete(synchronize_session=False)
            db_chunks = []
            for idx, c in enumerate(parsed_chunks):
                chunk_rec = DocumentChunk(
                    document_id=doc.id,
                    chunk_index=idx,
                    content=c.text,
                    page_number=c.page_number or 1,
                )
                session.add(chunk_rec)
                db_chunks.append(chunk_rec)
            session.commit()
            logger.info(f"[OpenKbEngine] Saved {len(parsed_chunks)} chunks to DocumentChunk table for doc '{doc.name}'")
        except Exception as db_err:
            session.rollback()
            logger.error(f"[OpenKbEngine] DB chunk save error: {db_err}")

        # Save raw chunks to disk: chunks/parents/ and chunks/children/
        emit(20, f"Đang lưu {len(parsed_chunks)} phân đoạn cha & con vào kho OpenKB...")
        for i, p_chunk in enumerate(parsed_chunks):
            page_info = f" (Trang {p_chunk.page_number})" if p_chunk.page_number else ""
            chunk_file_name = f"{sanitized_title}_{doc.id}_chunk_{i}.md"
            parent_body_text = (
                f"# {doc.name} — Phần {i + 1}/{len(parsed_chunks)}{page_info}\n"
                f"<!-- page: {p_chunk.page_number or 1} -->\n\n{p_chunk.text}"
            )
            parent_fm = {
                "type": "Chunk",
                "title": f"{doc.name} - Part {i + 1}/{len(parsed_chunks)}",
                "document_id": doc.id,
                "document_name": doc.name,
                "page": p_chunk.page_number or 1,
            }
            chunk_content_text = okf_bundle_service.serialize_okf_markdown(parent_fm, parent_body_text)

            # Save to chunks/ and chunks/parents/
            with open(os.path.join(chunks_path, chunk_file_name), "w", encoding="utf-8") as f:
                f.write(chunk_content_text)
            with open(os.path.join(parents_path, chunk_file_name), "w", encoding="utf-8") as f:
                f.write(chunk_content_text)

            # Save child chunks (600 chars, 150 overlap)
            parent_content = p_chunk.text
            CHILD_SIZE = 600
            CHILD_OVERLAP = 150
            child_idx = 0
            start_idx = 0

            while start_idx < len(parent_content):
                child_content = parent_content[start_idx:start_idx + CHILD_SIZE]
                child_file_name = f"{sanitized_title}_{doc.id}_chunk_{i}_child_{child_idx}.md"
                child_file_path = os.path.join(children_path, child_file_name)

                child_body_text = (
                    f"# {doc.name} — Phần {i + 1}/{len(parsed_chunks)} (Nhỏ {child_idx + 1})\n"
                    f"<!-- parent: {chunk_file_name}, page: {p_chunk.page_number or 1} -->\n\n{child_content}"
                )
                child_fm = {
                    "type": "Chunk",
                    "title": f"{doc.name} - Part {i + 1}/{len(parsed_chunks)} (Child {child_idx + 1})",
                    "document_id": doc.id,
                    "document_name": doc.name,
                    "page": p_chunk.page_number or 1,
                    "parent": chunk_file_name,
                }
                child_file_text = okf_bundle_service.serialize_okf_markdown(child_fm, child_body_text)

                with open(child_file_path, "w", encoding="utf-8") as f:
                    f.write(child_file_text)

                child_idx += 1
                if start_idx + CHILD_SIZE >= len(parent_content):
                    break
                start_idx += (CHILD_SIZE - CHILD_OVERLAP)

        # 3. Batch LLM Ingestion with POLE++ Extraction
        chunks_text = [c.text for c in parsed_chunks]
        BATCH_SIZE = 3
        batched_chunks = []
        for i in range(0, len(chunks_text), BATCH_SIZE):
            slice_items = chunks_text[i:i + BATCH_SIZE]
            combined = "\n\n---\n\n".join(slice_items)
            part_start = i + 1
            part_end = min(i + BATCH_SIZE, len(chunks_text))
            label = f" (Phần {part_start}-{part_end}/{len(chunks_text)})" if len(chunks_text) > BATCH_SIZE else ""
            batched_chunks.append({"text": combined, "label": label})

        pages_updated = []
        accumulated_log = ""
        index_path = os.path.join(wiki_path, "index.md")
        log_path = os.path.join(wiki_path, "log.md")
        chunk_slice = 65 / max(len(batched_chunks), 1)

        for i, b_item in enumerate(batched_chunks):
            chunk = b_item["text"]
            chunk_label = b_item["label"]
            chunk_start = 25 + int(i * chunk_slice)
            emit(chunk_start, f"Đang gửi phần {i + 1}/{len(batched_chunks)} tới AI để phân tích và tích hợp POLE++...")

            curr_index = ""
            if os.path.exists(index_path):
                with open(index_path, "r", encoding="utf-8") as f:
                    curr_index = f.read()

            prompt = (
                f"Bạn là Quản trị viên RAG & Knowledge Graph chuyên nghiệp. Hãy đọc đoạn tài liệu sau đây{chunk_label} và thực hiện hoạt động 'Ingest' (tích hợp tri thức POLE++):\n\n"
                f"TIÊU ĐỀ TÀI LIỆU: \"{doc.name}{chunk_label}\"\n"
                f"NỘI DUNG ĐOẠN TÀI LIỆU:\n\"\"\"\n{chunk}\n\"\"\"\n\n"
                f"WIKI INDEX HIỆN TẠI:\n\"\"\"\n{curr_index}\n\"\"\"\n\n"
                "Hãy phân tích đoạn tài liệu này để:\n"
                f"1. Tạo/cập nhật trang tóm tắt ngắn gọn cho tài liệu này (loại 'summary'). Tiêu đề trang tóm tắt thống nhất là 'Summary of {sanitized_title}'. Nếu trang đã tồn tại từ phần trước, bổ sung phần mới này vào.\n"
                "2. Trích xuất tối đa 2 khái niệm chính hoặc thực thể quan trọng nhất (như Person, Organization, Location, Event, Concept++ theo chuẩn POLE++) và biên soạn nội dung trang chi tiết ngắn gọn (loại 'concept' hoặc 'entity').\n"
                "3. Cập nhật Wiki Index hiện tại: thêm liên kết chéo [[Tên Trang]] đến trang tóm tắt mới và các khái niệm/thực thể mới kèm theo định nghĩa ngắn 1 dòng.\n"
                f"4. Sinh 1 dòng log tóm tắt hoạt động này dạng: \"- [Ingest] Đã tích hợp tài liệu '{doc.name}{chunk_label}'\".\n\n"
                "Hãy trả về kết quả dưới định dạng JSON sau:\n"
                "{\n"
                "  \"pagesToCreateOrUpdate\": [\n"
                "    {\n"
                "      \"title\": \"Tiêu đề trang (ví dụ: Summary of Doc, Tên Khái Niệm)\",\n"
                "      \"content\": \"Nội dung chi tiết bằng Markdown...\",\n"
                "      \"type\": \"summary\" | \"concept\" | \"entity\"\n"
                "    }\n"
                "  ],\n"
                "  \"indexContent\": \"Nội dung toàn bộ Wiki Index mới sau khi đã được cập nhật thêm các mục và liên kết chéo\",\n"
                "  \"logMessage\": \"Dòng log hoạt động (ví dụ: ## [2026-10-05] Ingest | Đã tích hợp tài liệu '...')\"\n"
                "}"
            )

            system_instruction = (
                "Bạn là công cụ phân tích tri thức RAG chuyên nghiệp. Hãy luôn trả về duy nhất một cấu trúc JSON hợp lệ khớp với đặc tả yêu cầu, "
                "không kèm theo bất kỳ văn bản giải thích hay mã markdown block (như ```json)."
            )

            try:
                raw_json = await llm_service.generate_text(prompt, system_instruction=system_instruction)
                clean_json = raw_json.replace("```json", "").replace("```", "").strip()
                result = json.loads(clean_json)
            except Exception as e:
                logger.warning(f"[OpenKbEngine] JSON extraction fallback for chunk {i+1}: {e}")
                result = {
                    "pagesToCreateOrUpdate": [
                        {
                            "title": f"Summary of {sanitized_title}",
                            "content": f"# Summary of {doc.name}\n\n{chunk[:1200]}...",
                            "type": "summary",
                        }
                    ],
                    "indexContent": curr_index + f"\n- [[Summary of {sanitized_title}]] — Tóm tắt tài liệu {doc.name}",
                    "logMessage": f"- [Ingest] Đã tích hợp tài liệu '{doc.name}{chunk_label}'",
                }

            # Save/update generated pages as markdown files
            for p_data in result.get("pagesToCreateOrUpdate", []):
                p_title = (p_data.get("title") or "").strip()
                c_title = cls.sanitize_filename(p_title)
                if not c_title or c_title.lower() in ["index", "log"]:
                    continue

                p_type = p_data.get("type", "concept")
                # Enhance classification with Laya System 1
                try:
                    from poledoc.services.laya_doc_service import laya_doc_service
                    if p_type != "summary" and laya_doc_service.is_available():
                        pole_cat = await laya_doc_service.categorize_pole_entity(p_title, p_data.get("content", ""))
                        if pole_cat in ["person", "organization", "location", "event"]:
                            p_type = "entity"
                        elif pole_cat == "concept":
                            p_type = "concept"
                except Exception as laya_err:
                    logger.debug(f"[OpenKbEngine] Laya categorization skipped: {laya_err}")

                type_dir = "summaries" if p_type == "summary" else "entities" if p_type == "entity" else "concepts"
                folder = ws[f"{type_dir}Path"] if f"{type_dir}Path" in ws else ws["conceptsPath"]
                file_page_path = os.path.join(folder, f"{c_title}.md")

                merged_content = p_data.get("content", "")
                old_fm = {}
                if os.path.exists(file_page_path):
                    try:
                        with open(file_page_path, "r", encoding="utf-8") as sf:
                            old_text = sf.read()
                        old_fm, old_body = okf_bundle_service.parse_okf_markdown(old_text)
                        if p_type == "summary":
                            merged_content = f"{old_body}\n\n## Phần tiếp theo\n{merged_content}"
                        elif old_body:
                            merged_content = old_body
                    except Exception:
                        pass

                page_fm = {
                    "type": p_type.capitalize() if p_type else "Concept",
                    "title": p_title,
                    "status": "active",
                    "trust": "generated",
                    "sources": [
                        {
                            "document_id": doc.id,
                            "document_name": doc.name,
                        }
                    ],
                }
                if old_fm and isinstance(old_fm.get("sources"), list):
                    merged_sources = list(old_fm["sources"])
                    if not any(isinstance(s, dict) and s.get("document_id") == doc.id for s in merged_sources):
                        merged_sources.append({"document_id": doc.id, "document_name": doc.name})
                    page_fm["sources"] = merged_sources

                full_page_text = okf_bundle_service.serialize_okf_markdown(page_fm, merged_content)
                with open(file_page_path, "w", encoding="utf-8") as sf:
                    sf.write(full_page_text)

                if p_title not in pages_updated:
                    pages_updated.append(p_title)

            # Update index.md
            new_index = result.get("indexContent")
            if new_index and len(new_index) > 20:
                with open(index_path, "w", encoding="utf-8") as f:
                    f.write(new_index)

            # Collect log
            today = datetime.utcnow().strftime("%Y-%m-%d")
            log_line = result.get("logMessage") or f"## [{today}] Ingest | {doc.name}{chunk_label}\n- Đã tích hợp đoạn tài liệu: {doc.name}{chunk_label}\n"
            accumulated_log += log_line + "\n"

        # Update log.md
        emit(92, "Đang cập nhật nhật ký hoạt động OpenKB...")
        if os.path.exists(log_path):
            with open(log_path, "r", encoding="utf-8") as lf:
                old_log = lf.read()
            with open(log_path, "w", encoding="utf-8") as lf:
                lf.write(old_log + "\n\n" + accumulated_log)

        # Update Document status in DB
        doc.status = "completed"
        doc.error_message = None
        session.commit()

        emit(100, "Hoàn thành tích hợp OpenKB RAG!")
        return {
            "logMessage": accumulated_log,
            "pagesUpdated": pages_updated,
        }
