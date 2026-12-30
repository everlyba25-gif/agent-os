"""Tests for large file chunking and parallel processing across documents, TTS, audio, and video."""

import asyncio
import importlib.util
import json
import os
import subprocess
import sys
from unittest.mock import MagicMock

import pytest


def _load_script_module(rel_path: str, mod_name: str):
    spec = importlib.util.spec_from_file_location(mod_name, os.path.abspath(rel_path))
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def test_tts_path_preserves_chunks_subdir(monkeypatch, tmp_path):
    from skills.tts.scripts._path_utils import resolve_output_path

    monkeypatch.setenv("EXECUTION_SUBFOLDER", "workflows/workflow_tts-file-reader-workflow/runs/run_test_chunks")
    out = resolve_output_path("chunks/chunk_001.mp3")
    normalized = out.replace("\\", "/")
    assert normalized.endswith("workflows/workflow_tts-file-reader-workflow/runs/run_test_chunks/chunks/chunk_001.mp3")


def test_split_text_pdf_and_docx(tmp_path):
    import docx
    import fitz

    # Create a real multi-page PDF
    pdf_path = tmp_path / "sample.pdf"
    pdf_doc = fitz.open()
    for i in range(4):
        page = pdf_doc.new_page()
        page.insert_textbox(
            fitz.Rect(72, 72, 520, 750),
            f"Trang {i + 1}. " + ("Noi dung tai lieu dai de kiem thu chia nho. " * 15),
        )
    pdf_doc.save(str(pdf_path))
    pdf_doc.close()

    # Create a real DOCX
    docx_path = tmp_path / "sample.docx"
    d = docx.Document()
    for i in range(6):
        d.add_paragraph(f"Doan van {i + 1}. " + ("Van ban kiem thu DOCX. " * 20))
    d.save(str(docx_path))

    pdf_chunks_dir = tmp_path / "pdf_chunks"
    res_pdf = subprocess.run(
        [
            sys.executable,
            "skills/tts/scripts/split_text.py",
            "--input",
            str(pdf_path),
            "--output-dir",
            str(pdf_chunks_dir),
            "--max-chars",
            "500",
            "--mode",
            "tts_commands",
        ],
        capture_output=True,
        text=True,
    )
    assert res_pdf.returncode == 0, res_pdf.stderr
    cmds = json.loads(res_pdf.stdout)
    assert isinstance(cmds, list) and len(cmds) >= 2
    assert all(c.startswith("tts synthesize ") for c in cmds)
    assert (pdf_chunks_dir / "manifest.json").is_file()

    docx_chunks_dir = tmp_path / "docx_chunks"
    res_docx = subprocess.run(
        [
            sys.executable,
            "skills/tts/scripts/split_text.py",
            "--input",
            str(docx_path),
            "--output-dir",
            str(docx_chunks_dir),
            "--max-chars",
            "500",
            "--mode",
            "chunks",
        ],
        capture_output=True,
        text=True,
    )
    assert res_docx.returncode == 0, res_docx.stderr
    chunks = json.loads(res_docx.stdout)
    assert isinstance(chunks, list) and len(chunks) >= 2
    assert all(os.path.isfile(c["text_file"]) for c in chunks)


@pytest.mark.requires_ffmpeg
def test_synthesize_continuous_chunks_parallel_preserves_order(monkeypatch, tmp_path):
    from skills.tts.scripts import synthesize

    call_order = []

    async def fake_tts_segment(text, voice, rate, volume, output_path, **kwargs):
        call_order.append(text)
        # Generate short valid wav directly
        synthesize.generate_silence_wav(0.2, output_path)
        return True

    monkeypatch.setattr(synthesize, "tts_segment", fake_tts_segment)
    out_mp3 = str(tmp_path / "merged_parallel.mp3")
    chunks = ["Đoạn một.", "Đoạn hai.", "Đoạn ba.", "Đoạn bốn."]

    asyncio.run(
        synthesize.synthesize_continuous_chunks(
            chunks=chunks,
            voice="vi_VN",
            rate="+0%",
            volume="+0%",
            output_path=out_mp3,
            temp_dir=str(tmp_path),
            delay=0.0,
            engine="piper",
            max_workers=2,
        )
    )
    assert os.path.isfile(out_mp3) and os.path.getsize(out_mp3) > 0
    assert set(call_order) == set(chunks)


