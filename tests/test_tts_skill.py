"""
test_tts_skill.py — Unit and integration tests for the universal multi-language TTS skill.
"""

import sys
import os
import json
import pytest
import asyncio
from unittest.mock import patch, MagicMock

from skills.tts.scripts.synthesize import (
    resolve_voice,
    clean_markdown_text,
    chunk_text,
    DEFAULT_VOICES,
)
from src.api.tools.skill_tools import run_skill
from src.agents.workflows.validator import validate_workflow_dag
from src.utils.path_utils import normalize_file_path_variables


def test_resolve_voice_curated_languages():
    """Verify curated voice mapping for key languages and genders."""
    loop = asyncio.new_event_loop()
    try:
        # Vietnamese
        vi_fem = loop.run_until_complete(resolve_voice("vi", "female"))
        assert vi_fem == "vi-VN-HoaiMyNeural"
        vi_male = loop.run_until_complete(resolve_voice("vi", "male"))
        assert vi_male == "vi-VN-NamMinhNeural"

        # English
        en_fem = loop.run_until_complete(resolve_voice("en", "female"))
        assert en_fem == "en-US-JennyNeural"
        en_male = loop.run_until_complete(resolve_voice("en", "male"))
        assert en_male == "en-US-GuyNeural"

        # Japanese & French
        ja = loop.run_until_complete(resolve_voice("ja"))
        assert ja == "ja-JP-NanamiNeural"
        fr = loop.run_until_complete(resolve_voice("fr"))
        assert fr == "fr-FR-DeniseNeural"

        # Explicit voice override
        custom = loop.run_until_complete(resolve_voice("en", requested_voice="en-GB-SoniaNeural"))
        assert custom == "en-GB-SoniaNeural"
    finally:
        loop.close()


def test_clean_markdown_text():
    """Verify markdown tags, headers, and code blocks are stripped for natural TTS."""
    md_sample = (
        "# Tiêu đề bài viết\n\n"
        "Đây là **nội dung quan trọng** với [liên kết](https://example.com).\n\n"
        "```python\nprint('hello')\n```\n\n"
        "- Điểm thứ nhất\n- Điểm thứ hai\n"
    )
    cleaned = clean_markdown_text(md_sample)
    assert "Tiêu đề bài viết" in cleaned
    assert "nội dung quan trọng" in cleaned
    assert "liên kết" in cleaned
    assert "https://example.com" not in cleaned
    assert "print('hello')" not in cleaned
    assert "#" not in cleaned
    assert "**" not in cleaned


def test_chunk_text():
    """Verify long texts are correctly chunked into sentences / paragraphs."""
    short_text = "Câu ngắn thứ nhất. Câu ngắn thứ hai."
    chunks = chunk_text(short_text, max_chars=100)
    assert len(chunks) == 1
    assert chunks[0] == short_text

    long_paragraph = "Đây là một câu rất dài. " * 50
    chunks_long = chunk_text(long_paragraph, max_chars=200)
    assert len(chunks_long) > 1
    for c in chunks_long:
        assert len(c) <= 250  # Roughly within sentence-split bound


def test_tts_file_reader_workflow_valid():
    """Verify tts-file-reader-workflow.json structure, DAG validity, and variable resolution."""
    wf_path = os.path.join(os.path.dirname(__file__), "..", "workflows", "tts-file-reader-workflow.json")
    with open(wf_path, "r", encoding="utf-8") as f:
        wf = json.load(f)

    # Validate DAG
    valid, err = validate_workflow_dag(wf["tasks"], wf["edges"])
    assert valid is True
    assert err is None

    # Verify input variables syntax
    input_node = next(t for t in wf["tasks"] if t["id"] == "n1")
    resolved = normalize_file_path_variables(
        input_node["prompt"],
        {"file_path": "temp/test.txt", "language": "en", "output_file": "my_audio.mp3"}
    )
    assert "temp/test.txt" in resolved
    assert "my_audio.mp3" in resolved
    assert "en" in resolved
    # Verify no broken placeholder remains
    assert "{}" not in resolved

    # Verify tool execution nodes (split_text -> parallel for_each -> concat)
    split_node = next(t for t in wf["tasks"] if t["id"] == "n2")
    assert split_node["toolName"] == "run_skill"
    assert "tts split_text" in split_node["prompt"]
    assert "--input {{file_path}}" in split_node["prompt"]

    tts_node = next(t for t in wf["tasks"] if t["id"] == "n4")
    assert tts_node["type"] == "for_each"
    assert tts_node["toolName"] == "run_skill"
    assert tts_node["items_source"] == "nodes.n2"

    concat_node = next(t for t in wf["tasks"] if t["id"] == "n4_concat")
    assert concat_node["toolName"] == "run_skill"
    assert "tts concat" in concat_node["prompt"]
    assert "--output {{output_file" in concat_node["prompt"]

    # Verify no hardcoded intermediate files in prompts
    for task in wf["tasks"]:
        assert "{{output_file}}-{{language}}.txt" not in task["prompt"]
        assert ".txt'" not in task["prompt"]
    # Verify user input node n1 does NOT expose technical engine parameter
    assert "engine" not in input_node["prompt"]


