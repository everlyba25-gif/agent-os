#!/usr/bin/env python3
"""
test_voice.py — Generate a short test audio preview for any language or voice.
"""

import argparse
import asyncio
import os
import sys

# Path utility import
try:
    from _path_utils import ensure_output_dir
except ImportError:
    try:
        from skills.tts.scripts._path_utils import ensure_output_dir
    except ImportError:
        def ensure_output_dir(p):
            os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
            return p

from synthesize import resolve_voice


DEFAULT_TEST_TEXTS = {
    "vi": "Xin chào! Đây là bản nghe thử giọng đọc tiếng Việt của hệ thống.",
    "en": "Hello! This is a test preview of the English text-to-speech voice.",
    "ja": "こんにちは！これは音声合成プレビューのテストです。",
    "zh": "你好！这是语音合成预览测试。",
    "fr": "Bonjour ! Ceci est un aperçu de la synthèse vocale en français.",
    "es": "¡Hola! Esta es una prueba de voz para la síntesis de texto.",
    "de": "Hallo! Dies ist eine Vorschau der Text-to-Speech-Sprachsynthese.",
    "ko": "안녕하세요! 이것은 음성 합성 미리보기 테스트입니다.",
}


async def run_test(language: str, voice: str, gender: str, text: str, output: str):
    try:
        import edge_tts
    except ImportError:
        print("Error: edge-tts is not installed.", file=sys.stderr)
        print("Install with: pip install edge-tts", file=sys.stderr)
        sys.exit(1)

    resolved_voice = await resolve_voice(language, gender, voice)
    
    if not text:
        lang_key = (language or "vi").lower().split("-")[0]
        text = DEFAULT_TEST_TEXTS.get(lang_key, DEFAULT_TEST_TEXTS["en"])

    safe_output = ensure_output_dir(output)

    print(f"Generating voice test preview...")
    print(f"  Language: {language}")
    print(f"  Voice:    {resolved_voice}")
    print(f"  Gender:   {gender}")
    print(f"  Text:     \"{text}\"")
    print(f"  Output:   {safe_output}")

    communicate = edge_tts.Communicate(text, resolved_voice)
    await communicate.save(safe_output)

    if os.path.exists(safe_output) and os.path.getsize(safe_output) > 0:
        size_kb = os.path.getsize(safe_output) / 1024
        print(f"\n✅ Success: Test audio saved to {safe_output} ({size_kb:.1f} KB)")
    else:
        print("\n❌ Error: Output file was not created.", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Test Edge-TTS voice preview")
    parser.add_argument("--language", "-l", default="vi", help="Language code (vi, en, ja, fr, etc.)")
    parser.add_argument("--voice", "-v", default="", help="Specific voice name to test")
    parser.add_argument("--gender", default="female", choices=["female", "male"], help="Voice gender")
    parser.add_argument("--text", "-t", default="", help="Custom text to speak")
    parser.add_argument("--output", "-o", default="temp/test_voice.mp3", help="Output audio file path")
    args = parser.parse_args()

    asyncio.run(run_test(args.language, args.voice, args.gender, args.text, args.output))


if __name__ == "__main__":
    main()
