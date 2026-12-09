#!/usr/bin/env python3
"""
list_voices.py — List available Vietnamese voices from Edge-TTS.
"""

import asyncio
import sys


async def list_vietnamese_voices():
    try:
        import edge_tts
    except ImportError:
        print("Error: edge-tts is not installed.", file=sys.stderr)
        print("Install with: pip install edge-tts", file=sys.stderr)
        sys.exit(1)

    voices = await edge_tts.list_voices()

    print("Available Vietnamese voices:\n")
    print(f"{'Voice Name':<30} {'Gender':<10} {'Locale':<10}")
    print("-" * 50)

    vi_voices = [v for v in voices if v["Locale"].startswith("vi")]

    if not vi_voices:
        print("No Vietnamese voices found.")
        return

    for v in vi_voices:
        print(f"{v['ShortName']:<30} {v['Gender']:<10} {v['Locale']:<10}")

    print(f"\nTotal: {len(vi_voices)} Vietnamese voice(s)")
    print("\nRecommended: vi-VN-HoaiMyNeural (Female, natural and warm)")


if __name__ == "__main__":
    asyncio.run(list_vietnamese_voices())
