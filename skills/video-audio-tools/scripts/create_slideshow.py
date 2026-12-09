#!/usr/bin/env python3
"""
create_slideshow.py — Create a video from a collection of images and an audio file using FFmpeg.
Supports single image loop or multi-image slideshows matching audio duration.
Auto-pads or scales images to preserve aspect ratio without distortion.
"""

import argparse
import glob
import json
import os
import random
import re
import subprocess
import sys
import tempfile
from typing import List, Tuple


def get_audio_duration(file_path: str) -> float:
    """Get audio duration in seconds using ffprobe."""
    if not os.path.exists(file_path):
        return 0.0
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
        return float(data.get("format", {}).get("duration", 0.0))
    except (json.JSONDecodeError, ValueError):
        return 0.0


def parse_image_inputs(raw_images: List[str], image_dir: str = None, random_count: int = 0) -> List[str]:
    """Parse images from CLI arguments (list, comma-separated, JSON, or directory)."""
    collected = []

    # 1. Directory search if provided (treat 'ai'/'none'/'auto'/empty as not a directory)
    clean_dir = (image_dir or "").strip().strip("'\"")
    if clean_dir and clean_dir.lower() not in ("ai", "none", "auto"):
        expanded_raw = os.path.expanduser(clean_dir)
        expanded_dir = os.path.abspath(expanded_raw)
        if not os.path.isdir(expanded_dir) and not os.path.isabs(expanded_raw):
            project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
            root_candidate = os.path.abspath(os.path.join(project_root, expanded_raw))
            if os.path.isdir(root_candidate):
                expanded_dir = root_candidate
        if not os.path.isdir(expanded_dir):
            print(f"Error: Image directory '{expanded_dir}' does not exist.", file=sys.stderr)
            return []
        valid_exts = ("*.jpg", "*.jpeg", "*.png", "*.webp", "*.bmp")
        dir_images = []
        for ext in valid_exts:
            dir_images.extend(glob.glob(os.path.join(expanded_dir, ext)))
            dir_images.extend(glob.glob(os.path.join(expanded_dir, ext.upper())))
        dir_images = sorted(set(os.path.abspath(p) for p in dir_images if os.path.isfile(p)))
        if random_count and random_count > 0 and dir_images:
            if len(dir_images) > random_count:
                dir_images = random.sample(dir_images, random_count)
            else:
                random.shuffle(dir_images)
        return dir_images

    # 2. Raw arguments
    if raw_images:
        for item in raw_images:
            item_str = str(item).strip()
            # Handle JSON array string e.g. '["img1.png", "img2.png"]'
            if item_str.startswith("[") and item_str.endswith("]"):
                try:
                    parsed = json.loads(item_str)
                    if isinstance(parsed, list):
                        for p in parsed:
                            collected.append(str(p).strip())
                        continue
                except Exception:
                    pass

            # Handle comma-separated paths
            if "," in item_str:
                parts = [p.strip() for p in item_str.split(",") if p.strip()]
                collected.extend(parts)
            else:
                collected.append(item_str)

    # 3. Clean and filter valid images
    valid_images = []
    seen = set()
    for img_path in collected:
        # Strip quotes
        cleaned = img_path.strip("'\"")
        abs_path = os.path.abspath(cleaned)
        if not os.path.isfile(abs_path) and (cleaned.startswith("temp/") or cleaned.startswith("temp\\")):
            stripped = cleaned[5:]
            stripped_abs = os.path.abspath(stripped)
            if os.path.isfile(stripped_abs):
                abs_path = stripped_abs
        if abs_path not in seen and os.path.isfile(abs_path):
            valid_images.append(abs_path)
            seen.add(abs_path)

    return valid_images


def build_looped_timeline(images: List[str], audio_duration: float, slide_duration: float) -> List[Tuple[str, float]]:
    """Build a looped (image_path, duration) timeline covering audio_duration."""
    if not images:
        return []
    if len(images) == 1:
        return [(images[0], audio_duration)]
    if slide_duration <= 0:
        per_dur = audio_duration / len(images)
        return [(img, per_dur) for img in images]

    timeline: List[Tuple[str, float]] = []
    elapsed = 0.0
    cycle = 0
    pool = list(images)
    while elapsed < audio_duration - 1e-3:
        if cycle > 0 and len(pool) > 2:
            # Shuffle gently on subsequent cycles, avoiding consecutive duplicate at cycle boundary
            last_img = timeline[-1][0]
            shuffled = list(images)
            random.shuffle(shuffled)
            if shuffled[0] == last_img:
                shuffled.append(shuffled.pop(0))
            pool = shuffled
        for img in pool:
            remaining = audio_duration - elapsed
            if remaining <= 1e-3:
                break
            dur = min(slide_duration, remaining)
            timeline.append((img, max(dur, 0.2)))
            elapsed += dur
        cycle += 1
    return timeline


