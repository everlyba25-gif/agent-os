import json
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PREPARE_SCRIPT = PROJECT_ROOT / "skills" / "video-audio-tools" / "scripts" / "prepare_input.py"
PREVIEW_SCRIPT = PROJECT_ROOT / "skills" / "video-audio-tools" / "scripts" / "generate_preview_html.py"
WF_MAIN = PROJECT_ROOT / "workflows" / "video-dubbing-online.json"
WF_SKILL = PROJECT_ROOT / "skills" / "video-audio-tools" / "workflows" / "video-dubbing-online.json"


def test_prepare_input_local_mp4_without_subtitles(tmp_path):
    src_video = tmp_path / "sample.mp4"
    src_video.write_bytes(b"fake-mp4-data")
    out_dir = tmp_path / "run"
    out_dir.mkdir()

    res = subprocess.run(
        [
            sys.executable,
            str(PREPARE_SCRIPT),
            "--source", str(src_video),
            "--output", str(out_dir / "dubbing_input.mp4"),
            "--subtitles-output", str(out_dir / "dubbing_transcript_en.json"),
            "--audio-output", str(out_dir / "dubbing_original_audio.wav"),
        ],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, res.stderr
    assert "download_youtube" not in res.stdout + res.stderr
    assert "SUBTITLES_STATUS: NOT_FOUND" in res.stdout
    assert (out_dir / "dubbing_input.mp4").read_bytes() == b"fake-mp4-data"


def test_prepare_input_local_mp4_with_sidecar_srt(tmp_path):
    src_video = tmp_path / "lesson.mp4"
    src_video.write_bytes(b"fake-mp4")
    (tmp_path / "lesson.srt").write_text(
        "1\n00:00:01,000 --> 00:00:03,500\nHello world!\n\n"
        "2\n00:00:04,000 --> 00:00:06,250\nSecond line.\n",
        encoding="utf-8",
    )
    out_dir = tmp_path / "run"
    out_dir.mkdir()
    sub_out = out_dir / "dubbing_transcript_en.json"

    res = subprocess.run(
        [
            sys.executable,
            str(PREPARE_SCRIPT),
            "--source", str(src_video),
            "--output", str(out_dir / "dubbing_input.mp4"),
            "--subtitles-output", str(sub_out),
        ],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, res.stderr
    assert "SUBTITLES_STATUS: RETRIEVED" in res.stdout
    data = json.loads(sub_out.read_text(encoding="utf-8"))
    assert len(data["segments"]) == 2
    assert data["segments"][0]["start"] == 1.0
    assert data["segments"][0]["text"] == "Hello world!"


def test_prepare_input_local_vtt(tmp_path):
    src_vtt = tmp_path / "talk.vtt"
    src_vtt.write_text(
        "WEBVTT\n\n"
        "00:00.500 --> 00:02.000\n<i>Intro</i> text\n",
        encoding="utf-8",
    )
    sub_out = tmp_path / "out.json"
    res = subprocess.run(
        [
            sys.executable,
            str(PREPARE_SCRIPT),
            "--source", str(src_vtt),
            "--subtitles-output", str(sub_out),
        ],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, res.stderr
    assert "SUBTITLES_STATUS: RETRIEVED" in res.stdout
    data = json.loads(sub_out.read_text(encoding="utf-8"))
    assert data["segments"] == [{"id": 0, "start": 0.5, "end": 2.0, "text": "Intro text"}]


def test_prepare_input_local_wav(tmp_path):
    src_wav = tmp_path / "audio.wav"
    src_wav.write_bytes(b"RIFF-fake-wav")
    out_wav = tmp_path / "dubbing_original_audio.wav"

    res = subprocess.run(
        [
            sys.executable,
            str(PREPARE_SCRIPT),
            "--source", str(src_wav),
            "--audio-output", str(out_wav),
        ],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, res.stderr
    assert "SUBTITLES_STATUS: NOT_FOUND" in res.stdout
    assert out_wav.read_bytes() == b"RIFF-fake-wav"


def test_generate_preview_html_falls_back_to_dubbing_input_mp4(tmp_path):
    (tmp_path / "dubbing_input.mp4").write_bytes(b"mp4")
    (tmp_path / "dubbing_vi_audio.mp3").write_bytes(b"mp3")
    en_sub = tmp_path / "en.json"
    vi_sub = tmp_path / "vi.json"
    en_sub.write_text(json.dumps({"segments": [{"id": 0, "start": 0, "end": 2, "text": "Hi"}]}), encoding="utf-8")
    vi_sub.write_text(json.dumps({"segments": [{"id": 0, "start": 0, "end": 2, "text": "Xin chào"}]}), encoding="utf-8")
    out_html = tmp_path / "preview_player.html"

    res = subprocess.run(
        [
            sys.executable,
            str(PREVIEW_SCRIPT),
            "--video", "/some/external/path/my_original_video.mp4",
            "--audio", str(tmp_path / "dubbing_vi_audio.mp3"),
            "--en-sub", str(en_sub),
            "--vi-sub", str(vi_sub),
            "--output", str(out_html),
        ],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, res.stderr
    html_text = out_html.read_text(encoding="utf-8")
    assert 'const LOCAL_VIDEO_SRC = "dubbing_input.mp4";' in html_text


def test_workflow_json_files_synced_and_deterministic():
    wf1 = json.loads(WF_MAIN.read_text(encoding="utf-8"))
    wf2 = json.loads(WF_SKILL.read_text(encoding="utf-8"))
    assert wf1 == wf2
    assert "variables" in wf1

    tasks = {t["id"]: t for t in wf1["tasks"]}
    assert tasks["download-source"]["type"] == "tool"
    assert tasks["download-source"]["toolName"] == "run_skill"
    assert "prepare_input" in tasks["download-source"]["prompt"]
    assert tasks["extract-audio"]["type"] == "tool"
    assert tasks["transcribe"]["type"] == "tool"
    assert "--beam-size 1" in tasks["transcribe"]["prompt"]
    assert "--skip-existing" in tasks["transcribe"]["prompt"]
    assert tasks["translate-parallel"]["concurrency_limit"] == 5
