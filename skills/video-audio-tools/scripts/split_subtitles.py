#!/usr/bin/env python3
"""
split_subtitles.py — Split a large transcript/subtitle JSON file into smaller blocks
with overlap context for parallel translation via workflow for_each.
"""

import argparse
import json
import os
import sys
from typing import Any, Dict, List


def load_segments(input_path: str) -> List[Dict[str, Any]]:
    with open(input_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and isinstance(data.get("segments"), list):
        return data["segments"]
    raise ValueError(f"Unsupported transcript JSON structure in '{input_path}'")


def main():
    parser = argparse.ArgumentParser(description="Split transcript JSON into blocks for parallel translation.")
    parser.add_argument("--input", "-i", required=True, help="Input transcript JSON path")
    parser.add_argument("--output-dir", "-o", default="sub_blocks", help="Directory to write block JSON files")
    parser.add_argument("--block-size", type=int, default=40, help="Segments per block (default: 40)")
    parser.add_argument("--overlap", type=int, default=3, help="Preceding context segments (default: 3)")
    parser.add_argument("--skip-existing", action="store_true", help="Reuse existing block files if present")
    args = parser.parse_args()

    if not os.path.isfile(args.input):
        print(f"Error: Input transcript file not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    segments = load_segments(args.input)
    if not segments:
        print("Error: Transcript contains 0 segments.", file=sys.stderr)
        sys.exit(1)

    block_size = max(1, args.block_size)
    overlap = max(0, args.overlap)
    os.makedirs(args.output_dir, exist_ok=True)

    descriptors: List[Dict[str, Any]] = []
    total = len(segments)
    block_idx = 0

    for start_idx in range(0, total, block_size):
        block_idx += 1
        end_idx = min(start_idx + block_size, total)
        ctx_start = max(0, start_idx - overlap)

        block_id = f"block_{block_idx:03d}"
        in_file = os.path.join(args.output_dir, f"{block_id}.json")
        out_file = os.path.join(args.output_dir, f"{block_id}_vi.json")

        payload = {
            "block_id": block_id,
            "context_before": segments[ctx_start:start_idx],
            "segments": segments[start_idx:end_idx],
            "output_file": out_file,
        }
        with open(in_file, "w", encoding="utf-8") as bf:
            json.dump(payload, bf, ensure_ascii=False, indent=2)

        descriptors.append({
            "block_id": block_id,
            "input_file": in_file,
            "output_file": out_file,
            "count": end_idx - start_idx,
        })

    print(json.dumps(descriptors, ensure_ascii=False))


if __name__ == "__main__":
    main()
