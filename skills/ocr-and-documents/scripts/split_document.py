#!/usr/bin/env python3
"""
split_document.py — Split large documents (.pdf, .docx, .md, .txt) into balanced text chunks
and emit manifest.json / JSON arrays for parallel map-reduce processing in workflow for_each nodes.
"""

import argparse
import hashlib
import json
import os
import re
import sys
from typing import Any, Dict, List


def _split_text_blocks(text: str, max_chars: int = 4000) -> List[str]:
    """Split text into chunks up to max_chars at paragraph/sentence boundaries."""
    cleaned = text.strip()
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    paragraphs = re.split(r"\n\s*\n", cleaned)
    chunks: List[str] = []
    buf: List[str] = []
    buf_len = 0

    def _flush():
        nonlocal buf, buf_len
        if buf:
            chunks.append("\n\n".join(buf).strip())
            buf = []
            buf_len = 0

    for para in paragraphs:
        p = para.strip()
        if not p:
            continue
        if len(p) > max_chars:
            _flush()
            sentences = re.split(r"(?<=[.!?…。！？\n])\s+", p)
            s_buf: List[str] = []
            s_len = 0
            for sent in sentences:
                s = sent.strip()
                if not s:
                    continue
                if len(s) > max_chars:
                    if s_buf:
                        chunks.append(" ".join(s_buf).strip())
                        s_buf, s_len = [], 0
                    for i in range(0, len(s), max_chars):
                        chunks.append(s[i : i + max_chars].strip())
                    continue
                add = len(s) + (1 if s_buf else 0)
                if s_len + add > max_chars and s_buf:
                    chunks.append(" ".join(s_buf).strip())
                    s_buf, s_len = [s], len(s)
                else:
                    s_buf.append(s)
                    s_len += add
            if s_buf:
                chunks.append(" ".join(s_buf).strip())
            continue

        add = len(p) + (2 if buf else 0)
        if buf_len + add > max_chars and buf:
            _flush()
        buf.append(p)
        buf_len += len(p) + (2 if len(buf) > 1 else 0)

    _flush()
    return [c for c in chunks if c]


def split_document_file(
    input_path: str,
    output_dir: str,
    max_chars: int = 4000,
    pages_per_chunk: int = 5,
    skip_existing: bool = False,
) -> Dict[str, Any]:
    """Extract and split .pdf, .docx, .md, or .txt into chunk_XXX.txt files and manifest.json."""
    if not os.path.isfile(input_path):
        raise FileNotFoundError(f"Document file not found: {input_path}")

    source_abs = os.path.abspath(input_path)
    ext = os.path.splitext(source_abs)[1].lower()

    h = hashlib.sha256()
    with open(source_abs, "rb") as hf:
        for block in iter(lambda: hf.read(1024 * 1024), b""):
            h.update(block)
    source_sha = h.hexdigest()

    os.makedirs(output_dir, exist_ok=True)
    manifest_path = os.path.join(output_dir, "manifest.json")

    if skip_existing and os.path.isfile(manifest_path):
        try:
            with open(manifest_path, "r", encoding="utf-8") as mf:
                cached = json.load(mf)
            if (
                isinstance(cached, dict)
                and cached.get("source_sha256") == source_sha
                and cached.get("max_chars") == int(max_chars)
                and cached.get("pages_per_chunk") == int(pages_per_chunk)
            ):
                cached_chunks = cached.get("chunks", [])
                if cached_chunks and all(os.path.isfile(c.get("text_file", "")) for c in cached_chunks):
                    cached["manifest_path"] = manifest_path
                    return cached
        except Exception:
            pass

    raw_chunks: List[Dict[str, Any]] = []
    if ext == ".pdf":
        import fitz  # pymupdf

        doc = fitz.open(source_abs)
        try:
            total_pages = len(doc)
            step = max(1, int(pages_per_chunk))
            for p_start in range(0, total_pages, step):
                p_end = min(total_pages, p_start + step)
                page_texts = []
                for p_idx in range(p_start, p_end):
                    txt = doc[p_idx].get_text("text").strip()
                    if txt:
                        page_texts.append(f"--- Page {p_idx + 1} ---\n{txt}")
                combined = "\n\n".join(page_texts).strip()
                if not combined:
                    continue
                for sub_txt in _split_text_blocks(combined, max_chars=max(200, int(max_chars))):
                    raw_chunks.append({"text": sub_txt, "pages": f"{p_start + 1}-{p_end}"})
        finally:
            doc.close()
    elif ext == ".docx":
        import docx

        document = docx.Document(source_abs)
        full_text = "\n\n".join(p.text.strip() for p in document.paragraphs if p.text and p.text.strip())
        for sub_txt in _split_text_blocks(full_text, max_chars=max(200, int(max_chars))):
            raw_chunks.append({"text": sub_txt, "pages": None})
    else:
        with open(source_abs, "r", encoding="utf-8", errors="replace") as f:
            full_text = f.read()
        for sub_txt in _split_text_blocks(full_text, max_chars=max(200, int(max_chars))):
            raw_chunks.append({"text": sub_txt, "pages": None})

    if not raw_chunks:
        raise RuntimeError(f"Document produced no extractable text: {input_path}")

    manifest_chunks: List[Dict[str, Any]] = []
    for idx, item in enumerate(raw_chunks, start=1):
        cid = f"doc_chunk_{idx:03d}"
        text_file = os.path.join(output_dir, f"{cid}.txt")
        with open(text_file, "w", encoding="utf-8") as cf:
            cf.write(item["text"])
        entry: Dict[str, Any] = {
            "index": idx,
            "id": cid,
            "text_file": text_file,
            "chars": len(item["text"]),
        }
        if item["pages"] is not None:
            entry["pages"] = item["pages"]
        manifest_chunks.append(entry)

    manifest_data = {
        "source_path": source_abs,
        "source_sha256": source_sha,
        "file_type": ext.lstrip(".") or "txt",
        "max_chars": int(max_chars),
        "pages_per_chunk": int(pages_per_chunk),
        "total_chunks": len(manifest_chunks),
        "chunks": manifest_chunks,
    }
    with open(manifest_path, "w", encoding="utf-8") as mf:
        json.dump(manifest_data, mf, ensure_ascii=False, indent=2)

    manifest_data["manifest_path"] = manifest_path
    return manifest_data


def main():
    parser = argparse.ArgumentParser(description="Split a large document (.pdf/.docx/.md/.txt) into chunks.")
    parser.add_argument("--input", "-i", required=True, help="Input document path")
    parser.add_argument("--output-dir", "-o", default="doc_chunks", help="Output directory for chunks")
    parser.add_argument("--max-chars", type=int, default=4000, help="Max characters per chunk (default: 4000)")
    parser.add_argument("--pages-per-chunk", type=int, default=5, help="PDF pages per batch before char split (default: 5)")
    parser.add_argument("--skip-existing", action="store_true", help="Reuse cached chunks if source matches")
    args = parser.parse_args()

    try:
        res = split_document_file(
            input_path=args.input,
            output_dir=args.output_dir,
            max_chars=args.max_chars,
            pages_per_chunk=args.pages_per_chunk,
            skip_existing=args.skip_existing,
        )
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    print(json.dumps(res["chunks"], ensure_ascii=False))


if __name__ == "__main__":
    main()
