"""Unit tests for Translate Book math normalization and parser routing."""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "skills" / "translate-book" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


def _load_script(name: str):
    spec = importlib.util.spec_from_file_location(f"tb_{name}_test", str(SCRIPTS_DIR / f"{name}.py"))
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_normalize_latex_math_fixes_invalid_tex_and_unicode():
    mn = _load_script("math_normalize")

    raw = (
        "Xét $\\var(\\mathbf{z}_s) + \\(\\mathbf{x})$ với $2 \\< 3 \\vphantom{x} + 𝑒_j$.\n"
        "Với 𝜀 \\> 0, ta có 𝑦 = 𝜍(𝐖𝐱 + 𝐛) và 𝑥 ∈ ℝ.\n"
        "```python\nx = 1  # untouched code block 𝜀\n```\n"
    )
    out = mn.normalize_latex_math(raw)

    assert not re.search(r"\\var\b", out)
    assert r"\vphantom" not in out
    assert r"\<" not in out
    assert r"\>" not in out
    assert r"\varsigma" in out
    assert "e_j" in out
    assert r"$\varepsilon > 0$" in out
    assert r"$y = \varsigma(\mathbf{W} \mathbf{x} + \mathbf{b})$" in out or r"$y = \varsigma(\mathbf{W}\mathbf{x} + \mathbf{b})$" in out
    assert r"$x \in \mathbb{R}$." in out
    # Code blocks stay completely untouched
    assert "x = 1  # untouched code block 𝜀" in out
    assert not mn.has_unconverted_math_issues(out)


def test_detect_calibre_math_degradation():
    mn = _load_script("math_normalize")

    calibre_bad = " ".join(["𝑥", "𝑦", "𝛼"] * 12) + "\n\\[ \\] \\[ \\] \\[ \\]\n"
    diag_bad = mn.detect_calibre_math_degradation(calibre_bad)
    assert diag_bad["degraded"] is True
    assert diag_bad["unicode_math_chars"] >= 25
    assert diag_bad["empty_matrix_brackets"] == 3

    clean_tex = "Given $x_1 + x_2 > 1$ and $$\\mathbf{A} = \\begin{bmatrix} 1 & 2 \\\\ 3 & 4 \\end{bmatrix}.$$"
    diag_good = mn.detect_calibre_math_degradation(clean_tex)
    assert diag_good["degraded"] is False


def test_convert_parser_argv_supports_modern_mineru_and_legacy_kit():
    conv = _load_script("convert")

    assert conv._parser_argv("mineru", "/usr/local/bin/mineru", "/tmp/a.pdf", "/tmp/parsed") == [
        "/usr/local/bin/mineru",
        "-p",
        "/tmp/a.pdf",
        "-o",
        "/tmp/parsed",
    ]
    assert conv._parser_argv("mineru", "/usr/local/bin/mineru-kit", "/tmp/a.pdf", "/tmp/parsed") == [
        "/usr/local/bin/mineru-kit",
        "parse",
        "/tmp/a.pdf",
        "-o",
        "/tmp/parsed/book.md",
    ]


def test_scanned_markdown_and_vision_ocr_parser_validation(tmp_path):
    ocr_pdf = _load_script("ocr_pdf")
    conv = _load_script("convert")

    scanned_md = "\n\n".join(f"![](images/{i:06d}.png)" for i in range(1, 20))
    assert ocr_pdf.is_scanned_markdown(scanned_md) is True

    normal_md = "# Chapter 1\n\n" + ("This is real book text with enough content. " * 20) + "\n![](images/001.png)\n"
    assert ocr_pdf.is_scanned_markdown(normal_md) is False

    # _find_parser_executable & _check_request accept built-in vision-ocr
    assert conv._find_parser_executable("vision-ocr") == "vision-ocr"
    sample_pdf = tmp_path / "scanned.pdf"
    sample_pdf.write_bytes(b"%PDF-1.4\n%%EOF\n")
    checked = conv._check_request({"input": str(sample_pdf), "target_lang": "vi", "parser": "vision-ocr"})
    assert checked["parser"] == "vision-ocr"

    # Real Apple Vision OCR smoke check on page 16 of How to Solve It.pdf if available on host
    import sys
    how_pdf = Path("/Users/dmhoang/Downloads/How to Solve It.pdf")
    if sys.platform == "darwin" and how_pdf.is_file():
        assert ocr_pdf.is_scanned_pdf_via_pdftotext(str(how_pdf)) is True
        md_out = ocr_pdf.ocr_pdf_to_markdown(str(how_pdf), engine="apple-vision", first_page=16, last_page=16)
        assert "UNDERSTANDING THE PROBLEM" in md_out.upper()