def build_video_scale_filter(width: int, height: int, bg_mode: str = "blur") -> str:
    """Build FFmpeg video filter preserving aspect ratio (blur fill, crop, or black pad)."""
    if bg_mode == "crop":
        return (
            f"scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},setsar=1,format=yuv420p"
        )
    if bg_mode == "black":
        return (
            f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black,"
            f"setsar=1,format=yuv420p"
        )
    # Default 'blur': blurred full-bleed background + crisp aspect-preserved foreground centered
    return (
        f"split[bg][fg];"
        f"[bg]scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},format=yuv420p,gblur=sigma=20,setsar=1[bg_blur];"
        f"[fg]scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"format=yuv420p,setsar=1[fg_scaled];"
        f"[bg_blur][fg_scaled]overlay=(W-w)/2:(H-h)/2,format=yuv420p"
    )


def parse_resolution(res_str: str) -> Tuple[int, int]:
    """Parse resolution string e.g. '1280x720', '1920x1080', '720x1280'."""
    m = re.match(r"^(\d+)[xX:](\d+)$", res_str.strip())
    if m:
        return int(m.group(1)), int(m.group(2))
    return 1280, 720


def _detect_hw_encoder() -> List[str]:
    """Use macOS VideoToolbox hardware H.264 encoder when available, else fast libx264."""
    if sys.platform == "darwin":
        try:
            res = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=5)
            if "h264_videotoolbox" in res.stdout:
                return ["-c:v", "h264_videotoolbox", "-b:v", "2500k"]
        except Exception:
            pass
    return ["-c:v", "libx264", "-preset", "ultrafast", "-tune", "stillimage"]