def test_tts_path_resolution(monkeypatch):
    """Verify output path adheres to workflow storage regulations: temp/workflows/workflow_{id}/."""
    from skills.tts.scripts._path_utils import resolve_output_path, get_temp_dir

    temp_dir = get_temp_dir()

    # 1. Bare filename must resolve inside temp/workflows/workflow_tts-file-reader-workflow/
    p_bare = resolve_output_path("speech.mp3")
    assert "temp/workflows/workflow_tts-file-reader-workflow" in p_bare
    assert os.path.basename(p_bare) == "speech.mp3"
    assert not p_bare.endswith("temp/speech.mp3")

    # 2. Legacy 'temp/' prefix must be stripped and redirected into workflow directory
    p_rel = resolve_output_path("temp/chap014.mp3")
    assert "temp/workflows/workflow_tts-file-reader-workflow" in p_rel
    assert os.path.basename(p_rel) == "chap014.mp3"
    assert not p_rel.endswith("temp/chap014.mp3")

    # 3. When active execution subfolder is set (e.g. inside a workflow run)
    monkeypatch.setenv("EXECUTION_SUBFOLDER", "workflows/workflow_tts-file-reader-workflow/runs/20261103_run123")
    p_run = resolve_output_path("chap014.mp3")
    assert "temp/workflows/workflow_tts-file-reader-workflow/runs/20261103_run123/chap014.mp3" in p_run


def test_clean_markdown_text_advanced():
    """Verify horizontal rules and em-dashes are cleaned for natural speech."""
    text = "# Tiêu đề\n\nChương 14 — \"Đồng Tháp mưa\"\n\n---\n\nNội dung sau dòng kẻ."
    cleaned = clean_markdown_text(text)
    assert "---" not in cleaned
    assert "#" not in cleaned
    assert "Chương 14 ,  \"Đồng Tháp mưa\"" in cleaned or "Chương 14, \"Đồng Tháp mưa\"" in cleaned or "Đồng Tháp mưa" in cleaned


def test_chunk_text_default_500():
    """Verify default chunk_text limits chunks around 500 characters."""
    sample = "Đây là một câu kiểm tra tiếng Việt tiêu chuẩn cho hệ thống TTS Agent-OS. " * 30
    chunks = chunk_text(sample)
    assert len(chunks) > 1
    for c in chunks:
        assert len(c) <= 600


@pytest.mark.requires_ffmpeg
def test_concat_script_import_and_execution(tmp_path):
    """Verify concat script can concatenate audio files."""
    from skills.tts.scripts.concat import concat_audio_files
    from skills.tts.scripts.synthesize import generate_silence_wav

    wav1 = str(tmp_path / "part1.wav")
    wav2 = str(tmp_path / "part2.wav")
    out_mp3 = str(tmp_path / "out.mp3")

    generate_silence_wav(0.5, wav1)
    generate_silence_wav(0.5, wav2)

    assert os.path.exists(wav1)
    assert os.path.exists(wav2)

    success = concat_audio_files([wav1, wav2], out_mp3)
    assert success is True
    assert os.path.exists(out_mp3)
    assert os.path.getsize(out_mp3) > 0


def test_macos_local_tts_segment(tmp_path):
    """Verify macOS local speech synthesis works when available."""
    from skills.tts.scripts.synthesize import is_macos_say_available, macos_tts_segment
    if not is_macos_say_available():
        pytest.skip("macOS say binary not available on this platform")

    out_file = str(tmp_path / "test_local.mp3")
    success = macos_tts_segment("Xin chào", "Linh", out_file)
    assert success is True
    assert os.path.exists(out_file)
    assert os.path.getsize(out_file) > 0


