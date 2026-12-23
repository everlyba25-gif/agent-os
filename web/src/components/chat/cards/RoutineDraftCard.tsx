'use client';

import React, { useState } from 'react';
import { Clock, Play, Check, Trash2 } from 'lucide-react';
import type { RoutineDraftCardPayload } from './types';

interface Props {
  card: RoutineDraftCardPayload;
  onTest?: (card: RoutineDraftCardPayload) => Promise<void> | void;
  onEnable?: (card: RoutineDraftCardPayload) => Promise<void> | void;
  onUndo?: (card: RoutineDraftCardPayload) => Promise<void> | void;
}

export default function RoutineDraftCard({ card, onTest, onEnable, onUndo }: Props) {
  const [busy, setBusy] = useState<'test' | 'enable' | 'undo' | null>(null);
  const done = card.status === 'enabled' || card.status === 'removed';

  const run = async (action: 'test' | 'enable' | 'undo', fn?: (c: RoutineDraftCardPayload) => Promise<void> | void) => {
    if (!fn || busy) return;
    setBusy(action);
    try {
      await fn(card);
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
        gap: 10,
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <Clock size={16} style={{ color: '#4f46e5' }} />
          <span style={{ fontSize: '0.86rem', fontWeight: 600, color: 'var(--text-primary, #0f172a)' }}>
            {card.title}
          </span>
        </div>
        <span
          style={{
            fontSize: '0.7rem',
            fontWeight: 600,
            padding: '2px 8px',
            borderRadius: 999,
            background: card.status === 'enabled' ? 'rgba(34,197,94,0.14)' : 'rgba(79,70,229,0.12)',
            color: card.status === 'enabled' ? '#15803d' : '#4338ca',
          }}
        >
          {card.status === 'enabled' ? 'Đang chạy' : card.status === 'removed' ? 'Đã hủy' : 'Bản nháp'}
        </span>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '72px 1fr', gap: '4px 10px', fontSize: '0.78rem' }}>
        <span style={{ color: 'var(--text-secondary, #64748b)', fontWeight: 600 }}>What</span>
        <span style={{ color: 'var(--text-primary, #0f172a)' }}>{card.what}</span>
        <span style={{ color: 'var(--text-secondary, #64748b)', fontWeight: 600 }}>Starts</span>
        <span style={{ color: 'var(--text-primary, #0f172a)' }}>{card.starts}</span>
        <span style={{ color: 'var(--text-secondary, #64748b)', fontWeight: 600 }}>Does</span>
        <span style={{ color: 'var(--text-primary, #0f172a)' }}>
          {card.does === 'tell_only' ? 'Chỉ thông báo khi có phát hiện' : 'Thực thi (theo quyền phê duyệt)'}
        </span>
        <span style={{ color: 'var(--text-secondary, #64748b)', fontWeight: 600 }}>Until</span>
        <span style={{ color: 'var(--text-primary, #0f172a)' }}>
          {card.until === 'when_met' ? 'Khi đạt mục tiêu' : 'Cho đến khi bạn tắt'}
        </span>
        {card.onlyIf && (
          <>
            <span style={{ color: 'var(--text-secondary, #64748b)', fontWeight: 600 }}>Only if</span>
            <span style={{ color: 'var(--text-primary, #0f172a)' }}>{card.onlyIf}</span>
          </>
        )}
      </div>

      {card.simulatedPreview && (
        <div
          style={{
            padding: '7px 10px',
            borderRadius: 8,
            background: 'rgba(34,197,94,0.1)',
            color: '#166534',
            fontSize: '0.76rem',
          }}
        >
          {card.simulatedPreview}
        </div>
      )}

      {!done && (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
          {onTest && (
            <button
              type="button"
              disabled={busy !== null}
              onClick={() => void run('test', onTest)}
              style={{
                display: 'inline-flex', alignItems: 'center', gap: 5,
                padding: '6px 11px', borderRadius: 8,
                border: '1px solid var(--border-color, #cbd5e1)',
                background: 'var(--bg-color, #f8fafc)',
                color: 'var(--text-primary, #0f172a)',
                fontSize: '0.76rem', fontWeight: 600, cursor: 'pointer',
              }}
            >
              <Play size={12} />
              {busy === 'test' ? 'Đang mô phỏng…' : 'Test (Simulate writes)'}
            </button>
          )}
          {onEnable && (
            <button
              type="button"
              disabled={busy !== null}
              onClick={() => void run('enable', onEnable)}
              style={{
                display: 'inline-flex', alignItems: 'center', gap: 5,
                padding: '6px 12px', borderRadius: 8, border: 'none',
                background: '#4f46e5', color: '#fff',
                fontSize: '0.76rem', fontWeight: 600, cursor: 'pointer',
              }}
            >
              <Check size={12} />
              {busy === 'enable' ? 'Đang bật…' : 'Enable'}
            </button>
          )}
          {onUndo && (
            <button
              type="button"
              disabled={busy !== null}
              onClick={() => void run('undo', onUndo)}
              style={{
                display: 'inline-flex', alignItems: 'center', gap: 5,
                padding: '6px 10px', borderRadius: 8,
                border: '1px solid var(--border-color, #cbd5e1)',
                background: 'transparent', color: '#dc2626',
                fontSize: '0.76rem', fontWeight: 600, cursor: 'pointer',
              }}
            >
              <Trash2 size={12} /> Undo
            </button>
          )}
        </div>
      )}
    </div>
  );
}
