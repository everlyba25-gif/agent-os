#!/usr/bin/env python3
"""
merge_audio.py — Replace video's audio track with a new audio file.
Handles duration mismatch: pads audio with silence if shorter than video,
trims if longer.
"""

import argparse
import subprocess
import sys
import os
import json


def get_duration(file_path: str) -> float:
    """Get media file duration in seconds using ffprobe."""
    cmd = [
        "ffprobe", "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        file_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        return 0.0
    try:
        data = json.loads(result.stdout)
        return float(data.get("format", {}).get("duration", 0))
    except (json.JSONDecodeError, ValueError):
        return 0.0


def main():
    if hasattr(os, 'nice'):
        try: os.nice(10)
        except Exception: pass

    parser = argparse.ArgumentParser(description="Merge new audio track into video")
    parser.add_argument("--video", "-v", required=True, help="Input video file path")
    parser.add_argument("--audio", "-a", required=True, help="New audio file path")
    parser.add_argument(
        "--output", "-o",
        default="output_dubbed_vi.mp4",
        help="Output video file name (default: output_dubbed_vi.mp4). "
             "If only a file name is given, it is saved under ./temp/.",
    )
    args = parser.parse_args()

    # Ensure output lives under ./temp/ when only a bare file name is provided
    if "/" not in args.output:
        args.output = os.path.join("temp", args.output)

    if not os.path.exists(args.video):
        print(f"Error: Video file '{args.video}' not found.", file=sys.stderr)
        sys.exit(1)

    if not os.path.exists(args.audio):
        print(f"Error: Audio file '{args.audio}' not found.", file=sys.stderr)
        sys.exit(1)

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    video_duration = get_duration(args.video)
    audio_duration = get_duration(args.audio)

    print(f"Video duration: {video_duration:.2f}s")
    print(f"Audio duration: {audio_duration:.2f}s")

    # Build ffmpeg command
    # -shortest: finish when the shortest stream ends
    # If audio is shorter, pad with silence using apad filter
    if audio_duration < video_duration and audio_duration > 0:
        # Pad audio with silence to match video duration
        pad_duration = video_duration - audio_duration
        print(f"Audio is {pad_duration:.2f}s shorter than video — padding with silence.")
        cmd = [
            "ffmpeg", "-y",
            "-i", args.video,
            "-i", args.audio,
            "-filter_complex",
            f"[1:a]apad=whole_dur={video_duration}[aout]",
            "-map", "0:v:0",       # Take video from first input
            "-map", "[aout]",      # Take padded audio
            "-c:v", "copy",        # Copy video without re-encoding
            "-c:a", "aac",         # Encode audio as AAC
            "-b:a", "192k",
            "-shortest",
            args.output
        ]
    else:
        # Audio is same length or longer — use shortest flag to trim
        if audio_duration > video_duration and video_duration > 0:
            print(f"Audio is {audio_duration - video_duration:.2f}s longer than video — trimming to match.")
        cmd = [
            "ffmpeg", "-y",
            "-i", args.video,
            "-i", args.audio,
            "-map", "0:v:0",       # Take video from first input
            "-map", "1:a:0",       # Take audio from second input
            "-c:v", "copy",        # Copy video without re-encoding
            "-c:a", "aac",         # Encode audio as AAC
            "-b:a", "192k",
            "-shortest",           # Trim to shortest stream
            args.output
        ]

    print(f"Merging: video={args.video} + audio={args.audio} → {args.output}")

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"Error: ffmpeg failed.\n{result.stderr}", file=sys.stderr)
        sys.exit(1)

    if os.path.exists(args.output):
        size_mb = os.path.getsize(args.output) / (1024 * 1024)
        output_duration = get_duration(args.output)
        print(f"Success: Merged video saved to {args.output} ({size_mb:.1f} MB, {output_duration:.2f}s)")
    else:
        print("Error: Output file was not created.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
