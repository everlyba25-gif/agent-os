import pytest
from unittest.mock import patch, MagicMock
from src.gateway.router import triage_incoming_message, get_triage_candidates

def test_get_triage_candidates():
    candidates = get_triage_candidates()
    assert isinstance(candidates, dict)
    assert len(candidates) >= 2
    # Should include developer and researcher candidates
    assert any("developer" in k or "dev" in k for k in candidates)

def test_triage_developer_task():
    text = "Hệ thống bị crash lỗi 500 ở API /users, hãy kiểm tra và sửa code"
    agent, urgency = triage_incoming_message(text)
    assert agent == "emp_developer"
    assert urgency in ["low", "medium", "urgent", "critical"]

def test_triage_researcher_task():
    text = "Tìm kiếm tài liệu và phân tích các bài báo mới về DeepSeek V3"
    agent, urgency = triage_incoming_message(text)
    assert agent == "emp_researcher"

def test_triage_lead_pm_task():
    text = "Lập kế hoạch phân chia công việc cho sprint tiếp theo của tính năng thanh toán"
    agent, urgency = triage_incoming_message(text)
    assert agent == "emp_lead_pm"

def test_triage_fallback_on_failure():
    with patch("src.agents.laya_engine.get_laya_engine") as mock_engine:
        mock_instance = MagicMock()
        mock_instance.classify_intent.side_effect = Exception("Engine error")
        mock_instance.score_urgency.return_value = {"urgency": "medium", "score": 1}
        mock_engine.return_value = mock_instance
        agent, urgency = triage_incoming_message("Any input")
        assert agent == "emp_developer"
        assert urgency == "medium"

@pytest.mark.anyio
async def test_telegram_webhook_async_execution():
    from unittest.mock import AsyncMock, MagicMock
    import os
    from src.gateway.router import telegram_webhook
    secret = "test_telegram_secret"
    mock_req = MagicMock()
    mock_req.headers = {"X-Telegram-Bot-Api-Secret-Token": secret}
    mock_req.json = AsyncMock(return_value={
        "message": {
            "chat": {"id": 12345},
            "text": "Sửa lỗi 500 khi đăng nhập vào hệ thống"
        }
    })
    with patch("src.agents.orchestrator.trigger_orchestrator"), \
         patch.dict(os.environ, {"GATEWAY_SECRET": secret, "TELEGRAM_BOT_ID": ""}):
        res = await telegram_webhook(mock_req)
        assert res == {"status": "ok"}

