'use client';

import React, { useState } from 'react';
import { PauseCircle, Play, Square } from 'lucide-react';
import type { PauseBudgetCardPayload } from './types';

interface Props {
  card: PauseBudgetCardPayload;
  onDecision: (runId: string, decision: 'keep_going' | 'stop_here') => Promise<void> | void;
}

const DIAGNOSIS_COPY: Record<PauseBudgetCardPayload['diagnosis'], { heading: string; color: string }> = {
  progressing: { heading: 'Keep going? Bot đang tiến triển tốt', color: '#4f46e5' },
  has_results: { heading: 'Đã có kết quả có thể sử dụng ngay', color: '#16a34a' },
  looping: { heading: 'Có dấu hiệu lặp vòng không tiến triển', color: '#d97706' },
};

export default function PauseBudgetCard({ card, onDecision }: Props) {
  const [busy, setBusy] = useState<'keep_going' | 'stop_here' | null>(null);
  const meta = DIAGNOSIS_COPY[card.diagnosis];
  const resolved = card.status === 'keep_going' || card.status === 'stop_here';

  const handle = async (decision: 'keep_going' | 'stop_here') => {
    if (busy || resolved) return;
    setBusy(decision);
    try {
      await onDecision(card.runId, decision);
    } finally {
      setBusy(null);
    }
  };

  return (
    <div
      style={{
        border: '1px solid var(--border-color, #e2e8f0)',
        background: 'var(--panel-bg, #ffffff)',
        borderRadius: 12,
        padding: '12px 14px',
        display: 'flex',
        flexDirection: 'column',
        gap: 8,
      }}
    >
      <div style={{ display: 'flex', alignItems: 'flex-start', gap: 8 }}>
        <PauseCircle size={17} style={{ color: meta.color, marginTop: 2, flexShrink: 0 }} />
        <div>
          <div style={{ fontSize: '0.86rem', fontWeight: 600, color: 'var(--text-primary, #0f172a)' }}>
            {meta.heading}
          </div>
          <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary, #64748b)', marginTop: 2 }}>
            Đã chạy {card.stepsCompleted} bước{card.limitLabel ? ` · ${card.limitLabel}` : ''}
          </div>
          {card.summary && (
            <div style={{ fontSize: '0.8rem', color: 'var(--text-primary, #0f172a)', marginTop: 4 }}>
              {card.summary}
            </div>
          )}
        </div>
      </div>

      {resolved ? (
        <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary, #64748b)' }}>
          {card.status === 'keep_going' ? 'Đã chọn tiếp tục chạy.' : 'Đã dừng và tổng hợp kết quả.'}
        </div>
      ) : (
        <div style={{ display: 'flex', gap: 8 }}>
          <button
            type="button"
            disabled={busy !== null}
            onClick={() => handle('keep_going')}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: 5,
              padding: '6px 12px',
              borderRadius: 8,
              border: 'none',
              background: '#4f46e5',
              color: '#fff',
              fontSize: '0.78rem',
              fontWeight: 600,
              cursor: busy !== null ? 'not-allowed' : 'pointer',
            }}
          >
            <Play size={12} />
            {busy === 'keep_going' ? 'Đang gửi…' : 'Keep going'}
          </button>
          <button
            type="button"
            disabled={busy !== null}
            onClick={() => handle('stop_here')}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: 5,
              padding: '6px 12px',
              borderRadius: 8,
              border: '1px solid var(--border-color, #cbd5e1)',
              background: 'transparent',
              color: 'var(--text-primary, #0f172a)',
              fontSize: '0.78rem',
              fontWeight: 600,
              cursor: busy !== null ? 'not-allowed' : 'pointer',
            }}
          >
            <Square size={11} />
            {busy === 'stop_here' ? 'Đang dừng…' : 'Stop here'}
          </button>
        </div>
      )}
    </div>
  );
}
