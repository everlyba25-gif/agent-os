'use client';

import React from 'react';
import { Monitor, Hand } from 'lucide-react';
import type { TakeoverPromptCardPayload } from './types';

interface Props {
  card: TakeoverPromptCardPayload;
  onTakeControl: (agentId: string) => void;
}

export default function TakeoverPromptCard({ card, onTakeControl }: Props) {
  const released = card.status === 'released';
  const taken = card.status === 'taken';

  return (
    <div
      style={{
        border: '1px solid rgba(217,119,6,0.4)',
        background: 'var(--panel-bg, #ffffff)',
        borderRadius: 12,
        padding: '12px 14px',
        display: 'flex',
        flexDirection: 'column',
        gap: 8,
      }}
    >
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 10 }}>
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: 8 }}>
          <Monitor size={17} style={{ color: '#d97706', marginTop: 2, flexShrink: 0 }} />
          <div>
            <div style={{ fontSize: '0.86rem', fontWeight: 600, color: 'var(--text-primary, #0f172a)' }}>
              {card.botName || card.agentId} cần bạn tiếp quản màn hình
            </div>
            <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary, #64748b)', marginTop: 2 }}>
              {card.reason}
            </div>
            {card.pageUrl && (
              <div style={{ fontSize: '0.75rem', fontFamily: 'monospace', color: 'var(--text-secondary, #64748b)', marginTop: 3 }}>
                {card.pageUrl}
              </div>
            )}
          </div>
        </div>
        <span
          style={{
            fontSize: '0.7rem',
            fontWeight: 600,
            padding: '2px 8px',
            borderRadius: 999,
            background: released ? 'rgba(34,197,94,0.14)' : taken ? 'rgba(79,70,229,0.14)' : 'rgba(245,158,11,0.15)',
            color: released ? '#15803d' : taken ? '#4338ca' : '#b45309',
            flexShrink: 0,
          }}
        >
          {released ? 'Đã trả quyền' : taken ? 'Đang điều khiển' : 'Cần hỗ trợ'}
        </span>
      </div>

      {!released && (
        <div>
          <button
            type="button"
            onClick={() => onTakeControl(card.agentId)}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: 6,
              padding: '6px 12px',
              borderRadius: 8,
              border: 'none',
              background: '#0f172a',
              color: '#fff',
              fontSize: '0.78rem',
              fontWeight: 600,
              cursor: 'pointer',
            }}
          >
            <Hand size={13} />
            {taken ? 'Mở tab Computer' : 'Take control'}
          </button>
        </div>
      )}
    </div>
  );
}
