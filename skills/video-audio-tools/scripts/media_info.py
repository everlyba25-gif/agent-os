#!/usr/bin/env python3
"""
media_info.py — Get detailed media file information using ffprobe.
Returns JSON with duration, codecs, resolution, bitrate, etc.
"""

import argparse
import subprocess
import sys
import os
import json


def main():
    parser = argparse.ArgumentParser(description="Get media file information")
    parser.add_argument("--input", "-i", required=True, help="Input media file path")
    args = parser.parse_args()

    if not os.path.exists(args.input):
        print(f"Error: Input file '{args.input}' not found.", file=sys.stderr)
        sys.exit(1)

    cmd = [
        "ffprobe", "-v", "quiet",
        "-print_format", "json",
        "-show_format", "-show_streams",
        args.input
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"Error: ffprobe failed.\n{result.stderr}", file=sys.stderr)
        sys.exit(1)

    try:
        data = json.loads(result.stdout)

        # Build a human-readable summary
        fmt = data.get("format", {})
        streams = data.get("streams", [])

        info = {
            "file": os.path.basename(args.input),
            "duration_seconds": float(fmt.get("duration", 0)),
            "size_mb": round(int(fmt.get("size", 0)) / (1024 * 1024), 2),
            "format": fmt.get("format_long_name", "unknown"),
            "bitrate_kbps": round(int(fmt.get("bit_rate", 0)) / 1000),
            "streams": []
        }

        for s in streams:
            stream_info = {
                "type": s.get("codec_type"),
                "codec": s.get("codec_name"),
            }
            if s.get("codec_type") == "video":
                stream_info["resolution"] = f"{s.get('width', '?')}x{s.get('height', '?')}"
                stream_info["fps"] = s.get("r_frame_rate", "?")
            elif s.get("codec_type") == "audio":
                stream_info["sample_rate"] = s.get("sample_rate", "?")
                stream_info["channels"] = s.get("channels", "?")
            info["streams"].append(stream_info)

        print(json.dumps(info, indent=2, ensure_ascii=False))

    except json.JSONDecodeError:
        print(result.stdout)


if __name__ == "__main__":
    main()
