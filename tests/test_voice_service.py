import pytest
from src.voice.service import VoiceService

VALID_SDP_OFFER = (
    "v=0\r\n"
    "o=- 456789 2 IN IP4 127.0.0.1\r\n"
    "s=-\r\n"
    "t=0 0\r\n"
    "m=audio 9 UDP/TLS/RTP/SAVPF 111\r\n"
    "c=IN IP4 127.0.0.1\r\n"
    "a=sendrecv\r\n"
)

@pytest.mark.anyio
async def test_voice_service_full_lifecycle(isolate_db):
    service = VoiceService()
    session_id = "test_voice_turn_101"
    agent_id = "emp_developer"

    # 1. Invalid SDP offer should raise ValueError
    with pytest.raises(ValueError):
        await service.begin_call(session_id, agent_id, "invalid_sdp_string")

    # 2. Begin Call
    res = await service.begin_call(session_id, agent_id, VALID_SDP_OFFER)
    call_id = res["id"]
    assert res["status"] == "initiated"
    assert res["sdp"].startswith("v=0")
    assert "m=audio" in res["sdp"]

    # 3. Activate Call
    act = service.activate_call(call_id)
    assert act["status"] == "active"

    # 4. In-Call Compute Delegation
    comp_res = await service.delegate_compute(
        call_id=call_id,
        tool_call_id="call_tool_001",
        request="kiểm tra bản nháp review trong space"
    )
    assert isinstance(comp_res, str)
    assert len(comp_res) > 0

    # 5. End Call with transcript
    transcript = (
        "User: Chào bạn, hãy kiểm tra dự án này\n"
        "AI: Tôi đã kiểm tra xong, chúng ta thống nhất sẽ triển khai WebRTC audio.\n"
        "User: Đồng ý, hãy tạo task kiểm thử tính năng này nhé.\n"
    )
    end_res = await service.end_call(call_id, transcript)
    assert end_res["status"] == "ended"
    assert end_res["call"]["duration_seconds"] >= 0

    receipt = end_res["receipt"]
    assert receipt["call_id"] == call_id
    assert len(receipt["confirmed_decisions"]) >= 1
    assert any("thống nhất" in d or "đồng ý" in d.lower() for d in receipt["confirmed_decisions"])

    # Verify receipt retrieval
    fetched = service.get_receipt(call_id)
    assert fetched is not None
    assert fetched["call_id"] == call_id
