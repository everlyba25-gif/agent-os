import pytest
from src.agents.intent_router import classify_intent, IntentCategory

@pytest.mark.asyncio
async def test_classify_workflow_intent():
    prompt = "Hãy chạy workflow code_audit cho thư mục src/api"
    result = await classify_intent(prompt)
    assert result.category == IntentCategory.EXECUTE_WORKFLOW
    assert "code_audit" in (result.target_entity or "").lower()
    assert result.extracted_parameters.get("target_dir") == "src/api"

@pytest.mark.asyncio
async def test_classify_team_delegation_intent():
    prompt = "Giao cho team kỹ thuật thiết kế kiến trúc microservices mới"
    result = await classify_intent(prompt)
    assert result.category == IntentCategory.DELEGATE_TEAM
    assert result.target_entity is not None
    assert "kỹ thuật" in result.target_entity.lower()

@pytest.mark.asyncio
async def test_classify_living_space_intent():
    prompt = "Tạo một trang tài liệu mới tóm tắt kế hoạch Q4 vào Space 'Marketing'"
    result = await classify_intent(prompt)
    assert result.category == IntentCategory.LIVING_SPACE_MUTATION
    assert result.target_entity == "Marketing" or result.extracted_parameters.get("space_name") == "Marketing"

@pytest.mark.asyncio
async def test_classify_knowledge_query_intent():
    prompt = "Tra cứu trong kho tri thức về quy định công ty"
    result = await classify_intent(prompt)
    assert result.category == IntentCategory.KNOWLEDGE_QUERY

@pytest.mark.asyncio
async def test_classify_conversational_intent():
    prompt = "Xin chào bạn là ai"
    result = await classify_intent(prompt)
    assert result.category == IntentCategory.CONVERSATIONAL
