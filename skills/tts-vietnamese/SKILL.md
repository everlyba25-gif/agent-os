---
name: tts-vietnamese
description: "Text-to-Speech tiếng Việt using Edge-TTS. Generates audio from timestamped text segments with timing alignment."
version: 1.0.0
platforms: [linux, macos, windows]
metadata:
  agent_os:
    tags: [tts, speech, vietnamese, audio, dubbing, edge-tts]
---

# TTS Vietnamese — Text-to-Speech Tiếng Việt

## When to use

Use when you need to convert Vietnamese text to speech:
- Generate Vietnamese narration audio from translated transcript
- Create dubbed audio tracks for video dubbing pipelines
- Synthesize speech with timing alignment to original segments
- Part of video dubbing workflows (Step 4: TTS Generate)

## Prerequisites

```bash
# Install edge-tts (Microsoft Edge TTS — free, high quality)
pip install edge-tts
```

## Actions

### `synthesize` — Generate speech from timestamped segments

Takes a JSON file with timestamped text segments and produces a single WAV audio file
with proper timing alignment (silence padding between segments).

```
run_skill("tts-vietnamese", "synthesize", "--input temp/transcript_vi.json --output temp/vi_audio.wav")
```

**Arguments:**
- `--input` (required): Path to JSON file with segments (same format as whisper-stt output)
- `--output` (required): Path for output audio file (.wav or .mp3)
- `--voice` (optional): Edge-TTS voice name (default: `vi-VN-HoaiMyNeural`)
- `--rate` (optional): Speech rate adjustment, e.g. `+10%`, `-5%` (default: `+0%`)
- `--volume` (optional): Volume adjustment, e.g. `+20%` (default: `+0%`)

**Input JSON format (same as whisper-stt output):**
```json
{
  "segments": [
    {"id": 0, "start": 0.0, "end": 3.52, "text": "Chào mừng bạn đến với bài hướng dẫn về machine learning."},
    {"id": 1, "start": 3.84, "end": 7.20, "text": "Hôm nay chúng ta sẽ khám phá mạng neural."}
  ]
}
```

### `list_voices` — List available Vietnamese voices

```
run_skill("tts-vietnamese", "list_voices", "")
```

### `test_voice` — Generate a short test audio to preview a voice

```
run_skill("tts-vietnamese", "test_voice", "--voice vi-VN-HoaiMyNeural --text \"Xin chào\" --output temp/test.mp3")
```

## Available Vietnamese Voices

| Voice | Gender | Style |
|-------|--------|-------|
| `vi-VN-HoaiMyNeural` | Female | Natural, warm — **recommended** |
| `vi-VN-NamMinhNeural` | Male | Clear, professional |

## Timing Strategy

When synthesizing segments with timestamps, the skill:

1. Generates TTS audio for each segment independently
2. Measures the actual duration of each TTS segment
3. If TTS segment is **longer** than the original timing window:
   - Increases speech rate proportionally (up to 1.3x)
   - If still too long, trims to fit
4. If TTS segment is **shorter** than the original timing window:
   - Pads with silence to maintain alignment
5. Inserts silence gaps between segments to match original timing
6. Concatenates all segments into a single audio file

## Installation

```bash
# In the project's virtual environment:
pip install edge-tts

# Verify
python -c "import edge_tts; print('edge-tts OK')"
```
