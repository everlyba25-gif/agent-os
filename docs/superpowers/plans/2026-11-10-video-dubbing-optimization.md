# Video Dubbing Workflow Optimization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Refactor and optimize the "Video Dubbing: Online Preview" workflow into a unified Agent-OS native DAG featuring smart router branching, standardized skill contracts (removing hardcoded path hacks), and OS-independent local Piper ONNX TTS synthesis.

**Architecture:**
- **Skill Layer**: Clean up `skills/video-audio-tools/scripts/extract_audio.py` to be a pure deterministic utility without hardcoded workflow path checks. Unify TTS invocation to the universal `tts` skill (`skills/tts/`) using local Piper ONNX model (`vi_VN-25hours_single-low.onnx`).
- **Workflow Layer**: Restructure `video-dubbing-online.json` into an Agent-OS native DAG containing a `router` node (`check-subtitles`) with `YES`/`NO` branch edges. `YES` routes directly to the translation agent (bypassing audio extraction & Whisper STT), while `NO` routes to audio extraction + Whisper STT.
- **Agent Layer**: Standardize the `translate` agent prompt for natural dubbing cadence and strict JSON segment schema preservation; standardize the `preview` output node for synchronized audio/video playback.

**Tech Stack:** Agent-OS Workflow Engine (DAG, Router, Tools, Agents), Python 3.10+, Piper TTS (ONNX Runtime), yt-dlp, FFmpeg.

## Global Constraints

- Must strictly adhere to Agent-OS architecture: Skills as reusable CLI utilities, Agents for cognitive reasoning, Tools for invocation, and Router Nodes for branching.
- Zero case-by-case code patches or hardcoded temporary paths (e.g., `temp/dubbing_subtitles_en.json`).
- Local TTS must be 100% OS-independent, running via Piper ONNX on CPU without platform-specific dependencies.
- Audio output format for preview must be `.mp3` for fast streaming and compact size.

---

## File Structure

- **Modify:** `skills/video-audio-tools/scripts/extract_audio.py`
  - Responsibility: Pure audio extraction from media file using ffmpeg. Exits 0 on success, exits 1 on failure. No workflow-specific assumptions.
- **Modify:** `skills/video-audio-tools/scripts/download_youtube.py`
  - Responsibility: Downloads video, audio, or subtitles based on flags. Reports standard output indicating whether subtitles or audio fallback was generated. Removes ambiguous wildcard globs (`*.json3`) and supports auto-deriving file prefix from video ID.
- **Inspect/Verify:** `skills/tts/scripts/synthesize.py`
  - Responsibility: Multi-engine TTS script. Handles `--engine piper` with timestamped segments in `synthesize_aligned_segments`, caching Piper ONNX model and generating aligned `.mp3`.
- **Modify:** `skills/video-audio-tools/workflows/video-dubbing-online.json`
  - Responsibility: Declarative Agent-OS DAG workflow definition with `input`, `tool`, `router`, `agent`, and `output` nodes.
- **Create:** `tests/test_video_dubbing_workflow.py`
  - Responsibility: Automated tests for skill contracts, router branching logic, and DAG validity.

---

### Task 1: Sanitize and Standardize `skills/video-audio-tools`

**Files:**
- Modify: `skills/video-audio-tools/scripts/extract_audio.py:27-37`
- Modify: `skills/video-audio-tools/scripts/download_youtube.py:100-125`
- Test: `tests/test_video_audio_tools.py`

**Interfaces:**
- `extract_audio.py`: CLI arguments `--input`, `--output`, `--sample-rate`, `--channels`.
  - Consumes: An existing video/audio input file.
  - Produces: A WAV audio file. Exit code 0 if produced or already exists; Exit code 1 if input missing and output cannot be produced.
- `download_youtube.py`: CLI arguments `--url`, `--output`, `--mode preview`, `--subtitles`, `--subtitles-output`.
  - Produces: Subtitle JSON file or audio fallback file with clear summary messages on STDOUT.

- [x] **Step 1: Write test for `extract_audio.py` behavior without hardcoded paths**

```python
# tests/test_video_audio_tools.py
import subprocess
import sys
import os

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
```

- [x] **Step 2: Run test to observe current behavior and baseline**

Run:
```bash
./venv/bin/pytest tests/test_video_audio_tools.py
```

