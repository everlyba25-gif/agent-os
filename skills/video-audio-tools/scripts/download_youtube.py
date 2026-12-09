#!/usr/bin/env python3
"""
download_youtube.py — Download video from YouTube (or other supported sites) using yt-dlp.

Features:
- Downloads video + audio as MP4 (720p default)
- Optionally fetches existing subtitles instead of running Whisper (faster + more accurate)
- Uses android player client by default to bypass YouTube SABR web player blocks
- Outputs downloaded video path for downstream pipeline
"""

import argparse
import glob
import json
import os
import sys
import subprocess


def _run_yt_dlp(cmd: list, capture_output: bool = False):
    """Run yt-dlp command; retry with --no-check-certificates only if local SSL cert verification fails."""
    result = subprocess.run(cmd, capture_output=capture_output, text=True)
    if result.returncode != 0 and capture_output and "CERTIFICATE_VERIFY_FAILED" in (result.stderr or ""):
        retry_cmd = [cmd[0], cmd[1], cmd[2], "--no-check-certificates"] + cmd[3:]
        result = subprocess.run(retry_cmd, capture_output=capture_output, text=True)
    elif result.returncode != 0 and not capture_output:
        # Probe stderr quickly if interactive run failed due to SSL
        probe = subprocess.run([cmd[0], cmd[1], cmd[2], "--dump-json", "--skip-download", "--no-playlist", cmd[-1]], capture_output=True, text=True)
        if "CERTIFICATE_VERIFY_FAILED" in (probe.stderr or ""):
            retry_cmd = [cmd[0], cmd[1], cmd[2], "--no-check-certificates"] + cmd[3:]
            result = subprocess.run(retry_cmd, capture_output=False, text=True)
    return result


def get_video_info(url: str, venv_python: str) -> dict:
    """Fetch video metadata without downloading."""
    cmd = [
        venv_python, "-m", "yt_dlp",
        "--extractor-args", "youtube:player_client=android,web",
        "--dump-json", "--no-playlist", url
    ]
    result = _run_yt_dlp(cmd, capture_output=True)
    if result.returncode != 0:
        return {}
    for line in result.stdout.splitlines():
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            try:
                return json.loads(line)
            except json.JSONDecodeError:
                continue
    return {}


