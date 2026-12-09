#!/usr/bin/env python3
"""Shared helpers for splitting large audio and video files by time windows."""

import json
import math
import os
import subprocess
from typing import Any, Dict, List, Tuple


def get_media_duration(file_path: str) -> float:
    """Return media duration in seconds using ffprobe, or 0.0 on failure."""
    cmd = [
        "ffprobe",
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        file_path,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        return 0.0
    try:
        data = json.loads(res.stdout)
        return float((data.get("format") or {}).get("duration") or 0.0)
    except (json.JSONDecodeError, TypeError, ValueError):
        return 0.0


def compute_time_windows(
    total_duration: float,
    segment_seconds: float,
    overlap_seconds: float = 0.0,
) -> List[Tuple[float, float]]:
    """Compute (start_sec, end_sec) windows covering total_duration."""
    if total_duration <= 0:
        return []
    seg = max(1.0, float(segment_seconds))
    overlap = max(0.0, min(float(overlap_seconds), seg * 0.5))

    if total_duration <= seg:
        return [(0.0, round(total_duration, 3))]

    windows: List[Tuple[float, float]] = []
    start = 0.0
    step = seg - overlap
    max_iters = int(math.ceil(total_duration / max(1.0, step))) + 2

    for _ in range(max_iters):
        end = min(total_duration, start + seg)
        windows.append((round(start, 3), round(end, 3)))
        if end >= total_duration - 1e-3:
            break
        start += step

    return windows


def load_cached_manifest(
    manifest_path: str,
    source_abs: str,
    file_key: str,
    extra_match: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Return cached manifest chunks if metadata matches and all chunk files exist."""
    if not os.path.isfile(manifest_path):
        return []
    try:
        with open(manifest_path, "r", encoding="utf-8") as mf:
            cached = json.load(mf)
        if not isinstance(cached, dict):
            return []
        if cached.get("source_path") != source_abs:
            return []
        for k, v in extra_match.items():
            if cached.get(k) != v:
                return []
        chunks = cached.get("chunks", [])
        if chunks and all(os.path.isfile(c.get(file_key, "")) and os.path.getsize(c[file_key]) > 0 for c in chunks):
            return chunks
    except Exception:
        return []
    return []