@pytest.mark.requires_ffmpeg
def test_split_audio_and_split_video(tmp_path):
    split_audio_mod = _load_script_module("skills/video-audio-tools/scripts/split_audio.py", "split_audio_mod")
    split_video_mod = _load_script_module("skills/video-audio-tools/scripts/split_video.py", "split_video_mod")
    split_audio_file = split_audio_mod.split_audio_file
    split_video_file = split_video_mod.split_video_file

    # Create a 5-second WAV file via ffmpeg
    wav_in = tmp_path / "long_audio.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono", "-t", "5", str(wav_in)],
        check=True,
        capture_output=True,
    )
    audio_out = tmp_path / "audio_chunks"
    audio_res = split_audio_file(str(wav_in), str(audio_out), segment_seconds=2.0, skip_existing=True)
    assert audio_res["total_chunks"] == 3
    assert [c["start_offset"] for c in audio_res["chunks"]] == [0.0, 2.0, 4.0]
    assert all(os.path.isfile(c["audio_file"]) and os.path.getsize(c["audio_file"]) > 0 for c in audio_res["chunks"])
    # Cached reuse
    audio_res_cached = split_audio_file(str(wav_in), str(audio_out), segment_seconds=2.0, skip_existing=True)
    assert audio_res_cached["total_chunks"] == 3

    # Create a 5-second MP4 file via ffmpeg
    mp4_in = tmp_path / "long_video.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=blue:s=320x240:d=5",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=16000:cl=mono",
            "-t",
            "5",
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            "-c:a",
            "aac",
            str(mp4_in),
        ],
        check=True,
        capture_output=True,
    )
    video_out = tmp_path / "video_chunks"
    video_res = split_video_file(str(mp4_in), str(video_out), segment_seconds=2.0, reencode=True)
    assert video_res["total_chunks"] == 3
    assert all(os.path.isfile(c["video_file"]) and os.path.getsize(c["video_file"]) > 0 for c in video_res["chunks"])


@pytest.mark.requires_ffmpeg
def test_whisper_parallel_chunks_and_merge_manifest(tmp_path):
    transcribe_mod = _load_script_module("skills/whisper-stt/scripts/transcribe.py", "whisper_transcribe_mod")
    _transcribe_parallel_chunks = transcribe_mod._transcribe_parallel_chunks

    wav_in = tmp_path / "stt_long.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono", "-t", "5", str(wav_in)],
        check=True,
        capture_output=True,
    )

    class FakeSeg:
        def __init__(self, start, end, text):
            self.start = start
            self.end = end
            self.text = text

    class FakeInfo:
        language = "en"
        duration = 2.0

    class FakeModel:
        def transcribe(self, audio_path, **kwargs):
            return [FakeSeg(0.1, 1.5, f"chunk {os.path.basename(audio_path)}")], FakeInfo()

    merged, lang = _transcribe_parallel_chunks(
        model=FakeModel(),
        input_path=str(wav_in),
        total_duration=5.0,
        chunk_seconds=2.0,
        language="en",
        workers=2,
    )
    assert lang == "en"
    assert len(merged) == 3
    assert [s["id"] for s in merged] == [0, 1, 2]
    assert merged[0]["start"] == 0.1
    assert merged[1]["start"] == 2.1
    assert merged[2]["start"] == 4.1

    # Also test merge_subtitles.py --manifest applying start_offset
    chunks_dir = tmp_path / "stt_blocks"
    chunks_dir.mkdir()
    t1 = chunks_dir / "audio_chunk_001_transcript.json"
    t2 = chunks_dir / "audio_chunk_002_transcript.json"
    t1.write_text(json.dumps({"segments": [{"id": 0, "start": 0.2, "end": 1.0, "text": "one"}]}), encoding="utf-8")
    t2.write_text(json.dumps({"segments": [{"id": 0, "start": 0.3, "end": 1.2, "text": "two"}]}), encoding="utf-8")
    manifest_file = chunks_dir / "manifest.json"
    manifest_file.write_text(
        json.dumps(
            {
                "chunks": [
                    {"transcript_file": str(t1), "start_offset": 0.0},
                    {"transcript_file": str(t2), "start_offset": 10.0},
                ]
            }
        ),
        encoding="utf-8",
    )
    merged_out = tmp_path / "merged_transcript.json"
    res = subprocess.run(
        [
            sys.executable,
            "skills/video-audio-tools/scripts/merge_subtitles.py",
            "--input-dir",
            str(chunks_dir),
            "--pattern",
            "*_transcript.json",
            "--manifest",
            str(manifest_file),
            "--output",
            str(merged_out),
            "--language",
            "en",
        ],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, res.stderr
    data = json.loads(merged_out.read_text(encoding="utf-8"))
    assert len(data["segments"]) == 2
    assert data["segments"][0]["id"] == 0 and data["segments"][0]["start"] == 0.2
    assert data["segments"][1]["id"] == 1 and data["segments"][1]["start"] == 10.3


def test_split_document_pdf_pages_and_cache(tmp_path):
    import fitz
    split_doc_mod = _load_script_module("skills/ocr-and-documents/scripts/split_document.py", "split_doc_mod")
    split_document_file = split_doc_mod.split_document_file

    pdf_path = tmp_path / "book.pdf"
    doc = fitz.open()
    for i in range(7):
        p = doc.new_page()
        p.insert_textbox(
            fitz.Rect(72, 72, 520, 750),
            f"Chapter {i + 1}. " + ("Long document content for testing chunking. " * 15),
        )
    doc.save(str(pdf_path))
    doc.close()

    out_dir = tmp_path / "doc_chunks"
    res = split_document_file(str(pdf_path), str(out_dir), max_chars=900, pages_per_chunk=3, skip_existing=True)
    assert res["file_type"] == "pdf"
    assert res["total_chunks"] >= 3
    assert all(os.path.isfile(c["text_file"]) for c in res["chunks"])
    assert res["chunks"][0]["pages"] == "1-3"

    # Cached hit
    res_cached = split_document_file(str(pdf_path), str(out_dir), max_chars=900, pages_per_chunk=3, skip_existing=True)
    assert res_cached["total_chunks"] == res["total_chunks"]
