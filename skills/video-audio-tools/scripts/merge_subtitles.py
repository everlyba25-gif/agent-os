#!/usr/bin/env python3
"""
merge_subtitles.py — Merge translated subtitle block JSON files back into a single
unified transcript JSON file in natural order.
"""

import argparse
import glob
import json
import os
import re
import sys
from typing import Any, Dict, List


def _natural_sort_key(path: str):
    base = os.path.basename(path)
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", base)]


def _parse_json_lenient(raw_text: str) -> Any:
    s = raw_text.strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s, flags=re.DOTALL).strip()
    return json.loads(s)


def main():
    parser = argparse.ArgumentParser(description="Merge translated subtitle blocks into a single transcript JSON.")
    parser.add_argument("--input-dir", "-d", default="sub_blocks", help="Directory containing translated blocks")
    parser.add_argument("--pattern", default="*_vi.json", help="Glob pattern (default: *_vi.json)")
    parser.add_argument("--output", "-o", required=True, help="Output merged transcript JSON path")
    parser.add_argument("--language", default="vi", help="Target language code (default: vi)")
    parser.add_argument("--source", default="dubbing_translation", help="Source metadata field")
    parser.add_argument("--manifest", default="", help="Optional split_audio manifest.json to apply chunk start_offset")
    parser.add_argument("--reindex", action="store_true", help="Re-index merged segment IDs sequentially (0..N-1)")
    args = parser.parse_args()

    offset_by_file: Dict[str, float] = {}
    if args.manifest and os.path.isfile(args.manifest):
        try:
            with open(args.manifest, "r", encoding="utf-8") as mf:
                mf_data = json.load(mf)
            for c in mf_data.get("chunks", []) if isinstance(mf_data, dict) else []:
                if isinstance(c, dict) and c.get("transcript_file"):
                    offset_by_file[os.path.basename(c["transcript_file"])] = float(c.get("start_offset", 0.0))
        except Exception as e:
            print(f"Warning: Could not read manifest '{args.manifest}': {e}", file=sys.stderr)

    files = glob.glob(os.path.join(args.input_dir, args.pattern))
    files.sort(key=_natural_sort_key)

    if not files:
        print(f"Error: No subtitle block files found in '{args.input_dir}' matching '{args.pattern}'.", file=sys.stderr)
        sys.exit(1)

    merged_segments: List[Dict[str, Any]] = []
    seen_keys = set()

    for fp in files:
        try:
            with open(fp, "r", encoding="utf-8") as f:
                data = _parse_json_lenient(f.read())
        except Exception as e:
            print(f"Warning: Failed to parse '{fp}': {e}", file=sys.stderr)
            continue

        segs = data if isinstance(data, list) else data.get("segments", [])
        if not isinstance(segs, list):
            continue

        already_offset = isinstance(data, dict) and bool(data.get("offset_applied", False))
        file_offset = 0.0 if already_offset else offset_by_file.get(os.path.basename(fp), 0.0)

        for seg in segs:
            if not isinstance(seg, dict):
                continue
            seg_item = dict(seg)
            if file_offset:
                seg_item["start"] = round(float(seg_item.get("start", 0.0)) + file_offset, 3)
                seg_item["end"] = round(float(seg_item.get("end", 0.0)) + file_offset, 3)
                key = (seg_item.get("start"), seg_item.get("end"), seg_item.get("text"))
            else:
                key = (seg_item.get("id"), seg_item.get("start"), seg_item.get("end"))
            if key not in seen_keys:
                seen_keys.add(key)
                merged_segments.append(seg_item)

    if not merged_segments:
        print("Error: Merged transcript has 0 valid segments.", file=sys.stderr)
        sys.exit(1)

    # Ensure chronological order
    merged_segments.sort(key=lambda s: (float(s.get("start", 0.0)), int(s.get("id", 0)) if str(s.get("id", "")).isdigit() else 0))

    if args.reindex or offset_by_file:
        for new_idx, seg in enumerate(merged_segments):
            seg["id"] = new_idx

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    result = {
        "language": args.language,
        "source": args.source,
        "segments": merged_segments,
    }
    with open(args.output, "w", encoding="utf-8") as out_f:
        json.dump(result, out_f, ensure_ascii=False, indent=2)

    print(f"SUCCESS: Merged {len(merged_segments)} segments from {len(files)} block(s) into {args.output}")


if __name__ == "__main__":
    main()
