'use client';

import React, { useMemo } from 'react';
import { Send, Clock, X, Zap, TerminalSquare } from 'lucide-react';

export interface QueuedMessage {
  id: string;
  content: string;
  createdAt: number;
}

export interface SlashCommandItem {
  command: string;
  label: string;
  description: string;
}

export const DEFAULT_SLASH_COMMANDS: SlashCommandItem[] = [
  { command: '/goal', label: 'New Goal', description: 'Tạo mục tiêu mới cho đội ngũ' },
  { command: '/routine', label: 'New Routine', description: 'Lên lịch công việc tự chạy bằng ngôn ngữ tự nhiên' },
  { command: '/skill', label: 'Skill', description: 'Tạo hoặc chỉnh sửa kỹ năng ngay trong chat' },
  { command: '/approve-mode', label: 'Approval Mode', description: 'Đổi chế độ phê duyệt Manual / Auto' },
  { command: '/move', label: 'Move Conversation', description: 'Chuyển hội thoại sang Crew/Bot khác' },
];

interface UnifiedComposerProps {
  value: string;
  onChange: (value: string) => void;
  onSend: () => void;
  onQueue?: (content: string) => void;
  isRunning?: boolean;
  queuedMessages?: QueuedMessage[];
  onSendNow?: (id: string) => void;
  onRemoveQueued?: (id: string) => void;
  placeholder?: string;
  slashCommands?: SlashCommandItem[];
}

export default function UnifiedComposer({
  value,
  onChange,
  onSend,
  onQueue,
  isRunning = false,
  queuedMessages = [],
  onSendNow,
  onRemoveQueued,
  placeholder = 'Nhập yêu cầu… Gõ @ để chọn Bot hoặc / để gọi lệnh',
  slashCommands = DEFAULT_SLASH_COMMANDS,
}: UnifiedComposerProps) {
  const matchingSlash = useMemo(() => {
    const trimmed = value.trimStart();
    if (!trimmed.startsWith('/') || trimmed.includes(' ')) return [];
    const q = trimmed.toLowerCase();
    return slashCommands.filter((c) => c.command.toLowerCase().startsWith(q));
  }, [value, slashCommands]);

  const handleSubmit = () => {
    const trimmed = value.trim();
    if (!trimmed) return;
    if (isRunning && onQueue) {
      onQueue(trimmed);
      onChange('');
      return;
    }
    onSend();
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 6, width: '100%' }}>
      {queuedMessages.length > 0 && (
        <div
          style={{
            display: 'flex',
            flexDirection: 'column',
            gap: 4,
            padding: '6px 8px',
            borderRadius: 10,
            border: '1px solid var(--border-color, #e2e8f0)',
            background: 'var(--bg-color, #f8fafc)',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: 5, fontSize: '0.72rem', fontWeight: 600, color: 'var(--text-secondary, #64748b)' }}>
            <Clock size={12} />
            <span>Queued ({queuedMessages.length}) — sẽ gửi vào bước kế tiếp</span>
          </div>
          {queuedMessages.map((qm) => (
            <div
              key={qm.id}
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                gap: 8,
                padding: '4px 8px',
                borderRadius: 6,
                background: 'var(--panel-bg, #ffffff)',
                border: '1px solid var(--border-color, #e2e8f0)',
                fontSize: '0.78rem',
              }}
            >
              <span style={{ color: 'var(--text-primary, #0f172a)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                {qm.content}
              </span>
              <div style={{ display: 'flex', alignItems: 'center', gap: 4, flexShrink: 0 }}>
                {onSendNow && (
                  <button
                    type="button"
                    onClick={() => onSendNow(qm.id)}
                    style={{
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: 3,
                      padding: '2px 7px',
                      borderRadius: 6,
                      border: '1px solid var(--border-color, #cbd5e1)',
                      background: 'transparent',
                      color: '#4f46e5',
                      fontSize: '0.7rem',
                      fontWeight: 600,
                      cursor: 'pointer',
                    }}
                  >
                    <Zap size={11} /> Send now
                  </button>
                )}
                {onRemoveQueued && (
                  <button
                    type="button"
                    aria-label="Remove queued message"
                    onClick={() => onRemoveQueued(qm.id)}
                    style={{
                      display: 'inline-flex',
                      alignItems: 'center',
                      padding: 2,
                      border: 'none',
                      background: 'transparent',
                      color: 'var(--text-secondary, #64748b)',
                      cursor: 'pointer',
                    }}
                  >
                    <X size={13} />
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {matchingSlash.length > 0 && (
        <div
          style={{
            border: '1px solid var(--border-color, #e2e8f0)',
            background: 'var(--panel-bg, #ffffff)',
            borderRadius: 10,
            padding: 4,
            display: 'flex',
            flexDirection: 'column',
            gap: 2,
          }}
        >
          {matchingSlash.map((item) => (
            <button
              key={item.command}
              type="button"
              onClick={() => onChange(`${item.command} `)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 8,
                padding: '6px 8px',
                borderRadius: 6,
                border: 'none',
                background: 'transparent',
                textAlign: 'left',
                cursor: 'pointer',
                fontSize: '0.78rem',
              }}
            >
              <TerminalSquare size={13} style={{ color: '#4f46e5', flexShrink: 0 }} />
              <span style={{ fontFamily: 'monospace', fontWeight: 600, color: 'var(--text-primary, #0f172a)' }}>
                {item.command}
              </span>
              <span style={{ color: 'var(--text-secondary, #64748b)' }}>{item.description}</span>
            </button>
          ))}
        </div>
      )}

      <div
        style={{
          display: 'flex',
          alignItems: 'flex-end',
          gap: 8,
          border: '1px solid var(--border-color, #e2e8f0)',
          background: 'var(--panel-bg, #ffffff)',
          borderRadius: 12,
          padding: '8px 10px',
        }}
      >
        <textarea
          rows={1}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault();
              handleSubmit();
            }
          }}
          placeholder={placeholder}
          style={{
            flex: 1,
            resize: 'none',
            border: 'none',
            outline: 'none',
            background: 'transparent',
            color: 'var(--text-primary, #0f172a)',
            fontSize: '0.86rem',
            lineHeight: 1.45,
          }}
        />
        <button
          type="button"
          disabled={!value.trim()}
          onClick={handleSubmit}
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: 5,
            padding: '6px 12px',
            borderRadius: 8,
            border: 'none',
            background: isRunning ? '#0f172a' : '#4f46e5',
            color: '#fff',
            fontSize: '0.78rem',
            fontWeight: 600,
            cursor: value.trim() ? 'pointer' : 'not-allowed',
            opacity: value.trim() ? 1 : 0.5,
            flexShrink: 0,
          }}
        >
          {isRunning ? <Clock size={13} /> : <Send size={13} />}
          <span>{isRunning ? 'Queue' : 'Gửi'}</span>
        </button>
      </div>
    </div>
  );
}
