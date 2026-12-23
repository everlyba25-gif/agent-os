'use client';

import React, { useState } from 'react';
import { SlidersHorizontal, ArrowRight } from 'lucide-react';
import type { BotConfigDiffCardPayload } from './types';

interface Props {
  card: BotConfigDiffCardPayload;
  onApply: (changeId: string) => Promise<void> | void;
  onCancel: (changeId: string) => Promise<void> | void;
}

export default function BotConfigDiffCard({ card, onApply, onCancel }: Props) {
  const [busy, setBusy] = useState<'apply' | 'cancel' | null>(null);
  const done = card.status === 'applied' || card.status === 'cancelled';

  const handle = async (action: 'apply' | 'cancel') => {
    if (busy || done) return;
    setBusy(action);
    try {
      if (action === 'apply') await onApply(card.changeId);
      else await onCancel(card.changeId);
    } finally {
      setBusy(null);
    }
  };

  return (
    <div
      style={{
        border: `1px solid ${card.loosensSafety ? 'rgba(217,119,6,0.45)' : 'var(--border-color, #e2e8f0)'}`,
        background: 'var(--panel-bg, #ffffff)',
        borderRadius: 12,
        padding: '12px 14px',
        display: 'flex',
        flexDirection: 'column',
        gap: 10,
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <SlidersHorizontal size={16} style={{ color: card.loosensSafety ? '#d97706' : '#4f46e5' }} />
          <span style={{ fontSize: '0.86rem', fontWeight: 600, color: 'var(--text-primary, #0f172a)' }}>
            {card.title}
          </span>
        </div>
        {card.loosensSafety && (
          <span
            style={{
              fontSize: '0.7rem',
              fontWeight: 600,
              padding: '2px 8px',
              borderRadius: 999,
              background: 'rgba(245,158,11,0.15)',
              color: '#b45309',
            }}
          >
            Nới lỏng an toàn
          </span>
        )}
      </div>

      {card.summary && (
        <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary, #64748b)' }}>{card.summary}</div>
      )}

      <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
        {card.rows.map((row) => (
          <div
            key={row.field}
            style={{
              display: 'grid',
              gridTemplateColumns: '120px 1fr auto 1fr',
              alignItems: 'center',
              gap: 8,
              padding: '6px 8px',
              borderRadius: 8,
              background: 'var(--bg-color, #f8fafc)',
              fontSize: '0.78rem',
            }}
          >
            <span style={{ fontWeight: 600, color: 'var(--text-secondary, #64748b)' }}>{row.field}</span>
            <span style={{ color: '#dc2626', fontFamily: 'monospace' }}>{row.before}</span>
            <ArrowRight size={13} style={{ color: 'var(--text-secondary, #94a3b8)' }} />
            <span style={{ color: '#16a34a', fontFamily: 'monospace', fontWeight: 600 }}>{row.after}</span>
          </div>
        ))}
      </div>

      {done ? (
        <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary, #64748b)' }}>
          {card.status === 'applied' ? 'Đã áp dụng thay đổi.' : 'Đã hủy thay đổi.'}
        </div>
      ) : (
        <div style={{ display: 'flex', gap: 8 }}>
          <button
            type="button"
            disabled={busy !== null}
            onClick={() => handle('apply')}
            style={{
              padding: '6px 14px',
              borderRadius: 8,
              border: 'none',
              background: '#4f46e5',
              color: '#fff',
              fontSize: '0.78rem',
              fontWeight: 600,
              cursor: busy !== null ? 'not-allowed' : 'pointer',
            }}
          >
            {busy === 'apply' ? 'Đang lưu…' : 'Apply'}
          </button>
          <button
            type="button"
            disabled={busy !== null}
            onClick={() => handle('cancel')}
            style={{
              padding: '6px 14px',
              borderRadius: 8,
              border: '1px solid var(--border-color, #cbd5e1)',
              background: 'transparent',
              color: 'var(--text-primary, #0f172a)',
              fontSize: '0.78rem',
              fontWeight: 600,
              cursor: busy !== null ? 'not-allowed' : 'pointer',
            }}
          >
            Cancel
          </button>
        </div>
      )}
    </div>
  );
}
