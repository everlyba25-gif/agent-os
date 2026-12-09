import glob
import json
import logging
import os
import re
import uuid
from datetime import datetime
from typing import Any, Dict, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Response, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from poledoc.models import Document, DocumentProfile, Project, Topic, TutorMessage, TutorSession
from src.api.documents_profiles import (
    BUILTIN_PROFILES,
    ChatRequest,
    DocumentProfileCreate,
    DocumentProfileUpdate,
    ProjectCreate,
    QueryRequest,
    SessionCreate,
    TopicCreate,
    TopicUpdate,
    get_db,
    init_db,
)

logger = logging.getLogger("agentos.documents")
documents_router = APIRouter(prefix="", tags=["documents"])

_MEDIA_TYPE_MAP = {
    ".pdf": "application/pdf",
    ".txt": "text/plain; charset=utf-8",
    ".csv": "text/plain; charset=utf-8",
    ".md": "text/markdown; charset=utf-8",
}


def _serialize_profile(p: DocumentProfile, include_timestamps: bool = True) -> Dict[str, Any]:
    data: Dict[str, Any] = {
        "id": p.id,
        "name": p.name,
        "icon": p.icon,
        "color": p.color,
        "description": p.description,
        "soul_prompt": p.soul_prompt,
        "allowed_tools": p.allowed_tools or [],
        "retrieval_mode": p.retrieval_mode,
        "output_format": p.output_format,
        "model": p.model,
        "temperature": p.temperature,
        "is_builtin": p.is_builtin,
    }
    if include_timestamps:
        data["created_at"] = p.created_at.isoformat() if p.created_at else None
        data["updated_at"] = p.updated_at.isoformat() if p.updated_at else None
    return data


def _serialize_chunk(chunk: Any, doc: Optional[Document], chunk_id_override: Optional[str] = None) -> Dict[str, Any]:
    return {
        "id": chunk_id_override or str(chunk.id),
        "document_id": chunk.document_id,
        "document_name": doc.name if doc else f"Document #{chunk.document_id}",
        "chunk_index": chunk.chunk_index,
        "page_number": chunk.page_number,
        "content": chunk.content,
        "file_type": doc.file_type if doc else None,
        "file_path": doc.file_path if doc else None,
    }


def _lookup_chunk_from_openkb(chunk_id: str) -> Optional[Dict[str, Any]]:
    from poledoc.services.okf_bundle_service import OKFBundleService

    clean_cid = chunk_id if chunk_id.endswith(".md") else f"{chunk_id}.md"
    base_name = os.path.basename(clean_cid)
    matching_files = glob.glob(f"data/openkb_workspaces/*/chunks/{base_name}") + glob.glob(
        f"data/openkb_workspaces/*/chunks/parents/{base_name}"
    )
    if not matching_files:
        return None

    fpath = matching_files[0]
    with open(fpath, "r", encoding="utf-8", errors="replace") as f:
        raw_text = f.read()
    fm, body = OKFBundleService.parse_okf_markdown(raw_text)
    doc_name = fm.get("document_name") or fm.get("title") or base_name.replace(".md", "").replace("_", " ")
    if doc_name.endswith(".md"):
        doc_name = doc_name[:-3]
    return {
        "id": chunk_id,
        "document_id": fm.get("document_id"),
        "document_name": doc_name,
        "chunk_index": fm.get("chunk_index"),
        "page_number": fm.get("page", 1),
        "content": body.strip() if body.strip() else raw_text.strip(),
        "file_type": "md",
        "file_path": fpath,
    }


# Document Profiles APIs
@documents_router.get("/api/documents/profiles")
async def list_document_profiles(db: Session = Depends(get_db)):
    try:
        profiles = (
            db.query(DocumentProfile)
            .order_by(DocumentProfile.is_builtin.desc(), DocumentProfile.created_at.asc())
            .all()
        )
        return [_serialize_profile(p) for p in profiles]
    except Exception as e:
        logger.exception("Failed to list document profiles")
        raise HTTPException(500, str(e))


@documents_router.get("/api/documents/profiles/{profile_id}")
async def get_document_profile(profile_id: str, db: Session = Depends(get_db)):
    try:
        p = db.query(DocumentProfile).filter(DocumentProfile.id == profile_id).first()
        if not p:
            raise HTTPException(404, f"Profile '{profile_id}' not found")
        return _serialize_profile(p)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to get document profile")
        raise HTTPException(500, str(e))


