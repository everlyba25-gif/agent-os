import json
import pytest
import uuid
from src.spaces.service import spaces_service
from src.api.tools.space_tools import (
    review_space_page,
    list_spaces,
    list_space_pages,
    read_space_page,
    edit_space_page
)

def test_space_tools_review_and_crud():
    uid = uuid.uuid4().hex[:8]
    space = spaces_service.create_space(f"Tools Space {uid}", "Testing Tools")
    space_id = space["id"]

    # 1. Test review_space_page tool
    review_out = review_space_page.invoke({
        "title": "Kế Hoạch Sprint 1",
        "content": "# Sprint 1\n- Task 1\n- Task 2",
        "space_id": space_id,
        "notes": "Được tạo tự động bởi AI"
    })
    assert "````page-review" in review_out
    assert "Bản nháp trang tài liệu đã được gửi vào Thẻ Thẩm Định" in review_out

    # Parse JSON from fenced block
    json_block = review_out.split("````page-review\n")[1].split("\n````")[0]
    rev_payload = json.loads(json_block)
    assert rev_payload["title"] == "Kế Hoạch Sprint 1"
    assert rev_payload["status"] == "pending"
    assert rev_payload["space_id"] == space_id
    rev_id = rev_payload["review_id"]

    # Approve through service so we have a real page
    approved = spaces_service.approve_review(rev_id)
    page_id = approved["page"]["id"]

    # 2. Test list_spaces
    spaces_str = list_spaces.invoke({})
    spaces_list = json.loads(spaces_str)
    assert any(s["id"] == space_id for s in spaces_list)

    # 3. Test list_space_pages
    pages_str = list_space_pages.invoke({"space_id": space_id})
    pages_list = json.loads(pages_str)
    assert any(p["id"] == page_id for p in pages_list)

    # 4. Test read_space_page
    read_str = read_space_page.invoke({"space_id": space_id, "page_id": page_id})
    read_data = json.loads(read_str)
    assert read_data["title"] == "Kế Hoạch Sprint 1"
    assert read_data["revision"] == 1

    # 5. Test edit_space_page (valid revision)
    edit_str = edit_space_page.invoke({
        "space_id": space_id,
        "page_id": page_id,
        "content": "# Sprint 1 (Updated)",
        "expected_revision": 1,
        "title": "Kế Hoạch Sprint 1 v2"
    })
    edit_data = json.loads(edit_str)
    assert edit_data["revision"] == 2
    assert edit_data["title"] == "Kế Hoạch Sprint 1 v2"

    # 6. Test edit_space_page with conflict
    conflict_str = edit_space_page.invoke({
        "space_id": space_id,
        "page_id": page_id,
        "content": "# Stale edit",
        "expected_revision": 1
    })
    assert "Xung đột phiên bản" in conflict_str or "Conflict" in conflict_str

    # Cleanup
    spaces_service.delete_page(page_id)
    spaces_service.delete_space(space_id)
