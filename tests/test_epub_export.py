"""Tests for EPUB 3.0 Export Tool and Skill integration."""

import os
import zipfile
import pytest
from pathlib import Path

from src.spaces.exporter import convert_markdown_to_epub
from src.api.tools.io_tools import export_to_epub
from src.api.tools.skill_tools import run_skill


@pytest.fixture
def sample_book_dir(tmp_path):
    book_dir = tmp_path / "test_book"
    book_dir.mkdir()
    
    ch1 = book_dir / "chapter_01.md"
    ch1.write_text("# Chương 1: Khởi Đầu\n\nNội dung chương 1 rất hấp dẫn.", encoding="utf-8")
    
    ch2 = book_dir / "chapter_02.md"
    ch2.write_text("# Chương 2: Biến Cố\n\nNội dung chương 2 kịch tính.", encoding="utf-8")
    
    merged = book_dir / "full_book.md"
    merged.write_text(
        "# Chương 1: Khởi Đầu\n\nNội dung chương 1 rất hấp dẫn.\n\n---\n\n"
        "# Chương 2: Biến Cố\n\nNội dung chương 2 kịch tính.\n",
        encoding="utf-8"
    )
    return book_dir


def test_convert_markdown_to_epub_from_file(sample_book_dir):
    merged_file = sample_book_dir / "full_book.md"
    res = convert_markdown_to_epub(
        input_path=str(merged_file),
        output_path="test_book.epub",
        title="Sách Thử Nghiệm",
        author="Kiểm Thử Viên"
    )

    assert res["success"] is True
    assert res["chapters_count"] == 2
    out_path = Path(res["output_path"])
    assert out_path.exists()
    assert out_path.parent == sample_book_dir  # Defensive path alignment

    with zipfile.ZipFile(out_path, "r") as zf:
        namelist = zf.namelist()
        assert "mimetype" in namelist
        assert "META-INF/container.xml" in namelist
        assert "OEBPS/nav.xhtml" in namelist
        assert "OEBPS/content.opf" in namelist
        assert "OEBPS/chap_1.xhtml" in namelist
        assert "OEBPS/chap_2.xhtml" in namelist


def test_convert_markdown_to_epub_from_directory(sample_book_dir):
    res = convert_markdown_to_epub(
        input_path=str(sample_book_dir),
        output_path="dir_export.epub"
    )

    assert res["success"] is True
    assert res["chapters_count"] >= 2
    out_path = Path(res["output_path"])
    assert out_path.exists()
    assert out_path.parent == sample_book_dir


def test_export_to_epub_tool(sample_book_dir):
    merged_file = sample_book_dir / "full_book.md"
    out_str = export_to_epub.invoke({
        "input_path": str(merged_file),
        "output_file": "tool_export.epub",
        "title": "Tiêu Đề Tool",
        "author": "Agent OS"
    })

    assert "✅ Xuất EPUB thành công!" in out_str
    assert "Số chương: 2 chương" in out_str
    assert (sample_book_dir / "tool_export.epub").exists()


def test_markdown_exporter_skill_epub_intercept(sample_book_dir):
    merged_file = sample_book_dir / "full_book.md"
    out_msg = run_skill.invoke({
        "skill_name": "markdown-exporter",
        "action": "export",
        "action_args": f"--input {merged_file} --output skill_export.epub"
    })

    assert "Exit Code: 0" in out_msg
    assert "Xuất EPUB thành công!" in out_msg
    assert (sample_book_dir / "skill_export.epub").exists()