def main():
    if hasattr(os, 'nice'):
        try:
            os.nice(10)
        except Exception:
            pass

    parser = argparse.ArgumentParser(
        description="Create an MP4 video from a sequence of images and an audio file"
    )
    parser.add_argument(
        "--images", "-i",
        nargs="*",
        default=[],
        help="One or more image paths, or comma-separated list of image paths"
    )
    parser.add_argument(
        "--image-dir", "-d",
        default=None,
        help="Directory containing images to assemble into slideshow (pass 'ai' to use --images instead)"
    )
    parser.add_argument(
        "--random-count",
        type=int,
        default=0,
        help="Randomly select N images from --image-dir (0 = use all images)"
    )
    parser.add_argument(
        "--audio", "-a",
        required=True,
        help="Input audio file path (.mp3, .wav, .m4a, etc.)"
    )
    parser.add_argument(
        "--output", "-o",
        default="output_slideshow.mp4",
        help="Output video file path (default: output_slideshow.mp4 saved under ./temp/)"
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=2,
        help="Video frame rate (default: 2 for fast still-image encoding)"
    )
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        help="Skip rendering if output video already exists and is non-empty"
    )
    parser.add_argument(
        "--resolution", "-r",
        default="1280x720",
        help="Output resolution (default: 1280x720. For shorts use 720x1280)"
    )
    parser.add_argument(
        "--transition",
        choices=["none", "fade"],
        default="none",
        help="Transition between images (default: none)"
    )
    parser.add_argument(
        "--slide-duration",
        type=float,
        default=5.0,
        help="Seconds per image before cycling/looping to next image (default: 5.0; 0 = split audio evenly)"
    )
    parser.add_argument(
        "--bg-mode",
        choices=["blur", "crop", "black"],
        default="blur",
        help="Background fill mode for mismatched aspect ratios: blur (default), crop, or black"
    )

    args = parser.parse_args()

    # Ensure output lives under ./temp/ only when running at project root (not already inside EXECUTION_SUBFOLDER)
    output_path = args.output
    if "/" not in output_path and "\\" not in output_path and not os.environ.get("EXECUTION_SUBFOLDER"):
        output_path = os.path.join("temp", output_path)

    if args.skip_existing and os.path.isfile(output_path) and os.path.getsize(output_path) > 0:
        print(f"SKIPPED (cached): {output_path} already exists.")
        sys.exit(0)

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    # 1. Validate audio
    if not os.path.isfile(args.audio):
        print(f"Error: Audio file '{args.audio}' not found.", file=sys.stderr)
        sys.exit(1)

    audio_duration = get_audio_duration(args.audio)
    if audio_duration <= 0.0:
        print(f"Error: Could not determine duration of audio file '{args.audio}'.", file=sys.stderr)
        sys.exit(1)

    # 2. Collect and validate images
    images = parse_image_inputs(args.images, args.image_dir, random_count=args.random_count)
    if not images:
        print("Error: No valid image files found from --images or --image-dir.", file=sys.stderr)
        sys.exit(1)

    width, height = parse_resolution(args.resolution)
    print(f"Loaded {len(images)} images.")
    print(f"Audio file: {args.audio} (Duration: {audio_duration:.2f}s)")
    print(f"Target resolution: {width}x{height} @ {args.fps}fps")
    print(f"Output path: {output_path}")

    # Build scaling filter (blur fill by default to avoid black bars without distortion)
    scale_filter = build_video_scale_filter(width, height, bg_mode=args.bg_mode)

    vcodec_args = _detect_hw_encoder()
    out_fmt_args = ["-f", "mp4"] if not os.path.splitext(output_path)[1] else []

    # Case A: Single image loop
    if len(images) == 1:
        single_img = images[0]
        print(f"Rendering single-image loop: {single_img}")
        cmd = [
            "ffmpeg", "-y",
            "-loop", "1",
            "-framerate", str(args.fps),
            "-i", single_img,
            "-i", args.audio,
            "-vf", scale_filter,
            *vcodec_args,
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            "-movflags", "+faststart",
            *out_fmt_args,
            output_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0 and "h264_videotoolbox" in vcodec_args:
            cmd_sw = [
                "ffmpeg", "-y", "-loop", "1", "-framerate", str(args.fps),
                "-i", single_img, "-i", args.audio, "-vf", scale_filter,
                "-c:v", "libx264", "-preset", "ultrafast", "-tune", "stillimage",
                "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                *out_fmt_args,
                output_path
            ]
            result = subprocess.run(cmd_sw, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"Error: FFmpeg execution failed.\n{result.stderr}", file=sys.stderr)
            sys.exit(result.returncode)

    # Case B: Multi-image slideshow (looped at --slide-duration to cover full audio)
    else:
        timeline = build_looped_timeline(images, audio_duration, args.slide_duration)
        print(f"Rendering slideshow: {len(images)} unique image(s), {len(timeline)} slide(s) (~{args.slide_duration:.1f}s/slide, bg={args.bg_mode})")

        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f_concat:
            concat_path = f_concat.name
            for img, dur in timeline:
                # Escape single quote for concat demuxer
                escaped_img = img.replace("'", "'\\''")
                f_concat.write(f"file '{escaped_img}'\n")
                f_concat.write(f"duration {dur:.4f}\n")
            # FFmpeg concat demuxer requires repeating the last file
            last_escaped = timeline[-1][0].replace("'", "'\\''")
            f_concat.write(f"file '{last_escaped}'\n")

        try:
            cmd = [
                "ffmpeg", "-y",
                "-f", "concat",
                "-safe", "0",
                "-i", concat_path,
                "-i", args.audio,
                "-vf", scale_filter,
                "-r", str(args.fps),
                *vcodec_args,
                "-c:a", "aac",
                "-b:a", "192k",
                "-shortest",
                "-movflags", "+faststart",
                *out_fmt_args,
                output_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0 and "h264_videotoolbox" in vcodec_args:
                cmd_sw = [
                    "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_path,
                    "-i", args.audio, "-vf", scale_filter, "-r", str(args.fps),
                    "-c:v", "libx264", "-preset", "ultrafast",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                    *out_fmt_args,
                    output_path
                ]
                result = subprocess.run(cmd_sw, capture_output=True, text=True)
            if result.returncode != 0:
                print(f"Error: FFmpeg slideshow failed.\n{result.stderr}", file=sys.stderr)
                sys.exit(result.returncode)
        finally:
            if os.path.exists(concat_path):
                os.remove(concat_path)

    # Verify generated file
    if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
        file_size_mb = os.path.getsize(output_path) / (1024 * 1024)
        print(f"SUCCESS: Video successfully created at: {output_path} ({file_size_mb:.2f} MB)")
        sys.exit(0)
    else:
        print("Error: Output video file was not generated.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