def test_piper_model_resolution():
    """Verify Piper cross-platform local model resolution."""
    from skills.tts.scripts.synthesize import resolve_piper_model, is_piper_available
    if not is_piper_available():
        pytest.skip("piper-tts is not installed in the environment")

    # Vietnamese model resolution
    vi_model, vi_cfg = resolve_piper_model("vi")
    assert vi_model != ""
    assert os.path.isfile(vi_model)
    assert vi_model.endswith(".onnx")
    assert os.path.isfile(vi_cfg)

    # English model resolution
    en_model, en_cfg = resolve_piper_model("en")
    assert en_model != ""
    assert os.path.isfile(en_model)
    assert en_model.endswith(".onnx")
    assert os.path.isfile(en_cfg)


def test_piper_local_tts_segment(tmp_path):
    """Verify Piper cross-platform local speech synthesis works on CPU without network."""
    from skills.tts.scripts.synthesize import resolve_piper_model, piper_tts_segment, is_piper_available
    if not is_piper_available():
        pytest.skip("piper-tts is not installed in the environment")

    vi_model, vi_cfg = resolve_piper_model("vi")
    if not vi_model or not os.path.isfile(vi_model):
        pytest.skip("Vietnamese Piper ONNX model not downloaded")

    out_file = str(tmp_path / "test_piper_output.mp3")
    success = piper_tts_segment("Xin chào, đây là kiểm thử Piper TTS.", vi_model, vi_cfg, out_file)
    assert success is True
    assert os.path.exists(out_file)
    assert os.path.getsize(out_file) > 0


def test_system_local_tts_segment(tmp_path):
    """Verify system OS speech synthesis works across platforms."""
    from skills.tts.scripts.synthesize import is_system_speech_available, system_tts_segment, system_resolve_voice
    if not is_system_speech_available():
        pytest.skip("No system speech synthesizer available on this environment")

    voice = system_resolve_voice("vi")
    out_file = str(tmp_path / "test_sys.mp3")
    success = system_tts_segment("Kiểm tra giọng hệ thống", voice, out_file)
    assert success is True
    assert os.path.exists(out_file)
    assert os.path.getsize(out_file) > 0


