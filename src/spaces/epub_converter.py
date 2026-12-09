"""Standalone Markdown to EPUB 3.0 converter helper extracted from spaces/exporter.py."""

from __future__ import annotations

import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from src.spaces.compiler import CompiledBook, CompiledPage


def _resolve_epub_input_path(input_path: str, project_root: Path, base_temp_dir: Path) -> Path:
    clean_inp = input_path.replace("\\", "/").strip().strip("'\"")
    inp_p = Path(clean_inp)

    if inp_p.is_absolute() and inp_p.exists():
        return inp_p.resolve()

    candidates: List[Path] = []
    if clean_inp.startswith("temp/"):
        candidates.append(project_root / clean_inp)
    elif clean_inp.startswith("chats/"):
        candidates.append(base_temp_dir / clean_inp)

    candidates.extend([
        base_temp_dir / "chats" / "book-writer" / clean_inp,
        base_temp_dir / "chats" / clean_inp,
        base_temp_dir / clean_inp,
        project_root / clean_inp,
    ])
    for cand in candidates:
        if cand.exists():
            return cand.resolve()

    raise FileNotFoundError(f"Không tìm thấy file nguồn hoặc thư mục: '{input_path}'")


def _collect_pages_from_input(resolved_input: Path, title: Optional[str]) -> Tuple[List[CompiledPage], str, Path]:
    pages: List[CompiledPage] = []
    book_title = title or ""

    if resolved_input.is_dir():
        chapter_files = [
            f
            for f in resolved_input.iterdir()
            if f.is_file()
            and f.suffix.lower() == ".md"
            and ("chapter" in f.name.lower() or f.name.lower().startswith("ch"))
            and not f.name.lower().endswith("-full.md")
        ]
        if not chapter_files:
            chapter_files = [f for f in resolved_input.iterdir() if f.is_file() and f.suffix.lower() == ".md"]

        def _extract_ch_num(fp: Path) -> int:
            m = re.search(r"(?:chapter|ch)[-_]?0*(\d+)", fp.name, re.IGNORECASE)
            return int(m.group(1)) if m else 999999

        for idx, f in enumerate(sorted(chapter_files, key=lambda fp: (_extract_ch_num(fp), fp.name))):
            text = f.read_text(encoding="utf-8").strip()
            m_h = re.search(r"(?m)^#\s+(.+)$", text)
            ch_title = m_h.group(1).strip() if m_h else f.stem.replace("-", " ").replace("_", " ").title()
            pages.append(CompiledPage(page_id=f"p_{idx+1}", title=ch_title, content=text, depth=0, order_index=idx + 1))

        if not book_title:
            book_title = resolved_input.name.replace("-", " ").replace("_", " ").title()
        parent_dir = resolved_input
    else:
        text = resolved_input.read_text(encoding="utf-8").strip()
        sections = re.split(r"(?m)^#\s+(.+)$", text)
        if len(sections) > 1:
            for idx, (t, c) in enumerate(zip(sections[1::2], sections[2::2])):
                pages.append(CompiledPage(page_id=f"p_{idx+1}", title=t.strip(), content=c.strip(), depth=0, order_index=idx + 1))
        else:
            fallback_title = book_title or resolved_input.stem.replace("-", " ").replace("_", " ").title()
            pages.append(CompiledPage(page_id="p_1", title=fallback_title, content=text, depth=0, order_index=1))

        if not book_title:
            book_title = resolved_input.stem.replace("-", " ").replace("_", " ").title()
        parent_dir = resolved_input.parent

    return pages, book_title or "Sách Điện Tử", parent_dir


def _resolve_epub_output_path(
    output_path: Optional[str],
    resolved_input: Path,
    parent_dir: Path,
    project_root: Path,
) -> Path:
    if not output_path:
        out_name = f"{resolved_input.stem}.epub" if resolved_input.is_file() else f"{resolved_input.name}.epub"
        return parent_dir / out_name

    clean_out = output_path.replace("\\", "/").strip().strip("'\"")
    if not clean_out.lower().endswith(".epub"):
        clean_out += ".epub"
    out_p = Path(clean_out)
    if out_p.is_absolute():
        return out_p.resolve()
    if "/" not in clean_out:
        return (parent_dir / clean_out).resolve()
    if clean_out.startswith("temp/"):
        return (project_root / clean_out).resolve()
    return (parent_dir / out_p.name).resolve()


def convert_markdown_to_epub(
    input_path: str,
    output_path: Optional[str] = None,
    title: Optional[str] = None,
    author: Optional[str] = None,
    theme_name: str = "novel",
) -> Dict[str, Any]:
    """Converts a Markdown file or book directory into a standard EPUB 3.0 ebook."""
    from src.spaces.exporter import EpubExporter

    cwd_path = Path(os.getcwd()).resolve()
    module_root = Path(__file__).resolve().parent.parent.parent
    project_root = cwd_path if (cwd_path / "temp").exists() else module_root
    base_temp_dir = (project_root / "temp").resolve()

    resolved_input = _resolve_epub_input_path(input_path, project_root, base_temp_dir)
    pages, book_title, parent_dir = _collect_pages_from_input(resolved_input, title)
    final_out = _resolve_epub_output_path(output_path, resolved_input, parent_dir, project_root)
    final_out.parent.mkdir(parents=True, exist_ok=True)

    book = CompiledBook(
        space_id=parent_dir.name or "book",
        title=book_title,
        author=author or "Tác giả Agent-OS",
        date=datetime.utcnow().strftime("%Y-%m-%d"),
        pages=pages,
    )

    epub_bytes = EpubExporter().export(book, theme_name=theme_name or "novel")
    final_out.write_bytes(epub_bytes)
    size_kb = len(epub_bytes) // 1024

    return {
        "success": True,
        "output_path": str(final_out),
        "filename": final_out.name,
        "chapters_count": len(pages),
        "size_bytes": len(epub_bytes),
        "title": book_title,
        "summary": (
            f"✅ Xuất EPUB thành công!\n"
            f"- File: `{final_out}`\n"
            f"- Tiêu đề: {book_title}\n"
            f"- Số chương: {len(pages)} chương\n"
            f"- Dung lượng: ~{size_kb} KB\n"
            f"- Chuẩn: EPUB 3.0 (Theme: {theme_name})"
        ),
    }
