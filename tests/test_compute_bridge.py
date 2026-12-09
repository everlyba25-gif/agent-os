import pytest
import uuid
from src.compute.bridge import ComputeBridge, MAX_COMPUTE_TURNS

@pytest.mark.anyio
async def test_compute_bridge_permissions(isolate_db):
    bridge = ComputeBridge()
    agent_id = "emp_qa_tester"

    # Default: shell is False, files is True
    assert bridge.check_permission(agent_id, "shell") is False
    assert bridge.check_permission(agent_id, "files") is True

    # Try executing shell when disabled
    call_id = f"call_{uuid.uuid4().hex[:6]}"
    resp = await bridge.execute_compute(call_id, agent_id, "chạy lệnh bash ls -la")
    assert "vô hiệu hóa vì lý do an toàn" in resp

    # Enable shell and re-test
    isolate_db.set_agent_compute_permissions(agent_id, allow_shell=True)
    assert bridge.check_permission(agent_id, "shell") is True

@pytest.mark.anyio
async def test_compute_bridge_max_turns_limit(isolate_db):
    bridge = ComputeBridge()
    agent_id = "emp_developer"
    call_id = f"call_{uuid.uuid4().hex[:6]}"

    # Execute MAX_COMPUTE_TURNS times
    for i in range(MAX_COMPUTE_TURNS):
        resp = await bridge.execute_compute(call_id, agent_id, f"tra cứu tài liệu lần {i}")
        assert "đạt giới hạn" not in resp

    # 7th turn should be blocked by turn limit
    overflow_resp = await bridge.execute_compute(call_id, agent_id, "tra cứu thêm lần nữa")
    assert "đạt giới hạn tối đa 6 lượt tính toán" in overflow_resp

    # Clear session and verify reset
    bridge.clear_call_session(call_id)
    assert bridge.get_turn_count(call_id) == 0

@pytest.mark.anyio
async def test_compute_bridge_kanban_and_spaces_intent(isolate_db):
    bridge = ComputeBridge()
    agent_id = "emp_developer"
    call_id = f"call_{uuid.uuid4().hex[:6]}"

    # Test creating Kanban task via voice
    resp = await bridge.execute_compute(call_id, agent_id, "tạo task kiểm thử WebRTC audio stream")
    assert "Đã ghi nhận và tạo nhiệm vụ mới trên Kanban" in resp

    # Verify task in DB
    tasks = isolate_db.get_tasks_by_status()
    assert any("kiểm thử WebRTC audio stream" in t["title"] for t in tasks)

    # Test Living Spaces reviews query
    spaces_resp = await bridge.execute_compute(call_id, agent_id, "kiểm tra bản nháp review trong space")
    assert ("Hiện không có bản thảo nào" in spaces_resp) or ("bản thảo đang chờ duyệt" in spaces_resp)