@documents_router.post("/api/documents/profiles")
async def create_document_profile(body: DocumentProfileCreate, db: Session = Depends(get_db)):
    try:
        p_id = (body.id.strip().lower() if body.id else str(uuid.uuid4())[:8]).replace(" ", "_")
        if db.query(DocumentProfile).filter(DocumentProfile.id == p_id).first():
            raise HTTPException(400, f"Profile ID '{p_id}' already exists")

        profile = DocumentProfile(
            id=p_id,
            name=body.name.strip(),
            icon=body.icon or "🤖",
            color=body.color or "#3b82f6",
            description=body.description or "",
            soul_prompt=body.soul_prompt.strip(),
            allowed_tools=body.allowed_tools or [],
            retrieval_mode=body.retrieval_mode or "hybrid",
            output_format=body.output_format or "standard",
            model=body.model,
            temperature=body.temperature if body.temperature is not None else 0.2,
            is_builtin=False,
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)
        return _serialize_profile(profile, include_timestamps=False)
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.exception("Failed to create document profile")
        raise HTTPException(500, str(e))


@documents_router.put("/api/documents/profiles/{profile_id}")
async def update_document_profile(profile_id: str, body: DocumentProfileUpdate, db: Session = Depends(get_db)):
    try:
        p = db.query(DocumentProfile).filter(DocumentProfile.id == profile_id).first()
        if not p:
            raise HTTPException(404, f"Profile '{profile_id}' not found")

        for field in ("icon", "color", "description", "allowed_tools", "retrieval_mode", "output_format", "model", "temperature"):
            val = getattr(body, field)
            if val is not None:
                setattr(p, field, val)
        if body.name is not None:
            p.name = body.name.strip()
        if body.soul_prompt is not None:
            p.soul_prompt = body.soul_prompt.strip()

        p.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(p)
        return _serialize_profile(p, include_timestamps=False)
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.exception("Failed to update document profile")
        raise HTTPException(500, str(e))


@documents_router.delete("/api/documents/profiles/{profile_id}")
async def delete_document_profile(profile_id: str, db: Session = Depends(get_db)):
    try:
        p = db.query(DocumentProfile).filter(DocumentProfile.id == profile_id).first()
        if not p:
            raise HTTPException(404, f"Profile '{profile_id}' not found")
        if p.is_builtin:
            raise HTTPException(400, "Cannot delete built-in system profile")

        db.delete(p)
        db.commit()
        return {"success": True, "message": f"Profile '{profile_id}' deleted"}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.exception("Failed to delete document profile")
        raise HTTPException(500, str(e))


# Projects APIs
@documents_router.post("/api/projects")
async def create_project(body: ProjectCreate):
    try:
        from poledoc import PoledocClient

        project = await PoledocClient().get_or_create_project(body.name, body.description)
        return {"id": project.id, "name": project.name, "description": project.description}
    except Exception as e:
        logger.exception("Failed to create project")
        raise HTTPException(500, str(e))


@documents_router.get("/api/projects")
async def list_projects(db: Session = Depends(get_db)):
    try:
        projects = db.query(Project).order_by(Project.id.desc()).all()
        return [{"id": p.id, "name": p.name, "description": p.description} for p in projects]
    except Exception as e:
        logger.exception("Failed to list projects")
        raise HTTPException(500, str(e))


# Topics APIs
@documents_router.get("/api/topics")
async def get_topics(db: Session = Depends(get_db)):
    try:
        topics = db.query(Topic).order_by(Topic.parent_id.desc(), Topic.sort_order, Topic.created_at).all()
        map_nodes = {
            t.id: {
                "id": t.uid,
                "name": t.name,
                "type": t.type,
                "color": t.color,
                "path": t.path,
                "expanded": t.expanded,
                "children": [],
                "_dbId": t.id,
                "_parentId": t.parent_id,
                "projectId": str(t.project_id) if t.project_id else None,
            }
            for t in topics
        }
        roots = []
        for t in topics:
            node = map_nodes[t.id]
            if t.parent_id and t.parent_id in map_nodes:
                map_nodes[t.parent_id]["children"].append(node)
            else:
                roots.append(node)
        return roots
    except Exception as e:
        logger.exception("Failed to get topics")
        raise HTTPException(500, str(e))


@documents_router.post("/api/topics")
async def create_topic(body: TopicCreate, db: Session = Depends(get_db)):
    try:
        topic = Topic(
            uid=body.uid,
            name=body.name,
            type=body.type,
            parent_id=body.parent_id,
            color=body.color,
            path=body.path,
            expanded=body.expanded,
            project_id=body.project_id,
        )
        db.add(topic)
        db.commit()
        db.refresh(topic)
        return {
            "id": topic.id,
            "uid": topic.uid,
            "name": topic.name,
            "type": topic.type,
            "parent_id": topic.parent_id,
            "color": topic.color,
            "path": topic.path,
            "expanded": topic.expanded,
            "project_id": topic.project_id,
        }
    except Exception as e:
        db.rollback()
        logger.exception("Failed to create topic")
        raise HTTPException(500, str(e))


