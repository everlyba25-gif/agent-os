'use client';

import React, { useState } from 'react';
import { ShieldAlert, Check, X, Terminal } from 'lucide-react';
import type { ActionApprovalCardPayload, ApprovalDecision } from './types';

interface Props {
  card: ActionApprovalCardPayload;
  onResolve: (approvalId: string, decision: ApprovalDecision) => Promise<void> | void;
}

const CHOICE_META: Record<ApprovalDecision, { label: string; primary?: boolean; danger?: boolean }> = {
  allow_once: { label: 'Allow once', primary: true },
  allow_conversation: { label: 'Allow for this conversation' },
  always_allow_bot: { label: 'Always allow for this Bot' },
  deny: { label: 'Deny', danger: true },
};

function summarizePayload(preview?: Record<string, unknown>): Array<[string, string]> {
  if (!preview) return [];
  const skip = new Set(['goal_id', 'simulate_writes', 'password', 'token', 'api_key', 'secret']);
  const rows: Array<[string, string]> = [];
  for (const [k, v] of Object.entries(preview)) {
    if (skip.has(k.toLowerCase()) || v === undefined || v === null || v === '') continue;
    const text = typeof v === 'string' ? v : typeof v === 'number' || typeof v === 'boolean' ? String(v) : JSON.stringify(v);
    rows.push([k.replace(/_/g, ' '), text.length > 140 ? `${text.slice(0, 140)}…` : text]);
    if (rows.length >= 4) break;
  }
  return rows;
}

export default function ActionApprovalCard({ card, onResolve }: Props) {
  const [submitting, setSubmitting] = useState<ApprovalDecision | null>(null);
  const choices: ApprovalDecision[] =
    card.allowedChoices && card.allowedChoices.length > 0
      ? card.allowedChoices
      : ['allow_once', 'allow_conversation', 'always_allow_bot', 'deny'];

  const isResolved = card.status && card.status.toLowerCase() !== 'pending';
  const summaryRows = summarizePayload(card.payloadPreview);

  const handleClick = async (decision: ApprovalDecision) => {
    if (submitting || isResolved) return;
    setSubmitting(decision);
    try {
      await onResolve(card.approvalId, decision);
    } finally {
      setSubmitting(null);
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
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 10 }}>
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: 8 }}>
          <ShieldAlert size={18} style={{ color: '#d97706', marginTop: 2, flexShrink: 0 }} />
          <div>
            <div style={{ fontSize: '0.88rem', fontWeight: 600, color: 'var(--text-primary, #0f172a)' }}>
              {card.botName || card.botId || 'Bot'} muốn thực hiện:{' '}
              <span style={{ fontFamily: 'monospace' }}>{card.actionType}</span>
            </div>
            {card.reason && (
              <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary, #64748b)', marginTop: 2 }}>
                {card.reason}
              </div>
            )}
          </div>
        </div>
        <span
          style={{
            fontSize: '0.72rem',
            fontWeight: 600,
            padding: '2px 8px',
            borderRadius: 999,
            background: isResolved ? 'rgba(148,163,184,0.18)' : 'rgba(245,158,11,0.15)',
            color: isResolved ? 'var(--text-secondary, #64748b)' : '#b45309',
            flexShrink: 0,
          }}
        >
          {isResolved ? card.status : card.riskCategory || 'Ask first'}
        </span>
      </div>

      {card.command && (
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 6,
            padding: '6px 10px',
            borderRadius: 8,
            background: 'var(--bg-color, #f8fafc)',
            border: '1px solid var(--border-color, #e2e8f0)',
            fontFamily: 'monospace',
            fontSize: '0.78rem',
            color: 'var(--text-primary, #0f172a)',
            overflowX: 'auto',
          }}
        >
          <Terminal size={13} style={{ flexShrink: 0, opacity: 0.7 }} />
          <span>{card.command}</span>
        </div>
      )}

      {summaryRows.length > 0 && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
          {summaryRows.map(([k, v]) => (
            <div key={k} style={{ display: 'flex', gap: 8, fontSize: '0.78rem' }}>
              <span style={{ color: 'var(--text-secondary, #64748b)', textTransform: 'capitalize', minWidth: 88 }}>
                {k}
              </span>
              <span style={{ color: 'var(--text-primary, #0f172a)', wordBreak: 'break-word' }}>{v}</span>
            </div>
          ))}
        </div>
      )}

      {!isResolved && (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, paddingTop: 2 }}>
          {choices.map((choice) => {
            const meta = CHOICE_META[choice];
            const busy = submitting === choice;
            return (
              <button
                key={choice}
                type="button"
                disabled={submitting !== null}
                onClick={() => handleClick(choice)}
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: 5,
                  padding: '6px 12px',
                  borderRadius: 8,
                  fontSize: '0.78rem',
                  fontWeight: 600,
                  cursor: submitting !== null ? 'not-allowed' : 'pointer',
                  border: meta.primary ? 'none' : '1px solid var(--border-color, #cbd5e1)',
                  background: meta.primary
                    ? '#4f46e5'
                    : meta.danger
                      ? 'transparent'
                      : 'var(--bg-color, #f8fafc)',
                  color: meta.primary
                    ? '#ffffff'
                    : meta.danger
                      ? '#dc2626'
                      : 'var(--text-primary, #0f172a)',
                  opacity: submitting !== null && !busy ? 0.6 : 1,
                }}
              >
                {meta.primary && <Check size={13} />}
                {meta.danger && <X size={13} />}
                <span>{busy ? 'Đang xử lý…' : meta.label}</span>
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
