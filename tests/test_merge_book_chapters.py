"""
Tests for merge_book_chapters tool.
Verifies natural sorting of chapters, sandbox safety, and clean file concatenation.
"""

import os
import json
import pytest
from pathlib import Path

from src.api.tools.io_tools import merge_book_chapters
from src.agents.harness import get_profile_tools


def test_merge_book_chapters_natural_sort_and_merge(tmp_path, monkeypatch):
    # Setup dummy book directory
    book_folder = tmp_path / "temp" / "chats" / "book-writer" / "my-novel"
    book_folder.mkdir(parents=True)

    # Create chapters out of order: ch1, ch2, ch10, ch28, chapter_29
    (book_folder / "chapter1.md").write_text("# Chương 1\nNội dung chương 1.")
    (book_folder / "chapter2.md").write_text("# Chương 2\nNội dung chương 2.")
    (book_folder / "chapter10.md").write_text("# Chương 10\nNội dung chương 10.")
    (book_folder / "chapter28.md").write_text("# Chương 28\nNội dung chương 28.")
    (book_folder / "chapter_29.md").write_text("# Chương 29\nNội dung chương 29 (Phụ lục).")

    # Set root dir to tmp_path
    monkeypatch.chdir(tmp_path)

    # Call merge_book_chapters via .invoke
    result = merge_book_chapters.invoke({"book_dir": "temp/chats/book-writer/my-novel"})

    assert "Đã gộp thành công 5 chương" in result
    out_file = book_folder / "my-novel-full.md"
    assert out_file.exists()

    content = out_file.read_text(encoding="utf-8")
    # Verify natural order: Chapter 1 -> Chapter 2 -> Chapter 10 -> Chapter 28 -> Chapter 29
    idx_1 = content.find("Chương 1\n")
    idx_2 = content.find("Chương 2\n")
    idx_10 = content.find("Chương 10\n")
    idx_28 = content.find("Chương 28\n")
    idx_29 = content.find("Chương 29\n")

    assert 0 <= idx_1 < idx_2 < idx_10 < idx_28 < idx_29


def test_book_writer_profile_includes_merge_book_chapters():
    tools = get_profile_tools("Book-Writer")
    tool_names = [t.name for t in tools]
    assert "merge_book_chapters" in tool_names


def test_merge_book_chapters_relative_output_file_stays_in_temp(tmp_path, monkeypatch):
    # Setup dummy book directory in temp/chats/book-writer/hoa-mieu
    book_folder = tmp_path / "temp" / "chats" / "book-writer" / "hoa-mieu"
    book_folder.mkdir(parents=True)

    (book_folder / "chapter1.md").write_text("# Chương 1\nNội dung chương 1.")
    (book_folder / "chapter2.md").write_text("# Chương 2\nNội dung chương 2.")

    monkeypatch.chdir(tmp_path)

    # Calling with book_dir="hoa-mieu" and output_file="hoa-mieu/hoa-mieu-full.md"
    result = merge_book_chapters.invoke({
        "book_dir": "hoa-mieu",
        "output_file": "hoa-mieu/hoa-mieu-full.md"
    })

    assert "Đã gộp thành công 2 chương" in result
    # It must NOT write to root directory
    root_folder = tmp_path / "hoa-mieu"
    assert not root_folder.exists(), f"Found leaked folder in root: {root_folder}"

    # It MUST be inside temp/chats/book-writer/hoa-mieu/
    expected_out = book_folder / "hoa-mieu-full.md"
    assert expected_out.exists(), f"Merged file missing from expected location: {expected_out}"


def test_merge_book_chapters_prioritizes_temp_over_root(tmp_path, monkeypatch):
    # Setup real book directory in temp/chats/book-writer/hoa-mieu
    book_folder = tmp_path / "temp" / "chats" / "book-writer" / "hoa-mieu"
    book_folder.mkdir(parents=True)
    (book_folder / "chapter1.md").write_text("# Chương 1\nNội dung chương 1.")

    # Setup stray folder in root with NO chapters (simulating past bug symptom)
    stray_root = tmp_path / "hoa-mieu"
    stray_root.mkdir(parents=True)
    (stray_root / "hoa-mieu-full.md").write_text("old leaked file")

    monkeypatch.chdir(tmp_path)

    # Calling with book_dir="hoa-mieu" must prioritize temp/chats/book-writer/hoa-mieu over root/hoa-mieu
    result = merge_book_chapters.invoke({"book_dir": "hoa-mieu"})
    assert "Đã gộp thành công 1 chương" in result
    assert "Không tìm thấy file chương" not in result

    # The stray file in root must NOT have been updated
    assert (stray_root / "hoa-mieu-full.md").read_text() == "old leaked file"
    # The valid file in temp must exist with merged content
    assert (book_folder / "hoa-mieu-full.md").exists()
    assert "Nội dung chương 1." in (book_folder / "hoa-mieu-full.md").read_text()


def test_merge_book_chapters_outside_path_defense(tmp_path, monkeypatch):
    # Setup real book directory in temp/chats/book-writer/my-novel
    book_folder = tmp_path / "temp" / "chats" / "book-writer" / "my-novel"
    book_folder.mkdir(parents=True)
    (book_folder / "chapter1.md").write_text("# Chương 1\nNội dung chương 1.")

    monkeypatch.chdir(tmp_path)

    # Calling with an outside path attempting to leak outside temp
    outside_target = str(tmp_path / "outside_leak.md")
    result = merge_book_chapters.invoke({
        "book_dir": "my-novel",
        "output_file": outside_target
    })

    assert "Đã gộp thành công 1 chương" in result
    # It must NOT exist outside temp
    assert not (tmp_path / "outside_leak.md").exists()
    # It must have been redirected safely into the book folder in temp
    assert (book_folder / "outside_leak.md").exists()


