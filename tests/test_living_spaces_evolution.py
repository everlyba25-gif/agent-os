"""
tests/test_living_spaces_evolution.py - Comprehensive Verification for Living Spaces Evolution (4 Pillars)
"""

import os
import shutil
import tempfile
import pytest

from src.spaces.indexer import space_indexer
from src.spaces.disk_sync import slugify_vietnamese, disk_syncer, space_file_watcher
from src.spaces.compiler import space_compiler, CompiledBook, CompiledPage
from src.spaces.exporter import publication_service, THEME_CONFIGS
from src.spaces.service import spaces_service
from src.agents.tool_scoper import scope_agent_tools
from src.memory.db import memory_db


# ─── 1. PILLAR 1: RAG 2-WAY & KNOWLEDGE INDEXING ──────────────────────────────

def test_markdown_semantic_chunking_with_hierarchy():
    markdown_text = (
        "# Chương 1: Khởi Đầu Hệ Thống\n\n"
        "Đoạn văn mở đầu giới thiệu về kiến trúc tổng quan.\n\n"
        "## 1.1 Phân Hệ Bộ Nhớ\n\n"
        "Living Spaces đóng vai trò là bộ nhớ bền vững dài hạn.\n\n"
        "### 1.1.1 Cơ chế Vector\n\n"
        "Tích hợp pgvector trên PostgreSQL để nhúng ngữ nghĩa.\n\n"
        "## 1.2 Phân Hệ Phản Chiếu\n\n"
        "Đồng bộ hai chiều với ổ đĩa cục bộ."
    )

    chunks = space_indexer.split_markdown_chunks(
        content=markdown_text,
        title="Kiến Trúc AI 2026",
        space_name="Engineering"
    )

    assert len(chunks) >= 3, f"Expected at least 3 chunks, got {len(chunks)}"

    # Verify breadcrumb header context
    first_chunk = chunks[0]
    assert "Engineering" in first_chunk["content"]
    assert "Kiến Trúc AI 2026" in first_chunk["content"]

    # Verify hierarchy preservation
    vector_chunk = next((c for c in chunks if "pgvector" in c["content"]), None)
    assert vector_chunk is not None
    assert "1.1 Phân Hệ Bộ Nhớ" in vector_chunk["header_path"] or "1.1.1 Cơ chế Vector" in vector_chunk["header_path"]


def test_tool_scoping_space_knowledge_permission():
    """Verify search_space_knowledge is accessible across spaces without hard space binding,
    while mutation tools (read_space_page, edit_space_page) require explicit space_id context."""
    # Case A: Session without space_id (decoupled chat)
    scoped_none = scope_agent_tools(
        user_prompt="Hãy tra cứu tài liệu",
        profile_name="Book-Writer",
        surface="chat",
        session_id=None
    )
    # RAG tool is available to query knowledge across spaces
    assert "search_space_knowledge" in scoped_none.tool_names
    # But direct page access/editing tools are not granted without space context
    assert "read_space_page" not in scoped_none.tool_names
    assert "edit_space_page" not in scoped_none.tool_names

    # Case B: Session with space_id bound
    import src.memory.db as db_mod
    sess_id = "test_space_sess_999"
    db_mod.memory_db.create_session(sess_id, "Test Space Session", space_id="space_test_123")
    scoped_with_space = scope_agent_tools(
        user_prompt="Hãy tra cứu tài liệu",
        profile_name="Book-Writer",
        surface="chat",
        session_id=sess_id
    )
    assert "search_space_knowledge" in scoped_with_space.tool_names
    assert "read_space_page" in scoped_with_space.tool_names
    assert "edit_space_page" in scoped_with_space.tool_names


# ─── 2. PILLAR 2: DISK MIRRORING & CONFLICT HANDLING ──────────────────────────

def test_slugify_vietnamese_diacritics():
    assert slugify_vietnamese("Chương 1: Bình Minh Rực Rỡ") == "chuong-1-binh-minh-ruc-ro"
    assert slugify_vietnamese("Đột Phá Kỹ Thuật & AI 2026!") == "dot-pha-ky-thuat-ai-2026"
    assert slugify_vietnamese("") == "untitled"


def test_disk_atomic_write_and_frontmatter_parse():
    with tempfile.TemporaryDirectory() as tmpdir:
        space = {"id": "sp_test", "mount_path": tmpdir}
        page = {
            "id": "page_abc123",
            "space_id": "sp_test",
            "title": "Chương 1: Mở Đầu",
            "content": "Nội dung markdown thử nghiệm.",
            "revision": 2,
            "order_index": 1,
            "updated_by": "tester"
        }

        # 1. Write page to disk
        written_path = disk_syncer.write_page_to_disk(page, space)
        assert written_path is not None
        assert os.path.isfile(written_path)

        # 2. Parse markdown file back
        parsed = disk_syncer.parse_markdown_file(written_path)
        meta = parsed["meta"]
        assert meta["agentos_page_id"] == "page_abc123"
        assert meta["title"] == "Chương 1: Mở Đầu"
        assert meta["revision"] == 2
        assert "Nội dung markdown thử nghiệm." in parsed["body"]
        assert parsed["hash"] == disk_syncer.compute_hash(page["content"])


