'use client';

import React, { useState } from 'react';
import { Sparkles, Check, X } from 'lucide-react';
import type { SkillDraftCardPayload } from './types';

interface Props {
  card: SkillDraftCardPayload;
  onApprove?: (card: SkillDraftCardPayload) => Promise<void> | void;
  onReject?: (card: SkillDraftCardPayload) => Promise<void> | void;
}

export default function SkillDraftCard({ card, onApprove, onReject }: Props) {
  const [busy, setBusy] = useState<'save' | 'reject' | null>(null);
  const done = card.status === 'saved' || card.status === 'rejected';

  const run = async (kind: 'save' | 'reject', fn?: (c: SkillDraftCardPayload) => Promise<void> | void) => {
    if (!fn || busy || done) return;
    setBusy(kind);
    try {
      await fn(card);
    } finally {
      setBusy(null);
    }
  };

  return (
    <div style={{ border: '1px solid var(--border-color, #e2e8f0)', background: 'var(--panel-bg, #fff)', borderRadius: 12, padding: '12px 14px', display: 'flex', flexDirection: 'column', gap: 8 }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 7 }}>
          <Sparkles size={15} style={{ color: '#4f46e5' }} />
          <span style={{ fontSize: '0.86rem', fontWeight: 600, color: 'var(--text-primary, #0f172a)' }}>{card.title}</span>
          <span style={{ fontFamily: 'monospace', fontSize: '0.72rem', color: 'var(--text-secondary, #64748b)' }}>/{card.slug}</span>
        </div>
        <span style={{ fontSize: '0.68rem', fontWeight: 600, padding: '2px 7px', borderRadius: 999, background: 'rgba(79,70,229,0.12)', color: '#4338ca' }}>
          {card.folder === 'learned' ? 'learned/' : 'determined/'}
        </span>
      </div>
      <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary, #64748b)' }}>{card.description}</div>
      <pre style={{ margin: 0, padding: '8px 10px', borderRadius: 8, background: 'var(--bg-color, #f8fafc)', border: '1px solid var(--border-color, #e2e8f0)', fontSize: '0.74rem', color: 'var(--text-primary, #0f172a)', whiteSpace: 'pre-wrap', maxHeight: 160, overflowY: 'auto' }}>
        {card.instructionsPreview}
      </pre>
      {done ? (
        <div style={{ fontSize: '0.76rem', color: 'var(--text-secondary, #64748b)' }}>
          {card.status === 'saved' ? 'Đã lưu kỹ năng.' : 'Đã từ chối đề xuất kỹ năng.'}
        </div>
      ) : (
        <div style={{ display: 'flex', gap: 6 }}>
          <button type="button" disabled={busy !== null} onClick={() => void run('save', onApprove)} style={{ display: 'inline-flex', alignItems: 'center', gap: 4, padding: '6px 12px', borderRadius: 8, border: 'none', background: '#4f46e5', color: '#fff', fontSize: '0.76rem', fontWeight: 600, cursor: 'pointer' }}>
            <Check size={12} /> Approve & Save
          </button>
          <button type="button" disabled={busy !== null} onClick={() => void run('reject', onReject)} style={{ display: 'inline-flex', alignItems: 'center', gap: 4, padding: '6px 12px', borderRadius: 8, border: '1px solid var(--border-color, #cbd5e1)', background: 'transparent', color: '#dc2626', fontSize: '0.76rem', fontWeight: 600, cursor: 'pointer' }}>
            <X size={12} /> Reject
          </button>
        </div>
      )}
    </div>
  );
}