def test_env_resolution_and_preflight_checks(tmp_path):
    ocr_pdf = _load_script("ocr_pdf")
    conv = _load_script("convert")

    env_sample = {
        "PDF_MINERU_CLOUD_API_KEY": "mineru-key-123",
        "PDF_MINERU_CLOUD_BASE_URL": "https://mineru.net/api/v4/",
        "PDF_MINERU_CLOUD_MODEL": "pipeline",
        "PDF_MINERU_CLOUD_LANGUAGE": "en",
        "GEMINI_API_KEY": "gem-key-1",
        "GEMINI_OCR_MODEL": "gemini-2.5-flash",
        "GEMINI_OCR_BASE_URL": "https://generativelanguage.googleapis.com/v1beta",
        "OCR_API_KEY": "ocr-key-1",
        "OCR_API_MODEL": "nvidia/nemotron-ocr",
        "OCR_API_URL": "https://integrate.api.nvidia.com/v1",
    }

    cloud_cfg = ocr_pdf.resolve_mineru_cloud_config(env_sample)
    assert cloud_cfg["api_key"] == "mineru-key-123"
    assert cloud_cfg["base_url"] == "https://mineru.net/api/v4"
    assert cloud_cfg["model_version"] == "pipeline"
    assert cloud_cfg["language"] == "en"

    gem_cfgs = ocr_pdf.resolve_gemini_vision_configs(env_sample)
    assert gem_cfgs[0]["model"] == "gemini-2.5-flash"
    assert ocr_pdf._normalize_gemini_openai_url(gem_cfgs[0]["base_url"]).endswith("/v1beta/openai")

    vis_cfgs = ocr_pdf.resolve_vision_ocr_configs("vision-ocr", env_map=env_sample)
    assert vis_cfgs[0]["provider"] == "OCR_API"
    gem_order = ocr_pdf.resolve_vision_ocr_configs("gemini-ocr", env_map=env_sample)
    assert gem_order[0]["provider"] == "Gemini"

    # Preflight fails cleanly when cloud/gemini keys are missing
    ok_mc_empty, msg_mc_empty = conv.preflight_parser("mineru-cloud", env_map={})
    assert ok_mc_empty is False
    assert "PDF_MINERU_CLOUD_API_KEY" in msg_mc_empty

    ok_mc, msg_mc = conv.preflight_parser("mineru-cloud", env_map=env_sample)
    assert ok_mc is True and "mineru-cloud ready" in msg_mc

    ok_gem_empty, msg_gem_empty = conv.preflight_parser("gemini-ocr", env_map={})
    assert ok_gem_empty is False
    assert "GEMINI_API_KEY" in msg_gem_empty

    # Preflight catches missing local marker/docling cleanly
    ok_marker, _ = conv.preflight_parser("marker", env_map={})
    ok_docling, _ = conv.preflight_parser("docling", env_map={})
    assert ok_marker is False
    assert ok_docling is False

    # Preflight catches missing torch for local mineru on this host (or broken venv),
    # while allowing PDF_MINERU_BASE_URL remote HTTP client mode when binary exists.
    import shutil
    if shutil.which("mineru"):
        ok_local_mineru, msg_local_mineru = conv.preflight_parser("mineru", env_map={"PDF_MINERU_CLOUD_API_KEY": "k"})
        assert ok_local_mineru is False
        assert "torch" in msg_local_mineru or "mineru" in msg_local_mineru

        remote_env = {"PDF_MINERU_BASE_URL": "http://127.0.0.1:30000", "PDF_MINERU_BACKEND": "vlm-http-client"}
        ok_remote, msg_remote = conv.preflight_parser("mineru", env_map=remote_env)
        assert ok_remote is True and "vlm-http-client" in msg_remote
        argv_remote = conv._parser_argv("mineru", shutil.which("mineru"), "/tmp/a.pdf", "/tmp/out", env_map=remote_env)
        assert argv_remote[-4:] == ["-b", "vlm-http-client", "-u", "http://127.0.0.1:30000"]