- [x] **Step 3: Remove hardcoded path hack from `extract_audio.py`**

In `skills/video-audio-tools/scripts/extract_audio.py`, remove:
```python
# Check if subtitle file exists
if os.path.exists("temp/dubbing_subtitles_en.json"):
    print("Warning: Input not found, but subtitles exist. Skipping audio extraction.")
    sys.exit(0)
```
Ensure the script strictly validates inputs and outputs according to standard utility contracts.

- [x] **Step 4: Verify `download_youtube.py` preview mode output messages**

In `skills/video-audio-tools/scripts/download_youtube.py`, ensure that when `--mode preview` finds subtitles, it clearly prints:
`[SUBTITLES_RETRIEVED] True`
and when falling back to audio download:
`[SUBTITLES_RETRIEVED] False`
This provides a deterministic token for the downstream Router node.

- [x] **Step 5: Run tests and ensure all pass**

Run:
```bash
./venv/bin/pytest tests/test_video_audio_tools.py
```

- [x] **Step 6: Commit changes**

```bash
git add skills/video-audio-tools/ tests/test_video_audio_tools.py
git commit -m "refactor(video-audio-tools): remove hardcoded path hacks and standardize utility contracts"
```

---

### Task 2: Validate Local Piper ONNX Engine in `skills/tts` for Segment Dubbing

**Files:**
- Modify/Verify: `skills/tts/scripts/synthesize.py`
- Test: `tests/test_tts_skill.py`

**Interfaces:**
- `skills/tts/scripts/synthesize.py`:
  - CLI: `--input <segments.json> --output <audio.mp3> --language vi --engine piper`
  - Consumes: JSON file with `{"segments": [{"id": 0, "start": 0.0, "end": 2.5, "text": "..."}]}`.
  - Produces: Aligned MP3 file synchronized to segment timings.

- [x] **Step 1: Write test for timestamped segment synthesis with local Piper**

Add to `tests/test_tts_skill.py`:
```python
def test_piper_aligned_segments_synthesis(tmp_path):
    segments_json = tmp_path / "sample_segments.json"
    import json
    data = {
        "language": "vi",
        "segments": [
            {"id": 0, "start": 0.5, "end": 2.5, "text": "Xin chào đây là câu thứ nhất."},
            {"id": 1, "start": 3.0, "end": 5.0, "text": "Và đây là câu thứ hai nối tiếp."}
        ]
    }
    segments_json.write_text(json.dumps(data, ensure_ascii=False))
    out_mp3 = tmp_path / "dubbed_sample.mp3"
    cmd = [
        sys.executable,
        "skills/tts/scripts/synthesize.py",
        "--engine", "piper",
        "--language", "vi",
        "--input", str(segments_json),
        "--output", str(out_mp3)
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    assert result.returncode == 0, f"Synthesis failed: {result.stderr}"
    assert os.path.exists(out_mp3)
    assert os.path.getsize(out_mp3) > 1000
```

- [x] **Step 2: Run test and verify Piper local segment synthesis**

Run:
```bash
./venv/bin/pytest tests/test_tts_skill.py -k test_piper_aligned_segments_synthesis
```

- [x] **Step 3: Ensure PiperVoice cache and silence gap padding are clean**

Verify `synthesize.py` in `skills/tts/scripts/` avoids reloading ONNX models across segments and creates silence gaps accurately.

- [x] **Step 4: Commit changes if any adjustments were made**

```bash
git add skills/tts/ tests/test_tts_skill.py
git commit -m "test(tts): verify local Piper ONNX aligned segment synthesis"
```

---

### Task 3: Restructure `video-dubbing-online.json` with Agent-OS Native DAG Router

**Files:**
- Modify: `skills/video-audio-tools/workflows/video-dubbing-online.json`
- Test: `tests/test_video_dubbing_workflow.py`

