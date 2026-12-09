import os
import asyncio
from fastapi import APIRouter, Request, HTTPException
import logging
from src.memory.db import memory_db
from src.agents.laya_config import laya_config

logger = logging.getLogger(__name__)
gateway_router = APIRouter()

from src.gateway.slack.router import slack_gateway_router
gateway_router.include_router(slack_gateway_router)

EMPLOYEE_TRIAGE_CANDIDATES = {
    "emp_lead_pm": "lập kế hoạch dự án, phân chia công việc, roadmap, sprint planning, project manager, planning features",
    "emp_developer": "lập trình, viết code, sửa lỗi bug, backend, frontend, terminal, code, programming, implementation, fix error",
    "emp_researcher": "tìm kiếm, tra cứu tài liệu, nghiên cứu, đọc bài báo, tổng hợp thông tin, research, search, papers",
    "emp_qa": "kiểm thử, rà soát mã nguồn, kiểm tra bảo mật, test, QA review, code review, security audit"
}


def get_triage_candidates() -> dict[str, str]:
    """
    Returns AI employee triage criteria candidates. Preserves calibrated criteria
    for core roles and dynamically registers any newly created custom employees from DB.
    """
    candidates = dict(EMPLOYEE_TRIAGE_CANDIDATES)
    try:
        emps = memory_db.get_employees()
        if emps:
            for emp in emps:
                emp_id = emp.get("id")
                if not emp_id or emp.get("is_human") or emp_id == "emp_human" or "test" in str(emp_id):
                    continue
                if emp_id not in candidates:
                    role = emp.get("role_title", emp.get("role", ""))
                    soul = emp.get("soul_markdown", emp.get("system_prompt", ""))
                    snippet = soul.split(".")[0] if "." in soul else soul[:100]
                    candidates[emp_id] = f"{role}: {snippet}"
    except Exception as e:
        logger.debug(f"[Gateway] Error loading dynamic employee candidates: {e}")
    return candidates


def triage_incoming_message(text: str) -> tuple[str, str]:
    """
    Uses Laya System 1 to triage incoming messages to the best AI employee.
    Returns: (employee_id, urgency_label)
    """
    try:
        from src.agents.laya_engine import get_laya_engine
        engine = get_laya_engine()
        candidates = get_triage_candidates()
        intent_res = engine.classify_intent(
            text=text,
            candidates=candidates,
            question_instruction="Which AI employee is best suited to handle this user request?",
            min_confidence=laya_config.confidence_triage_min
        )
        urgency_res = engine.score_urgency(text)
        assigned = intent_res.get("choice", laya_config.default_fallback_agent)
        urgency = urgency_res.get("urgency", laya_config.default_fallback_urgency)
        return assigned, urgency
    except Exception as e:
        logger.warning(f"[Gateway] Laya triage fallback to default employee: {e}")
        return laya_config.default_fallback_agent, laya_config.default_fallback_urgency


@gateway_router.post("/webhook/telegram")
async def telegram_webhook(request: Request):
    """
    Unified Webhook for Telegram.
    Expects standard Telegram Update object.
    """
    secret = os.getenv("GATEWAY_SECRET")
    # In a real scenario, you'd check request headers (X-Telegram-Bot-Api-Secret-Token)
    token = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
    if secret and token != secret:
        raise HTTPException(status_code=403, detail="Unauthorized gateway access")
        
    try:
        update = await request.json()
        if "message" in update and "text" in update["message"]:
            chat_id = str(update["message"]["chat"]["id"])
            text = update["message"]["text"]
            
            # Security: Gateway Access Control
            telegram_bot_id = os.getenv("TELEGRAM_BOT_ID", "")
            if telegram_bot_id:
                allowed_list = [uid.strip() for uid in telegram_bot_id.split(",")]
                if chat_id not in allowed_list:
                    logger.warning(f"Blocked unauthorized access from Telegram ID {chat_id}")
                    raise HTTPException(status_code=403, detail="Your ID is not in the allowlist.")
            
            logger.info(f"Received Telegram message from {chat_id}: {text}")
            
            # Handle Direct /approve command
            stripped_text = text.strip()
            if stripped_text.startswith("/approve"):
                parts = stripped_text.split()
                if len(parts) >= 2 and parts[1].isdigit():
                    target_task_id = int(parts[1])
                    from src.api.kanban_router import hand_off_task_api
                    try:
                        res = await hand_off_task_api(target_task_id, {
                            "notes": f"Phê duyệt trực tiếp qua Telegram bởi User {chat_id}"
                        })
                        
                        tg_token = os.getenv("TELEGRAM_BOT_TOKEN", "")
                        if tg_token:
                            import httpx
                            url = f"https://api.telegram.org/bot{tg_token}/sendMessage"
                            reply_text = f"✅ <b>Đã phê duyệt Task #{target_task_id} thành công!</b>\nCác tasks tiếp theo đã được mở khóa và kích hoạt."
                            try:
                                async with httpx.AsyncClient(timeout=5.0) as client:
                                    await client.post(url, json={"chat_id": chat_id, "text": reply_text, "parse_mode": "HTML"})
                            except Exception as tg_send_err:
                                logger.warning(f"Failed to send Telegram confirmation: {tg_send_err}")
                        return {"status": "ok", "action": "approved", "task_id": target_task_id}
                    except Exception as app_err:
                        logger.error(f"Failed to approve task from Telegram: {app_err}")

            # 1. Store incoming message in DB
            session_id = f"tg_{chat_id}"
            memory_db.add_message(session_id, "user", text)
            
            # 2. Triage via Laya System 1 asynchronously (non-blocking) and add to Kanban Board
            assigned_agent, urgency = await asyncio.to_thread(triage_incoming_message, text)
            memory_db.add_kanban_task(
                title=f"Reply to Telegram User {chat_id}",
                description=f"User says: {text}\n[Urgency: {urgency.upper()}]",
                assigned_agent=assigned_agent
            )
            
            from src.agents.orchestrator import trigger_orchestrator
            from src.api.main import get_llm
            trigger_orchestrator(get_llm)
            
        return {"status": "ok"}
    except Exception as e:
        logger.error(f"Error processing Telegram webhook: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
