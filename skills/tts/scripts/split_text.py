#!/usr/bin/env python3
"""
split_text.py — Split large text/markdown files into balanced chunks at paragraph/sentence boundaries.
Writes chunk_XXX.txt files and manifest.json, and emits JSON arrays for workflow for_each fan-out.
"""

import argparse
import json
import os
import re
import sys
from typing import List, Dict, Any

try:
    from _path_utils import resolve_safe_input_path, read_document_text
except ImportError:
    try:
        from skills.tts.scripts._path_utils import resolve_safe_input_path, read_document_text
    except ImportError:
        def resolve_safe_input_path(p):
            return p

        def read_document_text(p):
            with open(p, "r", encoding="utf-8", errors="replace") as f:
                return f.read()


def split_text_smart(text: str, max_chars: int = 3000) -> List[str]:
    """Split text into chunks up to max_chars, preferring heading, paragraph, and sentence boundaries."""
    text = text.strip()
    if not text:
        return []
    if len(text) <= max_chars:
        return [text]

    # Split into paragraphs first (preserve double-newline boundaries)
    paragraphs = re.split(r"\n\s*\n", text)
    chunks: List[str] = []
    current_parts: List[str] = []
    current_len = 0

    def _flush():
        nonlocal current_parts, current_len
        if current_parts:
            chunks.append("\n\n".join(current_parts).strip())
            current_parts = []
            current_len = 0

    for para in paragraphs:
        p = para.strip()
        if not p:
            continue

        # If a single paragraph exceeds max_chars, split by sentences / lines
        if len(p) > max_chars:
            _flush()
            sentences = re.split(r"(?<=[.!?…。！？\n])\s+", p)
            sub_parts: List[str] = []
            sub_len = 0
            for sent in sentences:
                s = sent.strip()
                if not s:
                    continue
                if len(s) > max_chars:
                    # Hard wrap by words as last resort
                    if sub_parts:
                        chunks.append(" ".join(sub_parts).strip())
                        sub_parts = []
                        sub_len = 0
                    words = s.split()
                    w_buf: List[str] = []
                    w_len = 0
                    for w in words:
                        add_len = len(w) + (1 if w_buf else 0)
                        if w_len + add_len > max_chars and w_buf:
                            chunks.append(" ".join(w_buf))
                            w_buf = [w]
                            w_len = len(w)
                        else:
                            w_buf.append(w)
                            w_len += add_len
                    if w_buf:
                        chunks.append(" ".join(w_buf))
                    continue

                add_len = len(s) + (1 if sub_parts else 0)
                if sub_len + add_len > max_chars and sub_parts:
                    chunks.append(" ".join(sub_parts).strip())
                    sub_parts = [s]
                    sub_len = len(s)
                else:
                    sub_parts.append(s)
                    sub_len += add_len
            if sub_parts:
                chunks.append(" ".join(sub_parts).strip())
            continue

        add_len = len(p) + (2 if current_parts else 0)
        if current_len + add_len > max_chars and current_parts:
            _flush()
        current_parts.append(p)
        current_len += len(p) + (2 if len(current_parts) > 1 else 0)

    _flush()
    return [c for c in chunks if c.strip()]