def test_parse_pdf_with_mineru_cloud_mocked(tmp_path, monkeypatch):
    import io
    import zipfile
    import httpx

    ocr_pdf = _load_script("ocr_pdf")
    pdf_file = tmp_path / "book.pdf"
    pdf_file.write_bytes(b"%PDF-1.4\n%%EOF\n")

    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w") as zf:
        zf.writestr("sub/full.md", "# Chapter 1\n\nValue $\\var(x) + 𝜀$.\n\n![](images/fig1.png)\n")
        zf.writestr("sub/images/fig1.png", b"PNG")
        zf.writestr("../escape.md", "evil")
    zip_bytes = zip_buf.getvalue()

    class _FakeResp:
        def __init__(self, status_code=200, json_data=None, content=b"", text=""):
            self.status_code = status_code
            self._json = json_data
            self.content = content
            self.text = text

        def json(self):
            return self._json

    class _FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, url, **kwargs):
            assert url.endswith("/file-urls/batch")
            return _FakeResp(json_data={
                "code": 0,
                "data": {"batch_id": "b1", "file_urls": ["https://upload.example/put"]},
            })

        def put(self, url, **kwargs):
            assert url == "https://upload.example/put"
            return _FakeResp(status_code=200)

        def get(self, url, **kwargs):
            if url.endswith("/extract-results/batch/b1"):
                return _FakeResp(json_data={
                    "code": 0,
                    "data": {"extract_result": [{"state": "done", "full_zip_url": "https://cdn.example/out.zip"}]},
                })
            assert url == "https://cdn.example/out.zip"
            return _FakeResp(content=zip_bytes)

    monkeypatch.setattr(httpx, "Client", _FakeClient)
    monkeypatch.setattr(ocr_pdf.time, "sleep", lambda _: None)

    out_dir = tmp_path / "parsed"
    md_path = ocr_pdf.parse_pdf_with_mineru_cloud(
        str(pdf_file),
        str(out_dir),
        env_map={"PDF_MINERU_CLOUD_API_KEY": "secret", "PDF_MINERU_CLOUD_BASE_URL": "https://mineru.net/api/v4"},
    )
    assert md_path.is_file()
    content = md_path.read_text(encoding="utf-8")
    assert content and r"\varepsilon" in content
    assert not re.search(r"\\var\b", content)
    assert (out_dir / "sub" / "images" / "fig1.png").is_file()
    assert not (tmp_path / "escape.md").exists()


