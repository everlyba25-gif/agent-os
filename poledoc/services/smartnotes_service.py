import json
import logging
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from poledoc.models import SmartNote, Topic, Document, DocumentChunk, WikiPage
from poledoc.services.llm import LLMService

logger = logging.getLogger("poledoc.smartnotes")
llm_service = LLMService()

class SmartNotesService:
    def _get_topic_and_descendant_ids(self, session: Session, topic_id: int) -> List[int]:
        """Thu thập topic_id và tất cả ID các thư mục con cháu đệ quy."""
        topic_ids = [topic_id]
        frontier = [topic_id]
        while frontier:
            children = session.query(Topic.id).filter(Topic.parent_id.in_(frontier)).all()
            child_ids = [c[0] for c in children]
            frontier = [cid for cid in child_ids if cid not in topic_ids]
            topic_ids.extend(frontier)
        return topic_ids

    def get_effective_docs_and_chunks(
        self,
        session: Session,
        topic_id: int,
        project_id: Optional[int] = None
    ) -> tuple:
        """
        Xác định danh sách Document và DocumentChunk theo nguyên tắc phân cấp:
        - Nếu là Thư mục con: lấy tài liệu trong thư mục con đó (và các thư mục con cháu).
        - Nếu là Dự án (thư mục cấp cao nhất) hoặc không có thư mục con: lấy toàn bộ tài liệu trong Dự án.
        """
        topic = session.query(Topic).filter(Topic.id == topic_id).first()
        if not topic:
            raise ValueError(f"Topic id {topic_id} không tồn tại.")

        eff_proj_id = project_id or topic.project_id

        # Kiểm tra xem topic này là cấp Dự án (root) hay Thư mục con
        is_project_level = (topic.type == "project" or topic.parent_id is None)

        if is_project_level and eff_proj_id:
            # Lấy toàn bộ tài liệu thuộc dự án (cả tài liệu gốc và trong mọi folder con)
            docs = (
                session.query(Document)
                .filter(Document.project_id == eff_proj_id)
                .all()
            )
            chunks = (
                session.query(DocumentChunk)
                .join(Document)
                .filter(Document.project_id == eff_proj_id)
                .limit(40)
                .all()
            )
        else:
            # Lấy tài liệu trong thư mục con cụ thể
            topic_ids = self._get_topic_and_descendant_ids(session, topic_id)
            docs = (
                session.query(Document)
                .filter(Document.topic_id.in_(topic_ids))
                .all()
            )
            chunks = (
                session.query(DocumentChunk)
                .join(Document)
                .filter(Document.topic_id.in_(topic_ids))
                .limit(40)
                .all()
            )

        return topic, docs, chunks, eff_proj_id

    def get_notes_by_topic(
        self,
        session: Session,
        topic_id: int,
        project_id: Optional[int] = None
    ) -> List[SmartNote]:
        """Lấy tất cả ghi chú SmartNotes thuộc về một topic/thư mục hoặc toàn bộ dự án."""
        topic = session.query(Topic).filter(Topic.id == topic_id).first()
        eff_proj_id = project_id or (topic.project_id if topic else None)

        if topic and (topic.type == "project" or topic.parent_id is None) and eff_proj_id:
            return (
                session.query(SmartNote)
                .filter(
                    (SmartNote.project_id == eff_proj_id) | (SmartNote.topic_id == topic_id)
                )
                .order_by(SmartNote.updated_at.desc())
                .all()
            )

        topic_ids = self._get_topic_and_descendant_ids(session, topic_id) if topic else [topic_id]
        return (
            session.query(SmartNote)
            .filter(SmartNote.topic_id.in_(topic_ids))
            .order_by(SmartNote.updated_at.desc())
            .all()
        )

    def get_notes_by_project(self, session: Session, project_id: int) -> List[SmartNote]:
        """Lấy tất cả ghi chú SmartNotes thuộc về một project."""
        return (
            session.query(SmartNote)
            .filter(SmartNote.project_id == project_id)
            .order_by(SmartNote.updated_at.desc())
            .all()
        )

    def get_note_by_id(self, session: Session, note_id: int) -> Optional[SmartNote]:
        return session.query(SmartNote).filter(SmartNote.id == note_id).first()

    def create_note(
        self,
        session: Session,
        topic_id: Optional[int],
        project_id: Optional[int],
        title: str,
        content: str,
        cues: Optional[List[str]] = None,
        summary: Optional[str] = None,
        tags: Optional[List[str]] = None,
        source_citations: Optional[List[Dict[str, Any]]] = None,
        flashcards: Optional[List[Dict[str, Any]]] = None
    ) -> SmartNote:
        note = SmartNote(
            topic_id=topic_id,
            project_id=project_id,
            title=title,
            content=content,
            cues=cues or [],
            summary=summary or "",
            tags=tags or [],
            source_citations=source_citations or [],
            flashcards=flashcards or []
        )
        session.add(note)
        session.commit()
        session.refresh(note)
        return note

    def update_note(
        self,
        session: Session,
        note_id: int,
        title: Optional[str] = None,
        content: Optional[str] = None,
        cues: Optional[List[str]] = None,
        summary: Optional[str] = None,
        tags: Optional[List[str]] = None,
        flashcards: Optional[List[Dict[str, Any]]] = None
    ) -> Optional[SmartNote]:
        note = self.get_note_by_id(session, note_id)
        if not note:
            return None

        if title is not None:
            note.title = title
        if content is not None:
            note.content = content
        if cues is not None:
            note.cues = cues
        if summary is not None:
            note.summary = summary
        if tags is not None:
            note.tags = tags
        if flashcards is not None:
            note.flashcards = flashcards

        session.commit()
        session.refresh(note)
        return note

    def delete_note(self, session: Session, note_id: int) -> bool:
        note = self.get_note_by_id(session, note_id)
        if not note:
            return False
        session.delete(note)
        session.commit()
        return True

    async def generate_smartnotes_from_topic(
        self,
        session: Session,
        topic_id: int,
        project_id: Optional[int] = None
    ) -> List[SmartNote]:
        """
        Sử dụng LLM để đọc tài liệu trong Topic/Project và tự động sinh
        bộ SmartNotes theo phương pháp Cornell (Cues - Notes - Summary).
        """
        topic, docs, chunks, eff_proj_id = self.get_effective_docs_and_chunks(
            session=session, topic_id=topic_id, project_id=project_id
        )
        doc_names = [d.name for d in docs]
        
        context_parts = []
        for c in chunks:
            context_parts.append(f"--- Nguồn: {c.document.name} (Trang {c.page_number or 1}) ---\n{c.content[:1000]}")

        # Lấy thêm wiki page nếu có
        if eff_proj_id:
            wiki = session.query(WikiPage).filter(WikiPage.project_id == eff_proj_id).first()
            if wiki and wiki.content:
                context_parts.append(f"--- Wiki tổng quan ---\n{wiki.content[:2000]}")

        combined_context = "\n\n".join(context_parts)
        if not combined_context.strip():
            # Fallback nếu chưa có chunk, dùng nội dung trực tiếp của docs
            combined_context = "\n\n".join([
                f"Tài liệu {d.name}:\n{(d.content or '')[:1500]}"
                for d in docs if (d.content or '').strip()
            ])

        if not combined_context.strip():
            scope_desc = f"dự án '{topic.name}'" if (topic.type == "project" or topic.parent_id is None) else f"thư mục '{topic.name}'"
            raise ValueError(f"Không có đủ nội dung tài liệu trong {scope_desc} để sinh SmartNotes. Hãy upload tài liệu trước.")

        prompt = f"""Bạn là một chuyên gia nghiên cứu tri thức và phương pháp học tập Cornell Note / PageLM.
Hãy đọc kỹ ngữ cảnh tài liệu sau đây của chủ đề/dự án "{topic.name}" và tạo ra danh sách từ 2 đến 5 thẻ Ghi chú Thông minh (SmartNotes) chuẩn phương pháp Cornell.

Ngữ cảnh tài liệu:
{combined_context[:10000]}

Yêu cầu định dạng đầu ra bắt buộc là một JSON Array hợp lệ chứa các object với cấu trúc:
[
  {{
    "title": "Tiêu đề ghi chú ngắn gọn, súc tích",
    "cues": ["Câu hỏi ôn tập 1", "Khái niệm cốt lõi 2", "Từ khóa 3"],
    "content": "Nội dung ghi chép chi tiết bằng Markdown. Sử dụng gạch đầu dòng, công thức toán KaTeX ($...$ nếu có), bảng Markdown, code block nếu cần.",
    "summary": "Tóm tắt cốt lõi trong 2-3 câu ngắn gọn.",
    "tags": ["{topic.name}", "tag2"]
  }}
]

Chỉ trả về JSON thuần túy, không thêm văn bản giải thích nào khác ngoài khối JSON."""

        response_text = await llm_service.generate_text(
            prompt=prompt,
            system_instruction="You are a professional knowledge synthesis assistant. You output strict valid JSON arrays."
        )

        # Parse JSON
        clean_json = response_text.strip()
        if clean_json.startswith("```"):
            clean_json = clean_json.split("\n", 1)[1]
            if clean_json.endswith("```"):
                clean_json = clean_json.rsplit("```", 1)[0]
        clean_json = clean_json.strip()

        try:
            items = json.loads(clean_json)
        except Exception as e:
            logger.error(f"Lỗi parse JSON SmartNotes: {e}\nNội dung: {clean_json}")
            raise ValueError(f"Không thể đọc kết quả từ AI: {e}")

        created_notes = []
        for item in items:
            note = SmartNote(
                topic_id=topic_id,
                project_id=eff_proj_id,
                title=item.get("title", f"Ghi chú {topic.name}"),
                content=item.get("content", ""),
                cues=item.get("cues", []),
                summary=item.get("summary", ""),
                tags=item.get("tags", [topic.name]),
                source_citations=[{"doc_name": d} for d in doc_names[:3]],
                flashcards=[]
            )
            session.add(note)
            created_notes.append(note)

        session.commit()
        for n in created_notes:
            session.refresh(n)

        return created_notes

    async def generate_flashcards_from_note(
        self,
        session: Session,
        note_id: int
    ) -> List[Dict[str, Any]]:
        """Tự động sinh bộ thẻ ghi nhớ (Flashcards) từ một SmartNote."""
        note = self.get_note_by_id(session, note_id)
        if not note:
            raise ValueError(f"Ghi chú id {note_id} không tồn tại.")

        prompt = f"""Dựa trên nội dung ghi chú sau:
Tiêu đề: {note.title}
Từ khóa/Gợi ý: {json.dumps(note.cues, ensure_ascii=False)}
Nội dung chi tiết: {note.content}
Tóm tắt: {note.summary}

Hãy sinh từ 3 đến 5 Flashcards chất lượng cao để ôn tập (câu hỏi ngắn, đáp án súc tích, kèm gợi ý hint).
Định dạng đầu ra là một JSON Array hợp lệ:
[
  {{
    "front": "Câu hỏi ở mặt trước thẻ?",
    "back": "Đáp án ở mặt sau thẻ.",
    "hint": "Gợi ý nhớ nhanh"
  }}
]
Chỉ trả về JSON thuần túy."""

        response_text = await llm_service.generate_text(
            prompt=prompt,
            system_instruction="You are an expert study flashcards creator. You output strict JSON."
        )

        clean_json = response_text.strip()
        if clean_json.startswith("```"):
            clean_json = clean_json.split("\n", 1)[1]
            if clean_json.endswith("```"):
                clean_json = clean_json.rsplit("```", 1)[0]
        clean_json = clean_json.strip()

        try:
            cards = json.loads(clean_json)
        except Exception as e:
            logger.error(f"Lỗi parse JSON Flashcards: {e}")
            raise ValueError(f"Không thể đọc kết quả Flashcards từ AI: {e}")

        note.flashcards = cards
        session.commit()
        session.refresh(note)
        return cards

    async def generate_quiz_from_topic(
        self,
        session: Session,
        topic_id: int,
        project_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Sinh bộ câu hỏi trắc nghiệm kiểm tra kiến thức từ tài liệu/ghi chú của Topic/Project."""
        topic, docs, chunks, eff_proj_id = self.get_effective_docs_and_chunks(
            session=session, topic_id=topic_id, project_id=project_id
        )

        # Thu thập nội dung từ SmartNotes và Document
        notes = self.get_notes_by_topic(session, topic_id, eff_proj_id)
        notes_text = "\n\n".join([f"Ghi chú {n.title}:\n{n.content}\nTóm tắt: {n.summary}" for n in notes])
        
        chunks_text = "\n".join([c.content[:500] for c in chunks[:25]])
        if not chunks_text.strip() and docs:
            chunks_text = "\n".join([
                f"Tài liệu {d.name}:\n{(d.content or '')[:1000]}"
                for d in docs if (d.content or '').strip()
            ])

        full_context = f"{notes_text}\n\n{chunks_text}".strip()
        if not full_context:
            scope_desc = f"dự án '{topic.name}'" if (topic.type == "project" or topic.parent_id is None) else f"thư mục '{topic.name}'"
            raise ValueError(f"Không đủ dữ liệu trong {scope_desc} để tạo Quiz.")

        prompt = f"""Dựa vào kiến thức sau về chủ đề/dự án "{topic.name}":
{full_context[:8000]}

Hãy tạo một bài Quiz gồm 5 câu hỏi trắc nghiệm khách quan (mỗi câu 4 lựa chọn A, B, C, D) kèm giải thích lý do vì sao đúng.
Định dạng đầu ra là JSON Array hợp lệ:
[
  {{
    "question": "Câu hỏi trắc nghiệm?",
    "options": ["Lựa chọn A", "Lựa chọn B", "Lựa chọn C", "Lựa chọn D"],
    "answerIndex": 0,
    "explanation": "Giải thích chi tiết vì sao đáp án này đúng dựa trên tài liệu."
  }}
]
Chỉ trả về JSON thuần túy."""

        response_text = await llm_service.generate_text(
            prompt=prompt,
            system_instruction="You are an educational assessment creator. You output strict JSON."
        )

        clean_json = response_text.strip()
        if clean_json.startswith("```"):
            clean_json = clean_json.split("\n", 1)[1]
            if clean_json.endswith("```"):
                clean_json = clean_json.rsplit("```", 1)[0]
        clean_json = clean_json.strip()

        try:
            quiz = json.loads(clean_json)
            return quiz
        except Exception as e:
            logger.error(f"Lỗi parse JSON Quiz: {e}")
            raise ValueError(f"Không thể đọc kết quả Quiz từ AI: {e}")

smartnotes_service = SmartNotesService()