@documents_router.put("/api/topics/{uid}")
async def update_topic(uid: str, body: TopicUpdate, db: Session = Depends(get_db)):
    try:
        topic = db.query(Topic).filter(Topic.uid == uid).first()
        if not topic:
            raise HTTPException(404, "Topic not found")
        for field in ("name", "color", "expanded", "sort_order", "project_id"):
            val = getattr(body, field)
            if val is not None:
                setattr(topic, field, val)
        db.commit()
        return {"ok": True}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.exception("Failed to update topic")
        raise HTTPException(500, str(e))


@documents_router.delete("/api/topics/{uid}")
async def delete_topic(uid: str, db: Session = Depends(get_db)):
    try:
        topic = db.query(Topic).filter(Topic.uid == uid).first()
        if not topic:
            raise HTTPException(404, "Topic not found")
        db.delete(topic)
        db.commit()
        return {"ok": True}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.exception("Failed to delete topic")
        raise HTTPException(500, str(e))


# Documents list & upload APIs
@documents_router.get("/api/documents")
async def list_documents(projectId: int, db: Session = Depends(get_db)):
    try:
        docs = db.query(Document).filter(Document.project_id == projectId).order_by(Document.created_at.desc()).all()
        return [
            {
                "id": doc.id,
                "project_id": doc.project_id,
                "topic_id": doc.topic_id,
                "name": doc.name,
                "file_type": doc.file_type,
                "status": doc.status,
                "error_message": doc.error_message,
                "created_at": doc.created_at.isoformat() if doc.created_at else None,
            }
            for doc in docs
        ]
    except Exception as e:
        logger.exception("Failed to list documents")
        raise HTTPException(500, str(e))


