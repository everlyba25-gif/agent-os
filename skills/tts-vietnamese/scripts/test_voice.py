#!/usr/bin/env python3
"""
test_voice.py — Generate a short test audio to preview an Edge-TTS voice.
"""

import argparse
import asyncio
import sys
import os


async def test_voice(voice: str, text: str, output: str):
    try:
        import edge_tts
    except ImportError:
        print("Error: edge-tts is not installed.", file=sys.stderr)
        print("Install with: pip install edge-tts", file=sys.stderr)
        sys.exit(1)

    print(f"Generating test audio...")
    print(f"  Voice: {voice}")
    print(f"  Text: \"{text}\"")
    print(f"  Output: {output}")

    os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)

    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output)

    if os.path.exists(output):
        size_kb = os.path.getsize(output) / 1024
        print(f"\nSuccess: Test audio saved to {output} ({size_kb:.1f} KB)")
    else:
        print("Error: Output file was not created.", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Test an Edge-TTS voice")
    parser.add_argument("--voice", "-v", default="vi-VN-HoaiMyNeural",
                        help="Voice name (default: vi-VN-HoaiMyNeural)")
    parser.add_argument("--text", "-t", default="Xin chào, đây là giọng nói thử nghiệm tiếng Việt.",
                        help="Text to speak")
    parser.add_argument("--output", "-o", default="temp/test_voice.mp3",
                        help="Output file path (default: temp/test_voice.mp3)")
    args = parser.parse_args()

    asyncio.run(test_voice(args.voice, args.text, args.output))


if __name__ == "__main__":
    main()