def test_disk_conflict_creates_backup_file():
    with tempfile.TemporaryDirectory() as tmpdir:
        space = spaces_service.create_space("Conflict Test Space", mount_path=tmpdir, sync_mode="bidirectional")
        sp_id = space["id"]
        page = spaces_service.create_page(sp_id, "Tài Liệu Chung", "Nội dung gốc v1.")
        pid = page["id"]

        # Write to disk
        filepath = disk_syncer.write_page_to_disk(page, space)
        assert filepath is not None

        # Simulate external edit on disk while DB gets updated to v2
        spaces_service.update_page(pid, "Tài Liệu Chung", "Nội dung DB đã sửa v2.")

        # Modify disk file with outdated revision 1 in frontmatter
        external_content = (
            "---\n"
            f"agentos_page_id: {pid}\n"
            f"agentos_space_id: {sp_id}\n"
            "revision: 1\n"
            "title: Tài Liệu Chung\n"
            "---\n\n"
            "Nội dung người dùng sửa từ VSCode khi chưa pull."
        )
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(external_content)

        # Trigger sync from disk
        disk_syncer.sync_disk_to_space(filepath, sp_id)

        # Check that conflict backup file was created
        files_in_dir = os.listdir(tmpdir)
        conflict_files = [fn for fn in files_in_dir if ".conflict." in fn]
        assert len(conflict_files) > 0, "Expected a .conflict.<timestamp>.md file to be created!"

        # Clean up
        spaces_service.delete_space(sp_id)


# ─── 3. PILLAR 4: 1-CLICK MULTI-FORMAT EXPORT & 3 THEMES ──────────────────────

def test_compiler_ordering_and_toc():
    space = spaces_service.create_space("Compiler Test Space")
    sp_id = space["id"]

    p1 = spaces_service.create_page(sp_id, "Chương 1", "Nội dung 1")
    p2 = spaces_service.create_page(sp_id, "Chương 2", "Nội dung 2")
    # Sub-page of Chapter 1
    p1_sub = spaces_service.create_page(sp_id, "Mục 1.1", "Nội dung 1.1", parent_id=p1["id"])

    compiled = space_compiler.compile(
        space_id=sp_id,
        cover_meta={"title": "Tuyển Tập Sách AI", "author": "Kiến Trúc Sư"}
    )

    assert compiled.title == "Tuyển Tập Sách AI"
    assert compiled.author == "Kiến Trúc Sư"
    assert len(compiled.pages) == 3

    # Verify Chapter 1 comes first, then its subpage, then Chapter 2
    page_titles = [p.title for p in compiled.pages]
    assert page_titles == ["Chương 1", "Mục 1.1", "Chương 2"]
    assert len(compiled.toc) == 3

    spaces_service.delete_space(sp_id)


def test_export_pdf_epub_docx_across_all_3_themes():
    book = CompiledBook(
        space_id="test_export",
        title="Kỷ Nguyên Tác Nhân Tự Trị",
        subtitle="Hệ thống Agent-OS và Living Spaces",
        author="Kỹ Sư Trưởng",
        pages=[
            CompiledPage("p1", "Chương I: Khởi Thủy", "Đoạn văn mở đầu tác phẩm.\n\n* * *\n\nCảnh tiếp theo đầy kịch tính.", depth=0),
            CompiledPage("p2", "Chương II: Đột Phá", "Phân tích công nghệ chuyên sâu.\n\n### 2.1 Ma Trận Đa Tác Nhân\n\nNội dung kỹ thuật.", depth=0)
        ],
        toc=[{"title": "Chương I", "depth": 0}, {"title": "Chương II", "depth": 0}]
    )

    formats = ["pdf", "epub", "docx"]
    themes = ["academic", "modern", "novel"]

    for fmt in formats:
        for theme in themes:
            res = publication_service.export(book, format_type=fmt, theme_name=theme)
            assert res is not None
            assert len(res["data"]) > 0, f"Empty export for {fmt} - {theme}"
            assert res["filename"].endswith(f".{fmt}")
            if fmt == "pdf":
                assert res["mime_type"] == "application/pdf"
            elif fmt == "epub":
                assert res["mime_type"] == "application/epub+zip"
            elif fmt == "docx":
                assert "wordprocessingml" in res["mime_type"]
