import inspect
from typing import List, Optional
from langchain_core.tools import tool, BaseTool
from src.spaces.service import spaces_service

@tool
async def create_living_page(space_id: str, title: str, content: str, parent_id: Optional[str] = None) -> dict:
    """Tạo một trang tài liệu mới trong Living Space chỉ định."""
    res = spaces_service.create_page(
        space_id=space_id,
        title=title,
        content=content,
        parent_id=parent_id
    )
    page = await res if inspect.isawaitable(res) else res
    return {
        "action": "LIVING_PAGE_CREATED",
        "space_id": space_id,
        "page_id": page.get("page_id"),
        "title": title,
        "revision": page.get("revision", 1),
        "message": f"Đã tạo thành công trang '{title}' (ID: {page.get('page_id')}) trong Living Space '{space_id}'."
    }

@tool
async def propose_page_review(space_id: str, page_id: str, proposed_content: str, summary: str) -> dict:
    """Đề xuất cập nhật nội dung cho một trang có sẵn thông qua cơ chế Human Review (không ghi đè trực tiếp)."""
    res = spaces_service.create_review(
        space_id=space_id,
        page_id=page_id,
        proposed_content=proposed_content,
        summary=summary
    )
    review = await res if inspect.isawaitable(res) else res
    return {
        "action": "REVIEW_PROPOSED",
        "space_id": space_id,
        "review_id": review.get("review_id"),
        "page_id": page_id,
        "message": f"Đã tạo bản đề xuất chỉnh sửa cho trang '{page_id}'. Đang chờ Human Operator phê duyệt."
    }

@tool
async def search_living_space(space_id: str, query: str) -> dict:
    """Tìm kiếm nội dung tài liệu bên trong một Living Space cụ thể."""
    res = spaces_service.search_space(space_id=space_id, query=query)
    results = await res if inspect.isawaitable(res) else res
    return {
        "action": "LIVING_SPACE_SEARCHED",
        "space_id": space_id,
        "query": query,
        "results": results
    }

def get_living_space_tools() -> List[BaseTool]:
    """Trả về danh sách các công cụ tương tác Living Space cho Default Agent."""
    return [create_living_page, propose_page_review, search_living_space]
