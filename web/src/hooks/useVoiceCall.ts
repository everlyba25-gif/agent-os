import { useState, useRef, useCallback, useEffect } from 'react';
import { apiClient } from '../lib/api-client';

export interface VoiceReceipt {
  call_id: string;
  session_id: string;
  agent_id: string;
  duration_seconds: number;
  summary: string;
  confirmed_decisions: string[];
  action_items: Array<{ task: string; assignee: string }>;
}

export type CallStatus = 'idle' | 'connecting' | 'active' | 'computing' | 'ended';
export type VoiceMode = 'auto' | 'offline' | 'realtime';

const DUMMY_OFFER_SDP =
  'v=0\r\no=- 0 0 IN IP4 127.0.0.1\r\ns=-\r\nt=0 0\r\nm=audio 9 UDP/TLS/RTP/SAVPF 111\r\nc=IN IP4 127.0.0.1\r\na=sendrecv\r\n';

const RTC_ICE_SERVERS: RTCIceServer[] = [
  { urls: 'stun:stun.l.google.com:19302' },
  { urls: 'stun:stun1.l.google.com:19302' },
];

interface SpeechRecognitionInstance {
  continuous: boolean;
  interimResults: boolean;
  lang: string;
  onresult: ((event: { resultIndex: number; results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  start: () => void;
  stop: () => void;
}

function createOfflineRecognizer(onTranscript: (transcript: string) => void): SpeechRecognitionInstance | null {
  const win = window as unknown as {
    SpeechRecognition?: new () => SpeechRecognitionInstance;
    webkitSpeechRecognition?: new () => SpeechRecognitionInstance;
  };
  const SpeechRecognition = win.SpeechRecognition || win.webkitSpeechRecognition;
  if (!SpeechRecognition) return null;

  const recognizer = new SpeechRecognition();
  recognizer.continuous = true;
  recognizer.interimResults = false;
  recognizer.lang = 'vi-VN';

  recognizer.onresult = (event) => {
    const transcript = event.results[event.resultIndex]?.[0]?.transcript;
    if (transcript && transcript.trim()) {
      onTranscript(transcript.trim());
    }
  };

  recognizer.onerror = (e) => {
    if (e.error !== 'no-speech') {
      console.warn('[OfflineVoice] Speech recognition warning:', e.error);
    }
  };

  recognizer.start();
  return recognizer;
}

async function setupRealtimeConnection(
  stream: MediaStream,
  remoteSdp: string | undefined,
  onAiCaption: (text: string) => void,
  onUserTranscript: (text: string) => void
): Promise<{
  pc: RTCPeerConnection;
  audioEl: HTMLAudioElement;
  dc: RTCDataChannel;
}> {
  const pc = new RTCPeerConnection({ iceServers: RTC_ICE_SERVERS });
  stream.getTracks().forEach((track) => pc.addTrack(track, stream));

  const audioEl = new Audio();
  audioEl.autoplay = true;
  pc.ontrack = (event) => {
    if (event.streams?.[0]) {
      audioEl.srcObject = event.streams[0];
    }
  };

  const dc = pc.createDataChannel('voice-events');
  dc.onmessage = (e) => {
    try {
      const data = JSON.parse(e.data) as { type?: string; text?: string };
      if (data.type === 'caption' && data.text) {
        onAiCaption(data.text);
      } else if (data.type === 'user_transcript' && data.text) {
        onUserTranscript(data.text);
      }
    } catch {
      onAiCaption(String(e.data));
    }
  };

  if (remoteSdp) {
    await pc.setRemoteDescription(new RTCSessionDescription({ type: 'answer', sdp: remoteSdp }));
  }

  return { pc, audioEl, dc };
}

export function useVoiceCall(onCallSaved?: () => void) {
  const [status, setStatus] = useState<CallStatus>('idle');
  const [callId, setCallId] = useState<string | null>(null);
  const [agentId, setAgentId] = useState<string>('emp_developer');
  const [voiceMode, setVoiceMode] = useState<VoiceMode>('offline');
  const [activeEngine, setActiveEngine] = useState<'realtime' | 'offline'>('offline');
  const [isMuted, setIsMuted] = useState(false);
  const [isSpeakerMuted, setIsSpeakerMuted] = useState(false);
  const [userCaption, setUserCaption] = useState<string>('');
  const [aiCaption, setAiCaption] = useState<string>('');
  const [computeNote, setComputeNote] = useState<string>('');
  const [error, setError] = useState<string | null>(null);
  const [duration, setDuration] = useState<number>(0);
  const [receipt, setReceipt] = useState<VoiceReceipt | null>(null);

  const pcRef = useRef<RTCPeerConnection | null>(null);
  const localStreamRef = useRef<MediaStream | null>(null);
  const audioElementRef = useRef<HTMLAudioElement | null>(null);
  const dataChannelRef = useRef<RTCDataChannel | null>(null);
  const recognitionRef = useRef<SpeechRecognitionInstance | null>(null);
  const transcriptLinesRef = useRef<string[]>([]);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const cleanupMedia = useCallback(() => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {
        // Ignore stop errors if recognizer already halted
      }
      recognitionRef.current = null;
    }
    if (typeof window !== 'undefined' && window.speechSynthesis) {
      window.speechSynthesis.cancel();
    }
    if (localStreamRef.current) {
      localStreamRef.current.getTracks().forEach((track) => track.stop());
      localStreamRef.current = null;
    }
    if (dataChannelRef.current) {
      dataChannelRef.current.close();
      dataChannelRef.current = null;
    }
    if (pcRef.current) {
      pcRef.current.close();
      pcRef.current = null;
    }
    if (audioElementRef.current) {
      audioElementRef.current.pause();
      audioElementRef.current.srcObject = null;
    }
  }, []);

  const speakTextOffline = useCallback(
    (text: string) => {
      if (typeof window === 'undefined' || isSpeakerMuted) return;

      if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.lang = 'vi-VN';
        utterance.rate = 1.05;
        utterance.pitch = 1.0;
        window.speechSynthesis.speak(utterance);
      } else {
        const audio = new Audio(`/api/voice/tts/stream?text=${encodeURIComponent(text.slice(0, 200))}`);
        audio.play().catch(() => {});
      }
    },
    [isSpeakerMuted]
  );

