import os
import pytest
from pathlib import Path
from fastapi.testclient import TestClient
from src.api.tools.io_tools import resolve_safe_read_path


@pytest.fixture(autouse=True)
def sample_book_chapter():
    project_root = Path(__file__).resolve().parent.parent
    chapter_dir = project_root / "temp" / "chats" / "book-writer" / "huyet-an-trong-sinh"
    chapter_file = chapter_dir / "chapter02.md"
    created = False
    if not chapter_file.exists():
        chapter_dir.mkdir(parents=True, exist_ok=True)
        chapter_file.write_text("# Chapter 02\n" + ("Sample chapter content for preview resolution testing.\n" * 5), encoding="utf-8")
        created = True
    try:
        yield chapter_file
    finally:
        if created and chapter_file.exists():
            chapter_file.unlink()


def test_resolve_safe_read_path_relative_book_chapter():
    """Verify that relative book chapter paths are properly resolved inside temp/."""
    # Given the existing chapter02 in huyet-an-trong-sinh
    rel_path = "huyet-an-trong-sinh/chapter02.md"
    resolved = resolve_safe_read_path(rel_path)
    
    assert os.path.exists(resolved)
    assert "temp/chats/book-writer/huyet-an-trong-sinh/chapter02.md" in resolved.replace("\\", "/")


def test_resolve_safe_read_path_with_file_uri_and_quotes():
    """Verify that file:// and quote prefixes are cleanly stripped and resolved."""
    uri_path = "file://huyet-an-trong-sinh/chapter02.md"
    resolved = resolve_safe_read_path(uri_path)
    assert os.path.exists(resolved)

    quoted_path = '"huyet-an-trong-sinh/chapter02.md"'
    resolved_q = resolve_safe_read_path(quoted_path)
    assert os.path.exists(resolved_q)


def test_resolve_safe_read_path_picks_newest_on_duplicate_filename(tmp_path):
    """When multiple files match a base filename, resolve_safe_read_path picks newest."""
    project_root = Path(__file__).resolve().parent.parent
    test_temp_dir = project_root / "temp" / "test_preview_duplicate"
    test_temp_dir.mkdir(parents=True, exist_ok=True)
    
    sub1 = test_temp_dir / "draft_old"
    sub2 = test_temp_dir / "draft_new"
    sub1.mkdir(parents=True, exist_ok=True)
    sub2.mkdir(parents=True, exist_ok=True)
    
    f1 = sub1 / "test_sample_chapter.md"
    f2 = sub2 / "test_sample_chapter.md"
    
    f1.write_text("old content", encoding="utf-8")
    os.utime(str(f1), (1000, 1000))
    
    f2.write_text("new content", encoding="utf-8")
    os.utime(str(f2), (2000, 2000))
    
    try:
        resolved = resolve_safe_read_path("test_sample_chapter.md")
        assert os.path.exists(resolved)
        assert str(f2) == str(resolved)
    finally:
        if f1.exists():
            f1.unlink()
        if f2.exists():
            f2.unlink()
        if sub1.exists():
            sub1.rmdir()
        if sub2.exists():
            sub2.rmdir()
        if test_temp_dir.exists():
            test_temp_dir.rmdir()


def test_preview_endpoint_relative_book_path(client: TestClient):
    """Test /cron/result/file resolves relative chapter path and returns 200 with content."""
    res = client.get("/cron/result/file", params={"path": "huyet-an-trong-sinh/chapter02.md"})
    assert res.status_code == 200
    data = res.json()
    assert "content" in data
    assert len(data["content"]) > 100
    assert "path" in data
    assert "filename" in data
    assert data["filename"] == "chapter02.md"


def test_preview_endpoint_full_temp_path(client: TestClient):
    """Test /cron/result/file resolves full temp path."""
    res = client.get("/cron/result/file", params={"path": "temp/chats/book-writer/huyet-an-trong-sinh/chapter02.md"})
    assert res.status_code == 200
    data = res.json()
    assert "content" in data
    assert "path" in data


def test_preview_endpoint_file_not_found(client: TestClient):
    """Test /cron/result/file returns 404 for non-existent files."""
    res = client.get("/cron/result/file", params={"path": "non_existent_super_ghost_file_xyz.md"})
    assert res.status_code == 404
    assert res.json()["detail"] == "File not found"


def test_preview_endpoint_path_traversal_blocked(client: TestClient):
    """Test directory traversal with .. is blocked with 400."""
    res = client.get("/cron/result/file", params={"path": "../../etc/passwd"})
    assert res.status_code == 400
    assert res.json()["detail"] == "Invalid file path"


def test_preview_endpoint_outside_workspace_blocked(client: TestClient):
    """Test absolute path outside workspace is blocked with 400."""
    res = client.get("/cron/result/file", params={"path": "/etc/passwd"})
    assert res.status_code == 400
    assert res.json()["detail"] == "Invalid file path"
