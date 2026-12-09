"""
src/voice/service.py - Realtime WebRTC Voice Service Engine for Agent-OS.
Handles WebRTC call lifecycles, SDP negotiations, in-call compute delegation, and Voice Receipts.
Inspired by OpenDots' VoiceService architecture.
"""

import os
import re
import time
import uuid
import asyncio
import logging
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field

from src.memory.db import memory_db
from src.compute.bridge import compute_bridge
from src.gateway.slack.security import safe_failure

logger = logging.getLogger("agentos.voice.service")

DEFAULT_MOCK_ANSWER_SDP = (
    "v=0\r\n"
    "o=- 1234567890 2 IN IP4 127.0.0.1\r\n"
    "s=-\r\n"
    "t=0 0\r\n"
    "m=audio 9 UDP/TLS/RTP/SAVPF 111\r\n"
    "c=IN IP4 127.0.0.1\r\n"
    "a=rtcp:9 IN IP4 127.0.0.1\r\n"
    "a=rtpmap:111 opus/48000/2\r\n"
    "a=fmtp:111 minptime=10;useinbandfec=1\r\n"
    "a=sendrecv\r\n"
)


@dataclass
class CallSession:
    call_id: str
    session_id: str
    agent_id: str
    started_at: float
    deadline_task: Optional[asyncio.Task] = None
    provider_id: Optional[str] = None


