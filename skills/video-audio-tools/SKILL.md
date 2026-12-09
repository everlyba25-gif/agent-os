---
name: video-audio-tools
description: "FFmpeg-based video/audio manipulation: download YouTube videos, extract, strip, merge audio tracks for video dubbing pipelines."
version: 1.2.0
platforms: [linux, macos]
prerequisites:
  commands: [ffmpeg, ffprobe]
metadata:
  agent_os:
    tags: [video, audio, ffmpeg, dubbing, multimedia, youtube, yt-dlp]
---

# Video Audio Tools

## When to use

Use when you need to manipulate audio tracks in video files:
- **Download video from YouTube or other URLs** (NEW)
- Extract audio from a video file
- Strip (remove) audio from a video, keeping only the video stream
- Merge a new audio track into a video file
- Get media file information (duration, codecs, etc.)

## Prerequisites

Requires `ffmpeg` and `ffprobe` installed on the system.

```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg
```

## Actions

### `download_youtube` — Download video from YouTube URL ⭐ NEW

Downloads a YouTube video (or any yt-dlp supported URL) as MP4.
**Bonus**: Can also fetch existing subtitles to skip Whisper STT (faster pipeline).

```
run_skill("video-audio-tools", "download_youtube", "--url https://youtu.be/xxx --output temp/video.mp4")
```

**Arguments:**
- `--url` (required): YouTube video URL (or playlist URL, shorts, etc.)
- `--output` (optional): Output path (default: `temp/downloaded_video.mp4`)
- `--quality` (optional): Max video height: `480`, `720`, `1080` (default: `720`)
- `--subtitles` (optional flag): Download existing captions as pipeline-ready JSON
- `--subtitles-lang` (optional): Subtitle language code (default: `en`)
- `--subtitles-output` (optional): Path for subtitle JSON (default: `<output>.subtitles.json`)
- `--info-only` (optional flag): Print video info + subtitle availability without downloading

**Tip: Check subtitles first before downloading:**
```
run_skill("video-audio-tools", "download_youtube", "--url https://youtu.be/xxx --info-only")
```
If English subtitles are available, use `--subtitles` to skip Whisper STT entirely!

### `extract_audio` — Extract audio track from video

Extracts audio to WAV (PCM 16-bit, 16kHz mono — optimized for STT input).

```
run_skill("video-audio-tools", "extract_audio", "--input temp/video.mp4 --output temp/audio.wav")
```

**Arguments:**
- `--input` (required): Path to input video file
- `--output` (required): Path for output audio file (.wav)
- `--sample-rate` (optional): Sample rate in Hz (default: 16000)
- `--channels` (optional): Number of audio channels (default: 1 = mono)

### `strip_audio` — Remove audio from video

Creates a copy of the video with no audio track (muted).

```
run_skill("video-audio-tools", "strip_audio", "--input temp/video.mp4 --output temp/video_muted.mp4")
```

**Arguments:**
- `--input` (required): Path to input video file
- `--output` (required): Path for output video file

### `merge_audio` — Merge new audio into video

Replaces the video's audio track with a new audio file. The audio is trimmed or padded to match the video duration.

```
run_skill("video-audio-tools", "merge_audio", "--video temp/video.mp4 --audio temp/new_audio.wav --output temp/final.mp4")
```

**Arguments:**
- `--video` (required): Path to input video file
- `--audio` (required): Path to new audio file
- `--output` (required): Path for output video file

### `media_info` — Get media file information

Returns JSON with duration, video/audio codecs, resolution, etc.

```
run_skill("video-audio-tools", "media_info", "--input temp/video.mp4")
```

### `create_slideshow` — Create video from images and audio track ⭐ NEW

Creates an MP4 video from a single image or an image slideshow matching the exact duration of an audio file.
Handles aspect ratio scaling and padding (letterbox) automatically to prevent image distortion.

```
run_skill("video-audio-tools", "create_slideshow", "--images temp/scene1.jpg,temp/scene2.jpg --audio temp/audio.mp3 --output temp/slideshow.mp4")
```

**Arguments:**
- `--images` (optional if `--image-dir` is provided): One or more image paths, or comma-separated list of image paths
- `--image-dir` (optional): Directory containing image files (`.jpg`, `.png`, `.webp`)
- `--audio` (required): Input audio file path (`.mp3`, `.wav`, `.m4a`, etc.)
- `--output` (optional): Output video path (default: `output_slideshow.mp4` under `./temp/`)
- `--resolution` (optional): Target resolution, e.g. `1280x720` (default) or `720x1280` for portrait shorts/reels
- `--fps` (optional): Frame rate (default: `25`)

### `concat_videos` — Concatenate multiple MP4 clips into one video

Natively joins ordered `.mp4` clips (e.g. `chunks/chunk_001.mp4`, `chunks/chunk_002.mp4`) using FFmpeg concat demuxer with automatic re-encode fallback:

```
run_skill("video-audio-tools", "concat_videos", "--input-dir chunks --pattern \"*.mp4\" --output ./output_video.mp4")
```

**Arguments:**
- `--inputs`, `-i` (optional if `--input-dir` is provided): List of input `.mp4` file paths
- `--input-dir`, `-d` (optional): Directory containing `.mp4` clips
- `--pattern` (optional): Glob pattern (default: `*.mp4`, sorted naturally)
- `--output`, `-o` (optional): Output video file path

### `split_subtitles` — Split large transcript JSON into parallel translation blocks

Splits a transcript JSON (`{"segments": [...]}`) into smaller blocks (`block_001.json`, ...) with preceding context overlap for `for_each` parallel translation:

```
run_skill("video-audio-tools", "split_subtitles", "--input dubbing_transcript_en.json --output-dir sub_blocks --block-size 40 --overlap 3")
```

### `merge_subtitles` — Merge translated subtitle blocks into one transcript JSON

Combines translated block files (`*_vi.json`) in natural order into a unified transcript JSON:

```
run_skill("video-audio-tools", "merge_subtitles", "--input-dir sub_blocks --pattern \"*_vi.json\" --output dubbing_transcript_vi.json")
```

### `split_audio` — Split large audio files into chunks for parallel STT

Splits a long audio file (`.wav`, `.mp3`, `.m4a`) into time-bounded chunks (`audio_chunk_001.wav`, ...) + `manifest.json` and emits JSON commands for `for_each`:

```
run_skill("video-audio-tools", "split_audio", "--input long_audio.wav --output-dir audio_chunks --segment-seconds 300 --mode whisper_commands")
```

### `split_video` — Split large video files into MP4 segments for parallel processing

Splits a long video file (`.mp4`, `.mov`, `.mkv`) into time-bounded MP4 segments (`video_chunk_001.mp4`, ...) + `manifest.json`:

```
run_skill("video-audio-tools", "split_video", "--input long_video.mp4 --output-dir video_chunks --segment-seconds 300 --mode chunks")
```


