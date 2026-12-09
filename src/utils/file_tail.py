"""
File Tail Utility
=================
High-performance, memory-efficient reverse-block file reader for streaming/tailing logs.
Reads from the end of file in reverse chunks without loading the entire file into memory.
"""

import os
from typing import List


def read_last_lines(file_path: str, n: int = 100, chunk_size: int = 8192) -> List[str]:
    """
    Reads the last `n` lines from `file_path` in reverse order using binary chunks.
    Guarantees O(n * line_length) memory consumption regardless of file size.
    """
    if n <= 0 or not os.path.exists(file_path):
        return []

    file_size = os.path.getsize(file_path)
    if file_size == 0:
        return []

    buffer = bytearray()

    with open(file_path, "rb") as f:
        remaining_bytes = file_size
        f.seek(0, os.SEEK_END)

        while remaining_bytes > 0:
            read_size = min(remaining_bytes, chunk_size)
            remaining_bytes -= read_size
            f.seek(remaining_bytes, os.SEEK_SET)
            chunk = f.read(read_size)

            buffer = bytearray(chunk) + buffer
            # Count newline occurrences (n + 1 to ensure full boundary of the nth line from end)
            newline_count = buffer.count(b"\n")
            if newline_count >= n + 1:
                break

        # Decode buffer to string
        text = buffer.decode("utf-8", errors="replace")
        split_lines = text.splitlines(keepends=True)
        return split_lines[-n:]
