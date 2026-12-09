#!/usr/bin/env python3
"""
concat_videos.py — Concatenate multiple MP4 video clips into a single unified MP4 video using FFmpeg.
Part of the video-audio-tools skill for Agent-OS.
"""

import argparse
import glob
import os
import re
import subprocess
import sys
import tempfile
from typing import List


def _natural_sort_key(path: str):
    base = os.path.basename(path)
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", base)]


def concat_video_files(file_list: List[str], output_path: str) -> bool:
    """Concatenate a list of video files into output_path using ffmpeg."""
    valid_files = [os.path.abspath(f) for f in file_list if os.path.isfile(f) and os.path.getsize(f) > 0]
    if not valid_files:
        print("Error: No valid input video files found.", file=sys.stderr)
        return False

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    # Single video shortcut
    if len(valid_files) == 1:
        cmd = [
            "ffmpeg", "-y",
            "-i", valid_files[0],
            "-c", "copy",
            "-movflags", "+faststart",
            output_path
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode == 0 and os.path.isfile(output_path) and os.path.getsize(output_path) > 0:
            return True

    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f_list:
        list_path = f_list.name
        for fp in valid_files:
            escaped = fp.replace("'", "'\\''")
            f_list.write(f"file '{escaped}'\n")

    try:
        # Fast stream copy first
        cmd_copy = [
            "ffmpeg", "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", list_path,
            "-c", "copy",
            "-movflags", "+faststart",
            output_path
        ]
        res = subprocess.run(cmd_copy, capture_output=True, text=True)
        if res.returncode == 0 and os.path.isfile(output_path) and os.path.getsize(output_path) > 0:
            return True

        # Fallback: re-encode to uniform H.264/AAC (preferring macOS VideoToolbox)
        vcodec = ["-c:v", "libx264", "-preset", "ultrafast"]
        if sys.platform == "darwin":
            try:
                enc = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=5)
                if "h264_videotoolbox" in enc.stdout:
                    vcodec = ["-c:v", "h264_videotoolbox", "-b:v", "2500k"]
            except Exception:
                pass
        cmd_reencode = [
            "ffmpeg", "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", list_path,
            *vcodec,
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "192k",
            "-movflags", "+faststart",
            output_path
        ]
        res2 = subprocess.run(cmd_reencode, capture_output=True, text=True)
        if res2.returncode != 0:
            print(f"Error: FFmpeg video concatenation failed:\n{res2.stderr or res.stderr}", file=sys.stderr)
            return False

        return os.path.isfile(output_path) and os.path.getsize(output_path) > 0
    finally:
        if os.path.exists(list_path):
            try:
                os.remove(list_path)
            except Exception:
                pass


def main():
    if hasattr(os, "nice"):
        try:
            os.nice(10)
        except Exception:
            pass

    parser = argparse.ArgumentParser(description="Concatenate multiple MP4 videos into a single MP4.")
    parser.add_argument("--inputs", "-i", nargs="+", default=[], help="Input video file paths")
    parser.add_argument("--input-dir", "-d", default="", help="Directory containing video clips to concatenate")
    parser.add_argument("--pattern", default="*.mp4", help="Glob pattern when using --input-dir (default: *.mp4)")
    parser.add_argument("--output", "-o", default="output_video.mp4", help="Output video path")
    args = parser.parse_args()

    file_list: List[str] = list(args.inputs)
    if args.input_dir:
        found = glob.glob(os.path.join(args.input_dir, args.pattern))
        found.sort(key=_natural_sort_key)
        file_list.extend(found)

    if not file_list:
        print("Error: Either --inputs or --input-dir must be provided.", file=sys.stderr)
        sys.exit(1)

    output_path = args.output
    if "/" not in output_path and "\\" not in output_path and not os.environ.get("EXECUTION_SUBFOLDER"):
        output_path = os.path.join("temp", output_path)

    print(f"Concatenating {len(file_list)} video clip(s) into: {output_path}")
    if concat_video_files(file_list, output_path):
        size_mb = os.path.getsize(output_path) / (1024 * 1024)
        print(f"SUCCESS: Video concatenated at: {output_path} ({size_mb:.2f} MB)")
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
