import pytest
import uuid
from src.memory.db import memory_db

def test_spaces_and_pages_db_crud():
    uid = uuid.uuid4().hex[:8]
    space_id = f"test_space_{uid}"
    page_id = f"test_page_{uid}"
    rev_id = f"rev_{uid}"

    # Pre-cleanup
    memory_db.delete_space_page(page_id)
    memory_db.delete_space(space_id)

    # 1. Create space
    memory_db.create_space(space_id, "Test Space", "A test workspace", "folder", "#0969da")
    space = memory_db.get_space(space_id)
    assert space is not None
    assert space["id"] == space_id
    assert space["name"] == "Test Space"

    # 2. List spaces
    spaces = memory_db.get_spaces()
    assert any(s["id"] == space_id for s in spaces)

    # 3. Create page
    page = memory_db.create_space_page(
        page_id=page_id,
        space_id=space_id,
        title="Hello Page",
        content="# Content v1",
        parent_id=None,
        created_by="tester"
    )
    assert page["id"] == page_id
    assert page["revision"] == 1
    assert page["title"] == "Hello Page"
    assert page["content"] == "# Content v1"

    # 4. Get page
    fetched = memory_db.get_space_page(page_id)
    assert fetched is not None
    assert fetched["title"] == "Hello Page"

    # 5. List pages in space
    pages = memory_db.get_space_pages(space_id)
    assert len(pages) >= 1
    assert any(p["id"] == page_id for p in pages)

    # 6. Update page
    updated_page = memory_db.update_space_page(
        page_id=page_id,
        title="Hello Page v2",
        content="# Content v2",
        updated_by="tester",
        new_revision=2
    )
    assert updated_page is not None
    assert updated_page["revision"] == 2
    assert updated_page["title"] == "Hello Page v2"

    # 7. Check revisions history (ordered DESC)
    revs = memory_db.get_page_revisions(page_id)
    assert len(revs) == 2
    assert revs[0]["revision"] == 2
    assert revs[1]["revision"] == 1

    # 8. Create review draft
    rev = memory_db.create_page_review(
        review_id=rev_id,
        space_id=space_id,
        title="Draft Page",
        content="Draft content",
        page_id=None,
        notes="Initial notes",
        created_by="ai_agent"
    )
    assert rev["id"] == rev_id
    assert rev["status"] == "pending"
    assert rev["title"] == "Draft Page"

    # 9. Get review
    fetched_rev = memory_db.get_page_review(rev_id)
    assert fetched_rev is not None
    assert fetched_rev["status"] == "pending"

    # 10. Update review status
    approved_rev = memory_db.update_page_review_status(rev_id, "approved")
    assert approved_rev["status"] == "approved"

    # 11. Cleanup test records
    memory_db.delete_space_page(page_id)
    assert memory_db.get_space_page(page_id) is None
    memory_db.delete_space(space_id)
    assert memory_db.get_space(space_id) is None