def main():
    if hasattr(os, 'nice'):
        try: os.nice(10)
        except Exception: pass

    parser = argparse.ArgumentParser(description="Download video from YouTube URL using yt-dlp")
    parser.add_argument("--url", "-u", required=True, help="YouTube (or other) video URL")
    parser.add_argument("--output", "-o", default="downloaded_video.mp4",
                        help="Output video file path (default: downloaded_video.mp4)")
    parser.add_argument("--quality", "-q", default="720",
                        help="Max video height in pixels: 480, 720, 1080 (default: 720)")
    parser.add_argument("--subtitles", "-s", action="store_true",
                        help="Also download subtitles/captions if available (saves as .json for pipeline)")
    parser.add_argument("--subtitles-lang", default="en",
                        help="Subtitle language code to download (default: en)")
    parser.add_argument("--subtitles-output", default=None,
                        help="Path for subtitle JSON output (default: <output>.subtitles.json)")
    parser.add_argument("--mode", default="video", choices=["video", "preview"],
                        help="Download mode: 'video' downloads full video (default), 'preview' downloads subtitles only or falls back to audio stream")
    parser.add_argument("--audio-output", default=None,
                        help="Optional audio output path when falling back to audio download in preview mode")
    parser.add_argument("--info-only", action="store_true",
                        help="Only print video info, do not download")
    args = parser.parse_args()

    # Resolve venv python (yt-dlp is installed there)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.abspath(os.path.join(script_dir, "..", ".."))
    venv_python = os.path.join(project_root, "venv", "bin", "python")
    if not os.path.exists(venv_python):
        venv_python = sys.executable

    # --info-only mode
    if args.info_only:
        print(f"Fetching video info: {args.url}")
        info = get_video_info(args.url, venv_python)
        if not info:
            print("Error: Could not fetch video info. Check URL or network.", file=sys.stderr)
            sys.exit(1)

        subs = info.get("subtitles", {})
        auto_subs = info.get("automatic_captions", {})
        has_en_sub = "en" in subs
        has_en_auto = "en" in auto_subs or any(k.startswith("en") for k in auto_subs)

        print(f"\nTitle:     {info.get('title', 'N/A')}")
        print(f"Channel:   {info.get('channel', 'N/A')}")
        print(f"Duration:  {info.get('duration_string', 'N/A')} ({info.get('duration', 0)}s)")
        print(f"Views:     {info.get('view_count', 0):,}")
        print(f"Language:  {info.get('language', 'unknown')}")
        print(f"\nSubtitles available:")
        print(f"  Manual subtitles (EN): {'✅ Yes' if has_en_sub else '❌ No'}")
        print(f"  Auto-generated (EN):   {'✅ Yes' if has_en_auto else '❌ No'}")
        if has_en_sub or has_en_auto:
            print(f"  → You can use --subtitles to skip Whisper STT and use these directly!")
        return

    # Prepare output directory
    out_parent = os.path.dirname(os.path.abspath(args.output))
    if out_parent:
        os.makedirs(out_parent, exist_ok=True)

    has_subtitles = False
    download_audio_fallback = False

    if args.mode == "preview":
        print(f"Checking subtitles for: {args.url}")
        info = get_video_info(args.url, venv_python)
        if info:
            subs = info.get("subtitles", {})
            auto_subs = info.get("automatic_captions", {})
            lang = args.subtitles_lang
            has_en_sub = lang in subs
            has_en_auto = lang in auto_subs or any(k.startswith(lang) for k in auto_subs)
            if has_en_sub or has_en_auto:
                print("  Subtitles found. Will download subtitles only.")
                print("  [SUBTITLES_STATUS] AVAILABLE")
                has_subtitles = True
            else:
                print("  No subtitles found. Will download audio stream for Whisper STT.")
                print("  [SUBTITLES_STATUS] NOT_FOUND")
                download_audio_fallback = True
        else:
            print("  Warning: Could not fetch video info. Defaulting to audio download.")
            print("  [SUBTITLES_STATUS] NOT_FOUND")
            download_audio_fallback = True

    # ── Download video or audio ─────────────────────────────────────────────
    if args.mode == "video":
        print(f"Downloading: {args.url}")
        print(f"  Quality: up to {args.quality}p")
        print(f"  Output:  {args.output}")

        # Format: best video+audio up to specified quality, merged to mp4
        format_spec = f"bestvideo[height<={args.quality}][ext=mp4]+bestaudio[ext=m4a]/best[height<={args.quality}][ext=mp4]/best[height<={args.quality}]/best"

        cmd = [
            venv_python, "-m", "yt_dlp",
            "--extractor-args", "youtube:player_client=android,web",
            "--no-playlist",
            "-f", format_spec,
            "--merge-output-format", "mp4",
            "-o", args.output,
            "--no-warnings",
            "--progress",
            args.url
        ]

        result = subprocess.run(cmd, text=True)

        if result.returncode != 0:
            print(f"Error: Download failed (exit code {result.returncode})", file=sys.stderr)
            sys.exit(1)

        if not os.path.exists(args.output):
            print("Error: Output file was not created.", file=sys.stderr)
            sys.exit(1)

        size_mb = os.path.getsize(args.output) / (1024 * 1024)
        print(f"\nSuccess: Video downloaded to {args.output} ({size_mb:.1f} MB)")

    elif args.mode == "preview" and download_audio_fallback:
        audio_output = args.audio_output or (args.output.replace(".mp4", "") + "_audio.wav" if args.output.endswith(".mp4") else "dubbing_original_audio.wav")
        print(f"Downloading audio only: {args.url}")
        print(f"  Output: {audio_output}")

        cmd = [
            venv_python, "-m", "yt_dlp",
            "--extractor-args", "youtube:player_client=android,web",
            "--no-playlist",
            "-f", "bestaudio",
            "--extract-audio",
            "--audio-format", "wav",
            "--audio-quality", "0",
            "-o", audio_output.replace(".wav", ""),
            "--no-warnings",
            "--progress",
            args.url
        ]

        result = _run_yt_dlp(cmd, capture_output=False)
        # yt-dlp with extract-audio adds extension
        if not os.path.exists(audio_output) and os.path.exists(audio_output + ".wav"):
            os.rename(audio_output + ".wav", audio_output)

        if not os.path.exists(audio_output):
            # Try finding any wave files downloaded in current directory
            prefix = audio_output.replace(".wav", "")
            wav_files = glob.glob(f"{prefix}*.wav")
            if wav_files:
                os.rename(wav_files[0], audio_output)

        if not os.path.exists(audio_output):
            print("Error: Audio download failed.", file=sys.stderr)
            sys.exit(1)
        print(f"\nSuccess: Audio downloaded to {audio_output}")

    # ── Download subtitles (optional) ───────────────────────────────────────
    if args.subtitles:
        sub_output = args.subtitles_output or (args.output + ".subtitles.json")
        lang = args.subtitles_lang
        print(f"\nFetching subtitles ({lang})...")

        # Download subtitles as JSON3 format (contains timestamps)
        sub_cmd = [
            venv_python, "-m", "yt_dlp",
            "--extractor-args", "youtube:player_client=android,web",
            "--no-playlist",
            "--skip-download",
            "--write-subs",
            "--write-auto-subs",
            "--sub-langs", lang,
            "--sub-format", "json3",
            "-o", sub_output.replace(".json", ""),
            "--no-warnings",
            args.url
        ]
        sub_result = _run_yt_dlp(sub_cmd, capture_output=True)

        # yt-dlp saves as <name>.en.json3 — find and convert to our pipeline format
        sub_base = sub_output.replace(".json", "")
        json3_files = glob.glob(f"{sub_base}*.{lang}*.json3")
        if not json3_files:
            json3_files = glob.glob(f"{sub_base}*.json3")

        if json3_files:
            json3_path = json3_files[0]
            print(f"  Found subtitle file: {json3_path}")

            # Convert JSON3 → pipeline format (segments with start/end/text)
            with open(json3_path, "r", encoding="utf-8") as f:
                json3_data = json.load(f)

            segments = []
            events = json3_data.get("events", [])
            seg_id = 0
            for event in events:
                t_start_ms = event.get("tStartMs", 0)
                d_ms = event.get("dDurationMs", 0)
                if d_ms == 0:
                    continue

                texts = []
                for seg in event.get("segs", []):
                    t = seg.get("utf8", "").strip()
                    if t and t != "\n":
                        texts.append(t)

                full_text = " ".join(texts).strip()
                if not full_text:
                    continue

                segments.append({
                    "id": seg_id,
                    "start": round(t_start_ms / 1000, 3),
                    "end": round((t_start_ms + d_ms) / 1000, 3),
                    "text": full_text
                })
                seg_id += 1

            if segments:
                pipeline_data = {
                    "language": lang,
                    "source": "youtube_subtitles",
                    "segments": segments
                }
                with open(sub_output, "w", encoding="utf-8") as f:
                    json.dump(pipeline_data, f, indent=2, ensure_ascii=False)

                print(f"  ✅ Subtitles converted: {len(segments)} segments → {sub_output}")
                print(f"  [SUBTITLES_STATUS] RETRIEVED ({len(segments)} segments)")
                print(f"  → Skip Whisper STT! Use this file directly for translation.")

                # Cleanup raw json3 file
                try:
                    os.remove(json3_path)
                except Exception:
                    pass
            else:
                print(f"  ⚠ Subtitle file found but no usable segments extracted.")
                print(f"  [SUBTITLES_STATUS] NOT_FOUND")
        else:
            print(f"  ⚠ No subtitles found for language '{lang}'. Will need Whisper STT.")
            print(f"  [SUBTITLES_STATUS] NOT_FOUND")


if __name__ == "__main__":
    main()
