"""
src/api/spaces_router.py - REST endpoints for Living Spaces, Pages, Optimistic Locking, and Review Cards.
"""

import logging
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Depends, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from src.spaces.service import (
    spaces_service,
    RevisionConflictError,
    SpaceNotFoundError,
    PageNotFoundError,
    ReviewNotFoundError,
)

logger = logging.getLogger("agentos.api.spaces")
spaces_router = APIRouter(prefix="/api/spaces", tags=["Spaces & Pages"])


# ─── Pydantic Request Models ──────────────────────────────────────────────────

class SpaceCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = ""
    icon: Optional[str] = "folder"
    color: Optional[str] = "#0969da"
    space_id: Optional[str] = None


class PageCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=0)
    parent_id: Optional[str] = None
    author: Optional[str] = "user"


class PageUpdate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=0)
    expected_revision: Optional[int] = Field(None, ge=1)
    author: Optional[str] = "user"


class ReviewDraftCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=0)
    page_id: Optional[str] = None
    notes: Optional[str] = ""
    author: Optional[str] = "ai_agent"


class ReviewApproveRequest(BaseModel):
    final_title: Optional[str] = None
    final_content: Optional[str] = None
    reviewer: Optional[str] = "user"


class ReviewDeclineRequest(BaseModel):
    reason: Optional[str] = ""


class SpaceMountRequest(BaseModel):
    mount_path: str = Field(..., min_length=1)
    sync_mode: Optional[str] = "bidirectional"


class SpaceExportRequest(BaseModel):
    format: Optional[str] = "pdf"
    page_ids: Optional[List[str]] = None
    theme: Optional[str] = "modern"
    cover_meta: Optional[Dict[str, Any]] = None


class InlineTransformRequest(BaseModel):
    selected_text: str = Field(..., min_length=1)
    action: str = Field(..., description="improve, summarize, table, mermaid, custom")
    custom_instruction: Optional[str] = ""


# ─── Spaces Endpoints ─────────────────────────────────────────────────────────

