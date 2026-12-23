#!/usr/bin/env python3
"""
prepare_input.py — Deterministic input preparation for video dubbing workflows.

Handles ALL supported input sources without wasting LLM turns:
  1. HTTP/HTTPS URL (YouTube, etc.)  -> delegates to download_youtube.py (--mode preview)
  2. Local subtitle file (.json, .srt, .vtt) -> copies/converts to subtitles output, skips STT
  3. Local audio file (.wav, .mp3, .m4a, .aac, .flac, .ogg) -> prepares 16kHz mono WAV
  4. Local video file (.mp4, .mkv, .mov, .webm, .avi, .m4v) -> copies/links to output mp4;
     also auto-detects a sidecar .srt/.vtt/.json subtitle file next to the video if present.

Always prints a clear status marker:
  SUBTITLES_STATUS: RETRIEVED   (when subtitle JSON is ready -> skip STT)
  SUBTITLES_STATUS: NOT_FOUND   (when STT is required)
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple


VIDEO_EXTS = {".mp4", ".mkv", ".mov", ".webm", ".avi", ".m4v"}
AUDIO_EXTS = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg"}
SUBTITLE_EXTS = {".json", ".srt", ".vtt"}

_TS_RE = re.compile(
    r"(?:(\d{1,2}):)?(\d{1,2}):(\d{2})[,.](\d{1,3})\s*-->\s*(?:(\d{1,2}):)?(\d{1,2}):(\d{2})[,.](\d{1,3})"
)


def _ts_to_seconds(h: Optional[str], m: str, s: str, ms: str) -> float:
    hours = int(h) if h else 0
    minutes = int(m)
    seconds = int(s)
    millis = int(ms.ljust(3, "0")[:3])
    return round(hours * 3600 + minutes * 60 + seconds + millis / 1000.0, 3)


def parse_srt_or_vtt(content: str) -> List[Dict]:
    """Parse SRT or WebVTT content into pipeline segments [{id, start, end, text}]."""
    text = content.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"^\ufeff?WEBVTT[^\n]*\n+", "", text)
    blocks = re.split(r"\n{2,}", text.strip())

    segments: List[Dict] = []
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        ts_idx = None
        match = None
        for idx, line in enumerate(lines):
            m = _TS_RE.search(line)
            if m:
                ts_idx = idx
                match = m
                break
        if ts_idx is None or match is None:
            continue
        start = _ts_to_seconds(match.group(1), match.group(2), match.group(3), match.group(4))
        end = _ts_to_seconds(match.group(5), match.group(6), match.group(7), match.group(8))
        cue_lines = [re.sub(r"<[^>]+>", "", ln).strip() for ln in lines[ts_idx + 1 :]]
        cue_text = " ".join(ln for ln in cue_lines if ln).strip()
        if not cue_text:
            continue
        segments.append({
            "id": len(segments),
            "start": start,
            "end": max(end, start),
            "text": cue_text,
        })
    return segments


def convert_subtitle_file(src_path: str, dest_json: str, language: str = "en") -> int:
    """Convert .json/.srt/.vtt subtitle file into pipeline transcript JSON format."""
    ext = Path(src_path).suffix.lower()
    os.makedirs(os.path.dirname(os.path.abspath(dest_json)), exist_ok=True)

    if ext == ".json":
        with open(src_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            segments = data
        elif isinstance(data, dict) and isinstance(data.get("segments"), list):
            segments = data["segments"]
        else:
            raise ValueError(f"Unsupported subtitle JSON structure in '{src_path}'")
        payload = {"language": language, "source": "local_json", "segments": segments}
        with open(dest_json, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        return len(segments)

    with open(src_path, "r", encoding="utf-8", errors="replace") as f:
        raw = f.read()
    segments = parse_srt_or_vtt(raw)
    if not segments:
        raise ValueError(f"No valid subtitle segments found in '{src_path}'")

    payload = {"language": language, "source": f"local_{ext.lstrip('.')}", "segments": segments}
    with open(dest_json, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return len(segments)


def resolve_local_source(source: str) -> Optional[str]:
    """Resolve local path directly, or strip file:// prefix and check project root."""
    clean = source.strip()
    if clean.startswith("file://"):
        clean = clean[len("file://") :]
    clean = os.path.expanduser(clean)
    if os.path.exists(clean):
        return os.path.abspath(clean)

    script_dir = Path(__file__).resolve().parent
    project_root = script_dir.parent.parent.parent
    candidate = project_root / clean
    if candidate.exists():
        return str(candidate.resolve())
    return None


def find_sidecar_subtitle(video_path: str) -> Optional[str]:
    """Look for a matching .srt/.vtt/.en.srt/.en.vtt subtitle next to a local video."""
    p = Path(video_path)
    stem_base = p.parent / p.stem
    for suffix in (".en.srt", ".srt", ".en.vtt", ".vtt"):
        cand = Path(f"{stem_base}{suffix}")
        if cand.is_file():
            return str(cand)
    return None


