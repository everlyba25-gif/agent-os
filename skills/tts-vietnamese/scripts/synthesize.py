#!/usr/bin/env python3
"""
synthesize.py — Generate Vietnamese speech from timestamped text segments using Edge-TTS.
Produces a single WAV/MP3 audio file with proper timing alignment to original segments.

Key features:
- Per-segment TTS generation with Edge-TTS
- Silence padding to maintain timestamp alignment
- Speech rate adjustment if TTS output is too long
- Concatenation into single audio file
"""

import argparse
import asyncio
import json
import os
import struct
import sys
import tempfile
import subprocess
import wave


async def tts_segment(text: str, voice: str, rate: str, volume: str, output_path: str) -> bool:
    """Generate TTS audio for a single text segment using edge-tts. Returns True on success."""
    import edge_tts
    import asyncio

    for attempt in range(3):
        try:
            communicate = edge_tts.Communicate(text, voice, rate=rate, volume=volume)
            await asyncio.wait_for(communicate.save(output_path), timeout=15.0)
            if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                return True
        except Exception as e:
            if attempt == 2:
                print(f"    → Warning: TTS failed for segment. Error: {e}", file=sys.stderr)
                return False
            await asyncio.sleep(1)
    return False


def get_audio_duration(file_path: str) -> float:
    """Get duration of an audio file in seconds using ffprobe."""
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


def generate_silence_wav(duration_seconds: float, output_path: str, sample_rate: int = 24000):
    """Generate a WAV file of silence with the specified duration."""
    num_samples = int(sample_rate * duration_seconds)
    if num_samples <= 0:
        num_samples = 1

    with wave.open(output_path, 'w') as wav_file:
        wav_file.setnchannels(1)            # mono
        wav_file.setsampwidth(2)            # 16-bit
        wav_file.setframerate(sample_rate)
        # Write silence (zeros)
        silence_data = struct.pack(f'<{num_samples}h', *([0] * num_samples))
        wav_file.writeframes(silence_data)


def convert_to_wav(input_path: str, output_path: str, sample_rate: int = 24000):
    """Convert any audio file to WAV format using ffmpeg."""
    cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-acodec", "pcm_s16le",
        "-ar", str(sample_rate),
        "-ac", "1",
        output_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode == 0


def adjust_speed(input_path: str, output_path: str, speed_factor: float):
    """Adjust audio playback speed using ffmpeg atempo filter."""
    # atempo filter only supports 0.5 to 2.0, chain if needed
    filters = []
    remaining = speed_factor
    while remaining > 2.0:
        filters.append("atempo=2.0")
        remaining /= 2.0
    while remaining < 0.5:
        filters.append("atempo=0.5")
        remaining /= 0.5
    filters.append(f"atempo={remaining:.4f}")

    filter_chain = ",".join(filters)

    cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-filter:a", filter_chain,
        "-acodec", "pcm_s16le",
        "-ar", "24000",
        "-ac", "1",
        output_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode == 0


def concat_wav_files(file_list: list, output_path: str):
    """Concatenate WAV files using ffmpeg concat demuxer."""
    # Create a concat list file
    list_path = output_path + ".concat.txt"
    with open(list_path, "w") as f:
        for fp in file_list:
            # Escape single quotes in file paths
            safe_path = os.path.abspath(fp).replace("'", "'\\''")
            f.write(f"file '{safe_path}'\n")

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", list_path,
        "-acodec", "pcm_s16le",
        "-ar", "24000",
        "-ac", "1",
        output_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)

    # Cleanup
    if os.path.exists(list_path):
        os.remove(list_path)

    return result.returncode == 0


def parse_time(t) -> float:
    if isinstance(t, (int, float)):
        return float(t)
    parts = str(t).split(':')
    seconds = 0.0
    for p in parts:
        seconds = seconds * 60 + float(p)
    return seconds

