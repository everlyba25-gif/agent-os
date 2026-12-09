"""Tutor RAG chat streaming service extracted from documents_router.py."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any

from fastapi.responses import StreamingResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


def stream_tutor_chat(body: Any, db: Session) -> StreamingResponse:
    """Handles tutor chat persistence, query rewriting, and RAG SSE streaming."""
    from poledoc import PoledocClient
    from poledoc.models import Document, DocumentProfile, TutorMessage, TutorSession

    active_profile_id = body.profileId or body.soulId or "default"
    last_msg = body.messages[-1]["content"] if body.messages else ""

    if body.sessionId:
        try:
            session = db.query(TutorSession).filter(TutorSession.id == body.sessionId).first()
            if session:
                if not body.profileId and session.profile_id:
                    active_profile_id = session.profile_id
                elif body.profileId:
                    session.profile_id = body.profileId

                last_db_msg = (
                    db.query(TutorMessage)
                    .filter(TutorMessage.session_id == body.sessionId)
                    .order_by(TutorMessage.id.desc())
                    .first()
                )
                if not (last_db_msg and last_db_msg.role == "user" and last_db_msg.content.strip() == last_msg.strip()):
                    msg = TutorMessage(
                        session_id=body.sessionId,
                        profile_id=active_profile_id,
                        role="user",
                        content=last_msg,
                    )
                    db.add(msg)
                session.updated_at = datetime.utcnow()
                db.commit()
        except Exception as err:
            db.rollback()
            logger.error(f"Failed to write user message to DB: {err}")

    profile_obj = db.query(DocumentProfile).filter(DocumentProfile.id == active_profile_id).first()
    if not profile_obj:
        profile_obj = db.query(DocumentProfile).filter(DocumentProfile.id == "default").first()

    client = PoledocClient()

    async def event_stream():
        full_answer = ""
        sources_list = []
        try:
            allowed_ids = None
            if body.documentId:
                allowed_ids = [body.documentId]
            elif body.topicId:
                cte_query = """
                    WITH RECURSIVE child_topics AS (
                      SELECT id FROM topics WHERE id = :topic_id
                      UNION ALL
                      SELECT t.id FROM topics t JOIN child_topics c ON t.parent_id = c.id
                    )
                    SELECT id FROM child_topics
                """
                res = db.execute(text(cte_query), {"topic_id": body.topicId}).fetchall()
                topic_ids = [row[0] for row in res]
                if topic_ids:
                    docs = db.query(Document).filter(Document.topic_id.in_(topic_ids)).all()
                    allowed_ids = [doc.id for doc in docs]

            query_to_send = last_msg
            is_fast_path = False
            try:
                from poledoc.services.laya_doc_service import laya_doc_service

                triage = await laya_doc_service.classify_query_intent(last_msg)
                if triage.get("is_fast_path"):
                    is_fast_path = True
            except Exception as e:
                logger.debug(f"Laya pre-check skipped: {e}")

            if not is_fast_path and len(body.messages) > 1:
                try:
                    from poledoc.services.llm import llm_service

                    history_text = "".join(f"{m['role']}: {m['content']}\n" for m in body.messages[:-1])
                    rewrite_prompt = (
                        "Given the following conversation history and the latest user query, "
                        "rewrite the query to be a standalone, self-contained search query (in Vietnamese) "
                        "suitable for retrieving context from documents. Do NOT add any extra text or pleasantries, just output the rewritten query.\n\n"
                        f"History:\n{history_text}\n"
                        f"Latest query: {last_msg}\n\n"
                        "Standalone query:"
                    )
                    rewritten = await llm_service.generate_text(rewrite_prompt)
                    query_to_send = rewritten.strip()
                except Exception as e:
                    logger.error(f"Failed to rewrite query: {e}")

            if body.projectId:
                async for event_str in client.query_stream(body.projectId, query_to_send, allowed_ids, profile=profile_obj):
                    try:
                        event_data = json.loads(event_str.strip())
                        ev_type = event_data.get("type")
                        if ev_type == "chunk":
                            token = event_data.get("text", "")
                            full_answer += token
                            yield f"data: {json.dumps({'token': token})}\n\n"
                        elif ev_type == "status":
                            yield f"data: {json.dumps({'status': event_data.get('message', '')})}\n\n"
                        elif ev_type == "sources":
                            sources_list = event_data.get("sources", [])
                            yield f"data: {json.dumps({'sources': sources_list})}\n\n"
                        elif ev_type == "done" and event_data.get("sources"):
                            sources_list = event_data.get("sources", [])
                            yield f"data: {json.dumps({'sources': sources_list})}\n\n"
                    except json.JSONDecodeError:
                        full_answer += event_str
                        yield f"data: {json.dumps({'token': event_str})}\n\n"
            else:
                yield f"data: {json.dumps({'token': 'Vui lòng chọn một dự án.'})}\n\n"
        except Exception as e:
            logger.error(f"RAG query stream failed: {e}")
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

        if body.sessionId and full_answer:
            try:
                thinking = ""
                clean_content = full_answer
                if "<think>" in full_answer and "</think>" in full_answer:
                    parts = full_answer.split("</think>")
                    thinking = parts[0].replace("<think>", "").strip()
                    clean_content = parts[1].strip()

                msg = TutorMessage(
                    session_id=body.sessionId,
                    profile_id=active_profile_id,
                    role="assistant",
                    content=clean_content,
                    thinking=thinking or None,
                    sources=sources_list if sources_list else None,
                )
                db.add(msg)
                db.commit()
            except Exception as err:
                db.rollback()
                logger.error(f"Failed to write assistant message to DB: {err}")

        yield f"data: {json.dumps({'done': True, 'fullText': full_answer})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
