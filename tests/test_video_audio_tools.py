import subprocess
import sys
import os
import pytest

def test_extract_audio_missing_input_fails_cleanly(tmp_path):
    cmd = [
        sys.executable,
        "skills/video-audio-tools/scripts/extract_audio.py",
        "--input", str(tmp_path / "nonexistent.mp4"),
        "--output", str(tmp_path / "out.wav")
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    assert result.returncode == 1
    assert "Error: Input file" in result.stderr

def test_extract_audio_output_already_exists_succeeds(tmp_path):
    existing_out = tmp_path / "already.wav"
    existing_out.write_text("dummy")
    cmd = [
        sys.executable,
        "skills/video-audio-tools/scripts/extract_audio.py",
        "--input", str(tmp_path / "nonexistent.mp4"),
        "--output", str(existing_out)
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    assert result.returncode == 0

def test_extract_audio_no_hardcoded_temp_path():
    with open("skills/video-audio-tools/scripts/extract_audio.py", "r", encoding="utf-8") as f:
        content = f.read()
    assert "temp/dubbing_subtitles_en.json" not in content, (
        "extract_audio.py should not have hardcoded workflow path checks"
    )

def test_download_youtube_no_ambiguous_wildcard_glob():
    with open("skills/video-audio-tools/scripts/download_youtube.py", "r", encoding="utf-8") as f:
        content = f.read()
    assert 'glob.glob("*.json3")' not in content, (
        "download_youtube.py should not use ambiguous glob.glob('*.json3') that risks cross-run collisions"
    )

