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


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "prompt",
    [
        "dùng tutor mode để trình bày từng bước dao động con lắc",
        "dùng tutor mode skill để trình bày từng bước và giải thích dao động con lắc",
        "use the tutor mode skill to show me step by step how a root canal works.",
        "dùng architecture diagram thiết kế kiến trúc hệ thống cloud microservices",
        "dùng excalidraw phác thảo quy trình đăng nhập cho ứng dụng web",
        "tổng hợp giúp tôi các bước cài đặt Docker trên Ubuntu để học nhanh",
    ],
)
async def test_explicit_skill_and_tutor_prompts_do_not_hijack_to_team(prompt):
    result = await classify_intent(prompt)
    assert result.category == IntentCategory.CONVERSATIONAL
