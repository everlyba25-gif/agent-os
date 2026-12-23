---
name: translate-book
description: "Book translation pipeline (PDF/DOCX/EPUB/Markdown) with glossary consistency, batched parallel translation, meta-merge, and Pandoc/Calibre export."
version: 1.0.0
platforms: [linux, macos]
prerequisites:
  commands: [python3, pandoc, ebook-convert]
metadata:
  agent_os:
    tags: [translation, book, epub, pdf, docx, pandoc, calibre, glossary]
---

# Translate Book Skill

Internal `agent-os` skill wrapping the `translate-book` pipeline scripts inside `skills/translate-book/scripts/`.

## Prerequisites

- `python3`
- `pandoc`
- `ebook-convert` (Calibre)

## Actions

All scripts are invoked via `run_skill("translate-book", "<script.py>", "<args>")`.

### `workflow_helper.py`
- `write-request --input <path> --target-lang <lang> [--parser auto|mineru-cloud|gemini-ocr|vision-ocr|mineru|marker|docling] [--cover <path>]`
- `convert [--request-file translate-book-request.json] [--detect-page-numbers] [--use-glossary auto|true|false]`
- `ensure-glossary [--temp-dir <dir>] [--target-lang <lang>] [--use-glossary auto|true|false]`
- `translate-batches [--temp-dir <dir>] [--target-lang <lang>] [--batch-size 8] [--concurrency 8] [--max-execution-time 300] [--max-attempts 2]`
- `next-batch [--temp-dir <dir>] [--batch-size 8] [--target-lang <lang>] [--custom-instructions <text>]`
- `prepare-chunk-context [--temp-dir <dir>] --chunk-id <chunkNNNN>`
- `record-batch [--temp-dir <dir>]`
- `apply-merge [--temp-dir <dir>] [--decisions-file <path>]`
- `verify-outputs [--temp-dir <dir>]`
- `build [--temp-dir <dir>] [--formats all|pdf|epub|docx|html|markdown] [--cleanup]`

### PDF Parser Behavior (same as `translate-book`)
- `parser: null` (`auto`): uses Calibre (`ebook-convert`) for text PDF/DOCX/EPUB, automatically runs macOS Apple Vision OCR (free, zero-download) when a scanned image PDF is detected, or skips Calibre for `.md`/`.markdown` input.
- `parser: "mineru-cloud"`: uploads PDF to MinerU Cloud API v4 (`PDF_MINERU_CLOUD_API_KEY`, `PDF_MINERU_CLOUD_BASE_URL`, `PDF_MINERU_CLOUD_MODEL`, `PDF_MINERU_CLOUD_LANGUAGE` in `.env`) and imports `full.md` with LaTeX formulas & tables.
- `parser: "gemini-ocr"`: renders PDF pages and transcribes text + LaTeX math concurrently via Gemini Vision configured in `.env` (`GEMINI_API_KEY`, `GEMINI_OCR_MODEL`, `GEMINI_OCR_BASE_URL`, or `FALLBACK_*`), with per-page cache and Apple Vision fallback on transient single-page failures.
- `parser: "vision-ocr"`: renders PDF pages and transcribes text + LaTeX math concurrently using `OCR_API_KEY` / `OCR_API_MODEL` / `OCR_API_URL` (falling back to Gemini / active LLM configs in `.env`).
- `parser: "mineru" | "marker" | "docling"`: runs preflight dependency validation first (failing fast if local `torch`/package is missing or incompatible), or uses remote HTTP server (`PDF_MINERU_BASE_URL` / `PDF_MINERU_BACKEND`) for `mineru` when configured in `.env`.
  - Prefer `mineru` or `marker` when the PDF has inline LaTeX formulas (`$...$`); `docling` standard pipeline keeps display formulas (`$$...$$`) only.
  - `math_normalize.py` normalizes Unicode math and Pandoc-breaking TeX constructs into standard `$...$`/`$$...$$` LaTeX automatically during `batch_translator.py` and `merge_and_build.py`.
  - Do not install parsers without user consent (they download large models). If a parser is missing or fails, report the error or ask the user to run it manually and pass the resulting `.md` file as input.

### Core Scripts
- `convert.py` — Convert PDF/DOCX/EPUB/Markdown into chunks + `manifest.json` + `config.txt`
- `glossary.py` — `count-frequencies`, `print-terms-for-chunk`, `compute-hash`
- `chunk_context.py` — Print read-only neighbor excerpts (~300 chars before/after)
- `run_state.py` — `plan`, `record`, `record-all`, `status`
- `merge_meta.py` — `prepare-merge`, `apply-merge`, `status`
- `merge_and_build.py` — Merge `output_chunk*.md` into `output.md`, `book.html`, `book_doc.html`, `book.docx`, `book.epub`, `book.pdf`