def test_mineru_cloud_auth_probe_and_vision_cooldown(tmp_path, monkeypatch):
    import httpx

    ocr_pdf = _load_script("ocr_pdf")
    conv = _load_script("convert")

    # Bearer prefix is normalized cleanly
    cfg = ocr_pdf.resolve_mineru_cloud_config({"PDF_MINERU_CLOUD_API_KEY": "Bearer eyJ.abc.def"})
    assert cfg["api_key"] == "eyJ.abc.def"

    class _AuthFailResp:
        status_code = 401
        text = '{"traceId":"t1","msgCode":"A0202","msg":"user authenticate failed"}'

    monkeypatch.setattr(httpx, "get", lambda *a, **kw: _AuthFailResp())
    ok, msg = conv.preflight_parser(
        "mineru-cloud",
        env_map={"PDF_MINERU_CLOUD_API_KEY": "short_bad_key", "GEMINI_API_KEY": "gem-ok"},
        check_remote_auth=True,
    )
    assert ok is False
    assert "A0202" in msg or "401" in msg
    assert "gemini-ocr" in msg
    assert "mineru.net/apiManage/token" in msg

    # Verify Vision OCR provider cooldown skips flapping provider on subsequent pages
    ocr_pdf._VISION_COOLDOWNS.clear()
    page1 = tmp_path / "p1.png"
    page2 = tmp_path / "p2.png"
    page1.write_bytes(b"PNG1")
    page2.write_bytes(b"PNG2")

    calls = []

    class _MockResp:
        def __init__(self, status_code, data=None, text=""):
            self.status_code = status_code
            self._data = data or {}
            self.text = text

        def json(self):
            return self._data

    class _MockVisionClient:
        def __init__(self, *a, **kw):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def post(self, url, **kwargs):
            calls.append(url)
            if "primary.example" in url:
                return _MockResp(503, text='{"error":{"message":"temporarily unavailable"}}')
            return _MockResp(200, data={"choices": [{"message": {"content": "Page text $\\varepsilon$"}}]})

    monkeypatch.setattr(httpx, "Client", _MockVisionClient)
    providers = [
        {"provider": "Primary", "base_url": "https://primary.example/v1", "api_key": "k1", "model": "m1"},
        {"provider": "Gemini", "base_url": "https://backup.example/v1", "api_key": "k2", "model": "m2"},
    ]
    out1 = ocr_pdf._ocr_single_page_vision_llm(page1, 1, providers)
    out2 = ocr_pdf._ocr_single_page_vision_llm(page2, 2, providers)
    assert "Page text" in out1 and "Page text" in out2
    # Page 1 hit primary (503) then backup (200); page 2 skipped primary directly!
    assert calls == [
        "https://primary.example/v1/chat/completions",
        "https://backup.example/v1/chat/completions",
        "https://backup.example/v1/chat/completions",
    ]


def test_batch_translator_sanitizes_invented_images_and_footnotes():
    import pytest
    bt = _load_script("batch_translator")

    src = "Đoạn gốc không có ảnh và không có footnote.\n\n" + ("Đây là đoạn văn tiếng Anh khá dài. " * 30)
    hallucinated = (
        "Đoạn dịch tiếng Việt có dấu đầy đủ với câu văn tự nhiên.\n\n"
        "![Hình 17](fig17.png)\n\n"
        "Chi tiết tại đây.[^1] Và ghi chú.[^note]\n\n"
        "[^1]: Nguồn phụ thêm vào.\n\n"
        + ("Đây là phần nội dung đã dịch sang tiếng Việt rõ ràng. " * 15)
    )
    cleaned = bt.sanitize_and_validate_translation(src, hallucinated, "vi")
    assert "fig17.png" not in cleaned
    assert "[^1]" not in cleaned
    assert "[^note]" not in cleaned
    assert "(Chú thích 1: Nguồn phụ thêm vào.)" in cleaned
    assert "[1]" in cleaned

    # Untranslated English echo is rejected when target_lang='vi'
    english_echo = "This is almost pure English text without Vietnamese diacritics. " * 25
    with pytest.raises(RuntimeError, match="untranslated"):
        bt.sanitize_and_validate_translation(src, english_echo, "vi")

    # Dropping genuine source image or footnote still raises so batch retry recovers it
    src_with_refs = "Text with ![chart](img/c1.png) and ref[^7].\n\n[^7]: Source note.\n"
    with pytest.raises(RuntimeError, match="dropped source image"):
        bt.sanitize_and_validate_translation(src_with_refs, "Văn bản tiếng Việt bị thiếu ảnh[^7].\n\n[^7]: Ghi chú.\n", "vi")


