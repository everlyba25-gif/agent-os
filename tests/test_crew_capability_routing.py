import pytest
from src.agents.collaboration.goal_delegator import (
    classify_and_route_crew_goal,
    delegate_team_goal,
    CAPABILITY_PROFILES
)
from src.agents.intent_router import classify_intent, IntentCategory

@pytest.mark.anyio
async def test_layer_2_natural_operations_routing():
    """Tầng 2: Tự động nhận diện prompt Vận hành & Hạ tầng sang crew_operations."""
    prompt = "Lập kế hoạch sao lưu cơ sở dữ liệu định kỳ và quy trình ứng phó sự cố downtime."
    routing = classify_and_route_crew_goal(prompt)

    assert routing["crew_id"] == "crew_operations"
    assert "Operations" in routing["crew_name"]
    assert routing["confidence"] >= 0.75
    assert routing["is_inferred"] is True
    assert routing["is_ambiguous"] is False

@pytest.mark.anyio
async def test_layer_2_natural_research_routing():
    """Tầng 2: Tự động nhận diện prompt Nghiên cứu sang crew_research."""
    prompt = "Khảo sát và đánh giá đối thủ cạnh tranh trong mảng AI agents và đề xuất giải pháp benchmark."
    routing = classify_and_route_crew_goal(prompt)

    assert routing["crew_id"] == "crew_research"
    assert "Research" in routing["crew_name"]
    assert routing["confidence"] >= 0.75
    assert routing["is_inferred"] is True
    assert routing["is_ambiguous"] is False

@pytest.mark.anyio
async def test_layer_2_natural_engineering_routing():
    """Tầng 2: Tự động nhận diện prompt Kỹ thuật phần mềm sang crew_default."""
    prompt = "Thiết kế kiến trúc xác thực đa yếu tố (MFA) và RBAC cho hệ thống AgentOS."
    routing = classify_and_route_crew_goal(prompt)

    assert routing["crew_id"] == "crew_default"
    assert "Engineering" in routing["crew_name"]
    assert routing["confidence"] >= 0.75
    assert routing["is_inferred"] is True
    assert routing["is_ambiguous"] is False

@pytest.mark.anyio
async def test_layer_1_ambiguous_prompt_flagged_with_candidates():
    """Tầng 1: Prompt mơ hồ có confidence trong khoảng [0.35, 0.75) và cắm cờ is_ambiguous = True."""
    prompt = "Tối ưu hóa và rà soát hệ thống"
    routing = classify_and_route_crew_goal(prompt)

    assert 0.35 <= routing["confidence"] < 0.75
    assert routing["is_ambiguous"] is True
    assert len(routing["candidate_crews"]) >= 2

@pytest.mark.anyio
async def test_layer_1_low_confidence_rejection():
    """Tầng 1: Prompt không có đặc trưng dự án có confidence < 0.35."""
    prompt = "Hôm nay thời tiết đẹp quá"
    routing = classify_and_route_crew_goal(prompt)

    assert routing["confidence"] < 0.35
    assert routing["is_ambiguous"] is True

@pytest.mark.anyio
async def test_layer_4_natural_intent_classification():
    """Tầng 4: Intent Router nhận diện prompt hành động tự nhiên là DELEGATE_TEAM mà không cần từ khóa 'giao cho team'."""
    prompt = "Lập kế hoạch sao lưu cơ sở dữ liệu định kỳ và quy trình ứng phó sự cố downtime."
    res = await classify_intent(prompt)

    assert res.category == IntentCategory.DELEGATE_TEAM
    assert res.target_entity == "crew_operations"
    assert res.confidence >= 0.75

@pytest.mark.anyio
async def test_layer_4_informational_query_preserves_conversational():
    """Tầng 4: Câu hỏi thông tin thuần túy ('là gì', 'thế nào') giữ nguyên CONVERSATIONAL."""
    prompt = "MFA là gì và hoạt động như thế nào?"
    res = await classify_intent(prompt)

    assert res.category == IntentCategory.CONVERSATIONAL