  const handleOfflineTurn = useCallback(
    async (spokenText: string, currentCallId: string, currentSessionId: string, currentAgentId: string) => {
      if (!spokenText.trim()) return;

      setUserCaption(spokenText);
      transcriptLinesRef.current.push(`User: ${spokenText}`);
      setStatus('computing');
      setComputeNote('Đang suy luận & tra cứu hệ thống...');

      try {
        const data = await apiClient.post<{ response_text?: string }>('/api/voice/offline/turn', {
          call_id: currentCallId,
          session_id: currentSessionId,
          agent_id: currentAgentId,
          text: spokenText,
        });

        const aiResponse = data.response_text || 'Đã tiếp nhận yêu cầu.';
        setAiCaption(aiResponse);
        transcriptLinesRef.current.push(`AI: ${aiResponse}`);
        speakTextOffline(aiResponse);
      } catch (err: unknown) {
        const msg = err instanceof Error ? err.message : 'Lỗi mạng';
        setAiCaption(`Lỗi xử lý: ${msg}`);
      } finally {
        setStatus('active');
        setComputeNote('');
      }
    },
    [speakTextOffline]
  );

  const startCall = useCallback(
    async (sessionId: string, targetAgentId: string = 'emp_developer', modeOverride?: VoiceMode) => {
      cleanupMedia();
      setError(null);
      setReceipt(null);
      setUserCaption('');
      setAiCaption('');
      setComputeNote('');
      setDuration(0);
      setAgentId(targetAgentId);
      setStatus('connecting');
      transcriptLinesRef.current = [];

      const activeVoiceMode = modeOverride || voiceMode;

      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          audio: {
            echoCancellation: true,
            noiseSuppression: true,
            autoGainControl: true,
          },
        });
        localStreamRef.current = stream;