**Interfaces:**
- DAG Definition:
  - Nodes:
    1. `input-source` (`input`)
    2. `download-source` (`agent` calling `download_youtube`)
    3. `check-subtitles` (`router` with condition: `Does the download step output show subtitles were successfully retrieved?`)
    4. `extract-audio` (`tool` calling `video-audio-tools extract_audio`)
    5. `transcribe` (`agent` calling `whisper-stt transcribe`)
    6. `translate` (`agent` translating EN segments to VI)
    7. `tts-synthesize` (`tool` calling `tts synthesize --engine piper --language vi`)
    8. `preview` (`output` generating synchronized `preview_player.html`)
  - Edges:
    - `input-source` -> `download-source`
    - `download-source` -> `check-subtitles`
    - `check-subtitles` -> `translate` (label: `YES`)
    - `check-subtitles` -> `extract-audio` (label: `NO`)
    - `extract-audio` -> `transcribe`
    - `transcribe` -> `translate`
    - `translate` -> `tts-synthesize`
    - `tts-synthesize` -> `preview`

- [x] **Step 1: Write test to validate the new DAG schema and edge routing**

```python
# In tests/test_video_dubbing_workflow.py
import json
from src.agents.workflows.validator import validate_workflow_dag

def test_video_dubbing_dag_validation():
    with open("skills/video-audio-tools/workflows/video-dubbing-online.json", "r", encoding="utf-8") as f:
        wf = json.load(f)
    tasks = wf.get("tasks", [])
    edges = wf.get("edges", [])
    valid, err = validate_workflow_dag(tasks, edges)
    assert valid, f"DAG validation failed: {err}"
    
    # Check router node exists
    router_nodes = [t for t in tasks if t.get("type") == "router"]
    assert len(router_nodes) >= 1
    router_id = router_nodes[0]["id"]
    
    # Check edges out of router have YES and NO labels
    out_edges = [e for e in edges if e.get("from") == router_id or e.get("from_node") == router_id]
    labels = {e.get("label", "").upper() for e in out_edges}
    assert "YES" in labels
    assert "NO" in labels
```

- [x] **Step 2: Run test to verify it fails on old workflow**

Run:
```bash
./venv/bin/pytest tests/test_video_audio_tools.py -k test_video_dubbing_dag_validation
```

- [x] **Step 3: Update `skills/video-audio-tools/workflows/video-dubbing-online.json`**

Rewrite `video-dubbing-online.json` to incorporate:
- The `check-subtitles` router node.
- The `YES` branch straight to `translate`.
- The `NO` branch through `extract-audio` and `transcribe`.
- Modernized `translate` agent prompt requesting concise, spoken-cadence Vietnamese translations preserving JSON structure.
- Calling `tts` with `--engine piper` and `--output {{job_prefix|dubbing}}_vi_audio.mp3`.
- Robust `preview` node generating `preview_player.html` using YouTube IFrame API bidirectional sync.

- [x] **Step 4: Re-run DAG validation test**

Run:
```bash
./venv/bin/pytest tests/test_video_audio_tools.py -k test_video_dubbing_dag_validation
```

- [x] **Step 5: Commit changes**

```bash
git add skills/video-audio-tools/workflows/video-dubbing-online.json tests/test_video_audio_tools.py
git commit -m "feat(workflow): restructure video-dubbing-online with Agent-OS router node and Piper TTS"
```

---

### Task 4: End-to-End Verification with Test Video

**Files:**
- Test target: `https://youtu.be/rXFV1ivDe6c`
- Test script: `tests/test_video_dubbing_e2e.py`

- [x] **Step 1: Write integration test testing the complete execution path**

Create `tests/test_video_dubbing_e2e.py` to trigger DAG execution on a mock/sample run or verify node steps sequentially in an isolated run folder.

- [x] **Step 2: Run verification against the IBM video URL**

Execute the workflow with `input_source = https://youtu.be/rXFV1ivDe6c`:
1. Verify `download-source` fetches subtitles without downloading full video.
2. Verify `check-subtitles` router outputs `YES: Subtitles found`.
3. Verify `extract-audio` and `transcribe` are marked `SKIPPED`.
4. Verify `translate` produces valid `dubbing_transcript_vi.json`.
5. Verify `tts-synthesize` generates `dubbing_vi_audio.mp3` via local Piper ONNX in under 30 seconds.
6. Verify `preview_player.html` is generated and loads the synchronized player.

- [x] **Step 3: Run full pytest suite for workflow & tools**

Run:
```bash
./venv/bin/pytest tests/test_video_audio_tools.py tests/test_tts_skill.py
```

- [x] **Step 4: Final commit and cleanup**

```bash
git add tests/
git commit -m "test(video-dubbing): add end-to-end verification for optimized dubbing workflow"
```