def main():
    parser = argparse.ArgumentParser(description="Split a large text/markdown file into chunks for parallel TTS/Video.")
    parser.add_argument("--input", "-i", default="", help="Input text/markdown file path")
    parser.add_argument("--output-dir", "-o", default="chunks", help="Directory to store chunk files (default: chunks)")
    parser.add_argument("--max-chars", type=int, default=3000, help="Max characters per chunk (default: 3000)")
    parser.add_argument("--language", "-l", default="vi", help="TTS language code (default: vi)")
    parser.add_argument("--chunk-size", type=int, default=500, help="TTS internal chunk-size (default: 500)")
    parser.add_argument("--delay", type=float, default=0.3, help="TTS delay between sub-chunks (default: 0.3)")
    parser.add_argument("--from-manifest", default="", help="Read existing manifest.json instead of re-splitting")
    parser.add_argument("--skip-existing", action="store_true", help="Reuse cached chunks if manifest matches source")
    parser.add_argument(
        "--mode",
        choices=["tts_commands", "chunks", "slideshow_commands"],
        default="tts_commands",
        help="Output JSON format (default: tts_commands)"
    )
    args = parser.parse_args()

    manifest: List[Dict[str, Any]] = []

    if args.from_manifest and os.path.isfile(args.from_manifest):
        with open(args.from_manifest, "r", encoding="utf-8") as mf:
            loaded_mf = json.load(mf)
            manifest = loaded_mf.get("chunks", []) if isinstance(loaded_mf, dict) else loaded_mf
    else:
        if not args.input:
            print("Error: --input or --from-manifest is required.", file=sys.stderr)
            sys.exit(1)

        resolved_input = resolve_safe_input_path(args.input)
        if not os.path.isfile(resolved_input):
            print(f"Error: Input file not found: {args.input}", file=sys.stderr)
            sys.exit(1)

        import hashlib
        h = hashlib.sha256()
        with open(resolved_input, "rb") as hf:
            for block in iter(lambda: hf.read(1024 * 1024), b""):
                h.update(block)
        source_sha = h.hexdigest()

        manifest_path = os.path.join(args.output_dir, "manifest.json")
        if args.skip_existing and os.path.isfile(manifest_path):
            try:
                with open(manifest_path, "r", encoding="utf-8") as mf:
                    cached = json.load(mf)
                if isinstance(cached, dict) and cached.get("source_sha256") == source_sha:
                    cached_chunks = cached.get("chunks", [])
                    if cached_chunks and all(os.path.isfile(c["text_file"]) for c in cached_chunks):
                        manifest = cached_chunks
            except Exception:
                manifest = []

        if not manifest:
            raw_text = read_document_text(resolved_input)

            chunks = split_text_smart(raw_text, max_chars=max(200, args.max_chars))
            if not chunks:
                print("Error: Input file is empty.", file=sys.stderr)
                sys.exit(1)

            os.makedirs(args.output_dir, exist_ok=True)
            for idx, chunk_text in enumerate(chunks, start=1):
                cid = f"chunk_{idx:03d}"
                text_rel = os.path.join(args.output_dir, f"{cid}.txt")
                audio_rel = os.path.join(args.output_dir, f"{cid}.mp3")
                image_rel = os.path.join(args.output_dir, f"{cid}_scene.jpg")
                video_rel = os.path.join(args.output_dir, f"{cid}.mp4")

                with open(text_rel, "w", encoding="utf-8") as cf:
                    cf.write(chunk_text)

                manifest.append({
                    "index": idx,
                    "id": cid,
                    "text_file": text_rel,
                    "audio_file": audio_rel,
                    "image_file": image_rel,
                    "video_file": video_rel,
                    "chars": len(chunk_text),
                })

            with open(manifest_path, "w", encoding="utf-8") as mf:
                json.dump({
                    "source_path": os.path.abspath(resolved_input),
                    "source_sha256": source_sha,
                    "total_chunks": len(manifest),
                    "chunks": manifest,
                }, mf, ensure_ascii=False, indent=2)

    if args.mode == "tts_commands":
        cmds = [
            f"tts synthesize --input {item['text_file']} --output {item['audio_file']} "
            f"--language {args.language} --chunk-size {args.chunk_size} --delay {args.delay}"
            for item in manifest
        ]
        print(json.dumps(cmds, ensure_ascii=False))
    elif args.mode == "slideshow_commands":
        cmds = []
        # Collect any existing images as fallback if a specific chunk image failed
        fallback_imgs = [
            item["image_file"] for item in manifest if os.path.isfile(item["image_file"])
        ]
        for item in manifest:
            if not os.path.isfile(item["audio_file"]):
                continue
            img = item["image_file"]
            if not os.path.isfile(img):
                if fallback_imgs:
                    img = fallback_imgs[0]
                else:
                    continue
            cmds.append(
                f"video-audio-tools create_slideshow --images {img} "
                f"--audio {item['audio_file']} --output {item['video_file']}"
            )
        print(json.dumps(cmds, ensure_ascii=False))
    else:
        print(json.dumps(manifest, ensure_ascii=False))


if __name__ == "__main__":
    main()
