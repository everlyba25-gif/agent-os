import pytest
from src.spaces.tool_adapter import get_living_space_tools
from src.spaces.service import spaces_service

def test_living_space_tools_generation():
    tools = get_living_space_tools()
    tool_names = [t.name for t in tools]
    assert "create_living_page" in tool_names
    assert "propose_page_review" in tool_names
    assert "search_living_space" in tool_names

@pytest.mark.anyio
async def test_create_living_page_tool(monkeypatch):
    tools = get_living_space_tools()
    create_tool = next(t for t in tools if t.name == "create_living_page")
    
    async def mock_create_page(space_id, title, content, parent_id=None):
        return {"page_id": "test_page_123", "revision": 1, "title": title}
        
    monkeypatch.setattr(spaces_service, "create_page", mock_create_page)
    
    result = await create_tool.ainvoke({
        "space_id": "demo_space",
        "title": "Architecture Spec",
        "content": "# Arch Spec Details"
    })
    
    assert result["action"] == "LIVING_PAGE_CREATED"
    assert result["page_id"] == "test_page_123"
    assert result["space_id"] == "demo_space"
    assert result["title"] == "Architecture Spec"
    assert result["revision"] == 1
    assert "Đã tạo thành công" in result["message"]

@pytest.mark.anyio
async def test_propose_page_review_tool(monkeypatch):
    tools = get_living_space_tools()
    propose_tool = next(t for t in tools if t.name == "propose_page_review")
    
    async def mock_create_review(space_id, page_id, proposed_content, summary):
        return {"review_id": "test_rev_456", "page_id": page_id}
        
    monkeypatch.setattr(spaces_service, "create_review", mock_create_review)
    
    result = await propose_tool.ainvoke({
        "space_id": "demo_space",
        "page_id": "page_1",
        "proposed_content": "# Updated Content",
        "summary": "Updated architecture section"
    })
    
    assert result["action"] == "REVIEW_PROPOSED"
    assert result["review_id"] == "test_rev_456"
    assert result["page_id"] == "page_1"
    assert result["space_id"] == "demo_space"
    assert "Đã tạo bản đề xuất" in result["message"]

@pytest.mark.anyio
async def test_search_living_space_tool(monkeypatch):
    tools = get_living_space_tools()
    search_tool = next(t for t in tools if t.name == "search_living_space")
    
    async def mock_search_space(space_id, query):
        return [{"chunk_id": "c1", "content": "matching text"}]
        
    monkeypatch.setattr(spaces_service, "search_space", mock_search_space)
    
    result = await search_tool.ainvoke({
        "space_id": "demo_space",
        "query": "architecture"
    })
    
    assert result["action"] == "LIVING_SPACE_SEARCHED"
    assert result["space_id"] == "demo_space"
    assert result["query"] == "architecture"
    assert len(result["results"]) == 1
    assert result["results"][0]["chunk_id"] == "c1"

@pytest.mark.anyio
async def test_spaces_service_create_review_and_search_delegates(monkeypatch):
    # Test that spaces_service.create_review calls create_review_draft properly
    def mock_create_review_draft(space_id, title, content, page_id=None, notes="", author="ai_agent", review_id=None):
        return {
            "review_id": "draft_rev_1",
            "space_id": space_id,
            "title": title,
            "content": content,
            "page_id": page_id,
            "notes": notes,
        }
    monkeypatch.setattr(spaces_service, "create_review_draft", mock_create_review_draft)
    monkeypatch.setattr(spaces_service, "get_page", lambda pid: {"page_id": pid, "title": "My Existing Page"})
    
    review = await spaces_service.create_review(
        space_id="sp_1",
        page_id="pg_1",
        proposed_content="New proposed content",
        summary="Summary of change"
    )
    assert review["review_id"] == "draft_rev_1"
    assert review["title"] == "My Existing Page"
    assert review["content"] == "New proposed content"
    assert review["notes"] == "Summary of change"

    # Test spaces_service.search_space delegates to space_indexer
    from src.spaces.indexer import space_indexer
    async def mock_search_space_knowledge(query, space_id=None, top_k=5):
        return [{"chunk_id": "chunk_99", "content": f"Found for {query}"}]
    monkeypatch.setattr(space_indexer, "search_space_knowledge", mock_search_space_knowledge)

    search_res = await spaces_service.search_space(space_id="sp_1", query="query text")
    assert len(search_res) == 1
    assert search_res[0]["chunk_id"] == "chunk_99"