        const callData = await apiClient.post<{ id: string; sdp?: string }>('/api/voice/calls/begin', {
          session_id: sessionId,
          agent_id: targetAgentId,
          sdp: DUMMY_OFFER_SDP,
        });

        const newCallId = callData.id;
        setCallId(newCallId);
        await apiClient.post(`/api/voice/calls/${newCallId}/activate`);

        if (activeVoiceMode === 'offline') {
          setActiveEngine('offline');
          recognitionRef.current = createOfflineRecognizer((transcript) => {
            handleOfflineTurn(transcript, newCallId, sessionId, targetAgentId);
          });

          const greeting = `Xin chào! Tôi là ${targetAgentId}. Tôi đang lắng nghe bạn qua chế độ Offline.`;
          setAiCaption(greeting);
          speakTextOffline(greeting);
        } else {
          setActiveEngine('realtime');
          const { pc, audioEl, dc } = await setupRealtimeConnection(
            stream,
            callData.sdp,
            (text) => {
              setAiCaption(text);
              transcriptLinesRef.current.push(`AI: ${text}`);
            },
            (text) => {
              setUserCaption(text);
              transcriptLinesRef.current.push(`User: ${text}`);
            }
          );
          pcRef.current = pc;
          audioElementRef.current = audioEl;
          dataChannelRef.current = dc;
        }

        setStatus('active');

        const startTime = Date.now();
        timerRef.current = setInterval(() => {
          setDuration(Math.floor((Date.now() - startTime) / 1000));
        }, 1000);
      } catch (err: unknown) {
        cleanupMedia();
        setStatus('idle');
        if (err instanceof Error && err.name === 'NotAllowedError') {
          setError('Không thể truy cập Microphone. Vui lòng cấp quyền micro trên trình duyệt của bạn.');
        } else {
          const msg = err instanceof Error ? err.message : 'Không thể thiết lập cuộc gọi thoại.';
          setError(msg);
        }
      }
    },
    [cleanupMedia, voiceMode, speakTextOffline, handleOfflineTurn]
  );

  const endCall = useCallback(async () => {
    if (!callId) {
      cleanupMedia();
      setStatus('idle');
      return;
    }

    setStatus('ended');
    const finalTranscript = transcriptLinesRef.current.join('\n');
    cleanupMedia();

    try {
      const data = await apiClient.post<{ receipt?: VoiceReceipt }>(`/api/voice/calls/${callId}/end`, {
        transcript: finalTranscript,
      });
      if (data?.receipt) {
        setReceipt(data.receipt);
      }
      if (onCallSaved) {
        onCallSaved();
      }
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : 'Cuộc gọi kết thúc nhưng chưa lưu được biên bản.';
      setError(msg);
    }
  }, [callId, cleanupMedia, onCallSaved]);

  const toggleMuteMic = useCallback(() => {
    if (localStreamRef.current) {
      localStreamRef.current.getAudioTracks().forEach((track) => {
        track.enabled = !track.enabled;
      });
      setIsMuted((prev) => !prev);
    }
  }, []);

  const toggleMuteSpeaker = useCallback(() => {
    if (audioElementRef.current) {
      audioElementRef.current.muted = !audioElementRef.current.muted;
    }
    if (typeof window !== 'undefined' && window.speechSynthesis) {
      window.speechSynthesis.cancel();
    }
    setIsSpeakerMuted((prev) => !prev);
  }, []);

  const resetCall = useCallback(() => {
    cleanupMedia();
    setStatus('idle');
    setCallId(null);
    setReceipt(null);
    setError(null);
  }, [cleanupMedia]);

  useEffect(() => {
    return () => {
      cleanupMedia();
    };
  }, [cleanupMedia]);

  return {
    status,
    callId,
    agentId,
    voiceMode,
    activeEngine,
    setVoiceMode,
    isMuted,
    isSpeakerMuted,
    userCaption,
    aiCaption,
    computeNote,
    error,
    duration,
    receipt,
    startCall,
    endCall,
    toggleMuteMic,
    toggleMuteSpeaker,
    resetCall,
  };
}
