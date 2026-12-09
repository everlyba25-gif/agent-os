"""
src/api/voice_router.py - FastAPI router for Realtime WebRTC Voice Calling.
Handles SDP negotiation, activation, compute delegation, and Voice Receipts.
"""

from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from src.voice.service import voice_service
from src.memory.db import memory_db

voice_router = APIRouter(prefix="/api/voice", tags=["voice"])


class CallBeginRequest(BaseModel):
    session_id: str
    agent_id: Optional[str] = "emp_developer"
    sdp: str


class CallComputeRequest(BaseModel):
    tool_call_id: Optional[str] = "tool_call"
    request: str


class CallEndRequest(BaseModel):
    transcript: Optional[str] = ""


@voice_router.post("/calls/begin")
async def begin_voice_call(req: CallBeginRequest):
    try:
        res = await voice_service.begin_call(
            session_id=req.session_id,
            agent_id=req.agent_id or "emp_developer",
            sdp_offer=req.sdp
        )
        return res
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to initiate voice call: {e}")


@voice_router.post("/calls/{call_id}/activate")
async def activate_voice_call(call_id: str):
    try:
        res = voice_service.activate_call(call_id)
        return {"status": "active", "call": res}
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@voice_router.post("/calls/{call_id}/compute")
async def delegate_voice_compute(call_id: str, req: CallComputeRequest):
    try:
        output = await voice_service.delegate_compute(
            call_id=call_id,
            tool_call_id=req.tool_call_id or "call_tool",
            request=req.request
        )
        return {"result": output}
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@voice_router.post("/calls/{call_id}/end")
async def end_voice_call(call_id: str, req: CallEndRequest):
    try:
        res = await voice_service.end_call(
            call_id=call_id,
            transcript=req.transcript or ""
        )
        return res
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@voice_router.get("/calls/{call_id}")
async def get_voice_call(call_id: str):
    call = memory_db.get_voice_call(call_id)
    if not call:
        raise HTTPException(status_code=404, detail=f"Voice call '{call_id}' not found.")
    return call


@voice_router.get("/receipts/{call_id}")
async def get_voice_receipt(call_id: str):
    receipt = voice_service.get_receipt(call_id)
    if not receipt:
        raise HTTPException(status_code=404, detail=f"Receipt for call '{call_id}' not found.")
    return receipt


@voice_router.get("/calls")
async def list_voice_calls(session_id: Optional[str] = None):
    return memory_db.list_voice_calls(session_id=session_id)


# ─── Local Whisper STT & Offline Voice Engine Endpoints ──────────────────────
from fastapi import UploadFile, File, Response, Query
from src.voice.offline_engine import offline_voice_engine


class AudioTranscribeRequest(BaseModel):
    audio_base64: Optional[str] = None
    language: Optional[str] = "vi"


class OfflineTurnRequest(BaseModel):
    call_id: str
    session_id: str
    agent_id: Optional[str] = "emp_developer"
    text: str


@voice_router.post("/stt/transcribe")
async def transcribe_audio_file(
    file: Optional[UploadFile] = File(None),
    language: Optional[str] = Query("vi")
):
    """
    Transcribes audio using local faster-whisper on CPU/GPU.
    """
    try:
        if file:
            audio_bytes = await file.read()
        else:
            return {"text": ""}
        text = offline_voice_engine.transcribe_audio_bytes(audio_bytes, language=language)
        return {"text": text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Transcription failed: {e}")


@voice_router.post("/offline/turn")
async def handle_offline_voice_turn(req: OfflineTurnRequest):
    """
    Processes a voice turn in offline mode: handles compute intent or Ollama LLM.
    """
    try:
        res = await offline_voice_engine.process_voice_turn(
            call_id=req.call_id,
            session_id=req.session_id,
            agent_id=req.agent_id or "emp_developer",
            user_text=req.text
        )
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process offline turn: {e}")


@voice_router.get("/tts/stream")
async def stream_tts_speech(
    text: str = Query(...),
    voice: Optional[str] = Query("vi-VN-NamMinhNeural")
):
    """
    Synthesizes and streams spoken audio.
    """
    try:
        audio_bytes = await offline_voice_engine.synthesize_speech(text, voice or "vi-VN-NamMinhNeural")
        if not audio_bytes:
            return Response(content=b"", status_code=204)
        return Response(content=audio_bytes, media_type="audio/mpeg")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TTS synthesis failed: {e}")