@spaces_router.get("")
def list_spaces():
    """List all Living Spaces."""
    try:
        spaces = spaces_service.list_spaces()
        return {"status": "ok", "spaces": spaces}
    except Exception as e:
        logger.error(f"Error listing spaces: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@spaces_router.post("")
def create_space(req: SpaceCreate):
    """Create a new Living Space."""
    try:
        space = spaces_service.create_space(
            name=req.name,
            description=req.description or "",
            icon=req.icon or "folder",
            color=req.color or "#0969da",
            space_id=req.space_id
        )
        return {"status": "ok", "space": space}
    except Exception as e:
        logger.error(f"Error creating space: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@spaces_router.get("/{space_id}")
def get_space(space_id: str):
    """Get metadata for a specific Space."""
    try:
        space = spaces_service.get_space(space_id)
        return {"status": "ok", "space": space}
    except SpaceNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@spaces_router.delete("/{space_id}")
def delete_space(space_id: str):
    """Delete a Space and all its nested pages."""
    try:
        spaces_service.delete_space(space_id)
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ─── Pages Endpoints ──────────────────────────────────────────────────────────

@spaces_router.get("/{space_id}/pages")
def list_pages(space_id: str):
    """List all pages belonging to a specific Space."""
    try:
        pages = spaces_service.list_pages(space_id)
        return {"status": "ok", "pages": pages}
    except SpaceNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@spaces_router.post("/{space_id}/pages")
def create_page(space_id: str, req: PageCreate):
    """Create a new page in a specific Space."""
    try:
        page = spaces_service.create_page(
            space_id=space_id,
            title=req.title,
            content=req.content,
            parent_id=req.parent_id,
            author=req.author or "user"
        )
        return {"status": "ok", "page": page}
    except SpaceNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@spaces_router.get("/{space_id}/pages/{page_id}")
def get_page(space_id: str, page_id: str):
    """Get full content and revision metadata for a page."""
    try:
        page = spaces_service.get_page(page_id)
        return {"status": "ok", "page": page}
    except PageNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@spaces_router.put("/{space_id}/pages/{page_id}")
def update_page(space_id: str, page_id: str, req: PageUpdate):
    """Update a page with optimistic revision checking."""
    try:
        page = spaces_service.update_page(
            page_id=page_id,
            title=req.title,
            content=req.content,
            expected_revision=req.expected_revision,
            author=req.author or "user"
        )
        return {"status": "ok", "page": page}
    except RevisionConflictError as ce:
        raise HTTPException(status_code=409, detail=str(ce))
    except PageNotFoundError as pe:
        raise HTTPException(status_code=404, detail=str(pe))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@spaces_router.delete("/{space_id}/pages/{page_id}")
def delete_page(space_id: str, page_id: str):
    """Delete a page."""
    try:
        spaces_service.delete_page(page_id)
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@spaces_router.get("/{space_id}/pages/{page_id}/revisions")
def get_page_revisions(space_id: str, page_id: str):
    """Get revision history for a page."""
    try:
        revs = spaces_service.get_page_revisions(page_id)
        return {"status": "ok", "revisions": revs}
    except PageNotFoundError as pe:
        raise HTTPException(status_code=404, detail=str(pe))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ─── Human-in-the-Loop Review Endpoints ───────────────────────────────────────

@spaces_router.post("/{space_id}/reviews")
def create_review_draft(space_id: str, req: ReviewDraftCreate):
    """Create a draft review for Human-in-the-Loop approval."""
    try:
        review = spaces_service.create_review_draft(
            space_id=space_id,
            title=req.title,
            content=req.content,
            page_id=req.page_id,
            notes=req.notes or "",
            author=req.author or "ai_agent"
        )
        return {"status": "ok", "review": review}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@spaces_router.get("/reviews/{review_id}")
def get_review(review_id: str):
    """Get draft review details by ID."""
    try:
        review = spaces_service.get_review(review_id)
        return {"status": "ok", "review": review}
    except ReviewNotFoundError as re:
        raise HTTPException(status_code=404, detail=str(re))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@spaces_router.get("/reviews")
def list_reviews(space_id: Optional[str] = None, status: Optional[str] = None):
    """List reviews filtered by Space or Status."""
    try:
        reviews = spaces_service.list_reviews(space_id=space_id, status=status)
        return {"status": "ok", "reviews": reviews}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@spaces_router.post("/reviews/{review_id}/approve")
def approve_review(review_id: str, req: ReviewApproveRequest):
    """Approve draft review and commit page to Space."""
    try:
        result = spaces_service.approve_review(
            review_id=review_id,
            final_title=req.final_title,
            final_content=req.final_content,
            reviewer=req.reviewer or "user"
        )
        return result
    except ReviewNotFoundError as re:
        raise HTTPException(status_code=404, detail=str(re))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@spaces_router.post("/reviews/{review_id}/decline")
def decline_review(review_id: str, req: ReviewDeclineRequest):
    """Decline draft review with optional reason."""
    try:
        result = spaces_service.decline_review(
            review_id=review_id,
            reason=req.reason or ""
        )
        return result
    except ReviewNotFoundError as re:
        raise HTTPException(status_code=404, detail=str(re))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ─── Mount & Disk Mirroring Endpoints ─────────────────────────────────────────

@spaces_router.patch("/{space_id}/mount")
def mount_space(space_id: str, req: SpaceMountRequest):
    """Mount a physical folder to a Living Space for automatic bidirectional file sync."""
    try:
        space = spaces_service.mount_space(
            space_id=space_id,
            mount_path=req.mount_path,
            sync_mode=req.sync_mode or "bidirectional"
        )
        return {"status": "ok", "space": space}
    except SpaceNotFoundError as se:
        raise HTTPException(status_code=404, detail=str(se))
    except Exception as e:
        logger.error(f"Error mounting space '{space_id}': {e}")
        raise HTTPException(status_code=500, detail=str(e))


@spaces_router.delete("/{space_id}/mount")
def unmount_space(space_id: str):
    """Unmount a physical folder from a Living Space."""
    try:
        space = spaces_service.unmount_space(space_id)
        return {"status": "ok", "space": space}
    except SpaceNotFoundError as se:
        raise HTTPException(status_code=404, detail=str(se))
    except Exception as e:
        logger.error(f"Error unmounting space '{space_id}': {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─── 1-Click Multi-format Export Endpoints ─────────────────────────────────────

@spaces_router.post("/{space_id}/export")
def export_space(space_id: str, req: SpaceExportRequest):
    """Compiles space pages into PDF, EPUB, or DOCX with chosen theme."""
    try:
        from src.spaces.compiler import space_compiler
        from src.spaces.exporter import publication_service

        compiled_book = space_compiler.compile(
            space_id=space_id,
            page_ids=req.page_ids,
            cover_meta=req.cover_meta
        )

        result = publication_service.export(
            book=compiled_book,
            format_type=req.format or "pdf",
            theme_name=req.theme or "modern"
        )

        return Response(
            content=result["data"],
            media_type=result["mime_type"],
            headers={
                "Content-Disposition": f'attachment; filename="{result["filename"]}"'
            }
        )
    except SpaceNotFoundError as se:
        raise HTTPException(status_code=404, detail=str(se))
    except Exception as e:
        logger.error(f"Error exporting space '{space_id}': {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─── Knowledge RAG Search Endpoint ────────────────────────────────────────────

@spaces_router.get("/{space_id}/search")
async def search_space_knowledge(space_id: str, q: str, top_k: int = 5):
    """Search knowledge and chunks across pages of this Living Space."""
    try:
        from src.spaces.indexer import space_indexer
        results = await space_indexer.search_space_knowledge(query=q, space_id=space_id, top_k=top_k)
        return {"status": "ok", "query": q, "space_id": space_id, "results": results}
    except Exception as e:
        logger.error(f"Error searching space knowledge: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ─── Inline Canvas AI Transform Endpoint ──────────────────────────────────────

@spaces_router.post("/pages/{page_id}/inline-transform")
async def inline_transform_page_selection(page_id: str, req: InlineTransformRequest):
    """
    Transforms selected text within a page using AI (e.g. rewrite, summarize, table, mermaid).
    Returns transformed content to be applied inline on Canvas.
    """
    try:
        from src.spaces.service import spaces_service
        page = spaces_service.get_page(page_id)
    except PageNotFoundError as pe:
        raise HTTPException(status_code=404, detail=str(pe))

    action = req.action.lower()
    selected_text = req.selected_text.strip()
    custom_inst = req.custom_instruction.strip() if req.custom_instruction else ""

    action_prompts = {
        "improve": "Hãy viết lại đoạn văn bản sau cho mạch lạc, văn phong sắc bén, chuyên nghiệp và cuốn hút hơn.",
        "summarize": "Hãy tóm tắt ngắn gọn các ý chính của đoạn văn bản sau thành các gạch đầu dòng rõ ràng.",
        "table": "Hãy chuyển đổi cấu trúc thông tin trong đoạn văn bản sau thành bảng Markdown chỉn chu, có tiêu đề cột rõ ràng.",
        "mermaid": "Hãy phân tích nội dung sau và vẽ một sơ đồ Mermaid trực quan (flowchart, sequenceDiagram, hoặc classDiagram) thể hiện quy trình hoặc quan hệ.",
        "translate": "Hãy dịch chuẩn xác đoạn văn bản sau sang Tiếng Việt (nếu bản gốc là tiếng nước ngoài) hoặc sang Tiếng Anh (nếu bản gốc là Tiếng Việt). Giữ nguyên các thuật ngữ chuyên môn và định dạng Markdown.",
        "custom": custom_inst or "Hãy chỉnh sửa và cải thiện đoạn văn bản sau theo ngữ cảnh."
    }

    instruction = action_prompts.get(action, custom_inst or action_prompts["improve"])

    try:
        from src.api.llm import get_llm
        llm = get_llm()
        prompt = (
            f"Bạn là chuyên gia biên tập và kiến trúc sư nội dung. Nhiệm vụ của bạn:\n"
            f"{instruction}\n\n"
            f"Lưu ý: Chỉ trả về nội dung kết quả sau khi chuyển đổi/viết lại bằng Tiếng Việt (hoặc mã Mermaid tương ứng), "
            f"tuyệt đối KHÔNG kèm các câu mở đầu hay kết thúc thừa thãi như 'Dưới đây là...', 'Hy vọng giúp ích...'.\n\n"
            f"Văn bản gốc cần xử lý:\n```\n{selected_text}\n```"
        )
        response = await llm.ainvoke(prompt)
        transformed = response.content if hasattr(response, "content") else str(response)

        return {
            "status": "ok",
            "action": action,
            "original": selected_text,
            "transformed": transformed.strip()
        }
    except Exception as llm_err:
        logger.error(f"Error executing inline transform for page '{page_id}': {llm_err}")
        raise HTTPException(status_code=500, detail=f"Lỗi AI xử lý văn bản: {str(llm_err)}")

