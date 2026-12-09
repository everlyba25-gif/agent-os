#!/usr/bin/env python3
"""
split_video.py — Split a large video file into time-bounded MP4 segments for parallel processing.
Writes video_chunk_XXX.mp4 + manifest.json and emits JSON for workflow for_each.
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


def split_video_file(
    input_path: str,
    output_dir: str,
    segment_seconds: float = 300.0,
    reencode: bool = False,
    skip_existing: bool = False,
) -> Dict[str, Any]:
    """Split input video into ordered MP4 chunk files and write manifest.json."""
    if not os.path.isfile(input_path):
        raise FileNotFoundError(f"Input video file not found: {input_path}")

    source_abs = os.path.abspath(input_path)
    duration = get_media_duration(source_abs)
    if duration <= 0:
        raise RuntimeError(f"Could not determine video duration for: {input_path}")

    os.makedirs(output_dir, exist_ok=True)
    manifest_path = os.path.join(output_dir, "manifest.json")
    cache_params = {
        "segment_seconds": float(segment_seconds),
        "reencode": bool(reencode),
    }

    if skip_existing:
        cached = load_cached_manifest(manifest_path, source_abs, "video_file", cache_params)
        if cached:
            return {
                "source_path": source_abs,
                "duration_seconds": round(duration, 3),
                "total_chunks": len(cached),
                "chunks": cached,
                "manifest_path": manifest_path,
            }

    windows = compute_time_windows(duration, segment_seconds, overlap_seconds=0.0)
    chunks: List[Dict[str, Any]] = []

    for idx, (start_sec, end_sec) in enumerate(windows, start=1):
        cid = f"video_chunk_{idx:03d}"
        chunk_video = os.path.join(output_dir, f"{cid}.mp4")
        chunk_audio = os.path.join(output_dir, f"{cid}.wav")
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
        if reencode:
            cmd.extend(["-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac"])
        else:
            cmd.extend(["-c", "copy", "-avoid_negative_ts", "make_zero"])
        cmd.append(chunk_video)

        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not os.path.isfile(chunk_video) or os.path.getsize(chunk_video) == 0:
            raise RuntimeError(f"ffmpeg failed splitting video chunk {idx}: {res.stderr}")

        chunks.append(
            {
                "index": idx,
                "id": cid,
                "video_file": chunk_video,
                "audio_file": chunk_audio,
                "start_offset": start_sec,
                "end_offset": end_sec,
                "duration": seg_dur,
            }
        )

    manifest_data = {
        "source_path": source_abs,
        "duration_seconds": round(duration, 3),
        "segment_seconds": float(segment_seconds),
        "reencode": bool(reencode),
        "total_chunks": len(chunks),
        "chunks": chunks,
    }
    with open(manifest_path, "w", encoding="utf-8") as mf:
        json.dump(manifest_data, mf, ensure_ascii=False, indent=2)

    manifest_data["manifest_path"] = manifest_path
    return manifest_data


def main():
    parser = argparse.ArgumentParser(description="Split a large video file into MP4 segments for parallel processing.")
    parser.add_argument("--input", "-i", required=True, help="Input video file path")
    parser.add_argument("--output-dir", "-o", default="video_chunks", help="Directory for output video chunks")
    parser.add_argument("--segment-seconds", type=float, default=300.0, help="Duration per chunk in seconds (default: 300)")
    parser.add_argument("--reencode", action="store_true", help="Re-encode segments for exact cuts instead of stream copy")
    parser.add_argument("--skip-existing", action="store_true", help="Reuse cached chunks if manifest matches")
    parser.add_argument(
        "--mode",
        choices=["chunks", "extract_audio_commands"],
        default="chunks",
        help="Output JSON format (default: chunks)",
    )
    args = parser.parse_args()

    try:
        result = split_video_file(
            input_path=args.input,
            output_dir=args.output_dir,
            segment_seconds=args.segment_seconds,
            reencode=args.reencode,
            skip_existing=args.skip_existing,
        )
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    chunks = result["chunks"]
    if args.mode == "extract_audio_commands":
        cmds = [
            f"video-audio-tools extract_audio --input {c['video_file']} --output {c['audio_file']}"
            for c in chunks
        ]
        print(json.dumps(cmds, ensure_ascii=False))
    else:
        print(json.dumps(chunks, ensure_ascii=False))


if __name__ == "__main__":
    main()
