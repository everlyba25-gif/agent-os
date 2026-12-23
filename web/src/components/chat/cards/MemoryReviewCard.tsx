'use client';

import React, { useState } from 'react';
import { Brain, Check, X } from 'lucide-react';
import type { MemoryReviewCardPayload } from './types';

interface Props {
  card: MemoryReviewCardPayload;
  onConfirm?: (memoryId: string) => Promise<void> | void;
  onDecline?: (memoryId: string) => Promise<void> | void;
}

export default function MemoryReviewCard({ card, onConfirm, onDecline }: Props) {
  const [busy, setBusy] = useState<'confirm' | 'decline' | null>(null);
  const done = card.status === 'confirmed' || card.status === 'declined';

  const run = async (kind: 'confirm' | 'decline', fn?: (id: string) => Promise<void> | void) => {
    if (!fn || busy || done) return;
    setBusy(kind);
    try {
      await fn(card.memoryId);
    } finally {
      setBusy(null);
    }
  };

  return (
    <div style={{ border: '1px solid var(--border-color, #e2e8f0)', background: 'var(--panel-bg, #fff)', borderRadius: 12, padding: '12px 14px', display: 'flex', flexDirection: 'column', gap: 8 }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 7 }}>
          <Brain size={15} style={{ color: '#4f46e5' }} />
          <span style={{ fontSize: '0.84rem', fontWeight: 600, color: 'var(--text-primary, #0f172a)' }}>Xác nhận ghi nhớ mới</span>
        </div>
        <span style={{ fontSize: '0.68rem', fontWeight: 600, padding: '2px 7px', borderRadius: 999, background: 'rgba(148,163,184,0.16)', color: 'var(--text-secondary, #64748b)' }}>
          {card.scope === 'team' ? 'Team' : 'This Bot'}
        </span>
      </div>
      <div style={{ fontSize: '0.82rem', color: 'var(--text-primary, #0f172a)' }}>{card.content}</div>
      {card.source && <div style={{ fontSize: '0.72rem', color: 'var(--text-secondary, #64748b)' }}>Nguồn: {card.source}</div>}
      {done ? (
        <div style={{ fontSize: '0.76rem', color: 'var(--text-secondary, #64748b)' }}>
          {card.status === 'confirmed' ? 'Đã xác nhận lưu vào bộ nhớ.' : 'Đã bỏ qua.'}
        </div>
      ) : (
        <div style={{ display: 'flex', gap: 6 }}>
          <button type="button" disabled={busy !== null} onClick={() => void run('confirm', onConfirm)} style={{ display: 'inline-flex', alignItems: 'center', gap: 4, padding: '5px 11px', borderRadius: 8, border: 'none', background: '#4f46e5', color: '#fff', fontSize: '0.76rem', fontWeight: 600, cursor: 'pointer' }}>
            <Check size={12} /> Confirm
          </button>
          <button type="button" disabled={busy !== null} onClick={() => void run('decline', onDecline)} style={{ display: 'inline-flex', alignItems: 'center', gap: 4, padding: '5px 11px', borderRadius: 8, border: '1px solid var(--border-color, #cbd5e1)', background: 'transparent', color: 'var(--text-primary, #0f172a)', fontSize: '0.76rem', fontWeight: 600, cursor: 'pointer' }}>
            <X size={12} /> Decline
          </button>
        </div>
      )}
    </div>
  );
}