@documents_router.post("/api/documents/upload")
async def upload_document(
    project_id: int = Form(...),
    replace: bool = Form(False),
    topic_id: Optional[int] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    try:
        from poledoc import PoledocClient

        doc = await PoledocClient().upload_document(
            project_id=project_id,
            file=file.file,
            filename=file.filename or "untitled",
            replace=replace,
            db=db,
        )
        if topic_id:
            doc.topic_id = topic_id
            db.commit()
            db.refresh(doc)

        return {
            "id": doc.id,
            "name": doc.name,
            "file_type": doc.file_type,
            "status": doc.status,
            "created_at": doc.created_at.isoformat() if doc.created_at else None,
            "topic_id": doc.topic_id,
        }
    except Exception as e:
        logger.exception("Failed to upload document")
        raise HTTPException(500, str(e))


@documents_router.post("/api/documents/{document_id}/process")
async def process_document(document_id: int, background_tasks: BackgroundTasks):
    try:
        from poledoc import PoledocClient

        background_tasks.add_task(PoledocClient().process_document, document_id)
        return {"status": "ok", "document_id": document_id}
    except Exception as e:
        logger.exception("Document processing failed")
        raise HTTPException(500, str(e))


@documents_router.delete("/api/documents/{document_id}")
@documents_router.delete("/api/projects/{project_id}/documents/{document_id}")
async def delete_document(document_id: int, project_id: Optional[int] = None):
    try:
        from poledoc import PoledocClient

        await PoledocClient().delete_document(document_id)
        return {"status": "deleted", "document_id": document_id}
    except Exception as e:
        logger.exception("Delete document failed")
        raise HTTPException(500, str(e))


# Document View / Preview API
@documents_router.get("/api/documents/{document_id}/view")
async def view_document(document_id: int, convert: bool = False, db: Session = Depends(get_db)):
    try:
        doc = db.query(Document).filter(Document.id == document_id).first()
        if not doc:
            raise HTTPException(404, "Document not found")

        file_path = doc.file_path
        if not os.path.exists(file_path):
            raise HTTPException(404, "Physical file not found")

        ext = os.path.splitext(file_path)[1].lower()
        if ext in (".docx", ".xlsx", ".pptx") or convert:
            if doc.content and doc.content.strip():
                return {"markdown": doc.content}
            try:
                from markitdown import MarkItDown

                return {"markdown": MarkItDown().convert(file_path).text_content}
            except Exception as parse_err:
                logger.error(f"Failed parsing markdown: {parse_err}")
                return {"markdown": f"Không thể trích xuất nội dung markdown cho {doc.name}"}

        def iterfile():
            with open(file_path, "rb") as f:
                yield from f

        if ext in (".png", ".jpg", ".jpeg", ".webp"):
            media_type = f"image/{ext[1:]}"
        else:
            media_type = _MEDIA_TYPE_MAP.get(ext, "application/octet-stream")

        return StreamingResponse(iterfile(), media_type=media_type)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to view document")
        raise HTTPException(500, str(e))


# RAG & Agent Queries
@documents_router.post("/api/projects/{project_id}/query")
async def query_rag(project_id: int, body: QueryRequest):
    try:
        from poledoc import PoledocClient

        return await PoledocClient().query(project_id, body.query, body.document_ids)
    except Exception as e:
        logger.exception("RAG Query failed")
        raise HTTPException(500, str(e))


@documents_router.get("/api/projects/{project_id}/query/stream")
async def query_stream_rag(project_id: int, q: str, document_ids: Optional[str] = None):
    from poledoc import PoledocClient

    client = PoledocClient()
    ids = [int(x) for x in document_ids.split(",")] if document_ids else None

    async def event_stream():
        full_answer = ""
        async for event in client.query_stream(project_id, q, ids):
            full_answer += event
            yield f"data: {json.dumps({'token': event})}\n\n"
        yield f"data: {json.dumps({'done': True, 'answer': full_answer})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@documents_router.post("/api/projects/{project_id}/agent")
async def agent_query_rag(project_id: int, body: QueryRequest):
    from poledoc import PoledocClient

    client = PoledocClient()

    async def event_stream():
        async for event in client.agent_query(project_id, body.query):
            yield f"data: {json.dumps({'token': event})}\n\n"
        yield f"data: {json.dumps({'done': True})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


# Tutor Session APIs (for Chat History)
@documents_router.get("/api/sessions")
async def get_tutor_sessions(
    mode: Optional[str] = "all",
    project_id: Optional[int] = None,
    projectId: Optional[int] = None,
    db: Session = Depends(get_db),
):
    try:
        p_id = project_id if project_id is not None else projectId
        query = db.query(TutorSession)
        if mode and mode != "all":
            query = query.filter(TutorSession.mode == mode)
        if p_id is not None:
            query = query.filter(TutorSession.project_id == p_id)
        sessions = query.order_by(TutorSession.updated_at.desc()).all()
        return [
            {
                "id": s.id,
                "title": s.title,
                "mode": s.mode,
                "profile_id": s.profile_id or "default",
                "project_id": s.project_id,
                "document_id": s.document_id,
                "created_at": s.created_at.isoformat() if s.created_at else None,
            }
            for s in sessions
        ]
    except Exception as e:
        logger.exception("Failed to get tutor sessions")
        raise HTTPException(500, str(e))


@documents_router.post("/api/sessions")
async def create_tutor_session(body: SessionCreate, db: Session = Depends(get_db)):
    try:
        session = TutorSession(
            title=body.title,
            mode=body.mode,
            profile_id=body.profileId or "default",
            project_id=body.projectId,
            document_id=body.documentId,
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        return {
            "id": session.id,
            "title": session.title,
            "mode": session.mode,
            "profile_id": session.profile_id or "default",
            "project_id": session.project_id,
            "document_id": session.document_id,
            "created_at": session.created_at.isoformat() if session.created_at else None,
        }
    except Exception as e:
        db.rollback()
        logger.exception("Failed to create tutor session")
        raise HTTPException(500, str(e))


@documents_router.delete("/api/sessions/{session_id}")
async def delete_tutor_session(session_id: int, db: Session = Depends(get_db)):
    try:
        session = db.query(TutorSession).filter(TutorSession.id == session_id).first()
        if not session:
            raise HTTPException(404, "Session not found")
        db.delete(session)
        db.commit()
        return {"success": True}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.exception("Failed to delete tutor session")
        raise HTTPException(500, str(e))


@documents_router.post("/api/chat")
async def tutor_chat_endpoint(body: ChatRequest, db: Session = Depends(get_db)):
    from src.services.tutor_chat_service import stream_tutor_chat

    return stream_tutor_chat(body=body, db=db)


@documents_router.get("/api/sessions/{session_id}/messages")
async def get_session_messages(session_id: int, db: Session = Depends(get_db)):
    try:
        messages = db.query(TutorMessage).filter(TutorMessage.session_id == session_id).order_by(TutorMessage.id.asc()).all()
        deduped = []
        for m in messages:
            if (
                deduped
                and m.role == "user"
                and deduped[-1]["role"] == "user"
                and deduped[-1]["content"].strip() == m.content.strip()
            ):
                continue
            deduped.append({
                "id": str(m.id),
                "role": m.role,
                "profile_id": m.profile_id or "default",
                "content": m.content,
                "thinking": m.thinking,
                "sources": m.sources,
            })
        return {"messages": deduped}
    except Exception as e:
        logger.exception("Failed to get session messages")
        raise HTTPException(500, str(e))


@documents_router.delete("/api/messages/{message_id}")
async def delete_message(message_id: int, db: Session = Depends(get_db)):
    try:
        msg = db.query(TutorMessage).filter(TutorMessage.id == message_id).first()
        if not msg:
            raise HTTPException(404, "Message not found")
        db.delete(msg)
        db.commit()
        return {"ok": True}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.exception("Failed to delete message")
        raise HTTPException(500, str(e))


# Chunk Detail API for NotebookLM Citation Popups
@documents_router.get("/api/chunks/{chunk_id:path}")
async def get_chunk_detail(chunk_id: str, db: Session = Depends(get_db)):
    try:
        from poledoc.models import DocumentChunk

        if chunk_id.isdigit():
            chunk = db.query(DocumentChunk).filter(DocumentChunk.id == int(chunk_id)).first()
            if chunk:
                doc = db.query(Document).filter(Document.id == chunk.document_id).first()
                return _serialize_chunk(chunk, doc)

        disk_chunk = _lookup_chunk_from_openkb(chunk_id)
        if disk_chunk:
            return disk_chunk

        if "_chunk_" in chunk_id:
            parts = chunk_id.replace(".md", "").split("_chunk_")
            try:
                chunk_idx = int(parts[-1])
                doc_match = re.search(r"(\d+)$", parts[0])
                if doc_match:
                    doc_id = int(doc_match.group(1))
                    chunk = (
                        db.query(DocumentChunk)
                        .filter(DocumentChunk.document_id == doc_id, DocumentChunk.chunk_index == chunk_idx)
                        .first()
                    )
                    if chunk:
                        doc = db.query(Document).filter(Document.id == chunk.document_id).first()
                        return _serialize_chunk(chunk, doc, chunk_id_override=chunk_id)
            except Exception as _exc:
                logger.debug(f"Suppressed exception in documents_router.py: {_exc}")

        raise HTTPException(404, f"Chunk {chunk_id} not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to get chunk detail")
        raise HTTPException(500, str(e))


# Open Knowledge Format (OKF / OpenKB) Export & Import APIs
@documents_router.get("/api/projects/{project_id}/okf/export")
async def export_project_okf(project_id: int, format: str = "json", db: Session = Depends(get_db)):
    try:
        from poledoc.services.okf_service import okf_service

        if format.lower() == "bundle":
            zip_bytes = okf_service.export_project_okf_bundle_zip(project_id, db)
            return Response(
                content=zip_bytes,
                media_type="application/zip",
                headers={"Content-Disposition": f"attachment; filename=okf_project_{project_id}.zip"},
            )
        return okf_service.export_project_okf(project_id, db)
    except ValueError as ve:
        raise HTTPException(404, str(ve))
    except Exception as e:
        logger.exception("Failed to export OKF")
        raise HTTPException(500, str(e))


@documents_router.get("/api/projects/{project_id}/okf/bundle/export")
async def export_project_okf_bundle(project_id: int, db: Session = Depends(get_db)):
    try:
        from poledoc.services.okf_service import okf_service

        zip_bytes = okf_service.export_project_okf_bundle_zip(project_id, db)
        return Response(
            content=zip_bytes,
            media_type="application/zip",
            headers={"Content-Disposition": f"attachment; filename=okf_project_{project_id}.zip"},
        )
    except ValueError as ve:
        raise HTTPException(404, str(ve))
    except Exception as e:
        logger.exception("Failed to export OKF bundle")
        raise HTTPException(500, str(e))


@documents_router.post("/api/projects/{project_id}/okf/import")
async def import_project_okf(project_id: int, okf_data: dict, db: Session = Depends(get_db)):
    try:
        from poledoc.services.okf_service import okf_service

        return okf_service.import_project_okf(project_id, okf_data, db)
    except ValueError as ve:
        raise HTTPException(400, str(ve))
    except Exception as e:
        logger.exception("Failed to import OKF")
        raise HTTPException(500, str(e))


@documents_router.post("/api/projects/{project_id}/okf/bundle/import")
async def import_project_okf_bundle(project_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    try:
        from poledoc.services.okf_service import okf_service

        contents = await file.read()
        return okf_service.import_project_okf_bundle_zip(project_id, contents, db)
    except ValueError as ve:
        raise HTTPException(400, str(ve))
    except Exception as e:
        logger.exception("Failed to import OKF bundle")
        raise HTTPException(500, str(e))
