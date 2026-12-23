#!/usr/bin/env python3
"""
transcribe.py — Transcribe audio using faster-whisper.
Supports automatic chunking & parallel transcription for long audio files,
plus --time-offset for workflow for_each fan-out.
Outputs timestamped segments as JSON and optionally SRT subtitle format.
"""

import argparse
import concurrent.futures
import json
import os
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional, Tuple


def format_timestamp_srt(seconds: float) -> str:
    """Convert seconds to SRT timestamp format: HH:MM:SS,mmm"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def _probe_duration(file_path: str) -> float:
    """Return audio duration in seconds via ffprobe, or 0.0 if unavailable."""
    try:
        res = subprocess.run(
            ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", file_path],
            capture_output=True,
            text=True,
        )
        if res.returncode == 0:
            data = json.loads(res.stdout)
            return float((data.get("format") or {}).get("duration") or 0.0)
    except Exception:
        pass
    return 0.0


def _transcribe_single(
    model: Any,
    audio_path: str,
    language: Optional[str],
    time_offset: float = 0.0,
    beam_size: int = 5,
) -> Tuple[List[Dict[str, Any]], str, float]:
    """Transcribe a single audio file and shift timestamps by time_offset."""
    segments_gen, info = model.transcribe(
        audio_path,
        language=language,
        beam_size=max(1, int(beam_size)),
        vad_filter=True,
        vad_parameters=dict(
            min_silence_duration_ms=500,
            speech_pad_ms=200,
        ),
    )
    segments_list: List[Dict[str, Any]] = []
    for idx, segment in enumerate(segments_gen):
        start_t = round(float(segment.start) + time_offset, 3)
        end_t = round(float(segment.end) + time_offset, 3)
        seg_data = {
            "id": idx,
            "start": start_t,
            "end": end_t,
            "text": segment.text.strip(),
        }
        segments_list.append(seg_data)
        print(f"  [{start_t:.1f}s - {end_t:.1f}s] {seg_data['text']}")
    return segments_list, info.language, float(info.duration)


def _transcribe_parallel_chunks(
    model: Any,
    input_path: str,
    total_duration: float,
    chunk_seconds: float,
    language: Optional[str],
    workers: int,
    beam_size: int = 5,
) -> Tuple[List[Dict[str, Any]], str]:
    """Split long audio into temporary WAV chunks via ffmpeg and transcribe concurrently."""
    windows: List[Tuple[int, float, float]] = []
    start = 0.0
    idx = 0
    while start < total_duration - 0.1:
        end = min(total_duration, start + chunk_seconds)
        windows.append((idx, round(start, 3), round(end - start, 3)))
        idx += 1
        start += chunk_seconds

    print(
        f"Parallel STT mode: splitting {total_duration:.1f}s audio into {len(windows)} chunks "
        f"(~{chunk_seconds:.0f}s/chunk, workers={workers})..."
    )

    with tempfile.TemporaryDirectory(prefix="whisper_chunks_") as tmp_dir:
        chunk_jobs: List[Tuple[int, str, float]] = []
        for c_idx, c_start, c_dur in windows:
            chunk_wav = os.path.join(tmp_dir, f"stt_chunk_{c_idx:03d}.wav")
            cmd = [
                "ffmpeg",
                "-y",
                "-ss",
                str(c_start),
                "-t",
                str(c_dur),
                "-i",
                input_path,
                "-vn",
                "-acodec",
                "pcm_s16le",
                "-ar",
                "16000",
                "-ac",
                "1",
                chunk_wav,
            ]
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode != 0 or not os.path.isfile(chunk_wav):
                raise RuntimeError(f"ffmpeg failed creating STT chunk {c_idx}: {res.stderr}")
            chunk_jobs.append((c_idx, chunk_wav, c_start))

        chunk_results: List[Tuple[int, List[Dict[str, Any]], str]] = []
        max_w = max(1, min(workers, len(chunk_jobs)))
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_w) as executor:
            futures = {
                executor.submit(_transcribe_single, model, c_path, language, c_offset, beam_size): c_idx
                for c_idx, c_path, c_offset in chunk_jobs
            }
            for fut in concurrent.futures.as_completed(futures):
                c_idx = futures[fut]
                segs, det_lang, _ = fut.result()
                chunk_results.append((c_idx, segs, det_lang))

        chunk_results.sort(key=lambda item: item[0])
        merged: List[Dict[str, Any]] = []
        detected_lang = language or "en"
        for _, segs, det_lang in chunk_results:
            if det_lang and not language:
                detected_lang = det_lang
            for seg in segs:
                seg_copy = dict(seg)
                seg_copy["id"] = len(merged)
                merged.append(seg_copy)

        return merged, detected_lang


def main():
    if hasattr(os, "nice"):
        try:
            os.nice(10)
        except Exception:
            pass

    parser = argparse.ArgumentParser(description="Transcribe audio using faster-whisper")
    parser.add_argument("--input", "-i", required=True, help="Input audio file path")
    parser.add_argument("--output", "-o", required=True, help="Output JSON file path")
    parser.add_argument(
        "--language", "-l", default=None, help="Language code (e.g. 'en', 'vi'). Default: auto-detect"
    )
    parser.add_argument(
        "--model", "-m", default="base", help="Whisper model size: tiny, base, small, medium, large-v3 (default: base)"
    )
    parser.add_argument("--srt", default=None, help="Optional: also output SRT subtitle file at this path")
    parser.add_argument(
        "--skip-existing", action="store_true", help="Skip transcription if output JSON already exists and is non-empty"
    )
    parser.add_argument(
        "--time-offset", type=float, default=0.0, help="Timestamp offset in seconds to add to all segments"
    )
    parser.add_argument(
        "--chunk-seconds",
        type=float,
        default=300.0,
        help="Auto-split audio longer than this (seconds) for parallel STT (0 to disable, default: 300)",
    )
    parser.add_argument(
        "--workers", type=int, default=2, help="Parallel worker threads for chunked STT (default: 2)"
    )
    parser.add_argument(
        "--beam-size", type=int, default=5, help="Beam size for Whisper decoding (1=fastest greedy, default: 5)"
    )
    args = parser.parse_args()

    if args.skip_existing and os.path.isfile(args.output) and os.path.getsize(args.output) > 0:
        print(f"SKIPPED (cached): {args.output} already exists.")
        sys.exit(0)

    if not os.path.exists(args.input):
        print(f"Error: Input file '{args.input}' not found.", file=sys.stderr)
        sys.exit(1)

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("Error: faster-whisper is not installed.", file=sys.stderr)
        print("Install with: pip install faster-whisper", file=sys.stderr)
        sys.exit(1)

    cpu_threads = min(8, max(2, (os.cpu_count() or 4) // 2))
    print(f"Loading Whisper model '{args.model}' (cpu_threads={cpu_threads})...")
    model = WhisperModel(args.model, device="cpu", compute_type="int8", cpu_threads=cpu_threads)

    print(f"Transcribing: {args.input}")
    print(f"  Language: {args.language or 'auto-detect'}")

    total_duration = _probe_duration(args.input) if (args.chunk_seconds > 0 and args.time_offset == 0.0) else 0.0
    if args.chunk_seconds > 0 and args.time_offset == 0.0 and total_duration > args.chunk_seconds * 1.1:
        segments_list, detected_language = _transcribe_parallel_chunks(
            model=model,
            input_path=args.input,
            total_duration=total_duration,
            chunk_seconds=args.chunk_seconds,
            language=args.language,
            workers=max(1, args.workers),
            beam_size=max(1, args.beam_size),
        )
        duration = total_duration
    else:
        segments_list, detected_language, duration = _transcribe_single(
            model=model,
            audio_path=args.input,
            language=args.language,
            time_offset=float(args.time_offset),
            beam_size=max(1, args.beam_size),
        )

    output_data = {
        "language": detected_language,
        "duration_seconds": round(duration, 3),
        "offset_applied": float(args.time_offset) != 0.0,
        "segments": segments_list,
    }

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)

    print(f"\nSuccess: Transcription saved to {args.output}")
    print(f"  Total segments: {len(segments_list)}")

    if args.srt:
        os.makedirs(os.path.dirname(os.path.abspath(args.srt)), exist_ok=True)
        with open(args.srt, "w", encoding="utf-8") as f:
            for seg in segments_list:
                f.write(f"{seg['id'] + 1}\n")
                f.write(f"{format_timestamp_srt(seg['start'])} --> {format_timestamp_srt(seg['end'])}\n")
                f.write(f"{seg['text']}\n\n")
        print(f"  SRT subtitles saved to {args.srt}")


if __name__ == "__main__":
    main()
