'use client';

import React, { useState } from 'react';
import { ArrowRightLeft } from 'lucide-react';
import type { MoveConversationCardPayload } from './types';

interface Props {
  card: MoveConversationCardPayload;
  onMove?: (card: MoveConversationCardPayload) => Promise<void> | void;
  onCancel?: (card: MoveConversationCardPayload) => void;
}

export default function MoveConversationCard({ card, onMove, onCancel }: Props) {
  const [busy, setBusy] = useState(false);
  const done = card.status === 'moved' || card.status === 'cancelled';

  const handleMove = async () => {
    if (!onMove || busy || done) return;
    setBusy(true);
    try {
      await onMove(card);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div style={{ border: '1px solid var(--border-color, #e2e8f0)', background: 'var(--panel-bg, #fff)', borderRadius: 12, padding: '12px 14px', display: 'flex', flexDirection: 'column', gap: 8 }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
        <ArrowRightLeft size={15} style={{ color: '#4f46e5' }} />
        <span style={{ fontSize: '0.86rem', fontWeight: 600, color: 'var(--text-primary, #0f172a)' }}>
          Chuyển cuộc trò chuyện sang {card.targetCrewName}
        </span>
      </div>
      <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary, #64748b)' }}>
        Toàn bộ lịch sử hội thoại{card.routinesCount ? ` và ${card.routinesCount} routine gắn kèm` : ''} sẽ được chuyển sang.
      </div>
      {done ? (
        <div style={{ fontSize: '0.76rem', color: 'var(--text-secondary, #64748b)' }}>
          {card.status === 'moved' ? 'Đã chuyển cuộc trò chuyện.' : 'Đã hủy.'}
        </div>
      ) : (
        <div style={{ display: 'flex', gap: 6 }}>
          <button type="button" disabled={busy} onClick={() => void handleMove()} style={{ padding: '6px 12px', borderRadius: 8, border: 'none', background: '#4f46e5', color: '#fff', fontSize: '0.76rem', fontWeight: 600, cursor: 'pointer' }}>
            {busy ? 'Đang chuyển…' : 'Move to'}
          </button>
          <button type="button" disabled={busy} onClick={() => onCancel?.(card)} style={{ padding: '6px 12px', borderRadius: 8, border: '1px solid var(--border-color, #cbd5e1)', background: 'transparent', color: 'var(--text-primary, #0f172a)', fontSize: '0.76rem', fontWeight: 600, cursor: 'pointer' }}>
            Cancel
          </button>
        </div>
      )}
    </div>
  );
}
