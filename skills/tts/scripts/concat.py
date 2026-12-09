#!/usr/bin/env python3
"""
concat.py — Concatenates multiple audio files (.wav or .mp3) into a single unified audio file.
Part of the TTS Skill for Agent-OS.
"""

import argparse
import os
import subprocess
import sys

# Path utility import
try:
    from _path_utils import ensure_output_dir, get_project_root, get_temp_dir
except ImportError:
    try:
        from skills.tts.scripts._path_utils import ensure_output_dir, get_project_root, get_temp_dir
    except ImportError:
        def get_project_root():
            return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))

        def get_temp_dir():
            return os.path.join(get_project_root(), "temp")

        def ensure_output_dir(p):
            os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
            return p


def concat_audio_files(file_list: list, output_path: str, pause_seconds: float = 0.0) -> bool:
    """Concatenate a list of audio files into output_path using ffmpeg."""
    if not file_list:
        print("Error: No input audio files provided for concatenation.", file=sys.stderr)
        return False

    valid_files = [f for f in file_list if os.path.isfile(f) and os.path.getsize(f) > 0]
    if not valid_files:
        print("Error: None of the provided input audio files exist on disk or have non-zero size.", file=sys.stderr)
        return False

    temp_list_path = output_path + ".concat_list.txt"
    try:
        with open(temp_list_path, "w", encoding="utf-8") as f_out:
            for fp in valid_files:
                safe_fp = os.path.abspath(fp).replace("'", "'\\''")
                f_out.write(f"file '{safe_fp}'\n")

        # Use ffmpeg concat demuxer; default to mp3 muxer when output has no extension
        ext = os.path.splitext(output_path)[1].lower()
        is_mp3 = ext == ".mp3" or ext == ""
        if is_mp3:
            cmd = [
                "ffmpeg", "-y",
                "-f", "concat",
                "-safe", "0",
                "-i", temp_list_path,
                "-codec:a", "libmp3lame",
                "-b:a", "192k",
                *(["-f", "mp3"] if ext == "" else []),
                output_path
            ]
        else:
            cmd = [
                "ffmpeg", "-y",
                "-f", "concat",
                "-safe", "0",
                "-i", temp_list_path,
                "-c", "copy",
                output_path
            ]

        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            # Fallback re-encode if copy failed due to differing sample rates/formats
            if is_mp3:
                fallback_cmd = [
                    "ffmpeg", "-y",
                    "-f", "concat",
                    "-safe", "0",
                    "-i", temp_list_path,
                    "-codec:a", "libmp3lame",
                    "-b:a", "192k",
                    "-ar", "24000",
                    "-ac", "1",
                    *(["-f", "mp3"] if ext == "" else []),
                    output_path
                ]
            else:
                fallback_cmd = [
                    "ffmpeg", "-y",
                    "-f", "concat",
                    "-safe", "0",
                    "-i", temp_list_path,
                    "-acodec", "pcm_s16le",
                    "-ar", "24000",
                    "-ac", "1",
                    output_path
                ]
            res2 = subprocess.run(fallback_cmd, capture_output=True, text=True)
            if res2.returncode != 0:
                print(f"Error: FFmpeg concatenation failed: {res.stderr or res2.stderr}", file=sys.stderr)
                return False

        return os.path.isfile(output_path) and os.path.getsize(output_path) > 0
    finally:
        if os.path.exists(temp_list_path):
            try:
                os.remove(temp_list_path)
            except Exception:
                pass


def _natural_sort_key(path: str):
    import re
    base = os.path.basename(path)
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", base)]


def main():
    parser = argparse.ArgumentParser(description="Concatenate audio files into a single unified file")
    parser.add_argument("--inputs", "-i", nargs="+", default=[], help="List of input audio files")
    parser.add_argument("--input-dir", "-d", default="", help="Directory containing audio files to concatenate")
    parser.add_argument("--output", "-o", default="temp/concatenated.mp3", help="Output file path (.mp3 or .wav)")
    parser.add_argument("--pattern", default="", help="File pattern if using --input-dir (e.g. *.wav, *.mp3; auto-detects if omitted)")
    args = parser.parse_args()

    file_list = list(args.inputs)
    if args.input_dir:
        import glob
        patterns = [args.pattern] if args.pattern else ["*.wav", "*.mp3"]
        found = []
        for pat in patterns:
            found = glob.glob(os.path.join(args.input_dir, pat))
            if found:
                break
        found.sort(key=_natural_sort_key)
        file_list.extend(found)

    if not file_list:
        if args.input_dir:
            print(f"Error: No audio files (*.wav, *.mp3) found in directory: {os.path.abspath(args.input_dir)}", file=sys.stderr)
        else:
            print("Error: Either --inputs or --input-dir must be provided.", file=sys.stderr)
        sys.exit(1)

    safe_out = ensure_output_dir(args.output)
    print(f"Concatenating {len(file_list)} audio file(s) into: {safe_out}")
    success = concat_audio_files(file_list, safe_out)
    if success:
        size_mb = os.path.getsize(safe_out) / (1024 * 1024)
        print(f"✅ Successfully concatenated into {safe_out} ({size_mb:.2f} MB)")
    else:
        print("❌ Failed to concatenate audio files.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

