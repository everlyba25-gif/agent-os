---
name: tts
description: "Universal multi-language Text-to-Speech using Edge-TTS. Converts text or files (.txt, .md, .json) into speech in Vietnamese, English, and 300+ voices."
version: 1.1.0
platforms: [linux, macos, windows]
prerequisites:
  commands: [ffmpeg]
metadata:
  agent_os:
    tags: [tts, speech, audio, english, vietnamese, multilingual, dubbing, edge-tts]
---

# Multi-Language TTS — Text-to-Speech Tổng Hợp Đa Ngôn Ngữ

## When to use

Use when you need to convert text or documents to spoken audio:
- Read documents, notes, articles, or books from file (`.txt`, `.md`) to audio (`.mp3` or `.wav`)
- Generate voice narration in English (`en`), Vietnamese (`vi`), Japanese (`ja`), Chinese (`zh`), French (`fr`), etc.
- Synthesize timestamped segments for video dubbing workflows
- Convert direct text snippets to audio

## Prerequisites

```bash
# Edge-TTS & FFmpeg
pip install edge-tts
# macOS: brew install ffmpeg
# Ubuntu: sudo apt install ffmpeg
```

## Actions

### `synthesize` — Chuyển đổi văn bản hoặc file thành giọng nói

Hỗ trợ đọc từ chuỗi text trực tiếp, file văn bản (`.txt`, `.md`), hoặc file JSON (segments). Hỗ trợ cấu hình tự động (auto) qua biến môi trường `TTS_ENGINE`, mô hình Local AI ngoại tuyến đa nền tảng (`piper`), giọng đọc hệ điều hành (`system`), và Cloud AI (`edge`).

```
# 1. Chạy tự động (Mặc định: tự động chọn engine dựa theo cấu hình .env hoặc mô hình có sẵn):
run_skill("tts", "synthesize", "--input temp/document.txt --output temp/audio.mp3 --language vi")

# 2. Chạy với Local AI Model (Piper TTS siêu nhẹ, 100% offline, đa nền tảng Linux/macOS/Windows):
run_skill("tts", "synthesize", "--engine piper --input temp/document.txt --output temp/audio.mp3 --language vi")

# 3. Chạy với Giọng đọc có sẵn của Hệ điều hành (100% offline, siêu nhanh, macOS say / Windows / Linux):
run_skill("tts", "synthesize", "--engine system --input temp/document.txt --output temp/audio.mp3 --language vi")

# 4. Chạy với Microsoft Cloud Neural (Chất lượng cao online, cần internet):
run_skill("tts", "synthesize", "--engine edge --input temp/document.txt --output temp/audio.mp3 --language vi")
```

**Arguments:**
- `--input`, `-i`: Đường dẫn file đầu vào (`.txt`, `.md`, hoặc `.json`).
- `--text`, `-t`: Chuỗi văn bản trực tiếp cần đọc (nếu không dùng file).
- `--output`, `-o` (mặc định: `output.mp3`): Đường dẫn hoặc tên file âm thanh đầu ra (`.mp3` hoặc `.wav`). Tuân thủ quy chuẩn lưu trữ của Agent-OS, file sẽ được tự động lưu vào thư mục của workflow `temp/workflows/workflow_tts-file-reader-workflow/` (hoặc thư mục run tương ứng), tuyệt đối không lưu trực tiếp tại thư mục gốc `temp/`.
- `--language`, `-l` (mặc định: `vi`): Mã ngôn ngữ (`vi`, `en`, `ja`, `zh`, `fr`, `de`, `es`, `ko`, v.v.).
- `--engine` (mặc định: `auto`): Chọn engine tổng hợp giọng nói:
  - `auto`: **Tự động theo cấu hình hệ thống**. Đọc biến `TTS_ENGINE` trong file `.env` (`auto`, `piper`/`local`, `system`, `edge`). Nếu để `auto` hoặc chưa cấu hình, hệ thống tự động ưu tiên Local Piper AI model nếu đã có mô hình cho ngôn ngữ đó (100% offline, không lo lỗi mạng); nếu chưa có sẽ dùng Cloud Neural với fallback linh hoạt.
  - `piper` (hoặc `local`): **Mô hình AI ngoại tuyến cục bộ đa nền tảng (Linux, macOS, Windows)**, chạy siêu nhẹ bằng CPU qua ONNX Runtime, 100% offline.
  - `system` (hoặc `os`, `macos`): **Giọng đọc có sẵn của Hệ điều hành** (100% offline, tốc độ cực nhanh: macOS `say -v Linh`, Windows PowerShell SAPI, Linux `espeak-ng`).
  - `edge` (hoặc `online`): **Microsoft Cloud Neural TTS** (trực tuyến, chất lượng cao, có cơ chế chia chunk 500 ký tự và auto-fallback).
