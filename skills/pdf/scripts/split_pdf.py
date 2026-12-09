#!/usr/bin/env python3
"""
split_pdf.py — Split a large PDF into page batches with smart text-layer vs OCR triage.
Outputs chunk_XXX.pdf, optional extracted text for digital pages, and manifest.json for for_each.
"""

import argparse
import hashlib
import json
import os
import sys
from typing import Any, Dict, List


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description="Split large PDF into page batches with text/OCR triage.")
    parser.add_argument("--input", "-i", required=True, help="Input PDF file path")
    parser.add_argument("--output-dir", "-o", default="pdf_chunks", help="Output directory for PDF chunks")
    parser.add_argument("--batch-size", type=int, default=10, help="Pages per batch (default: 10)")
    parser.add_argument("--min-text-chars", type=int, default=50, help="Min chars to consider a page digital text")
    parser.add_argument("--skip-existing", action="store_true", help="Reuse cached manifest if source hash matches")
    args = parser.parse_args()

    if not os.path.isfile(args.input):
        print(f"Error: Input PDF not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    try:
        from pypdf import PdfReader, PdfWriter
    except ImportError:
        print("Error: pypdf is not installed. Run: pip install pypdf", file=sys.stderr)
        sys.exit(1)

    source_sha = _sha256_file(args.input)
    manifest_path = os.path.join(args.output_dir, "manifest.json")

    if args.skip_existing and os.path.isfile(manifest_path):
        try:
            with open(manifest_path, "r", encoding="utf-8") as mf:
                cached = json.load(mf)
            if cached.get("source_sha256") == source_sha and cached.get("chunks"):
                if all(os.path.isfile(c["pdf_file"]) for c in cached["chunks"]):
                    print(json.dumps(cached["chunks"], ensure_ascii=False))
                    return
        except Exception:
            pass

    reader = PdfReader(args.input)
    total_pages = len(reader.pages)
    if total_pages == 0:
        print("Error: PDF has 0 pages.", file=sys.stderr)
        sys.exit(1)

    os.makedirs(args.output_dir, exist_ok=True)
    batch_size = max(1, args.batch_size)
    chunks: List[Dict[str, Any]] = []
    batch_idx = 0

    for start_p in range(0, total_pages, batch_size):
        batch_idx += 1
        end_p = min(start_p + batch_size, total_pages)
        cid = f"chunk_{batch_idx:03d}"
        pdf_out = os.path.join(args.output_dir, f"{cid}.pdf")
        txt_out = os.path.join(args.output_dir, f"{cid}_text.txt")
        md_out = os.path.join(args.output_dir, f"{cid}.md")

        writer = PdfWriter()
        extracted_parts: List[str] = []
        ocr_pages: List[int] = []

        for p_idx in range(start_p, end_p):
            page = reader.pages[p_idx]
            writer.add_page(page)
            try:
                txt = (page.extract_text() or "").strip()
            except Exception:
                txt = ""
            if len(txt) >= args.min_text_chars:
                extracted_parts.append(f"--- Page {p_idx + 1} ---\n{txt}")
            else:
                ocr_pages.append(p_idx + 1)

        with open(pdf_out, "wb") as pf:
            writer.write(pf)

        has_text = len(extracted_parts) > 0
        if has_text:
            with open(txt_out, "w", encoding="utf-8") as tf:
                tf.write("\n\n".join(extracted_parts))

        chunks.append({
            "index": batch_idx,
            "id": cid,
            "range": f"pages:{start_p + 1}-{end_p}",
            "pdf_file": pdf_out,
            "text_file": txt_out if has_text else "",
            "output_file": md_out,
            "needs_ocr": len(ocr_pages) > 0,
            "ocr_pages": ocr_pages,
            "page_count": end_p - start_p,
        })

    manifest = {
        "source_path": os.path.abspath(args.input),
        "source_sha256": source_sha,
        "file_type": "pdf",
        "total_pages": total_pages,
        "total_chunks": len(chunks),
        "chunks": chunks,
    }
    with open(manifest_path, "w", encoding="utf-8") as mf:
        json.dump(manifest, mf, ensure_ascii=False, indent=2)

    print(json.dumps(chunks, ensure_ascii=False))


if __name__ == "__main__":
    main()
