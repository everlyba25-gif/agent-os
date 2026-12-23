'use client';

import React, { useState } from 'react';
import { HelpCircle, Send } from 'lucide-react';
import type { AskPersonCardPayload } from './types';

interface Props {
  card: AskPersonCardPayload;
  onAnswer: (questionId: string, answer: string) => Promise<void> | void;
}

export default function AskPersonCard({ card, onAnswer }: Props) {
  const [reply, setReply] = useState('');
  const [busy, setBusy] = useState(false);
  const answered = card.status === 'answered';

  const submit = async (text: string) => {
    const clean = text.trim();
    if (!clean || busy || answered) return;
    setBusy(true);
    try {
      await onAnswer(card.questionId, clean);
      setReply('');
    } finally {
      setBusy(false);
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
        <HelpCircle size={17} style={{ color: '#4f46e5', marginTop: 2, flexShrink: 0 }} />
        <div>
          <div style={{ fontSize: '0.86rem', fontWeight: 600, color: 'var(--text-primary, #0f172a)' }}>
            {card.botName ? `${card.botName} đang chờ bạn trả lời` : 'Bot đang chờ bạn trả lời'}
          </div>
          <div style={{ fontSize: '0.84rem', color: 'var(--text-primary, #0f172a)', marginTop: 3 }}>
            {card.question}
          </div>
          {card.context && (
            <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary, #64748b)', marginTop: 3 }}>
              {card.context}
            </div>
          )}
        </div>
      </div>

      {answered ? (
        <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary, #64748b)' }}>
          Đã trả lời: <strong>{card.answer}</strong>
        </div>
      ) : (
        <>
          {card.options && card.options.length > 0 && (
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              {card.options.map((opt) => (
                <button
                  key={opt}
                  type="button"
                  disabled={busy}
                  onClick={() => submit(opt)}
                  style={{
                    padding: '5px 10px',
                    borderRadius: 8,
                    border: '1px solid var(--border-color, #cbd5e1)',
                    background: 'var(--bg-color, #f8fafc)',
                    color: 'var(--text-primary, #0f172a)',
                    fontSize: '0.78rem',
                    fontWeight: 500,
                    cursor: busy ? 'not-allowed' : 'pointer',
                  }}
                >
                  {opt}
                </button>
              ))}
            </div>
          )}
          <div style={{ display: 'flex', gap: 6 }}>
            <input
              type="text"
              value={reply}
              onChange={(e) => setReply(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  e.preventDefault();
                  void submit(reply);
                }
              }}
              placeholder="Nhập câu trả lời của bạn…"
              style={{
                flex: 1,
                padding: '6px 10px',
                borderRadius: 8,
                border: '1px solid var(--border-color, #cbd5e1)',
                background: 'var(--bg-color, #f8fafc)',
                color: 'var(--text-primary, #0f172a)',
                fontSize: '0.8rem',
              }}
            />
            <button
              type="button"
              disabled={busy || !reply.trim()}
              onClick={() => submit(reply)}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: 4,
                padding: '6px 12px',
                borderRadius: 8,
                border: 'none',
                background: '#4f46e5',
                color: '#fff',
                fontSize: '0.78rem',
                fontWeight: 600,
                cursor: busy || !reply.trim() ? 'not-allowed' : 'pointer',
                opacity: busy || !reply.trim() ? 0.55 : 1,
              }}
            >
              <Send size={13} />
              Gửi
            </button>
          </div>
        </>
      )}
    </div>
  );
}
