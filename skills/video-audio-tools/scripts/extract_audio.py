#!/usr/bin/env python3
"""
extract_audio.py — Extract audio track from video file using ffmpeg.
Outputs WAV format optimized for STT (16kHz mono PCM16).
"""

import argparse
import subprocess
import sys
import os


def main():
    if hasattr(os, 'nice'):
        try: os.nice(10)
        except Exception: pass

    parser = argparse.ArgumentParser(description="Extract audio from video file")
    parser.add_argument("--input", "-i", required=True, help="Input video file path")
    parser.add_argument("--output", "-o", required=True, help="Output audio file path (.wav)")
    parser.add_argument("--sample-rate", "-sr", type=int, default=16000,
                        help="Sample rate in Hz (default: 16000, optimal for Whisper)")
    parser.add_argument("--channels", "-c", type=int, default=1,
                        help="Number of audio channels (default: 1 = mono)")
    args = parser.parse_args()

    if not os.path.exists(args.input):
        if os.path.exists(args.output):
            print(f"Warning: Input '{args.input}' not found, but output '{args.output}' already exists. Assuming audio was downloaded directly. Skipping extraction.")
            sys.exit(0)
        print(f"Error: Input file '{args.input}' not found.", file=sys.stderr)
        sys.exit(1)

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    is_mp3 = args.output.lower().endswith(".mp3")
    codec_args = ["-acodec", "libmp3lame", "-b:a", "192k"] if is_mp3 else ["-acodec", "pcm_s16le"]

    cmd = [
        "ffmpeg", "-y",
        "-i", args.input,
        "-vn",                          # No video
        *codec_args,
        "-ar", str(args.sample_rate),   # Sample rate
        "-ac", str(args.channels),      # Channels
        args.output
    ]

    print(f"Extracting audio: {args.input} → {args.output}")
    print(f"  Sample rate: {args.sample_rate} Hz, Channels: {args.channels}")

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"Error: ffmpeg failed.\n{result.stderr}", file=sys.stderr)
        sys.exit(1)

    # Verify output exists and get file size
    if os.path.exists(args.output):
        size_mb = os.path.getsize(args.output) / (1024 * 1024)
        print(f"Success: Audio extracted to {args.output} ({size_mb:.1f} MB)")
    else:
        print("Error: Output file was not created.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