- `--voice`, `-v` (tùy chọn): Tên giọng đọc cụ thể (ví dụ: `vi-VN-HoaiMyNeural` cho Edge, hoặc `vi_VN-25hours_single-low` cho Piper).
- `--gender` (mặc định: `female`): Giới tính giọng đọc (`female` hoặc `male`).
- `--rate` (mặc định: `+0%`): Điều chỉnh tốc độ đọc (ví dụ: `+10%`, `-5%`).
- `--volume` (mặc định: `+0%`): Điều chỉnh âm lượng (ví dụ: `+20%`, `-10%`).
- `--chunk-size`, `--max-chars` (mặc định: `500`): Giới hạn ký tự tối đa cho mỗi đoạn đọc riêng biệt để tăng tốc độ và độ ổn định kết nối.
- `--delay` (mặc định: `0.5`): Thời gian chờ (giây) giữa các đoạn giúp tránh bị giới hạn lưu lượng (rate-limiting) từ server TTS.

### `concat` — Nối các file âm thanh thành một file duy nhất

Hỗ trợ nối danh sách file âm thanh hoặc toàn bộ file trong thư mục:

```
run_skill("tts", "concat", "--inputs temp/chunk_001.wav temp/chunk_002.wav --output temp/full.mp3")
run_skill("tts", "concat", "--input-dir temp/audio_chunks --output temp/full.mp3")
```

### `split_text` — Chia nhỏ file văn bản lớn thành từng đoạn để xử lý song song

Chia file `.txt` / `.md` theo ranh giới đoạn văn/câu, xuất `chunks/chunk_001.txt`, `chunks/manifest.json` và in ra mảng JSON cho node `for_each`:

```
run_skill("tts", "split_text", "--input document.md --output-dir chunks --max-chars 3000 --language vi --mode tts_commands")
```

### `list_voices` — Liệt kê danh sách giọng đọc theo ngôn ngữ

```
run_skill("tts", "list_voices", "--language en")
run_skill("tts", "list_voices", "--language vi")
```

### `test_voice` — Nghe thử nhanh một giọng đọc

```
run_skill("tts", "test_voice", "--language en --output temp/test_en.mp3")
run_skill("tts", "test_voice", "--language vi --voice vi-VN-NamMinhNeural --output temp/test_vi.mp3")
```

## Giọng đọc mặc định tiêu biểu

| Ngôn ngữ | Nữ (Default) | Nam |
|----------|--------------|-----|
| Tiếng Việt (`vi`) | `vi-VN-HoaiMyNeural` | `vi-VN-NamMinhNeural` |
| Tiếng Anh (`en`) | `en-US-JennyNeural` | `en-US-GuyNeural` |
| Tiếng Nhật (`ja`) | `ja-JP-NanamiNeural` | `ja-JP-KeitaNeural` |
| Tiếng Trung (`zh`) | `zh-CN-XiaoxiaoNeural` | `zh-CN-YunxiNeural` |
| Tiếng Pháp (`fr`) | `fr-FR-DeniseNeural` | `fr-FR-HenriNeural` |
| Tiếng Đức (`de`) | `de-DE-KatjaNeural` | `de-DE-ConradNeural` |
| Tiếng Tây Ban Nha (`es`) | `es-ES-ElviraNeural` | `es-ES-AlvaroNeural` |
| Tiếng Hàn (`ko`) | `ko-KR-SunHiNeural` | `ko-KR-InJoonNeural` |