def test_mineru_cloud_multipart_split_rewrite_and_cache(tmp_path, monkeypatch):
    import io
    import zipfile
    import httpx

    ocr_pdf = _load_script("ocr_pdf")
    conv = _load_script("convert")

    momi_pdf = Path("/Users/dmhoang/Downloads/MOMI - THE MATHEMATICS OF MACHINE INTELLIGENCE.pdf")
    if momi_pdf.is_file():
        split_dir = tmp_path / "split"
        parts = ocr_pdf._split_pdf_into_parts(str(momi_pdf), str(split_dir), max_pages=180)
        assert len(parts) == 2
        assert parts[0][:2] == (1, 180)
        assert parts[1][:2] == (181, 333)
        assert parts[0][2].is_file() and parts[1][2].is_file()

    # Mock a 2-part PDF upload & merge with image collision avoidance + ZIP cache reuse
    fake_pdf = tmp_path / "long_book.pdf"
    fake_pdf.write_bytes(b"%PDF-1.4\n%%EOF\n")
    p1 = tmp_path / "part1.pdf"
    p2 = tmp_path / "part2.pdf"
    p1.write_bytes(b"%PDF-1.4 part1")
    p2.write_bytes(b"%PDF-1.4 part2")
    monkeypatch.setattr(ocr_pdf, "_pdf_page_count", lambda *_: 250)
    monkeypatch.setattr(ocr_pdf, "_split_pdf_into_parts", lambda *a, **kw: [(1, 150, p1), (151, 250, p2)])
    monkeypatch.setattr(ocr_pdf.time, "sleep", lambda _: None)

    def _make_zip(heading: str) -> bytes:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("nested/full.md", f"# {heading}\n\n![](images/fig1.png)\n")
            zf.writestr("nested/images/fig1.png", heading.encode("utf-8"))
        return buf.getvalue()

    uploads = []

    class _FakeResp:
        def __init__(self, status_code=200, json_data=None, content=b"", text=""):
            self.status_code = status_code
            self._json = json_data
            self.content = content
            self.text = text

        def json(self):
            return self._json

    class _FakeClient:
        def __init__(self, *a, **kw):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def post(self, url, json=None, **kwargs):
            name = (json or {}).get("files", [{}])[0].get("name", "part")
            uploads.append(name)
            return _FakeResp(json_data={
                "code": 0,
                "data": {"batch_id": name, "file_urls": [f"https://up.example/{name}"]},
            })

        def put(self, url, **kwargs):
            return _FakeResp(status_code=200)

        def get(self, url, **kwargs):
            part_id = url.rsplit("/", 1)[-1]
            if "/extract-results/batch/" in url:
                return _FakeResp(json_data={
                    "code": 0,
                    "data": {"extract_result": [{"state": "done", "full_zip_url": f"https://dl.example/{part_id}.zip"}]},
                })
            return _FakeResp(content=_make_zip("Part One" if "part1" in part_id else "Part Two"))

    monkeypatch.setattr(httpx, "Client", _FakeClient)
    out_dir = tmp_path / "parsed"
    cache_dir = tmp_path / "cache"
    env_cfg = {"PDF_MINERU_CLOUD_API_KEY": "eyJ.a.b", "PDF_MINERU_CLOUD_MAX_PAGES": "150"}

    merged = ocr_pdf.parse_pdf_with_mineru_cloud(str(fake_pdf), str(out_dir), env_map=env_cfg, cache_dir=str(cache_dir))
    assert merged == out_dir / "book.md"
    txt = merged.read_text(encoding="utf-8")
    assert "# Part One" in txt and "# Part Two" in txt
    assert "part_001/nested/images/fig1.png" in txt
    assert "part_002/nested/images/fig1.png" in txt
    assert (out_dir / "part_001/nested/images/fig1.png").read_bytes() == b"Part One"
    assert (out_dir / "part_002/nested/images/fig1.png").read_bytes() == b"Part Two"
    assert len(uploads) == 2

    # Second call with same cache_dir uses cached ZIPs without any HTTP calls
    uploads.clear()
    out_dir2 = tmp_path / "parsed2"
    merged2 = ocr_pdf.parse_pdf_with_mineru_cloud(str(fake_pdf), str(out_dir2), env_map=env_cfg, cache_dir=str(cache_dir))
    assert merged2.is_file()
    assert uploads == []
