import pytest
from fastapi.testclient import TestClient
from src.api.main import app

VALID_SDP_OFFER = (
    "v=0\r\n"
    "o=- 789012 2 IN IP4 127.0.0.1\r\n"
    "s=-\r\n"
    "t=0 0\r\n"
    "m=audio 9 UDP/TLS/RTP/SAVPF 111\r\n"
    "c=IN IP4 127.0.0.1\r\n"
    "a=sendrecv\r\n"
)

def test_voice_api_full_flow(isolate_db):
    client = TestClient(app)
    session_id = "test_api_voice_session_99"
    agent_id = "emp_developer"

    # 1. Begin call
    begin_resp = client.post("/api/voice/calls/begin", json={
        "session_id": session_id,
        "agent_id": agent_id,
        "sdp": VALID_SDP_OFFER
    })
    assert begin_resp.status_code == 200
    data = begin_resp.json()
    call_id = data["id"]
    assert data["status"] == "initiated"
    assert "sdp" in data

    # 2. Activate call
    act_resp = client.post(f"/api/voice/calls/{call_id}/activate")
    assert act_resp.status_code == 200
    assert act_resp.json()["status"] == "active"

    # 3. In-call Compute delegation
    comp_resp = client.post(f"/api/voice/calls/{call_id}/compute", json={
        "tool_call_id": "tool_01",
        "request": "tạo task nghiên cứu WebRTC Audio"
    })
    assert comp_resp.status_code == 200
    assert "Đã ghi nhận và tạo nhiệm vụ mới trên Kanban" in comp_resp.json()["result"]

    # 4. End call with transcript
    end_resp = client.post(f"/api/voice/calls/{call_id}/end", json={
        "transcript": "User: Cần chuẩn bị tài liệu gì?\nAI: Chúng ta thống nhất dùng Opus codec.\n"
    })
    assert end_resp.status_code == 200
    end_data = end_resp.json()
    assert end_data["status"] == "ended"
    assert "receipt" in end_data

    # 5. Fetch call details & receipt
    get_call = client.get(f"/api/voice/calls/{call_id}")
    assert get_call.status_code == 200
    assert get_call.json()["id"] == call_id

    get_receipt = client.get(f"/api/voice/receipts/{call_id}")
    assert get_receipt.status_code == 200
    assert get_receipt.json()["call_id"] == call_id

def test_compute_api_permissions_and_action(isolate_db):
    client = TestClient(app)
    agent_id = "emp_researcher"

    # 1. Get permissions
    get_p = client.get(f"/api/compute/permissions/{agent_id}")
    assert get_p.status_code == 200
    assert get_p.json()["allow_shell"] is False

    # 2. Update permissions
    update_p = client.put(f"/api/compute/permissions/{agent_id}", json={
        "enabled": True,
        "allow_browser": True,
        "allow_files": True,
        "allow_shell": True
    })
    assert update_p.status_code == 200
    assert update_p.json()["permissions"]["allow_shell"] is True

    # 3. Direct action endpoint
    act_resp = client.post("/api/compute/action", json={
        "agent_id": agent_id,
        "request": "tra cứu Living Space tài liệu"
    })
    assert act_resp.status_code == 200
    assert "result" in act_resp.json()

def test_offline_voice_turn_and_stt(isolate_db):
    client = TestClient(app)
    call_id = "call_offline_test_01"
    session_id = "test_offline_session"
    agent_id = "emp_developer"

    isolate_db.create_voice_call(call_id, session_id, agent_id)

    # 1. Offline turn with compute task creation
    turn_resp = client.post("/api/voice/offline/turn", json={
        "call_id": call_id,
        "session_id": session_id,
        "agent_id": agent_id,
        "text": "tạo task triển khai Whisper local audio"
    })
    assert turn_resp.status_code == 200
    data = turn_resp.json()
    assert "Đã ghi nhận và tạo nhiệm vụ mới trên Kanban" in data["response_text"]
    assert "audio_url" in data

    # 2. STT endpoint with empty file returns empty string safely
    stt_resp = client.post("/api/voice/stt/transcribe")
    assert stt_resp.status_code == 200
    assert stt_resp.json()["text"] == ""
