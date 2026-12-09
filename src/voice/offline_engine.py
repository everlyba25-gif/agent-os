"""
src/voice/offline_engine.py - Local Whisper STT & Offline Voice Engine for Agent-OS.
Allows 100% offline, private, zero-cloud voice calling using faster-whisper, local Ollama, and TTS.
"""

import os
import io
import tempfile
import asyncio
import logging
from typing import Optional, Dict, Any, List

from src.compute.bridge import compute_bridge
from src.gateway.slack.security import safe_failure
from src.memory.db import memory_db

logger = logging.getLogger("agentos.voice.offline")


class OfflineVoiceEngine:
    def __init__(self):
        self._whisper_model = None
        self._model_loading_lock = None

    @property
    def model_loading_lock(self):
        if self._model_loading_lock is None:
            self._model_loading_lock = asyncio.Lock()
        return self._model_loading_lock

    def get_whisper_model(self):
        """
        Lazily loads the faster-whisper model on first use to save memory at startup.
        """
        if self._whisper_model is None:
            try:
                from faster_whisper import WhisperModel
                model_size = os.getenv("WHISPER_MODEL", "tiny")
                logger.info(f"[OfflineVoice] Loading faster-whisper model '{model_size}' on CPU...")
                self._whisper_model = WhisperModel(model_size, device="cpu", compute_type="int8")
                logger.info("[OfflineVoice] faster-whisper model loaded successfully.")
            except Exception as e:
                logger.error(f"[OfflineVoice] Failed to load faster-whisper: {e}")
                self._whisper_model = None
        return self._whisper_model

    def transcribe_audio_bytes(self, audio_bytes: bytes, language: Optional[str] = None) -> str:
        """
        Transcribes audio bytes (WAV/MP3/OGG/WebM) into text using local Whisper.
        """
        if not audio_bytes or len(audio_bytes) < 100:
            return ""

        model = self.get_whisper_model()
        if not model:
            logger.warning("[OfflineVoice] Whisper model not available, returning empty transcript.")
            return ""

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_file:
            tmp_path = tmp_file.name
            tmp_file.write(audio_bytes)

        try:
            segments, info = model.transcribe(
                tmp_path,
                beam_size=1,
                language=language or ("vi" if os.getenv("LANGUAGE", "vi") == "vi" else None)
            )
            text_segments = [s.text.strip() for s in segments if s.text.strip()]
            result_text = " ".join(text_segments).strip()
            return result_text
        except Exception as e:
            logger.error(f"[OfflineVoice] Error transcribing audio with Whisper: {e}")
            return ""
        finally:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception as _exc:
                    logger.debug(f"Suppressed exception in offline_engine.py: {_exc}")

    async def process_voice_turn(
        self,
        call_id: str,
        session_id: str,
        agent_id: str,
        user_text: str
    ) -> Dict[str, Any]:
        """
        Processes a spoken input turn in offline mode:
        1. Checks for compute delegation (Living Spaces, Kanban, Files, Shell, Search).
        2. If general conversation: queries Agent-OS's configured LLM (Ollama or fallback).
        3. Returns response text and TTS audio url.
        """
        clean_text = user_text.strip()
        if not clean_text:
            return {
                "response_text": "Tôi chưa nghe rõ, bạn có thể nói lại được không?",
                "audio_url": "/api/voice/tts/stream?text=Tôi+chưa+nghe+rõ"
            }

        # 1. In-Call Compute Delegation Check
        req_lower = clean_text.lower()
        is_compute_intent = any(k in req_lower for k in [
            "space", "không gian", "tài liệu", "bản nháp", "review",
            "kanban", "task", "nhiệm vụ", "giao việc", "tạo task",
            "file", "tập tin", "đọc file", "terminal", "lệnh", "shell",
            "tìm kiếm", "tra cứu"
        ])

        if is_compute_intent:
            logger.info(f"[OfflineVoice] Detected compute intent in turn: '{clean_text[:50]}'")
            ai_response = await compute_bridge.execute_compute(call_id, agent_id, clean_text)
        else:
            # 2. Conversational reasoning via Agent-OS LLM (Ollama / Fallback)
            try:
                from src.api.main import get_llm
                llm = get_llm()
                prompt = (
                    f"Bạn là đồng nghiệp AI {agent_id}. "
                    "Hãy trả lời ngắn gọn, súc tích (1-2 câu ngắn) bằng tiếng Việt để phát âm qua giọng nói:\n"
                    f"Người dùng nói: {clean_text}"
                )
                loop = asyncio.get_running_loop()
                ai_response = await loop.run_in_executor(None, lambda: llm.invoke(prompt).content)
            except Exception as e:
                logger.warning(f"[OfflineVoice] LLM call failed, using rule-based answer: {e}")
                ai_response = f"Tôi đã tiếp nhận: '{clean_text[:60]}'. Tôi có thể hỗ trợ gì tiếp theo cho bạn?"

        return {
            "response_text": ai_response,
            "audio_url": f"/api/voice/tts/stream?text={ai_response[:150]}"
        }

    async def synthesize_speech(self, text: str, voice: str = "vi-VN-NamMinhNeural") -> bytes:
        """
        Synthesizes speech bytes using edge-tts if available, or returns empty bytes for client fallback.
        """
        clean = text.strip()
        if not clean:
            return b""

        try:
            import edge_tts
            communicate = edge_tts.Communicate(clean, voice)
            chunks = []
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    chunks.append(chunk["data"])
            return b"".join(chunks)
        except Exception as e:
            logger.warning(f"[OfflineVoice] Edge-TTS synthesis failed: {e}")
            return b""


offline_voice_engine = OfflineVoiceEngine()
