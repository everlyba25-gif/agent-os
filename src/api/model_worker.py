"""
model_worker.py — Lightweight persistent local worker daemon keeping heavy ML models
(Whisper STT & Piper ONNX TTS) warm in RAM across workflow / for_each invocations.

Run standalone:
    venv/bin/python -m src.api.model_worker --port 8055
"""

import argparse
import logging
import os
import threading
from collections import OrderedDict
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

logger = logging.getLogger(__name__)
app = FastAPI(title="Agent-OS Persistent Model Worker", version="1.0.0")

_MODEL_LOCK = threading.Lock()
_WHISPER_CACHE: "OrderedDict[str, Any]" = OrderedDict()
_MAX_WHISPER_MODELS = 2


class TranscribeRequest(BaseModel):
    input_path: str
    language: Optional[str] = None
    model_size: str = "base"


def _get_whisper_model(model_size: str):
    with _MODEL_LOCK:
        if model_size in _WHISPER_CACHE:
            _WHISPER_CACHE.move_to_end(model_size)
            return _WHISPER_CACHE[model_size]

        from faster_whisper import WhisperModel
        cpu_threads = min(8, max(2, (os.cpu_count() or 4) // 2))
        model = WhisperModel(model_size, device="cpu", compute_type="int8", cpu_threads=cpu_threads)
        _WHISPER_CACHE[model_size] = model
        if len(_WHISPER_CACHE) > _MAX_WHISPER_MODELS:
            _WHISPER_CACHE.popitem(last=False)
        return model


@app.get("/health")
def health():
    return {
        "status": "ok",
        "loaded_whisper_models": list(_WHISPER_CACHE.keys()),
    }


@app.post("/whisper/transcribe")
def whisper_transcribe(req: TranscribeRequest) -> Dict[str, Any]:
    if not os.path.isfile(req.input_path):
        raise HTTPException(status_code=404, detail=f"Audio file not found: {req.input_path}")

    model = _get_whisper_model(req.model_size)
    segments_gen, info = model.transcribe(
        req.input_path,
        language=req.language,
        beam_size=5,
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=500, speech_pad_ms=200),
    )
    segments = [
        {
            "id": idx,
            "start": round(seg.start, 3),
            "end": round(seg.end, 3),
            "text": seg.text.strip(),
        }
        for idx, seg in enumerate(segments_gen)
    ]
    return {
        "language": info.language,
        "duration_seconds": round(info.duration, 3),
        "segments": segments,
    }


def main():
    parser = argparse.ArgumentParser(description="Run persistent local ML model worker.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=int(os.getenv("MODEL_WORKER_PORT", "8055")))
    args = parser.parse_args()

    import uvicorn
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()