def copy_file_fast(src: str, dst: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    if os.path.abspath(src) == os.path.abspath(dst):
        return
    if os.path.exists(dst):
        os.remove(dst)
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def convert_audio_to_wav(src: str, dst: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    if Path(src).suffix.lower() == ".wav":
        copy_file_fast(src, dst)
        return
    cmd = [
        "ffmpeg", "-y",
        "-i", src,
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", "16000",
        "-ac", "1",
        dst,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not os.path.exists(dst):
        raise RuntimeError(f"ffmpeg failed converting audio '{src}': {res.stderr}")


def run_youtube_download(args: argparse.Namespace) -> Tuple[int, bool]:
    script_dir = Path(__file__).resolve().parent
    yt_script = script_dir / "download_youtube.py"
    cmd = [
        sys.executable,
        str(yt_script),
        "--url", args.source,
        "--output", args.output,
        "--subtitles",
        "--subtitles-lang", args.subtitles_lang,
        "--subtitles-output", args.subtitles_output,
        "--audio-output", args.audio_output,
        "--mode", args.mode,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.stdout:
        print(res.stdout, end="" if res.stdout.endswith("\n") else "\n")
    if res.stderr:
        print(res.stderr, end="" if res.stderr.endswith("\n") else "\n", file=sys.stderr)
    has_sub = os.path.isfile(args.subtitles_output) and os.path.getsize(args.subtitles_output) > 0
    if "SUBTITLES_STATUS] RETRIEVED" in (res.stdout or "") or has_sub:
        return res.returncode, True
    return res.returncode, False


def main():
    parser = argparse.ArgumentParser(description="Prepare local file or YouTube URL for video dubbing.")
    parser.add_argument("--source", "-s", required=True, help="YouTube URL or local video/audio/subtitle file path")
    parser.add_argument("--output", "-o", default="dubbing_input.mp4", help="Destination video path for local video")
    parser.add_argument("--subtitles-output", default="dubbing_transcript_en.json", help="Destination subtitle JSON path")
    parser.add_argument("--audio-output", default="dubbing_original_audio.wav", help="Destination audio WAV path")
    parser.add_argument("--subtitles-lang", default="en", help="Subtitle language code (default: en)")
    parser.add_argument("--mode", default="preview", choices=["preview", "video"], help="YouTube download mode")
    args = parser.parse_args()

    source = args.source.strip()
    if source.startswith(("http://", "https://")):
        rc, has_sub = run_youtube_download(args)
        if rc != 0:
            sys.exit(rc)
        print(f"SUBTITLES_STATUS: {'RETRIEVED' if has_sub else 'NOT_FOUND'}")
        return

    local_path = resolve_local_source(source)
    if not local_path or not os.path.isfile(local_path):
        print(f"Error: Local input file not found: {source}", file=sys.stderr)
        sys.exit(1)

    ext = Path(local_path).suffix.lower()

    if ext in SUBTITLE_EXTS:
        count = convert_subtitle_file(local_path, args.subtitles_output, language=args.subtitles_lang)
        print(f"Prepared local subtitle file: {local_path} -> {args.subtitles_output} ({count} segments)")
        print("SUBTITLES_STATUS: RETRIEVED")
        return

    if ext in AUDIO_EXTS:
        convert_audio_to_wav(local_path, args.audio_output)
        print(f"Prepared local audio file: {local_path} -> {args.audio_output}")
        print("SUBTITLES_STATUS: NOT_FOUND")
        return

    if ext in VIDEO_EXTS:
        copy_file_fast(local_path, args.output)
        size_mb = os.path.getsize(args.output) / (1024 * 1024)
        print(f"Prepared local video file: {local_path} -> {args.output} ({size_mb:.1f} MB)")

        sidecar = find_sidecar_subtitle(local_path)
        if sidecar:
            try:
                count = convert_subtitle_file(sidecar, args.subtitles_output, language=args.subtitles_lang)
                print(f"Detected sidecar subtitles: {sidecar} -> {args.subtitles_output} ({count} segments)")
                print("SUBTITLES_STATUS: RETRIEVED")
                return
            except Exception as exc:
                print(f"Warning: Could not parse sidecar subtitle '{sidecar}': {exc}", file=sys.stderr)

        print("SUBTITLES_STATUS: NOT_FOUND")
        return

    print(
        f"Error: Unsupported input file extension '{ext}'. "
        f"Supported: video={sorted(VIDEO_EXTS)}, audio={sorted(AUDIO_EXTS)}, subtitles={sorted(SUBTITLE_EXTS)}",
        file=sys.stderr,
    )
    sys.exit(1)


if __name__ == "__main__":
    main()
