import logging
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from poledoc.session import SessionLocal
from poledoc.services.smartnotes_service import smartnotes_service

logger = logging.getLogger("agentos.smartnotes")
smartnotes_router = APIRouter(prefix="", tags=["smartnotes"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Pydantic Schemas
class SmartNoteCreate(BaseModel):
    title: str
    content: str
    cues: Optional[List[str]] = []
    summary: Optional[str] = ""
    tags: Optional[List[str]] = []
    source_citations: Optional[List[Dict[str, Any]]] = []
    flashcards: Optional[List[Dict[str, Any]]] = []
    project_id: Optional[int] = None

class SmartNoteUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    cues: Optional[List[str]] = None
    summary: Optional[str] = None
    tags: Optional[List[str]] = None
    flashcards: Optional[List[Dict[str, Any]]] = None

class AutoGenerateRequest(BaseModel):
    project_id: Optional[int] = None

def serialize_note(note) -> Dict[str, Any]:
    return {
        "id": note.id,
        "topic_id": note.topic_id,
        "project_id": note.project_id,
        "title": note.title,
        "cues": note.cues or [],
        "content": note.content,
        "summary": note.summary or "",
        "tags": note.tags or [],
        "source_citations": note.source_citations or [],
        "flashcards": note.flashcards or [],
        "created_at": note.created_at.isoformat() if note.created_at else None,
        "updated_at": note.updated_at.isoformat() if note.updated_at else None,
    }

@smartnotes_router.get("/api/topics/{topic_id}/smartnotes")
def get_topic_smartnotes(topic_id: int, project_id: Optional[int] = None, db: Session = Depends(get_db)):
    """Lấy danh sách các ghi chú SmartNotes thuộc một Topic hoặc Project."""
    notes = smartnotes_service.get_notes_by_topic(db, topic_id, project_id)
    return {"status": "success", "smartnotes": [serialize_note(n) for n in notes]}

@smartnotes_router.post("/api/topics/{topic_id}/smartnotes")
def create_topic_smartnote(topic_id: int, req: SmartNoteCreate, db: Session = Depends(get_db)):
    """Tạo một ghi chú SmartNote mới."""
    note = smartnotes_service.create_note(
        session=db,
        topic_id=topic_id,
        project_id=req.project_id,
        title=req.title,
        content=req.content,
        cues=req.cues,
        summary=req.summary,
        tags=req.tags,
        source_citations=req.source_citations,
        flashcards=req.flashcards
    )
    return {"status": "success", "smartnote": serialize_note(note)}

@smartnotes_router.post("/api/topics/{topic_id}/smartnotes/auto-generate")
async def auto_generate_smartnotes(topic_id: int, req: AutoGenerateRequest = AutoGenerateRequest(), db: Session = Depends(get_db)):
    """Tự động đọc tài liệu trong Topic và sinh bộ ghi chú Cornell SmartNotes."""
    try:
        notes = await smartnotes_service.generate_smartnotes_from_topic(
            session=db,
            topic_id=topic_id,
            project_id=req.project_id
        )
        return {
            "status": "success",
            "message": f"Đã sinh {len(notes)} ghi chú Cornell SmartNotes thành công.",
            "smartnotes": [serialize_note(n) for n in notes]
        }
    except Exception as e:
        logger.error(f"Lỗi khi tự động sinh SmartNotes: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@smartnotes_router.post("/api/topics/{topic_id}/smartnotes/quiz")
async def generate_topic_quiz(topic_id: int, req: AutoGenerateRequest = AutoGenerateRequest(), db: Session = Depends(get_db)):
    """Tự động sinh bài Quiz trắc nghiệm kiểm tra kiến thức từ tài liệu/ghi chú."""
    try:
        quiz = await smartnotes_service.generate_quiz_from_topic(session=db, topic_id=topic_id, project_id=req.project_id)
        return {"status": "success", "quiz": quiz}
    except Exception as e:
        logger.error(f"Lỗi khi sinh Quiz: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@smartnotes_router.post("/api/smartnotes/{note_id}/flashcards")
async def generate_note_flashcards(note_id: int, db: Session = Depends(get_db)):
    """Tự động sinh bộ Flashcards từ một SmartNote cụ thể."""
    try:
        cards = await smartnotes_service.generate_flashcards_from_note(session=db, note_id=note_id)
        return {"status": "success", "flashcards": cards}
    except Exception as e:
        logger.error(f"Lỗi khi sinh Flashcards: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@smartnotes_router.put("/api/smartnotes/{note_id}")
def update_smartnote(note_id: int, req: SmartNoteUpdate, db: Session = Depends(get_db)):
    """Cập nhật nội dung ghi chú SmartNote."""
    note = smartnotes_service.update_note(
        session=db,
        note_id=note_id,
        title=req.title,
        content=req.content,
        cues=req.cues,
        summary=req.summary,
        tags=req.tags,
        flashcards=req.flashcards
    )
    if not note:
        raise HTTPException(status_code=404, detail="Ghi chú không tồn tại.")
    return {"status": "success", "smartnote": serialize_note(note)}

@smartnotes_router.delete("/api/smartnotes/{note_id}")
def delete_smartnote(note_id: int, db: Session = Depends(get_db)):
    """Xóa ghi chú SmartNote."""
    success = smartnotes_service.delete_note(db, note_id)
    if not success:
        raise HTTPException(status_code=404, detail="Ghi chú không tồn tại.")
    return {"status": "success", "message": "Đã xóa ghi chú thành công."}
