"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";

export interface SubtitleSegment {
  id?: string | number;
  start: number;
  end: number;
  original?: string;
  translated?: string;
}

export interface DubbingPreviewProps {
  /** YouTube URL or path/URL to a local video file (mp4/webm). */
  videoUrl?: string;
  /** URL to the Vietnamese-dubbed audio track (e.g. /temp/.../video1_vi_audio.mp3). */
  audioUrl?: string;
  /** API base used to resolve relative temp/ paths (e.g. http://localhost:8050). */
  apiBase?: string;
  /** Workflow ID to auto-fetch runtime dubbing info if paths are missing. */
  workflowId?: string;
  /** Optional specific run ID to fetch historical run artifacts */
  runId?: string;
  /** Optional title shown in the header. */
  title?: string;
  /** Optional standalone preview HTML URL. */
  previewHtmlUrl?: string;
  /** Optional list of subtitle segments. */
  subtitles?: SubtitleSegment[];
  /** Callback when video source URL is resolved */
  onVideoResolved?: (url: string) => void;
  /** Callback when standalone preview HTML URL is resolved */
  onPreviewHtmlResolved?: (url: string) => void;
}

function parseYouTubeId(url?: string): string | null {
  if (!url) return null;
  const regExp =
    /^.*(youtu\.be\/|v\/|u\/\w\/|embed\/|watch\?v=|\&v=)([^#\&\?]*).*/;
  const match = url.match(regExp);
  return match && match[2].length === 11 ? match[2] : null;
}

function isYouTube(url?: string): boolean {
  return !!url && /youtube\.com|youtu\.be/i.test(url);
}

function resolveUrl(url?: string, apiBase?: string): string {
  if (!url) return "";
  if (/^https?:\/\//i.test(url)) return url;
  const base = (apiBase || "").replace(/\/$/, "");
  const cleanPath = url.replace(/^\//, "");
  return base ? `${base}/${cleanPath}` : `/${cleanPath}`;
}

function formatTime(seconds: number): string {
  if (isNaN(seconds) || seconds < 0) return "0:00";
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  return `${mins}:${secs.toString().padStart(2, "0")}`;
}

/**
 * DubbingPreview — Professional synchronised video & audio dubbing player.
 *
 * Plays original video (muted) while seamlessly syncing the Vietnamese audio track.
 * Video and Controls are strictly decoupled (controls never overlay/block the video).
 */
export default function DubbingPreview({
  videoUrl: propVideoUrl,
  audioUrl: propAudioUrl,
  apiBase = "",
  workflowId = "video-dubbing-online",
  runId,
  title = "Preview Video Lồng Tiếng Việt",
  previewHtmlUrl: propPreviewHtmlUrl,
  subtitles: propSubtitles,
  onVideoResolved,
  onPreviewHtmlResolved,
}: DubbingPreviewProps) {
  // Dynamic state loaded from backend if not provided
  const [effectiveVideoUrl, setEffectiveVideoUrl] = useState(propVideoUrl || "");
  const [effectiveAudioUrl, setEffectiveAudioUrl] = useState(propAudioUrl || "");
  const [effectivePreviewHtml, setEffectivePreviewHtml] = useState(propPreviewHtmlUrl || "");
  const [subtitles, setSubtitles] = useState<SubtitleSegment[]>(propSubtitles || []);
  const [loadingInfo, setLoadingInfo] = useState(false);

  useEffect(() => {
    if (propVideoUrl && !propVideoUrl.includes("{{")) {
      onVideoResolved?.(propVideoUrl);
    }
  }, [propVideoUrl, onVideoResolved]);

  // Auto-fetch fresh runtime info from backend when workflowId is available
  useEffect(() => {
    if (!workflowId) return;

    let isMounted = true;
    const fetchDubbingInfo = async () => {
      try {
        setLoadingInfo(true);
        const base = apiBase ? apiBase.replace(/\/$/, "") : "";
        const url = `${base}/api/workflows/${workflowId}/dubbing-info${runId ? `?run_id=${encodeURIComponent(runId)}` : ""}`;
        const res = await fetch(url);
        if (!res.ok) {
          // Fallback if endpoint not reached: resolve video if provided
          if (propVideoUrl && !propVideoUrl.includes("{{")) {
            onVideoResolved?.(propVideoUrl);
          }
          return;
        }
        const data = await res.json();
        if (!isMounted || data.status !== "success") return;

        if (data.videoUrl && (!propVideoUrl || propVideoUrl.includes("{{"))) {
          setEffectiveVideoUrl(data.videoUrl);
          onVideoResolved?.(data.videoUrl);
        } else if (propVideoUrl) {
          setEffectiveVideoUrl(propVideoUrl);
          onVideoResolved?.(propVideoUrl);
        }

        if (data.audioUrl) {
          setEffectiveAudioUrl(data.audioUrl);
        }

        if (data.previewHtmlUrl) {
          setEffectivePreviewHtml(data.previewHtmlUrl);
          onPreviewHtmlResolved?.(data.previewHtmlUrl);
        }

        if (Array.isArray(data.subtitles) && data.subtitles.length > 0) {
          setSubtitles(data.subtitles);
        }
      } catch (err) {
        console.warn("Could not auto-fetch dubbing info:", err);
      } finally {
        if (isMounted) setLoadingInfo(false);
      }
    };

    fetchDubbingInfo();
    return () => {
      isMounted = false;
    };
  }, [workflowId, runId, apiBase, propVideoUrl, onVideoResolved, onPreviewHtmlResolved]);

  const ytId = useMemo(() => parseYouTubeId(effectiveVideoUrl), [effectiveVideoUrl]);
  const youTube = useMemo(() => isYouTube(effectiveVideoUrl), [effectiveVideoUrl]);
  const fullAudioSrc = useMemo(() => resolveUrl(effectiveAudioUrl, apiBase), [effectiveAudioUrl, apiBase]);

  const audioRef = useRef<HTMLAudioElement>(null);
  const localVideoRef = useRef<HTMLVideoElement>(null);
  const ytPlayerRef = useRef<any>(null);
  const activeSubRef = useRef<HTMLDivElement>(null);

  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [volume, setVolume] = useState(1.0);
  const [syncStatus, setSyncStatus] = useState("Sẵn sàng");
  const [audioError, setAudioError] = useState(false);
  const [showSubtitles, setShowSubtitles] = useState(false);

  // YouTube IFrame API lifecycle
  useEffect(() => {
    if (!youTube || !ytId) return;

    let player: any = null;
    let loadCheck: any = null;
    let syncCheck: any = null;

    const initPlayer = () => {
      const YT = (window as any).YT;
      if (!YT || !YT.Player) return;
      clearInterval(loadCheck);

      player = new YT.Player("dubbing-yt-player", {
        height: "100%",
        width: "100%",
        videoId: ytId,
        playerVars: {
          playsinline: 1,
          controls: 0,
          mute: 1,
          rel: 0,
          modestbranding: 1,
          disablekb: 1,
        },
        events: {
          onReady: (event: any) => {
            try {
              event.target.mute();
              event.target.setVolume(0);
            } catch (e) {}
            const d = player.getDuration?.() ?? 0;
            if (d > 0) setDuration(d);
          },
          onStateChange: (event: any) => {
            try {
              event.target.mute();
              event.target.setVolume(0);
            } catch (e) {}
            const audio = audioRef.current;
            if (!audio) return;
            const YTPlaying = 1;
            if (event.data === YTPlaying) {
              setIsPlaying(true);
              const ytCurTime = player.getCurrentTime();
              audio.currentTime = ytCurTime;
              const dur = player.getDuration?.() ?? 0;
              if (dur > 0) setDuration(dur);
              audio.play().catch(() => {});
              setSyncStatus("Đang đồng bộ...");
            } else if (event.data === 2 || event.data === 0) {
              setIsPlaying(false);
              audio.pause();
            } else if (event.data === 3) {
              audio.pause();
              setSyncStatus("Đang tải đệm...");
            }
          },
        },
      });
      ytPlayerRef.current = player;
    };

    if (!(window as any).YT) {
      const tag = document.createElement("script");
      tag.src = "https://www.youtube.com/iframe_api";
      const first = document.getElementsByTagName("script")[0];
      first.parentNode?.insertBefore(tag, first);
      loadCheck = setInterval(initPlayer, 200);
    } else {
      initPlayer();
    }

    syncCheck = setInterval(() => {
      const p = ytPlayerRef.current;
      const audio = audioRef.current;
      if (!p || !p.getCurrentTime || !audio) return;
      const ytTime = p.getCurrentTime();
      const diff = Math.abs(ytTime - audio.currentTime);
      setCurrentTime(ytTime);

      const d = p.getDuration?.() ?? 0;
      if (d > 0 && d !== duration) setDuration(d);

      if (diff > 0.4 && !audio.paused) {
        audio.currentTime = ytTime;
        setSyncStatus("Đang chỉnh nhịp...");
      } else if (isPlaying) {
        setSyncStatus("Đồng bộ tốt");
      }
    }, 500);

    return () => {
      clearInterval(syncCheck);
      if (loadCheck) clearInterval(loadCheck);
      if (player && player.destroy) player.destroy();
      ytPlayerRef.current = null;
    };
  }, [youTube, ytId]);

  // Local file sync
  useEffect(() => {
    if (youTube || !localVideoRef.current) return;
    const video = localVideoRef.current;
    const onTime = () => {
      setCurrentTime(video.currentTime);
      const audio = audioRef.current;
      if (!audio) return;
      const diff = Math.abs(video.currentTime - audio.currentTime);
      if (diff > 0.4 && !audio.paused) {
        audio.currentTime = video.currentTime;
        setSyncStatus("Đang chỉnh nhịp...");
      } else if (isPlaying) {
        setSyncStatus("Đồng bộ tốt");
      }
    };
    const onMeta = () => setDuration(video.duration || 0);
    video.addEventListener("timeupdate", onTime);
    video.addEventListener("loadedmetadata", onMeta);
    return () => {
      video.removeEventListener("timeupdate", onTime);
      video.removeEventListener("loadedmetadata", onMeta);
    };
  }, [youTube]);

  // Active subtitle index calculation & auto-scroll
  const activeSubIndex = useMemo(() => {
    if (!subtitles || subtitles.length === 0) return -1;
    return subtitles.findIndex(
      (s) => currentTime >= s.start && currentTime <= s.end
    );
  }, [subtitles, currentTime]);

  useEffect(() => {
    if (activeSubRef.current) {
      activeSubRef.current.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  }, [activeSubIndex]);

  // Master seek
  function seekAll(t: number) {
    const clamped = Math.max(0, Math.min(t, duration || t));
    setCurrentTime(clamped);
    if (youTube) {
      ytPlayerRef.current?.seekTo?.(clamped, true);
    } else if (localVideoRef.current) {
      localVideoRef.current.currentTime = clamped;
    }
    if (audioRef.current) audioRef.current.currentTime = clamped;
  }

  function handleJump(offset: number) {
    seekAll(currentTime + offset);
  }

  function resync() {
    const base = youTube
      ? ytPlayerRef.current?.getCurrentTime?.() ?? 0
      : localVideoRef.current?.currentTime ?? 0;
    if (audioRef.current) audioRef.current.currentTime = base;
    setCurrentTime(base);
    setSyncStatus("Đã đồng bộ lại");
  }

  function handleTogglePlay() {
    if (isPlaying) {
      if (youTube) ytPlayerRef.current?.pauseVideo?.();
      else localVideoRef.current?.pause();
      audioRef.current?.pause();
      setIsPlaying(false);
    } else {
      if (youTube) ytPlayerRef.current?.playVideo?.();
      else {
        const v = localVideoRef.current;
        if (v) {
          v.currentTime = audioRef.current?.currentTime ?? 0;
          v.play().catch(() => {});
        }
      }
      audioRef.current?.play().catch(() => {});
      setIsPlaying(true);
    }
  }

  function handleVolumeChange(v: number) {
    setVolume(v);
    if (audioRef.current) audioRef.current.volume = v;
  }

  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        gap: "10px",
        width: "100%",
        maxHeight: "calc(94vh - 80px)",
        overflow: "hidden",
      }}
    >
      {/* Main Video + Subtitles Container */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: subtitles.length > 0 && showSubtitles ? "1fr 320px" : "1fr",
          gap: "12px",
          alignItems: "stretch",
          overflow: "hidden",
          flex: 1,
          minHeight: 0,
        }}
      >
        {/* Left / Main Column: Video + Single-Row Transport Bar */}
        <div
          style={{
            display: "flex",
            flexDirection: "column",
            gap: "8px",
            width: "100%",
            overflow: "hidden",
            justifyContent: "center",
          }}
        >
          {/* Unobstructed 16:9 Video Container */}
          <div
            style={{
              width: "100%",
              maxHeight: "calc(94vh - 142px)",
              aspectRatio: "16/9",
              background: "#000",
              borderRadius: "8px",
              overflow: "hidden",
              boxShadow: "0 6px 20px rgba(0,0,0,0.35)",
              position: "relative",
              margin: "0 auto",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
            }}
          >
            {youTube && ytId ? (
              <div id="dubbing-yt-player" style={{ width: "100%", height: "100%" }} />
            ) : effectiveVideoUrl && !youTube ? (
              <video
                ref={localVideoRef}
                src={resolveUrl(effectiveVideoUrl, apiBase)}
                muted
                playsInline
                controls={false}
                style={{ width: "100%", height: "100%", objectFit: "contain" }}
              />
            ) : (
              <div
                style={{
                  width: "100%",
                  height: "100%",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  color: "#888",
                  fontSize: "0.95rem",
                }}
              >
                {loadingInfo ? "Đang chuẩn bị video..." : "Chưa có nguồn video"}
              </div>
            )}
          </div>

          {/* Hidden Audio Player driving the dubbed sound track */}
          {fullAudioSrc && (
            <audio
              ref={audioRef}
              src={fullAudioSrc}
              preload="auto"
              onError={() => setAudioError(true)}
              onCanPlay={() => setAudioError(false)}
            />
          )}

          {/* Audio Error Alert if file not reachable */}
          {audioError && (
            <div
              style={{
                padding: "6px 12px",
                background: "rgba(239, 68, 68, 0.1)",
                border: "1px solid #ef4444",
                borderRadius: "6px",
                color: "#ef4444",
                fontSize: "0.8rem",
                display: "flex",
                alignItems: "center",
                gap: "6px",
              }}
            >
              ⚠️ Không tìm thấy file âm thanh thuyết minh tại: <code>{effectiveAudioUrl || "chưa xác định"}</code>
            </div>
          )}

          {/* Single-Row Transport Control Bar */}
          <div
            style={{
              padding: "7px 12px",
              background: "rgba(0, 0, 0, 0.04)",
              borderRadius: "8px",
              border: "1px solid var(--border-color)",
              display: "flex",
              alignItems: "center",
              gap: "8px",
              boxSizing: "border-box",
            }}
          >
            {/* Play / Pause Button */}
            <button
              onClick={handleTogglePlay}
              style={{
                width: "30px",
                height: "30px",
                minWidth: "30px",
                borderRadius: "50%",
                border: "none",
                background: "var(--accent-color, #6366f1)",
                color: "#fff",
                fontSize: "0.9rem",
                cursor: "pointer",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                boxShadow: "0 2px 6px rgba(99,102,241,0.3)",
              }}
              title={isPlaying ? "Tạm dừng" : "Phát"}
            >
              {isPlaying ? "⏸" : "▶"}
            </button>

            {/* Jump -10s */}
            <button
              onClick={() => handleJump(-10)}
              style={{
                padding: "3px 7px",
                borderRadius: "5px",
                border: "1px solid var(--border-color)",
                background: "rgba(0,0,0,0.03)",
                color: "var(--text-primary)",
                cursor: "pointer",
                fontSize: "0.76rem",
                fontWeight: 600,
                lineHeight: "1.2",
              }}
              title="Lùi 10 giây"
            >
              -10
            </button>

            {/* Jump +10s */}
            <button
              onClick={() => handleJump(10)}
              style={{
                padding: "3px 7px",
                borderRadius: "5px",
                border: "1px solid var(--border-color)",
                background: "rgba(0,0,0,0.03)",
                color: "var(--text-primary)",
                cursor: "pointer",
                fontSize: "0.76rem",
                fontWeight: 600,
                lineHeight: "1.2",
              }}
              title="Tiến 10 giây"
            >
              +10
            </button>

            {/* Resync Button (Icon only) */}
            <button
              onClick={resync}
              style={{
                padding: "3px 7px",
                borderRadius: "5px",
                border: "1px solid var(--border-color)",
                background: "rgba(0,0,0,0.03)",
                color: "var(--text-primary)",
                cursor: "pointer",
                fontSize: "0.82rem",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                lineHeight: "1.2",
              }}
              title="Đồng bộ lại audio và video"
            >
              🔄
            </button>

            {/* Current Time Display */}
            <span
              style={{
                fontFamily: "monospace",
                fontSize: "0.8rem",
                color: "var(--text-secondary)",
                minWidth: "38px",
                textAlign: "right",
                marginLeft: "2px",
              }}
            >
              {formatTime(currentTime)}
            </span>

            {/* Scrubber Progress Slider */}
            <input
              type="range"
              min={0}
              max={duration || 100}
              step={0.1}
              value={Math.min(currentTime, duration || currentTime)}
              onChange={(e) => seekAll(parseFloat(e.target.value))}
              style={{
                flex: 1,
                height: "5px",
                accentColor: "var(--accent-color, #6366f1)",
                cursor: "pointer",
              }}
              title="Tua video & audio"
            />

            {/* Duration Display */}
            <span
              style={{
                fontFamily: "monospace",
                fontSize: "0.8rem",
                color: "var(--text-secondary)",
                minWidth: "38px",
                textAlign: "left",
              }}
            >
              {formatTime(duration)}
            </span>

            {/* Subtitle Toggle Icon (if subtitles available) */}
            {subtitles.length > 0 && (
              <button
                onClick={() => setShowSubtitles(!showSubtitles)}
                style={{
                  padding: "3px 7px",
                  borderRadius: "5px",
                  border: "1px solid var(--border-color)",
                  background: showSubtitles ? "rgba(99,102,241,0.15)" : "transparent",
                  color: showSubtitles ? "var(--accent-color, #6366f1)" : "var(--text-secondary)",
                  cursor: "pointer",
                  fontSize: "0.76rem",
                  fontWeight: 600,
                  display: "flex",
                  alignItems: "center",
                  gap: "3px",
                }}
                title={showSubtitles ? "Ẩn phụ đề" : `Hiện phụ đề (${subtitles.length} câu)`}
              >
                💬
              </button>
            )}
          </div>
        </div>

        {/* Right Column: Optional Subtitles Timeline (if toggled) */}
        {subtitles.length > 0 && showSubtitles && (
          <div
            style={{
              display: "flex",
              flexDirection: "column",
              background: "rgba(0, 0, 0, 0.03)",
              border: "1px solid var(--border-color)",
              borderRadius: "8px",
              maxHeight: "calc(94vh - 100px)",
              overflow: "hidden",
            }}
          >
            <div
              style={{
                padding: "8px 12px",
                borderBottom: "1px solid var(--border-color)",
                fontWeight: 600,
                fontSize: "0.82rem",
                color: "var(--text-primary)",
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                background: "rgba(0,0,0,0.02)",
              }}
            >
              <span>Phụ Đề Song Ngữ</span>
              <span style={{ fontSize: "0.72rem", color: "var(--text-secondary)" }}>
                {activeSubIndex >= 0 ? `${activeSubIndex + 1}/${subtitles.length}` : `${subtitles.length} câu`}
              </span>
            </div>

            <div style={{ flex: 1, overflowY: "auto", padding: "6px", display: "flex", flexDirection: "column", gap: "5px" }}>
              {subtitles.map((sub, idx) => {
                const isActive = idx === activeSubIndex;
                return (
                  <div
                    key={sub.id || idx}
                    ref={isActive ? activeSubRef : null}
                    onClick={() => seekAll(sub.start)}
                    style={{
                      padding: "6px 10px",
                      borderRadius: "5px",
                      cursor: "pointer",
                      transition: "all 0.15s ease",
                      background: isActive ? "rgba(99,102,241,0.18)" : "transparent",
                      borderLeft: isActive ? "3px solid var(--accent-color, #6366f1)" : "3px solid transparent",
                    }}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.7rem", color: isActive ? "var(--accent-color, #6366f1)" : "var(--text-secondary)", marginBottom: "2px", fontFamily: "monospace" }}>
                      <span>{formatTime(sub.start)} - {formatTime(sub.end)}</span>
                      {isActive && <span style={{ fontWeight: 600 }}>ĐANG ĐỌC</span>}
                    </div>
                    {sub.translated && (
                      <div style={{ fontSize: "0.82rem", fontWeight: isActive ? 600 : 500, color: "var(--text-primary)", lineHeight: "1.35" }}>
                        {sub.translated}
                      </div>
                    )}
                    {sub.original && (
                      <div style={{ fontSize: "0.74rem", color: "var(--text-secondary)", marginTop: "2px", lineHeight: "1.25" }}>
                        {sub.original}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