class VoiceService:
    def __init__(self):
        self._active_sessions: Dict[str, CallSession] = {}

    def get_session(self, call_id: str) -> Optional[CallSession]:
        return self._active_sessions.get(call_id)

    async def begin_call(
        self,
        session_id: str,
        agent_id: str,
        sdp_offer: str
    ) -> Dict[str, Any]:
        """
        Initiates a new voice call with SDP offer/answer negotiation.
        """
        if not sdp_offer or not sdp_offer.startswith("v=0") or "m=audio" not in sdp_offer:
            raise ValueError("An audio WebRTC SDP offer is required.")

        call_id = f"call_{uuid.uuid4().hex[:12]}"
        now = time.time()

        # 1. Create call in DB
        memory_db.create_voice_call(call_id, session_id, agent_id)

        session = CallSession(
            call_id=call_id,
            session_id=session_id,
            agent_id=agent_id,
            started_at=now
        )
        self._active_sessions[call_id] = session

        # 2. WebRTC Provider Negotiation (OpenAI Realtime or Local Audio Gateway)
        voice_key = os.getenv("VOICE_API_KEY") or os.getenv("OPENAI_API_KEY")
        answer_sdp = DEFAULT_MOCK_ANSWER_SDP

        if voice_key and voice_key.startswith("sk-"):
            try:
                import httpx
                url = os.getenv("VOICE_GATEWAY_URL", "https://api.openai.com/v1/realtime/calls")
                headers = {"Authorization": f"Bearer {voice_key}"}
                
                # Form-data with SDP offer and session configuration
                files = {"sdp": ("offer.sdp", sdp_offer, "application/sdp")}
                data = {
                    "model": os.getenv("VOICE_MODEL", "gpt-4o-realtime-preview"),
                    "voice": os.getenv("VOICE_NAME", "alloy")
                }
                async with httpx.AsyncClient(timeout=15.0) as client:
                    resp = await client.post(url, headers=headers, data=data, files=files)
                    if resp.status_code == 200:
                        body = resp.text
                        if body.startswith("v=0") and "m=audio" in body:
                            answer_sdp = body
                            location = resp.headers.get("location")
                            if location:
                                session.provider_id = location.split("/")[-1]
            except Exception as e:
                logger.warning(f"[VoiceService] Realtime provider negotiation failed, falling back to local SDP: {e}")

        return {
            "id": call_id,
            "session_id": session_id,
            "agent_id": agent_id,
            "sdp": answer_sdp,
            "status": "initiated"
        }

    def activate_call(self, call_id: str) -> Dict[str, Any]:
        """
        Activates call session once WebRTC PeerConnection connects.
        Starts 15-minute auto-expiry timer.
        """
        call = memory_db.get_voice_call(call_id)
        if not call:
            raise KeyError(f"Voice call '{call_id}' not found.")

        updated = memory_db.update_voice_call_status(call_id, "active")

        session = self._active_sessions.get(call_id)
        if session:
            # Set 15-min timeout deadline (15 * 60s)
            async def auto_expire():
                await asyncio.sleep(15 * 60)
                await self.end_call(call_id, "Cuộc gọi tự động kết thúc sau 15 phút.")

            session.deadline_task = asyncio.create_task(auto_expire())

        return updated or {}

    async def delegate_compute(self, call_id: str, tool_call_id: str, request: str) -> str:
        """
        Handles in-call compute delegation from voice model.
        """
        call = memory_db.get_voice_call(call_id)
        if not call:
            raise KeyError(f"Voice call '{call_id}' not found.")

        agent_id = call.get("agent_id", "emp_developer")
        logger.info(f"[VoiceService] Delegating compute for call {call_id} [{agent_id}]: {request}")

        result = await compute_bridge.execute_compute(call_id, agent_id, request)
        return result

    async def end_call(self, call_id: str, transcript: str = "") -> Dict[str, Any]:
        """
        Ends the call, cancels deadlines, computes duration, generates and persists Voice Receipt.
        """
        session = self._active_sessions.pop(call_id, None)
        if session and session.deadline_task:
            session.deadline_task.cancel()

        compute_bridge.clear_call_session(call_id)

        call = memory_db.get_voice_call(call_id)
        if not call:
            raise KeyError(f"Voice call '{call_id}' not found.")

        duration = 0
        if session:
            duration = max(1, int(time.time() - session.started_at))
        elif call.get("started_at"):
            # Estimate from DB
            duration = max(1, call.get("duration_seconds", 1))

        # Update call to ended
        updated_call = memory_db.update_voice_call_status(
            call_id=call_id,
            status="ended",
            duration_seconds=duration,
            transcript=transcript
        )

        session_id = call.get("session_id", "default_session")
        agent_id = call.get("agent_id", "emp_developer")

        # Generate Voice Receipt
        receipt_id = f"rcpt_{uuid.uuid4().hex[:12]}"
        receipt_data = self._summarize_receipt(duration, transcript, agent_id)

        receipt = memory_db.save_voice_call_receipt(
            receipt_id=receipt_id,
            call_id=call_id,
            session_id=session_id,
            agent_id=agent_id,
            duration_seconds=duration,
            summary=receipt_data["summary"],
            confirmed_decisions=receipt_data["confirmed_decisions"],
            action_items=receipt_data["action_items"]
        )

        # Sync to chat history
        decisions_str = "\n".join([f"• {d}" for d in receipt_data["confirmed_decisions"]]) or "• Không có"
        actions_str = "\n".join([f"• {a.get('task')} (Gán cho: {a.get('assignee')})" for a in receipt_data["action_items"]]) or "• Không có"
        chat_msg = (
            f"📞 **Biên bản cuộc gọi WebRTC ({duration}s - {agent_id})**\n\n"
            f"**Tóm tắt:** {receipt_data['summary']}\n\n"
            f"**Quyết định đã xác nhận:**\n{decisions_str}\n\n"
            f"**Đầu việc tiếp theo:**\n{actions_str}"
        )
        try:
            memory_db.add_message(session_id, "assistant", chat_msg)
        except Exception as e:
            logger.warning(f"[VoiceService] Failed to sync call receipt to session history: {e}")

        return {
            "status": "ended",
            "call": updated_call,
            "receipt": receipt
        }

    def get_receipt(self, call_id: str) -> Optional[Dict[str, Any]]:
        return memory_db.get_voice_call_receipt(call_id)

    def _summarize_receipt(self, duration: int, transcript: str, agent_id: str) -> Dict[str, Any]:
        """
        Synthesizes a structured Voice Receipt from call transcript.
        Extracts summary, confirmed decisions, and action items.
        """
        if not transcript or not transcript.strip():
            return {
                "summary": f"Cuộc gọi thoại đàm thoại kết thúc sau {duration} giây (không có nội dung chép lời).",
                "confirmed_decisions": [],
                "action_items": []
            }

        lines = [l.strip() for l in transcript.split("\n") if l.strip()]
        user_lines = [l for l in lines if l.lower().startswith("user:") or l.lower().startswith("người dùng:")]

        # Heuristic extraction
        summary = f"Cuộc gọi thoại kéo dài {duration} giây giữa người dùng và nhân viên {agent_id}."
        if user_lines:
            sample = user_lines[0].replace("User:", "").replace("Người dùng:", "").strip()
            summary += f" Chủ đề trao đổi chính: '{sample[:80]}'."

        confirmed_decisions = []
        action_items = []

        for line in lines:
            line_lower = line.lower()
            if any(k in line_lower for k in ["đồng ý", "thống nhất", "chốt", "quyết định", "duyệt", "confirm"]):
                clean = re.sub(r"^(ai:|user:|người dùng:)\s*", "", line, flags=re.IGNORECASE).strip()
                if clean and clean not in confirmed_decisions:
                    confirmed_decisions.append(clean[:120])
            if any(k in line_lower for k in ["sẽ làm", "cần làm", "giao việc", "tạo task", "triển khai", "kiểm thử"]):
                clean = re.sub(r"^(ai:|user:|người dùng:)\s*", "", line, flags=re.IGNORECASE).strip()
                if clean:
                    action_items.append({"task": clean[:100], "assignee": agent_id})

        return {
            "summary": summary,
            "confirmed_decisions": confirmed_decisions[:5],
            "action_items": action_items[:5]
        }


voice_service = VoiceService()
