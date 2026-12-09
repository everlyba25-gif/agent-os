#!/usr/bin/env python3
"""
split_audio.py — Split a large audio file into time-bounded chunks for parallel STT or processing.
Writes audio_chunk_XXX.wav (or source ext) + manifest.json and emits JSON for workflow for_each.
"""

import argparse
import json
import os
import subprocess
import sys
from typing import Any, Dict, List

try:
    from _media_split_utils import compute_time_windows, get_media_duration, load_cached_manifest
except ImportError:
    _scripts_dir = os.path.dirname(os.path.abspath(__file__))
    if _scripts_dir not in sys.path:
        sys.path.insert(0, _scripts_dir)
    from _media_split_utils import (
        compute_time_windows,
        get_media_duration,
        load_cached_manifest,
    )


def split_audio_file(
    input_path: str,
    output_dir: str,
    segment_seconds: float = 300.0,
    overlap_seconds: float = 0.0,
    sample_rate: int = 16000,
    channels: int = 1,
    audio_format: str = "wav",
    skip_existing: bool = False,
) -> Dict[str, Any]:
    """Split input audio into ordered chunk files and write manifest.json."""
    if not os.path.isfile(input_path):
        raise FileNotFoundError(f"Input audio file not found: {input_path}")

    source_abs = os.path.abspath(input_path)
    duration = get_media_duration(source_abs)
    if duration <= 0:
        raise RuntimeError(f"Could not determine audio duration for: {input_path}")

    os.makedirs(output_dir, exist_ok=True)
    manifest_path = os.path.join(output_dir, "manifest.json")
    cache_params = {
        "segment_seconds": float(segment_seconds),
        "overlap_seconds": float(overlap_seconds),
        "audio_format": audio_format,
    }

    if skip_existing:
        cached = load_cached_manifest(manifest_path, source_abs, "audio_file", cache_params)
        if cached:
            return {
                "source_path": source_abs,
                "duration_seconds": round(duration, 3),
                "total_chunks": len(cached),
                "chunks": cached,
                "manifest_path": manifest_path,
            }

    windows = compute_time_windows(duration, segment_seconds, overlap_seconds)
    chunks: List[Dict[str, Any]] = []

    for idx, (start_sec, end_sec) in enumerate(windows, start=1):
        cid = f"audio_chunk_{idx:03d}"
        ext = audio_format.lstrip(".")
        chunk_audio = os.path.join(output_dir, f"{cid}.{ext}")
        chunk_transcript = os.path.join(output_dir, f"{cid}_transcript.json")
        seg_dur = round(end_sec - start_sec, 3)

        cmd = [
            "ffmpeg",
            "-y",
            "-ss",
            str(start_sec),
            "-t",
            str(seg_dur),
            "-i",
            source_abs,
        ]
        if ext == "wav":
            cmd.extend(["-vn", "-acodec", "pcm_s16le", "-ar", str(sample_rate), "-ac", str(channels)])
        else:
            cmd.extend(["-vn", "-c:a", "copy"])
        cmd.append(chunk_audio)

        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not os.path.isfile(chunk_audio) or os.path.getsize(chunk_audio) == 0:
            raise RuntimeError(f"ffmpeg failed splitting audio chunk {idx}: {res.stderr}")

        chunks.append(
            {
                "index": idx,
                "id": cid,
                "audio_file": chunk_audio,
                "transcript_file": chunk_transcript,
                "start_offset": start_sec,
                "end_offset": end_sec,
                "duration": seg_dur,
            }
        )

    manifest_data = {
        "source_path": source_abs,
        "duration_seconds": round(duration, 3),
        "segment_seconds": float(segment_seconds),
        "overlap_seconds": float(overlap_seconds),
        "audio_format": audio_format,
        "total_chunks": len(chunks),
        "chunks": chunks,
    }
    with open(manifest_path, "w", encoding="utf-8") as mf:
        json.dump(manifest_data, mf, ensure_ascii=False, indent=2)

    manifest_data["manifest_path"] = manifest_path
    return manifest_data


def main():
    parser = argparse.ArgumentParser(description="Split a large audio file into chunks for parallel STT/processing.")
    parser.add_argument("--input", "-i", required=True, help="Input audio file path")
    parser.add_argument("--output-dir", "-o", default="audio_chunks", help="Directory for output chunks")
    parser.add_argument("--segment-seconds", type=float, default=300.0, help="Duration per chunk in seconds (default: 300)")
    parser.add_argument("--overlap-seconds", type=float, default=0.0, help="Overlap between chunks in seconds (default: 0)")
    parser.add_argument("--sample-rate", type=int, default=16000, help="WAV sample rate (default: 16000)")
    parser.add_argument("--channels", type=int, default=1, help="WAV channels (default: 1)")
    parser.add_argument("--format", default="wav", choices=["wav", "mp3", "m4a"], help="Chunk audio format (default: wav)")
    parser.add_argument("--language", default="", help="Optional language hint for whisper_commands mode")
    parser.add_argument("--whisper-model", default="base", help="Whisper model for whisper_commands mode")
    parser.add_argument("--skip-existing", action="store_true", help="Reuse cached chunks if manifest matches")
    parser.add_argument(
        "--mode",
        choices=["chunks", "whisper_commands"],
        default="chunks",
        help="Output JSON format (default: chunks)",
    )
    args = parser.parse_args()

    try:
        result = split_audio_file(
            input_path=args.input,
            output_dir=args.output_dir,
            segment_seconds=args.segment_seconds,
            overlap_seconds=args.overlap_seconds,
            sample_rate=args.sample_rate,
            channels=args.channels,
            audio_format=args.format,
            skip_existing=args.skip_existing,
        )
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    chunks = result["chunks"]
    if args.mode == "whisper_commands":
        lang_flag = f" --language {args.language}" if args.language.strip() else ""
        cmds = [
            f"whisper-stt transcribe --input {c['audio_file']} --output {c['transcript_file']}"
            f" --model {args.whisper_model}{lang_flag} --time-offset {c['start_offset']}"
            for c in chunks
        ]
        print(json.dumps(cmds, ensure_ascii=False))
    else:
        print(json.dumps(chunks, ensure_ascii=False))


if __name__ == "__main__":
    main()