@pytest.mark.anyio
async def test_layer_3_reassign_endpoint(monkeypatch):
    """Tầng 3: API Reassign chuyển giao mục tiêu, xóa task cũ và tái phân rã theo team mới."""
    from src.api.crews_router import reassign_crew_goal_api
    from src.memory.db import memory_db

    # Tạo một goal giả lập ban đầu thuộc crew_default
    goal_id = "goal_test_reassign_01"
    memory_db.crew_goal_repo.create_goal(
        crew_id="crew_default",
        title="Kế hoạch sao lưu hệ thống",
        raw_prompt="Lập kế hoạch sao lưu",
        goal_id=goal_id
    )

    # Thêm 1 task ban đầu thuộc crew_default
    memory_db.kanban_repo.add_task(
        title="Task cũ kỹ thuật",
        description="Soạn specs",
        assigned_agent="senior_developer",
        status="todo",
        crew_id="crew_default",
        goal_id=goal_id
    )

    # Thực hiện reassign sang crew_operations
    result = await reassign_crew_goal_api(new_crew_id="crew_operations", goal_id=goal_id)

    assert result["success"] is True
    assert result["crew_id"] == "crew_operations"
    assert len(result["tasks"]) >= 3
    # Xác nhận các task mới đã được phân rã cho crew_operations
    new_task_titles = [t["title"] for t in result["tasks"]]
    assert any("hạ tầng" in t.lower() or "sao lưu" in t.lower() for t in new_task_titles)

@pytest.mark.anyio
async def test_fast_direct_dispatch_monitoring_prompt(monkeypatch):
    """Kiểm tra Chatbot tự động ủy quyền trực tiếp cho Operations & SRE Squad mà không chạy vòng lặp LLM viết file."""
    from src.api.chat.execution import execute_default_orchestrator
    from src.agents import intent_router

    # The fast path needs confidence >= 0.80; pin it so the test never calls an LLM.
    real_classify = intent_router.classify_intent

    async def confident_classify(message):
        result = await real_classify(message)
        result.confidence = 0.9
        return result

    monkeypatch.setattr(intent_router, "classify_intent", confident_classify)
    prompt = "Xây dựng hệ thống giám sát tải cao và cảnh báo tự động qua Prometheus/Grafana khi CPU hoặc RAM máy chủ vượt ngưỡng 85%."

    result = await execute_default_orchestrator(
        session_id="test_sess_fast_dispatch",
        message=prompt,
        chat_history=[]
    )

    assert "team-receipt" in result["output"]
    assert "Operations & SRE Squad" in result["output"]
    assert len(result["intermediate_steps"]) == 1
    action, obs = result["intermediate_steps"][0]
    assert obs["crew_id"] == "crew_operations"
    assert obs["status"] == "ASSIGNED"
    assert len(obs["tasks"]) >= 3

@pytest.mark.anyio
async def test_dynamic_routing_for_future_crew():
    """Kiểm tra Laya tự động nhận diện và định tuyến cho một team mới tạo trong tương lai mà không cần sửa code."""
    from src.memory.db import memory_db
    from src.agents.collaboration.goal_delegator import classify_and_route_crew_goal

    # Tạo giả lập một team mới: crew_legal
    memory_db.crew_repo.create_crew(
        crew_id="crew_legal",
        name="Legal & Compliance Squad",
        chief_of_staff_id="emp_legal_cos",
        description="Rà soát hợp đồng pháp lý, thẩm định tuân thủ GDPR, chính sách bảo mật và điều khoản dịch vụ",
        domain_type="LEGAL_COMPLIANCE"
    )

    res = classify_and_route_crew_goal("Thẩm định hợp đồng bảo mật dữ liệu khách hàng theo tiêu chuẩn GDPR.")
    assert res["crew_id"] == "crew_legal"
    assert "Legal" in res["crew_name"]
    assert res["confidence"] >= 0.40

