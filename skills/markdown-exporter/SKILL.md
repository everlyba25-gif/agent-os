---
name: markdown-exporter
description: Convert Markdown text to EPUB, DOCX, PPTX, XLSX, PDF, PNG, HTML, IPYNB, MD, CSV, JSON, JSONL, XML files, and package ebooks.
metadata:
   agent_os:
      tags: [epub, pdf, docx, ebook, export, markdown, convert, formatting, "định dạng", "đóng gói", "gộp bản thảo", "xuất file"]
---

# Markdown Exporter Skill Playbook

CRITICAL INSTRUCTION FOR AGENTS:
This tool is ALREADY INSTALLED on the system as a native CLI executable.
DO NOT use `terminal`, `npx`, `node`, `pip`, or python scripts to convert Markdown files.
ALWAYS execute conversions using the `run_skill` tool!

### Standard Execution Syntax:
To convert or export a Markdown file to PDF, DOCX, or any format:
Call: `run_skill(skill_name="markdown-exporter", action="export", action_args="--input <input_md_file> --output <output_file>")`

### Subfolder & Book Project Alignment:
When working with files located inside a project or book subfolder (e.g. `trong-sinh-nu-doc-vu/`):
ALWAYS specify the output file inside the SAME subfolder as the input file!
Example:
`run_skill(skill_name="markdown-exporter", action="export", action_args="--input trong-sinh-nu-doc-vu/full.md --output trong-sinh-nu-doc-vu/full.pdf")`

### Usage Examples:
1. **Export Book / Workspace Markdown to EPUB (Standard EPUB 3.0)**:
   `run_skill(skill_name="markdown-exporter", action="export", action_args="--input my-book/book_combined.md --output my-book/AIAgent4B.epub")`

2. **Export Book / Workspace Markdown to PDF**:
   `run_skill(skill_name="markdown-exporter", action="export", action_args="--input my-book/book_combined.md --output my-book/AIAgent4B.pdf")`

3. **Export Markdown to DOCX**:
   `run_skill(skill_name="markdown-exporter", action="export", action_args="--input my-book/book_combined.md --output my-book/AIAgent4B.docx")`

4. **Export Markdown to HTML**:
   `run_skill(skill_name="markdown-exporter", action="export", action_args="--input my-book/book_combined.md --output my-book/AIAgent4B.html")`
