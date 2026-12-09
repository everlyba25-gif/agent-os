#!/usr/bin/env python3
"""
list_voices.py — List available Edge-TTS voices with optional language filtering.
"""

import argparse
import asyncio
import sys


async def list_voices(language: str = ""):
    try:
        import edge_tts
    except ImportError:
        print("Error: edge-tts is not installed.", file=sys.stderr)
        print("Install with: pip install edge-tts", file=sys.stderr)
        sys.exit(1)

    voices = await edge_tts.list_voices()
    filter_lang = (language or "").strip().lower()

    if filter_lang:
        filtered = [v for v in voices if v["Locale"].lower().startswith(filter_lang)]
    else:
        filtered = voices

    print(f"\nAvailable Voices {'(Filtered: ' + filter_lang + ')' if filter_lang else '(All languages)'}:\n")
    print(f"{'Voice Name':<32} {'Gender':<10} {'Locale':<12} {'Suggested Style'}")
    print("-" * 75)

    if not filtered:
        print(f"No voices found matching language filter '{language}'.")
        return

    for v in filtered:
        short_name = v.get("ShortName", "")
        gender = v.get("Gender", "Unknown")
        locale = v.get("Locale", "")
        desc = "Female" if "Female" in gender else "Male"
        print(f"{short_name:<32} {gender:<10} {locale:<12} {desc}")

    print(f"\nTotal: {len(filtered)} voice(s) found.")


def main():
    parser = argparse.ArgumentParser(description="List Edge-TTS voices")
    parser.add_argument("--language", "-l", default="", help="Language prefix to filter (e.g. 'vi', 'en', 'ja', 'fr')")
    args = parser.parse_args()

    asyncio.run(list_voices(args.language))


if __name__ == "__main__":
    main()
