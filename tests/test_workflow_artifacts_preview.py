from pathlib import Path
import pytest

import src.services.workflow_artifacts as wa


def test_collect_run_artifacts_filters_intermediates_and_sorts(tmp_path, monkeypatch):
    monkeypatch.setattr(wa, "_PROJECT_ROOT", tmp_path)
    run_dir = tmp_path / "temp" / "workflows" / "workflow_translate-book" / "runs" / "20261206_113224_abc123" / "MyBook_temp"
    run_dir.mkdir(parents=True, exist_ok=True)

    # Intermediates that must be ignored
    (run_dir / "chunk0001.md").write_text("src", encoding="utf-8")
    (run_dir / "output_chunk0001.md").write_text("out", encoding="utf-8")
    (run_dir / "input.md").write_text("in", encoding="utf-8")
    (run_dir / "glossary.json").write_text("{}", encoding="utf-8")

    # Deliverables that must be returned
    (run_dir / "output.md").write_text("# Book", encoding="utf-8")
    (run_dir / "book.html").write_text("<html></html>", encoding="utf-8")
    (run_dir / "book.pdf").write_bytes(b"%PDF-1.4")
    (run_dir / "My_Book.pdf").write_bytes(b"%PDF-1.4")
    (run_dir / "My_Book.epub").write_bytes(b"PK")

    res = wa.collect_run_artifacts("translate-book", "abc123")
    names = [a["name"] for a in res["artifacts"]]

    assert res["runDirectory"] == "20261206_113224_abc123"
    assert "chunk0001.md" not in names
    assert "output_chunk0001.md" not in names
    assert "input.md" not in names
    assert "glossary.json" not in names
    assert names == ["My_Book.pdf", "My_Book.epub", "book.pdf", "book.html", "output.md"]


def test_render_document_preview_blocks_traversal(tmp_path, monkeypatch):
    monkeypatch.setattr(wa, "_PROJECT_ROOT", tmp_path)
    (tmp_path / "temp").mkdir(parents=True, exist_ok=True)
    (tmp_path / "secret.txt").write_text("nope", encoding="utf-8")

    with pytest.raises(ValueError):
        wa.render_document_preview_html("/temp/../secret.txt")


def test_collect_live_batch_progress_from_progress_file_and_disk_fallback(tmp_path, monkeypatch):
    monkeypatch.setattr(wa, "_PROJECT_ROOT", tmp_path)
    run_dir = tmp_path / "temp" / "workflows" / "workflow_translate-book" / "runs" / "20261206_131840_live01"
    book_dir = run_dir / "Book_temp"
    book_dir.mkdir(parents=True, exist_ok=True)
    (book_dir / "chunk0001.md").write_text("a", encoding="utf-8")
    (book_dir / "chunk0002.md").write_text("b", encoding="utf-8")
    (book_dir / "output_chunk0001.md").write_text("a_vi", encoding="utf-8")

    # Fallback without translate_progress.json
    steps_fallback = wa.collect_live_batch_progress("translate-book", "live01")
    assert steps_fallback and "1/2 chunks (50%)" in steps_fallback[0]["tool"]

    # With translate_progress.json
    (run_dir / "translate_progress.json").write_text(
        '{"batch": 2, "total_batches": 3, "completed_chunks": 10, "total_chunks": 20, "phase": "translating"}',
        encoding="utf-8",
    )
    steps_prog = wa.collect_live_batch_progress("translate-book", "live01")
    assert steps_prog and "Batch 2/3 · 10/20 chunks (50%)" in steps_prog[0]["tool"]


def test_collect_run_artifacts_filters_pdf_only_and_ignores_temp_subdirs(tmp_path, monkeypatch):
    import json

    monkeypatch.setattr(wa, "_PROJECT_ROOT", tmp_path)
    book_dir = tmp_path / "temp" / "workflows" / "workflow_translate-book" / "runs" / "20261206_153631_pdf001" / "MyBook_temp"
    conv_dir = book_dir / "book_doc_conversion_xyz"
    conv_dir.mkdir(parents=True, exist_ok=True)

    (conv_dir / "work.html").write_text("<html>tmp</html>", encoding="utf-8")
    (book_dir / "failed_chunks.json").write_text('["chunk0001"]', encoding="utf-8")
    (book_dir.parent / "translate_progress.json").write_text("{}", encoding="utf-8")
    (book_dir / "output.md").write_text("# Book", encoding="utf-8")
    (book_dir / "book.html").write_text("<html></html>", encoding="utf-8")
    (book_dir / "book_doc.html").write_text("<html></html>", encoding="utf-8")
    (book_dir / "book.pdf").write_bytes(b"%PDF-1.4")
    (book_dir / "Sach_Dich.pdf").write_bytes(b"%PDF-1.4")
    (book_dir / ".requested_formats.json").write_text(
        json.dumps({"formats": "pdf", "canonical_outputs": ["book.pdf"], "aliases": ["Sach_Dich.pdf"]}),
        encoding="utf-8",
    )

    res = wa.collect_run_artifacts("translate-book", "pdf001")
    names = [a["name"] for a in res["artifacts"]]
    assert names == ["Sach_Dich.pdf"]


def test_export_named_aliases_respects_formats_pdf(tmp_path):
    import importlib.util
    script_path = Path(__file__).resolve().parent.parent / "skills" / "translate-book" / "scripts" / "merge_and_build.py"
    spec = importlib.util.spec_from_file_location("merge_and_build", script_path)
    mb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mb)

    (tmp_path / "output.md").write_text("# Book", encoding="utf-8")
    (tmp_path / "book.html").write_text("<html></html>", encoding="utf-8")
    (tmp_path / "book_doc.html").write_text("<html></html>", encoding="utf-8")
    (tmp_path / "book.pdf").write_bytes(b"%PDF-1.4")

    copied = mb.export_named_aliases(str(tmp_path), "Sach_PDF", formats_spec="pdf")
    assert copied == ["Sach_PDF.pdf"]
    assert (tmp_path / "Sach_PDF.pdf").is_file()
    assert not (tmp_path / "Sach_PDF.html").exists()
    assert not (tmp_path / "Sach_PDF.md").exists()