async def synthesize_segments(segments: list, voice: str, rate: str, volume: str,
                               output_path: str, temp_dir: str):
    """
    Synthesize all segments with timing alignment.

    Strategy:
    1. For each segment, generate TTS audio
    2. If segment starts after previous segment ends, insert silence gap
    3. If TTS audio is longer than the time window, speed it up (max 1.3x)
    4. If TTS audio is shorter than the time window, pad with silence
    5. Concatenate everything
    """
    audio_parts = []
    current_time = 0.0  # Track where we are in the timeline

    for idx, seg in enumerate(segments):
        seg_start = parse_time(seg["start"])
        seg_end = parse_time(seg["end"])
        seg_text = seg["text"].strip()
        seg_window = seg_end - seg_start  # Available time window

        if not seg_text:
            print(f"  Segment {idx}: [empty text, skipping]")
            continue

        print(f"  Segment {idx}: [{seg_start:.2f}s - {seg_end:.2f}s] \"{seg_text[:50]}...\"")

        # 1. Insert silence gap if needed (from current_time to seg_start)
        gap = seg_start - current_time
        if gap > 0.05:  # Only if gap > 50ms
            silence_path = os.path.join(temp_dir, f"silence_gap_{idx}.wav")
            generate_silence_wav(gap, silence_path)
            audio_parts.append(silence_path)
            print(f"    → Gap silence: {gap:.2f}s")

        # 2. Generate TTS audio for this segment
        tts_mp3 = os.path.join(temp_dir, f"tts_seg_{idx}.mp3")
        tts_wav = os.path.join(temp_dir, f"tts_seg_{idx}.wav")

        success = await tts_segment(seg_text, voice, rate, volume, tts_mp3)
        if not success:
            generate_silence_wav(seg_window, tts_wav)
            audio_parts.append(tts_wav)
            current_time = seg_end
            continue

        # Convert to WAV for processing
        if not convert_to_wav(tts_mp3, tts_wav):
            print(f"    ⚠ Warning: Failed to convert segment {idx}, skipping.")
            current_time = seg_end
            continue

        tts_duration = get_audio_duration(tts_wav)
        print(f"    → TTS duration: {tts_duration:.2f}s (window: {seg_window:.2f}s)")

        # 3. Adjust timing
        if tts_duration > seg_window * 1.05 and seg_window > 0:
            # TTS is longer than window — speed up
            speed_factor = tts_duration / seg_window
            if speed_factor > 1.5:
                speed_factor = 1.5  # Cap at 1.5x to keep intelligibility
                print(f"    → Capped speed to {speed_factor:.2f}x (would need {tts_duration / seg_window:.2f}x)")
            else:
                print(f"    → Speeding up to {speed_factor:.2f}x")

            adjusted_wav = os.path.join(temp_dir, f"tts_seg_{idx}_adjusted.wav")
            if adjust_speed(tts_wav, adjusted_wav, speed_factor):
                audio_parts.append(adjusted_wav)
                adjusted_duration = get_audio_duration(adjusted_wav)
                # If still longer after speed adjustment, we just accept it
                # (slight overlap is better than cutting words)
                current_time = seg_start + adjusted_duration
            else:
                audio_parts.append(tts_wav)
                current_time = seg_start + tts_duration

        elif tts_duration < seg_window * 0.95 and seg_window > 0:
            # TTS is shorter than window — add trailing silence
            audio_parts.append(tts_wav)
            pad_duration = seg_window - tts_duration
            if pad_duration > 0.05:
                pad_path = os.path.join(temp_dir, f"silence_pad_{idx}.wav")
                generate_silence_wav(pad_duration, pad_path)
                audio_parts.append(pad_path)
                print(f"    → Padding: {pad_duration:.2f}s silence")
            current_time = seg_end

        else:
            # Duration roughly matches — use as-is
            audio_parts.append(tts_wav)
            current_time = seg_start + tts_duration

    # 4. Concatenate all parts
    if not audio_parts:
        print("Error: No audio segments were generated.", file=sys.stderr)
        sys.exit(1)

    print(f"\nConcatenating {len(audio_parts)} audio parts...")

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    # If output is MP3, concat to WAV first then convert
    if output_path.lower().endswith(".mp3"):
        temp_wav_out = os.path.join(temp_dir, "final_concat.wav")
        if not concat_wav_files(audio_parts, temp_wav_out):
            print("Error: Failed to concatenate audio parts.", file=sys.stderr)
            sys.exit(1)
        # Convert to MP3
        cmd = ["ffmpeg", "-y", "-i", temp_wav_out, "-codec:a", "libmp3lame", "-b:a", "192k", output_path]
        subprocess.run(cmd, capture_output=True, text=True)
    else:
        if not concat_wav_files(audio_parts, output_path):
            print("Error: Failed to concatenate audio parts.", file=sys.stderr)
            sys.exit(1)


def main():
    # Lower process priority to yield CPU to other apps
    if hasattr(os, 'nice'):
        try:
            os.nice(10)
        except Exception:
            pass

    parser = argparse.ArgumentParser(description="Generate Vietnamese speech from timestamped segments")
    parser.add_argument("--input", "-i", required=True, help="Input JSON file with segments")
    parser.add_argument("--output", "-o", required=True, help="Output audio file (.wav or .mp3)")
    parser.add_argument("--voice", "-v", default="vi-VN-HoaiMyNeural",
                        help="Edge-TTS voice name (default: vi-VN-HoaiMyNeural)")
    parser.add_argument("--rate", default="+0%",
                        help="Speech rate adjustment, e.g. '+10%%', '-5%%' (default: '+0%%')")
    parser.add_argument("--volume", default="+0%",
                        help="Volume adjustment, e.g. '+20%%' (default: '+0%%')")
    args = parser.parse_args()

    # Validate input
    if not os.path.exists(args.input):
        print(f"Error: Input file '{args.input}' not found.", file=sys.stderr)
        sys.exit(1)

    # Import edge_tts
    try:
        import edge_tts
    except ImportError:
        print("Error: edge-tts is not installed.", file=sys.stderr)
        print("Install with: pip install edge-tts", file=sys.stderr)
        sys.exit(1)

    # Load segments
    with open(args.input, "r", encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, list):
        segments = data
    else:
        segments = data.get("segments", [])
    if not segments:
        print("Error: No segments found in input JSON.", file=sys.stderr)
        sys.exit(1)

    print(f"TTS Vietnamese — Edge-TTS")
    print(f"  Voice: {args.voice}")
    print(f"  Rate: {args.rate}")
    print(f"  Segments: {len(segments)}")
    print(f"  Output: {args.output}")
    print()

    # Create temp directory for intermediate files
    with tempfile.TemporaryDirectory(prefix="tts_vi_") as temp_dir:
        asyncio.run(synthesize_segments(
            segments=segments,
            voice=args.voice,
            rate=args.rate,
            volume=args.volume,
            output_path=args.output,
            temp_dir=temp_dir
        ))

    # Verify output
    if os.path.exists(args.output):
        size_mb = os.path.getsize(args.output) / (1024 * 1024)
        duration = get_audio_duration(args.output)
        print(f"\nSuccess: Audio saved to {args.output} ({size_mb:.1f} MB, {duration:.2f}s)")
    else:
        print("Error: Output file was not created.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
