#!/usr/bin/env python3
"""
strip_audio.py — Remove audio track from video, keeping only the video stream.
"""

import argparse
import subprocess
import sys
import os


def main():
    if hasattr(os, 'nice'):
        try: os.nice(10)
        except Exception: pass

    parser = argparse.ArgumentParser(description="Strip audio from video file")
    parser.add_argument("--input", "-i", required=True, help="Input video file path")
    parser.add_argument("--output", "-o", required=True, help="Output video file path (no audio)")
    args = parser.parse_args()

    if not os.path.exists(args.input):
        print(f"Error: Input file '{args.input}' not found.", file=sys.stderr)
        sys.exit(1)

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    cmd = [
        "ffmpeg", "-y",
        "-i", args.input,
        "-an",                  # No audio
        "-c:v", "copy",         # Copy video stream without re-encoding
        args.output
    ]

    print(f"Stripping audio: {args.input} → {args.output}")

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"Error: ffmpeg failed.\n{result.stderr}", file=sys.stderr)
        sys.exit(1)

    if os.path.exists(args.output):
        size_mb = os.path.getsize(args.output) / (1024 * 1024)
        print(f"Success: Video (no audio) saved to {args.output} ({size_mb:.1f} MB)")
    else:
        print("Error: Output file was not created.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
