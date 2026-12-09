import React from 'react';
import { CallStatus, VoiceReceipt } from '../hooks/useVoiceCall';

interface CallViewModalProps {
  isOpen: boolean;
  status: CallStatus;
  agentId: string;
  duration: number;
  isMuted: boolean;
  isSpeakerMuted: boolean;
  userCaption: string;
  aiCaption: string;
  computeNote: string;
  receipt: VoiceReceipt | null;
  error: string | null;
  voiceMode?: 'auto' | 'offline' | 'realtime';
  activeEngine?: 'realtime' | 'offline';
  onSelectVoiceMode?: (mode: 'auto' | 'offline' | 'realtime') => void;
  onEndCall: () => void;
  onToggleMuteMic: () => void;
  onToggleMuteSpeaker: () => void;
  onClose: () => void;
}

export const CallViewModal: React.FC<CallViewModalProps> = ({
  isOpen,
  status,
  agentId,
  duration,
  isMuted,
  isSpeakerMuted,
  userCaption,
  aiCaption,
  computeNote,
  receipt,
  error,
  voiceMode = 'auto',
  activeEngine = 'realtime',
  onSelectVoiceMode,
  onEndCall,
  onToggleMuteMic,
  onToggleMuteSpeaker,
  onClose,
}) => {
  if (!isOpen) return null;

  const formatTime = (secs: number) => {
    const m = Math.floor(secs / 60);
    const s = secs % 60;
    return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
  };

  const getStatusLabel = () => {
    switch (status) {
      case 'connecting':
        return activeEngine === 'offline'
          ? 'Đang khởi tạo Offline Voice Engine (Whisper)...'
          : 'Đang thiết lập kết nối WebRTC...';
      case 'computing':
        return '🤖 Đang tính toán & tra cứu hệ thống...';
      case 'active':
        return activeEngine === 'offline'
          ? 'Đàm thoại Offline (Local STT & TTS)'
          : 'Đang đàm thoại hai chiều trực tiếp';
      case 'ended':
        return 'Cuộc gọi đã kết thúc';
      default:
        return 'Sẵn sàng';
    }
  };

  return (
    <div
      style={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        backgroundColor: 'rgba(0, 0, 0, 0.75)',
        backdropFilter: 'blur(8px)',
        zIndex: 9999,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '20px',
      }}
    >
      <div
        style={{
          width: '100%',
          maxWidth: '560px',
          background: 'linear-gradient(145deg, #161b22, #0d1117)',
          border: '1px solid rgba(255, 255, 255, 0.12)',
          borderRadius: '16px',
          boxShadow: '0 20px 40px rgba(0, 0, 0, 0.6)',
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
          color: '#e6edf3',
        }}
      >
        {/* Header */}
        <div
          style={{
            padding: '16px 20px',
            borderBottom: '1px solid rgba(255, 255, 255, 0.08)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span
              style={{
                display: 'inline-block',
                width: '10px',
                height: '10px',
                borderRadius: '50%',
                backgroundColor: status === 'active' ? '#238636' : status === 'computing' ? '#a371f7' : '#f85149',
                boxShadow: status === 'active' ? '0 0 8px #238636' : 'none',
              }}
            />
            <span style={{ fontWeight: 600, fontSize: '0.95rem' }}>
              Realtime Voice Call: <strong style={{ color: '#58a6ff' }}>{agentId}</strong>
            </span>
          </div>

          <div
            style={{
              padding: '4px 10px',
              borderRadius: '12px',
              backgroundColor: 'rgba(255, 255, 255, 0.06)',
              fontSize: '0.85rem',
              fontFamily: 'monospace',
              color: '#8b949e',
            }}
          >
            {formatTime(duration)}
          </div>
        </div>

        {/* Body */}
        <div style={{ padding: '24px 20px', display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
          {error && (
            <div
              style={{
                width: '100%',
                padding: '12px 16px',
                marginBottom: '16px',
                borderRadius: '8px',
                backgroundColor: 'rgba(248, 81, 73, 0.15)',
                border: '1px solid rgba(248, 81, 73, 0.4)',
                color: '#f85149',
                fontSize: '0.88rem',
              }}
            >
              ⚠️ {error}
            </div>
          )}

          {/* Voice Receipt View (When Call Ended) */}
          {receipt ? (
            <div style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  color: '#3fb950',
                  fontWeight: 600,
                  fontSize: '1rem',
                }}
              >
                <span>✅</span> Biên bản cuộc gọi thoại (Voice Receipt)
              </div>

              <div
                style={{
                  padding: '14px',
                  borderRadius: '10px',
                  backgroundColor: 'rgba(255, 255, 255, 0.04)',
                  border: '1px solid rgba(255, 255, 255, 0.08)',
                  fontSize: '0.9rem',
                  lineHeight: '1.5',
                  color: '#c9d1d9',
                }}
              >
                <div style={{ fontWeight: 600, color: '#58a6ff', marginBottom: '4px' }}>Tóm tắt cuộc họp:</div>
                {receipt.summary}
              </div>

              {receipt.confirmed_decisions && receipt.confirmed_decisions.length > 0 && (
                <div
                  style={{
                    padding: '12px',
                    borderRadius: '10px',
                    backgroundColor: 'rgba(56, 139, 253, 0.08)',
                    border: '1px solid rgba(56, 139, 253, 0.2)',
                  }}
                >
                  <div style={{ fontWeight: 600, color: '#58a6ff', fontSize: '0.88rem', marginBottom: '6px' }}>
                    Quyết định đã thống nhất:
                  </div>
                  <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '0.85rem', color: '#e6edf3' }}>
                    {receipt.confirmed_decisions.map((dec, idx) => (
                      <li key={idx} style={{ marginBottom: '4px' }}>
                        {dec}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {receipt.action_items && receipt.action_items.length > 0 && (
                <div
                  style={{
                    padding: '12px',
                    borderRadius: '10px',
                    backgroundColor: 'rgba(163, 113, 247, 0.08)',
                    border: '1px solid rgba(163, 113, 247, 0.2)',
                  }}
                >
                  <div style={{ fontWeight: 600, color: '#a371f7', fontSize: '0.88rem', marginBottom: '6px' }}>
                    Nhiệm vụ cần làm tiếp theo:
                  </div>
                  <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '0.85rem', color: '#e6edf3' }}>
                    {receipt.action_items.map((act, idx) => (
                      <li key={idx} style={{ marginBottom: '4px' }}>
                        {act.task} <span style={{ color: '#8b949e' }}>({act.assignee})</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              <button
                type="button"
                onClick={onClose}
                style={{
                  marginTop: '8px',
                  width: '100%',
                  padding: '10px 16px',
                  borderRadius: '8px',
                  backgroundColor: '#238636',
                  color: '#ffffff',
                  fontWeight: 600,
                  fontSize: '0.9rem',
                  border: 'none',
                  cursor: 'pointer',
                  transition: 'background-color 0.2s',
                }}
              >
                Đóng & Quay lại Chat
              </button>
            </div>
          ) : (
            /* Active Call Visualization */
            <>
              {/* Engine Mode Selector & Indicator */}
              <div
                style={{
                  width: '100%',
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  gap: '8px',
                  marginBottom: '12px',
                }}
              >
                {/* Engine Mode Tabs */}
                {onSelectVoiceMode && status !== 'ended' && (
                  <div
                    style={{
                      display: 'flex',
                      background: 'rgba(255, 255, 255, 0.05)',
                      padding: '3px',
                      borderRadius: '20px',
                      border: '1px solid rgba(255, 255, 255, 0.08)',
                      gap: '4px',
                    }}
                  >
                    <button
                      type="button"
                      onClick={() => onSelectVoiceMode('auto')}
                      style={{
                        padding: '4px 12px',
                        borderRadius: '16px',
                        border: 'none',
                        fontSize: '0.78rem',
                        fontWeight: 500,
                        cursor: 'pointer',
                        backgroundColor: voiceMode === 'auto' ? '#1f6feb' : 'transparent',
                        color: voiceMode === 'auto' ? '#ffffff' : '#8b949e',
                        transition: 'all 0.2s',
                      }}
                    >
                      ⚡ Auto
                    </button>
                    <button
                      type="button"
                      onClick={() => onSelectVoiceMode('offline')}
                      style={{
                        padding: '4px 12px',
                        borderRadius: '16px',
                        border: 'none',
                        fontSize: '0.78rem',
                        fontWeight: 500,
                        cursor: 'pointer',
                        backgroundColor: voiceMode === 'offline' ? '#8957e5' : 'transparent',
                        color: voiceMode === 'offline' ? '#ffffff' : '#8b949e',
                        transition: 'all 0.2s',
                      }}
                    >
                      💻 Offline Whisper
                    </button>
                    <button
                      type="button"
                      onClick={() => onSelectVoiceMode('realtime')}
                      style={{
                        padding: '4px 12px',
                        borderRadius: '16px',
                        border: 'none',
                        fontSize: '0.78rem',
                        fontWeight: 500,
                        cursor: 'pointer',
                        backgroundColor: voiceMode === 'realtime' ? '#238636' : 'transparent',
                        color: voiceMode === 'realtime' ? '#ffffff' : '#8b949e',
                        transition: 'all 0.2s',
                      }}
                    >
                      ☁️ Cloud Realtime
                    </button>
                  </div>
                )}

                {/* Active Engine Badge */}
                <div
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    padding: '3px 10px',
                    borderRadius: '12px',
                    fontSize: '0.75rem',
                    backgroundColor:
                      activeEngine === 'offline' ? 'rgba(137, 87, 229, 0.15)' : 'rgba(35, 134, 54, 0.15)',
                    border: `1px solid ${
                      activeEngine === 'offline' ? 'rgba(137, 87, 229, 0.3)' : 'rgba(35, 134, 54, 0.3)'
                    }`,
                    color: activeEngine === 'offline' ? '#d2a8ff' : '#7ee787',
                  }}
                >
                  <span>{activeEngine === 'offline' ? '💻' : '☁️'}</span>
                  <span>
                    {activeEngine === 'offline'
                      ? 'Local Engine: faster-whisper + Ollama / Local Speech (Offline)'
                      : 'Cloud Engine: OpenAI Realtime WebRTC'}
                  </span>
                </div>
              </div>

              {/* Mascot Pulse Circle */}
              <div
                style={{
                  position: 'relative',
                  width: '120px',
                  height: '120px',
                  borderRadius: '50%',
                  background:
                    status === 'active'
                      ? 'radial-gradient(circle, #238636 0%, #161b22 80%)'
                      : status === 'computing'
                      ? 'radial-gradient(circle, #a371f7 0%, #161b22 80%)'
                      : 'radial-gradient(circle, #388bfd 0%, #161b22 80%)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  margin: '16px 0 24px 0',
                  boxShadow:
                    status === 'active'
                      ? '0 0 30px rgba(35, 134, 54, 0.4)'
                      : status === 'computing'
                      ? '0 0 30px rgba(163, 113, 247, 0.4)'
                      : 'none',
                  transition: 'all 0.3s ease',
                }}
              >
                <span style={{ fontSize: '3rem' }}>{status === 'computing' ? '⚡' : '🎙️'}</span>
              </div>

              {/* Status Banner */}
              <div
                style={{
                  fontSize: '0.92rem',
                  fontWeight: 500,
                  color: status === 'computing' ? '#a371f7' : '#8b949e',
                  marginBottom: '16px',
                  textAlign: 'center',
                }}
              >
                {getStatusLabel()}
                {computeNote && <div style={{ fontSize: '0.82rem', color: '#c9d1d9', marginTop: '4px' }}>{computeNote}</div>}
              </div>

              {/* Live Captions Area */}
              <div
                style={{
                  width: '100%',
                  minHeight: '80px',
                  maxHeight: '120px',
                  overflowY: 'auto',
                  padding: '12px 14px',
                  borderRadius: '8px',
                  backgroundColor: 'rgba(0, 0, 0, 0.25)',
                  border: '1px solid rgba(255, 255, 255, 0.06)',
                  fontSize: '0.85rem',
                  color: '#e6edf3',
                  marginBottom: '20px',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '6px',
                }}
              >
                {userCaption && (
                  <div>
                    <strong style={{ color: '#58a6ff' }}>Bạn:</strong> {userCaption}
                  </div>
                )}
                {aiCaption ? (
                  <div>
                    <strong style={{ color: '#3fb950' }}>{agentId}:</strong> {aiCaption}
                  </div>
                ) : (
                  !userCaption && <span style={{ color: '#6e7681', fontStyle: 'italic' }}>Đang lắng nghe âm thanh từ microphone...</span>
                )}
              </div>

              {/* Controls Bar */}
              <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                {/* Mute Mic */}
                <button
                  type="button"
                  onClick={onToggleMuteMic}
                  title={isMuted ? 'Bật Microphone' : 'Tắt Microphone'}
                  style={{
                    width: '46px',
                    height: '46px',
                    borderRadius: '50%',
                    backgroundColor: isMuted ? '#da3633' : 'rgba(255, 255, 255, 0.08)',
                    color: '#ffffff',
                    border: '1px solid rgba(255, 255, 255, 0.12)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    cursor: 'pointer',
                    fontSize: '1.1rem',
                  }}
                >
                  {isMuted ? '🔇' : '🎤'}
                </button>

                {/* Mute Speaker */}
                <button
                  type="button"
                  onClick={onToggleMuteSpeaker}
                  title={isSpeakerMuted ? 'Bật Loa' : 'Tắt Loa'}
                  style={{
                    width: '46px',
                    height: '46px',
                    borderRadius: '50%',
                    backgroundColor: isSpeakerMuted ? '#da3633' : 'rgba(255, 255, 255, 0.08)',
                    color: '#ffffff',
                    border: '1px solid rgba(255, 255, 255, 0.12)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    cursor: 'pointer',
                    fontSize: '1.1rem',
                  }}
                >
                  {isSpeakerMuted ? '🔈' : '🔊'}
                </button>

                {/* End Call Button */}
                <button
                  type="button"
                  onClick={status === 'ended' ? onClose : onEndCall}
                  title="Kết thúc cuộc gọi"
                  style={{
                    width: '56px',
                    height: '56px',
                    borderRadius: '50%',
                    backgroundColor: '#da3633',
                    color: '#ffffff',
                    border: 'none',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    cursor: 'pointer',
                    fontSize: '1.3rem',
                    boxShadow: '0 4px 14px rgba(218, 54, 51, 0.5)',
                  }}
                >
                  📞
                </button>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
