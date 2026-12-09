---
name: whisper-stt
description: "Speech-to-Text transcription using faster-whisper. Outputs timestamped segments as JSON and SRT."
version: 1.0.0
platforms: [linux, macos]
prerequisites:
  commands: [ffmpeg]
metadata:
  agent_os:
    tags: [stt, speech, transcription, whisper, audio, subtitles]
---

# Whisper STT — Speech-to-Text Transcription

## When to use

Use when you need to convert audio/video files to text:
- Transcribe narration, speech, or dialogue from audio/video files
- Generate subtitles (SRT format) from audio
- Extract timestamped text segments for translation pipelines
- Part of video dubbing workflows (Step 2: Transcribe)

## Prerequisites

```bash
# Install faster-whisper (CPU-optimized Whisper implementation)
pip install faster-whisper

# ffmpeg is also required for audio processing
brew install ffmpeg  # macOS
```

## Actions

### `transcribe` — Transcribe audio to text with timestamps

Outputs both JSON (for programmatic use) and SRT (for subtitles).

```
run_skill("whisper-stt", "transcribe", "--input temp/audio.wav --output temp/transcript.json --language en")
```

**Arguments:**
- `--input` (required): Path to audio file (.wav, .mp3, .m4a, etc.)
- `--output` (required): Path for output JSON file
- `--language` (optional): Language code (default: auto-detect). Common: `en`, `vi`, `ja`, `zh`
- `--model` (optional): Whisper model size (default: `base`). Options: `tiny`, `base`, `small`, `medium`, `large-v3`
- `--srt` (optional): Also output SRT subtitle file at this path
- `--chunk-seconds` (optional): Auto-split audio longer than this (seconds) for parallel STT (default: `300`, `0` to disable)
- `--workers` (optional): Number of parallel worker threads for chunked STT (default: `2`)
- `--time-offset` (optional): Offset in seconds added to segment timestamps (used by `for_each` chunked workflows)

**Output JSON format:**
```json
{
  "language": "en",
  "duration_seconds": 125.4,
  "segments": [
    {
      "id": 0,
      "start": 0.0,
      "end": 3.52,
      "text": "Welcome to this tutorial on machine learning."
    },
    {
      "id": 1,
      "start": 3.84,
      "end": 7.20,
      "text": "Today we will explore neural networks."
    }
  ]
}
```

## Model Size Guide

| Model | Size | Speed (CPU) | Accuracy | Use case |
|-------|------|-------------|----------|----------|
| `tiny` | 39M | ~32x realtime | Low | Quick tests |
| `base` | 74M | ~16x realtime | Good | **Default — balanced** |
| `small` | 244M | ~6x realtime | Better | Most production use |
| `medium` | 769M | ~2x realtime | High | Complex audio |
| `large-v3` | 1.5G | ~1x realtime | Best | Maximum accuracy |

> For a 5-minute video, `base` model takes ~20s on CPU. `small` takes ~50s. `large-v3` takes ~5 minutes.

## Installation

```bash
# In the project's virtual environment:
pip install faster-whisper

# Verify installation
python -c "from faster_whisper import WhisperModel; print('faster-whisper OK')"
```
