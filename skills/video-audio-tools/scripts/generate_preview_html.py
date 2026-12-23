#!/usr/bin/env python3
"""
generate_preview_html.py — Generate a standalone, self-contained preview_player.html
that synchronizes muted original video (YouTube or local MP4) with Vietnamese dubbed audio
and interactive bilingual subtitles.
"""
import argparse
import html
import json
import os
import re
import sys


def extract_youtube_id(url: str) -> str:
    if not url:
        return ""
    m = re.search(r"(?:youtu\.be/|v/|u/\w/|embed/|watch\?v=|&v=)([^#&?]{11})", url)
    return m.group(1) if m else ""


def load_segments(path: str) -> list:
    if not path or not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data.get("segments", []) or []
        if isinstance(data, list):
            return data
    except Exception:
        return []
    return []


def build_bilingual_subtitles(en_path: str, vi_path: str) -> list:
    en_segs = load_segments(en_path)
    vi_segs = load_segments(vi_path)
    en_by_id = {str(s.get("id")): s.get("text", "") for s in en_segs if s.get("id") is not None}

    merged = []
    source = vi_segs if vi_segs else en_segs
    for idx, seg in enumerate(source):
        sid = seg.get("id", idx)
        start = float(seg.get("start", 0) or 0)
        end = float(seg.get("end", start + 3) or (start + 3))
        vi_text = seg.get("text", "") if vi_segs else ""
        en_text = en_by_id.get(str(sid), "")
        if not en_text and idx < len(en_segs):
            en_text = en_segs[idx].get("text", "")
        merged.append({
            "id": sid,
            "start": round(start, 2),
            "end": round(end, 2),
            "en": en_text,
            "vi": vi_text,
        })
    return merged


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Video Dubbing Preview Player</title>
  <style>
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: #0f172a;
      color: #f8fafc;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
    }
    header {
      padding: 14px 24px;
      background: #1e293b;
      border-bottom: 1px solid #334155;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }
    header h1 {
      margin: 0;
      font-size: 1.05rem;
      font-weight: 700;
      color: #f8fafc;
    }
    .meta {
      font-size: 0.8rem;
      color: #94a3b8;
    }
    main {
      flex: 1;
      display: grid;
      grid-template-columns: minmax(0, 1.35fr) minmax(320px, 1fr);
      gap: 20px;
      padding: 20px 24px;
      max-width: 1440px;
      width: 100%;
      margin: 0 auto;
    }
    @media (max-width: 960px) {
      main { grid-template-columns: 1fr; }
    }
    .player-card {
      background: #1e293b;
      border: 1px solid #334155;
      border-radius: 14px;
      padding: 16px;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }
    .video-box {
      position: relative;
      width: 100%;
      aspect-ratio: 16 / 9;
      background: #000;
      border-radius: 10px;
      overflow: hidden;
    }
    .video-box iframe, .video-box video {
      width: 100%;
      height: 100%;
      border: none;
    }
    .controls {
      display: flex;
      flex-direction: column;
      gap: 10px;
      background: #0f172a;
      padding: 12px 14px;
      border-radius: 10px;
      border: 1px solid #334155;
    }
    .controls-row {
      display: flex;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
    }
    button.btn {
      padding: 8px 16px;
      border-radius: 8px;
      border: none;
      background: #4f46e5;
      color: #fff;
      font-weight: 600;
      font-size: 0.85rem;
      cursor: pointer;
    }
    button.btn:hover { background: #4338ca; }
    audio { width: 100%; height: 38px; }
    .sub-panel {
      background: #1e293b;
      border: 1px solid #334155;
      border-radius: 14px;
      display: flex;
      flex-direction: column;
      max-height: 76vh;
      overflow: hidden;
    }
    .sub-header {
      padding: 12px 16px;
      border-bottom: 1px solid #334155;
      font-weight: 700;
      font-size: 0.9rem;
      color: #e2e8f0;
    }
    .sub-list {
      flex: 1;
      overflow-y: auto;
      padding: 10px;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .sub-item {
      padding: 10px 12px;
      border-radius: 8px;
      background: #0f172a;
      border: 1px solid #334155;
      cursor: pointer;
      transition: all 0.15s ease;
    }
    .sub-item:hover { border-color: #6366f1; }
    .sub-item.active {
      border-color: #38bdf8;
      background: rgba(56, 189, 248, 0.12);
    }
    .sub-time {
      font-size: 0.72rem;
      font-family: monospace;
      color: #38bdf8;
      margin-bottom: 4px;
    }
    .sub-vi { font-size: 0.88rem; font-weight: 600; color: #f8fafc; line-height: 1.4; }
    .sub-en { font-size: 0.78rem; color: #94a3b8; margin-top: 3px; line-height: 1.35; }
  </style>
</head>
<body>
  <header>
    <h1>📺 Video Dubbing Preview (Audio Tiếng Việt đồng bộ)</h1>
    <div class="meta">Nguồn: __VIDEO_LABEL__ · Audio: __AUDIO_LABEL__ · __SUB_COUNT__ câu phụ đề</div>
  </header>
  <main>
    <section class="player-card">
      <div class="video-box" id="video-container"></div>
      <div class="controls">
        <div class="controls-row">
          <button class="btn" id="sync-play-btn" type="button">▶ Phát đồng bộ</button>
          <span class="meta" id="sync-status">Điều khiển bằng thanh Audio bên dưới hoặc click vào từng câu phụ đề để tua đồng bộ.</span>
        </div>
        <audio id="dub-audio" controls preload="metadata" src="__AUDIO_SRC__"></audio>
      </div>
    </section>
    <aside class="sub-panel">
      <div class="sub-header">📝 Phụ đề Song ngữ (__SUB_COUNT__ đoạn)</div>
      <div class="sub-list" id="sub-list"></div>
    </aside>
  </main>

  <script>
    const YOUTUBE_ID = __YOUTUBE_ID_JSON__;
    const LOCAL_VIDEO_SRC = __LOCAL_VIDEO_JSON__;
    const SUBTITLES = __SUBTITLES_JSON__;

    const audio = document.getElementById('dub-audio');
    const syncBtn = document.getElementById('sync-play-btn');
    const subList = document.getElementById('sub-list');
    const videoContainer = document.getElementById('video-container');

    let ytPlayer = null;
    let localVideo = null;
    let isSyncing = false;

    function fmt(sec) {
      const m = Math.floor(sec / 60);
      const s = Math.floor(sec % 60);
      return m + ':' + String(s).padStart(2, '0');
    }

    // Render subtitle list
    SUBTITLES.forEach((seg, idx) => {
      const div = document.createElement('div');
      div.className = 'sub-item';
      div.id = 'seg-' + idx;
      div.innerHTML =
        '<div class="sub-time">' + fmt(seg.start) + ' → ' + fmt(seg.end) + '</div>' +
        (seg.vi ? '<div class="sub-vi"></div>' : '') +
        (seg.en ? '<div class="sub-en"></div>' : '');
      if (seg.vi) div.querySelector('.sub-vi').textContent = seg.vi;
      if (seg.en) div.querySelector('.sub-en').textContent = seg.en;
      div.addEventListener('click', () => {
        audio.currentTime = seg.start;
        syncVideoTime(seg.start);
        audio.play().catch(() => {});
      });
      subList.appendChild(div);
    });

    function syncVideoTime(t) {
      if (ytPlayer && typeof ytPlayer.seekTo === 'function') {
        const ytTime = typeof ytPlayer.getCurrentTime === 'function' ? ytPlayer.getCurrentTime() : 0;
        if (Math.abs(ytTime - t) > 0.6) {
          ytPlayer.seekTo(t, true);
        }
      } else if (localVideo) {
        if (Math.abs(localVideo.currentTime - t) > 0.4) {
          localVideo.currentTime = t;
        }
      }
    }

    function playVideo() {
      if (ytPlayer && typeof ytPlayer.playVideo === 'function') ytPlayer.playVideo();
      else if (localVideo) localVideo.play().catch(() => {});
    }

    function pauseVideo() {
      if (ytPlayer && typeof ytPlayer.pauseVideo === 'function') ytPlayer.pauseVideo();
      else if (localVideo) localVideo.pause();
    }

    if (YOUTUBE_ID) {
      const div = document.createElement('div');
      div.id = 'yt-player';
      videoContainer.appendChild(div);
      const tag = document.createElement('script');
      tag.src = 'https://www.youtube.com/iframe_api';
      document.head.appendChild(tag);
      window.onYouTubeIframeAPIReady = function () {
        ytPlayer = new YT.Player('yt-player', {
          videoId: YOUTUBE_ID,
          playerVars: { enablejsapi: 1, mute: 1, rel: 0, modestbranding: 1 },
          events: {
            onReady: function (ev) {
              ev.target.mute();
            },
          },
        });
      };
    } else if (LOCAL_VIDEO_SRC) {
      localVideo = document.createElement('video');
      localVideo.src = LOCAL_VIDEO_SRC;
      localVideo.muted = true;
      localVideo.playsInline = true;
      videoContainer.appendChild(localVideo);
    } else {
      videoContainer.innerHTML = '<div style="display:flex;align-items:center;justify-content:center;height:100%;color:#94a3b8;font-size:0.9rem;">Không có video gốc, chỉ phát audio tiếng Việt</div>';
    }

    syncBtn.addEventListener('click', () => {
      if (audio.paused) {
        audio.play().catch(() => {});
      } else {
        audio.pause();
      }
    });

    audio.addEventListener('play', () => {
      syncBtn.textContent = '⏸ Tạm dừng';
      syncVideoTime(audio.currentTime);
      playVideo();
    });

    audio.addEventListener('pause', () => {
      syncBtn.textContent = '▶ Phát đồng bộ';
      pauseVideo();
    });

    audio.addEventListener('seeked', () => {
      syncVideoTime(audio.currentTime);
    });

    let lastActiveIdx = -1;
    audio.addEventListener('timeupdate', () => {
      const t = audio.currentTime;
      syncVideoTime(t);
      const activeIdx = SUBTITLES.findIndex((s) => t >= s.start && t <= s.end);
      if (activeIdx !== lastActiveIdx) {
        if (lastActiveIdx >= 0) {
          const prevEl = document.getElementById('seg-' + lastActiveIdx);
          if (prevEl) prevEl.classList.remove('active');
        }
        if (activeIdx >= 0) {
          const curEl = document.getElementById('seg-' + activeIdx);
          if (curEl) {
            curEl.classList.add('active');
            curEl.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
          }
        }
        lastActiveIdx = activeIdx;
      }
    });
  </script>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description="Generate standalone preview_player.html")
    parser.add_argument("--video", default="", help="YouTube URL or local video path")
    parser.add_argument("--audio", required=True, help="Vietnamese dubbed audio path")
    parser.add_argument("--en-sub", default="", help="English subtitle JSON path")
    parser.add_argument("--vi-sub", default="", help="Vietnamese subtitle JSON path")
    parser.add_argument("--output", default="preview_player.html", help="Output HTML file path")
    args = parser.parse_args()

    out_dir = os.path.dirname(os.path.abspath(args.output))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    yt_id = extract_youtube_id(args.video)
    if yt_id:
        local_video = ""
    elif args.video:
        candidate = os.path.basename(args.video)
        if os.path.exists(os.path.join(out_dir, candidate)):
            local_video = candidate
        elif os.path.exists(os.path.join(out_dir, "dubbing_input.mp4")):
            local_video = "dubbing_input.mp4"
        else:
            local_video = candidate
    else:
        local_video = "dubbing_input.mp4" if os.path.exists(os.path.join(out_dir, "dubbing_input.mp4")) else ""
    audio_rel = os.path.basename(args.audio)
    subtitles = build_bilingual_subtitles(args.en_sub, args.vi_sub)

    rendered = (
        HTML_TEMPLATE
        .replace("__VIDEO_LABEL__", html.escape(args.video or "N/A"))
        .replace("__AUDIO_LABEL__", html.escape(audio_rel))
        .replace("__SUB_COUNT__", str(len(subtitles)))
        .replace("__AUDIO_SRC__", html.escape(audio_rel))
        .replace("__YOUTUBE_ID_JSON__", json.dumps(yt_id))
        .replace("__LOCAL_VIDEO_JSON__", json.dumps(local_video))
        .replace("__SUBTITLES_JSON__", json.dumps(subtitles, ensure_ascii=False))
    )

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(rendered)

    print(json.dumps({
        "status": "ok",
        "output_html": args.output,
        "audio": audio_rel,
        "youtube_id": yt_id,
        "subtitle_count": len(subtitles),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