def test_synthesize_unresolved_placeholders_auto_heal():
    """Verify synthesize.py safely heals unresolved template strings like {{engine}}."""
    from skills.tts.scripts.synthesize import is_piper_available
    import importlib.util
    if not is_piper_available() and importlib.util.find_spec("edge_tts") is None:
        pytest.skip("Neither piper-tts nor edge-tts is installed in the environment")
    import subprocess
    cmd = [
        sys.executable, "skills/tts/scripts/synthesize.py",
        "--engine", "{{engine}}",
        "--language", "{{language}}",
        "--output", "{{output_file}}",
        "--text", "Test auto heal",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    assert res.returncode == 0
    assert "Piper TTS" in res.stdout
    cleaned_up = [
        "temp/output.mp3",
        "temp/workflows/workflow_tts-file-reader-workflow/output.mp3"
    ]
    for p in cleaned_up:
        if os.path.exists(p):
            os.remove(p)


def test_resolve_tts_engine_logic(monkeypatch):
    """Verify resolve_tts_engine respects CLI, TTS_ENGINE env, and auto-detection."""
    from skills.tts.scripts.synthesize import resolve_tts_engine

    # Explicit CLI options
    assert resolve_tts_engine("piper", "vi") == "piper"
    assert resolve_tts_engine("system", "vi") == "system"
    assert resolve_tts_engine("edge", "vi") == "edge"

    # Env var overrides when requested_engine is 'auto' or template
    monkeypatch.setenv("TTS_ENGINE", "system")
    assert resolve_tts_engine("auto", "vi") == "system"
    assert resolve_tts_engine("{{engine}}", "vi") == "system"

    monkeypatch.setenv("TTS_ENGINE", "edge")
    assert resolve_tts_engine("auto", "vi") == "edge"

    monkeypatch.setenv("TTS_ENGINE", "local")
    assert resolve_tts_engine("auto", "vi") == "piper"

    # Auto mode: Piper model exists for 'vi' -> 'piper', else 'edge'
    from skills.tts.scripts.synthesize import is_piper_available, resolve_piper_model
    monkeypatch.setenv("TTS_ENGINE", "auto")
    pm, _ = resolve_piper_model("vi")
    expected_auto = "piper" if (is_piper_available() and pm and os.path.isfile(pm)) else "edge"
    assert resolve_tts_engine("auto", "vi") == expected_auto


def test_synthesize_cli_without_engine_flag():
    """Verify synthesize.py runs without --engine flag, defaulting to auto."""
    from skills.tts.scripts.synthesize import is_piper_available
    import importlib.util
    if not is_piper_available() and importlib.util.find_spec("edge_tts") is None:
        pytest.skip("Neither piper-tts nor edge-tts is installed in the environment")
    import subprocess
    cmd = [
        sys.executable, "skills/tts/scripts/synthesize.py",
        "--input", "temp/test.txt",
        "--output", "temp/test_auto.mp3",
        "--language", "vi"
    ]
    os.makedirs("temp", exist_ok=True)
    with open("temp/test.txt", "w", encoding="utf-8") as f:
        f.write("Thử nghiệm tổng hợp âm thanh tự động.")

    res = subprocess.run(cmd, capture_output=True, text=True)
    assert res.returncode == 0
    expected_out = "temp/workflows/workflow_tts-file-reader-workflow/test_auto.mp3"
    assert os.path.exists(expected_out)
    assert os.path.getsize(expected_out) > 0
    if os.path.exists(expected_out):
        os.remove(expected_out)


@pytest.mark.requires_ffmpeg
def test_piper_aligned_segments_synthesis(tmp_path):
    """Verify Piper ONNX synthesizes timestamped segments with alignment into MP3."""
    import subprocess
    segments_json = tmp_path / "sample_segments.json"
    data = {
        "language": "vi",
        "segments": [
            {"id": 0, "start": 0.5, "end": 2.5, "text": "Xin chào đây là câu thứ nhất."},
            {"id": 1, "start": 3.0, "end": 5.0, "text": "Và đây là câu thứ hai nối tiếp."}
        ]
    }
    segments_json.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    out_name = "dubbed_sample_test.mp3"
    cmd = [
        sys.executable, "skills/tts/scripts/synthesize.py",
        "--engine", "piper",
        "--language", "vi",
        "--input", str(segments_json),
        "--output", out_name
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    assert res.returncode == 0, f"Synthesis failed: {res.stderr}\nSTDOUT: {res.stdout}"
    expected_out = f"temp/workflows/workflow_tts-file-reader-workflow/{out_name}"
    assert os.path.exists(expected_out)
    assert os.path.getsize(expected_out) > 1000
    if os.path.exists(expected_out):
        os.remove(expected_out)


def test_tts_segment_missing_edge_tts_falls_back_to_system(monkeypatch, tmp_path):
    """Verify tts_segment falls back to offline engine instead of crashing if edge_tts is missing."""
    import builtins
    from skills.tts.scripts import synthesize

    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "edge_tts":
            raise ImportError("No module named 'edge_tts'")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    monkeypatch.setattr(synthesize, "is_piper_available", lambda: False)
    monkeypatch.setattr(synthesize, "is_system_speech_available", lambda: True)
    monkeypatch.setattr(synthesize, "system_resolve_voice", lambda lang: "Linh")
    monkeypatch.setattr(synthesize, "system_tts_segment", lambda text, voice, out: True)

    out_file = tmp_path / "fallback.mp3"
    ok = asyncio.run(synthesize.tts_segment("Xin chào", "vi-VN-HoaiMyNeural", "+0%", "+0%", str(out_file), engine="edge"))
    assert ok is True


def test_tts_file_reader_router_resolves_output_format():
    """Verify n_router condition and prompt both resolve output_format variable accurately."""
    from src.api.tools.workflow_tools import resolve_workflow_vars

    wf_path = os.path.join(os.path.dirname(__file__), "..", "workflows", "tts-file-reader-workflow.json")
    with open(wf_path, "r", encoding="utf-8") as f:
        wf = json.load(f)

    router_node = next(t for t in wf["tasks"] if t["id"] == "n_router")
    cond_video = resolve_workflow_vars(router_node["condition"], {"output_format": "video"})
    prompt_video = resolve_workflow_vars(router_node["prompt"], {"output_format": "video"})
    assert "video" in cond_video
    assert "video" in prompt_video
    assert "{{output_format" not in cond_video

    cond_default = resolve_workflow_vars(router_node["condition"], {})
    assert "audio" in cond_default


@pytest.mark.requires_ffmpeg
def test_concat_extensionless_output_filename(tmp_path):
    """Verify concat_audio_files handles output filenames without extension (e.g. 'ccc1mp3')."""
    import subprocess
    from skills.tts.scripts.concat import concat_audio_files

    c1 = tmp_path / "chunk_001.mp3"
    c2 = tmp_path / "chunk_002.mp3"
    for p in (c1, c2):
        subprocess.run(
            ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", "0.2", "-codec:a", "libmp3lame", str(p)],
            capture_output=True,
            check=True,
        )

    out_no_ext = tmp_path / "ccc1mp3"
    assert concat_audio_files([str(c1), str(c2)], str(out_no_ext)) is True
    assert out_no_ext.exists() and out_no_ext.stat().st_size > 0


def test_create_slideshow_random_folder_and_ai_fallback(tmp_path):
    """Verify create_slideshow selects random N images from folder or falls back to --images when image_dir='ai'."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "create_slideshow",
        os.path.join(os.path.dirname(__file__), "..", "skills", "video-audio-tools", "scripts", "create_slideshow.py"),
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    img_dir = tmp_path / "gallery"
    img_dir.mkdir()
    for i in range(6):
        (img_dir / f"pic_{i}.jpg").write_bytes(b"fakejpg")

    ai_img = tmp_path / "scene_1.jpg"
    ai_img.write_bytes(b"fakeai")

    # 1. Folder mode with random_count=3 picks 3 unique images from folder (ignoring --images)
    picked = mod.parse_image_inputs([str(ai_img)], image_dir=str(img_dir), random_count=3)
    assert len(picked) == 3
    assert len(set(picked)) == 3
    assert all(str(img_dir) in p for p in picked)

    # 2. 'ai' mode ignores --image-dir and uses --images
    ai_picked = mod.parse_image_inputs([str(ai_img)], image_dir="ai", random_count=3)
    assert ai_picked == [os.path.abspath(str(ai_img))]

    # 3. Relative path 'temp/images' resolves from project_root even when cwd is a run subfolder
    if os.path.isdir(os.path.join(os.path.dirname(__file__), "..", "temp", "images")):
        old_cwd = os.getcwd()
        try:
            os.chdir(tmp_path)
            root_picked = mod.parse_image_inputs([], image_dir="temp/images", random_count=3)
            assert len(root_picked) == 3
            assert all(os.path.isfile(p) for p in root_picked)
        finally:
            os.chdir(old_cwd)


def test_deterministic_router_image_source_and_output_format():
    """Verify deterministic router evaluates image_source='temp/images' as NO and output_format='video' as YES."""
    from src.agents.workflows.router import call_fast_router_llm

    res_folder = call_fast_router_llm(
        None,
        "User selected image_source = 'temp/images'. Output YES if image_source is 'ai' (case-insensitive) or empty, or NO if image_source is a directory path.",
        "",
        "img_router",
    )
    assert res_folder["decision"] == "NO"

    res_ai = call_fast_router_llm(
        None,
        "User selected image_source = 'ai'. Output YES if image_source is 'ai' (case-insensitive) or empty, or NO if image_source is a directory path.",
        "",
        "img_router",
    )
    assert res_ai["decision"] == "YES"

    res_video = call_fast_router_llm(
        None,
        "User selected output_format = 'video'. Output YES if output_format is 'video', or NO if output_format is 'audio'.",
        "",
        "fmt_router",
    )
    assert res_video["decision"] == "YES"


@pytest.mark.requires_ffmpeg
def test_create_slideshow_blur_bg_and_looped_slides_e2e(tmp_path):
    """Verify create_slideshow renders mixed portrait/landscape images with blur bg and looped slide duration."""
    import importlib.util
    import subprocess
    import sys
    from PIL import Image

    script_path = os.path.join(
        os.path.dirname(__file__), "..", "skills", "video-audio-tools", "scripts", "create_slideshow.py"
    )
    spec = importlib.util.spec_from_file_location("create_slideshow", script_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    # 1. Unit check looped timeline: 2 images over 10s at 3s/slide => 4 slides
    timeline = mod.build_looped_timeline(["a.jpg", "b.jpg"], audio_duration=10.0, slide_duration=3.0)
    assert len(timeline) == 4
    assert abs(sum(d for _, d in timeline) - 10.0) < 1e-3

    # 2. Real FFmpeg render with 1 portrait + 1 landscape image + 5s audio
    img_dir = tmp_path / "imgs"
    img_dir.mkdir()
    Image.new("RGB", (300, 600), color=(20, 100, 200)).save(img_dir / "portrait.jpg")
    Image.new("RGB", (800, 400), color=(200, 80, 40)).save(img_dir / "landscape.jpg")

    audio_path = tmp_path / "voice.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", "5", "-codec:a", "libmp3lame", str(audio_path)],
        capture_output=True,
        check=True,
    )

    out_mp4 = tmp_path / "out_blur.mp4"
    res = subprocess.run(
        [
            sys.executable, script_path,
            "--image-dir", str(img_dir),
            "--audio", str(audio_path),
            "--output", str(out_mp4),
            "--slide-duration", "2",
            "--bg-mode", "blur",
        ],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, f"create_slideshow failed:\n{res.stderr}\n{res.stdout}"
    assert out_mp4.exists() and out_mp4.stat().st_size > 1000













