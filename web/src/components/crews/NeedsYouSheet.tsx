'use client';

import React, { useCallback, useEffect, useState } from 'react';
import { Bell, X, ThumbsUp, ThumbsDown, Check, ArrowRight, RefreshCw } from 'lucide-react';
import { getApiUrl } from '../../utils/api';

export interface NeedsYouItem {
  id: string;
  crew_id?: string;
  bot_id?: string;
  kind: 'approval' | 'question' | 'pause' | 'finding';
  priority: 'now' | 'today';
  title: string;
  summary?: string;
  status: string;
  feedback?: 'useful' | 'not_useful' | null;
  ref_id?: string;
  conversation_id?: string;
  created_at?: string;
}

interface Props {
  open: boolean;
  onClose: () => void;
  crewId?: string;
  onOpenItem?: (item: NeedsYouItem) => void;
  onCountChange?: (count: number) => void;
}

export default function NeedsYouSheet({ open, onClose, crewId, onOpenItem, onCountChange }: Props) {
  const [items, setItems] = useState<NeedsYouItem[]>([]);
  const [loading, setLoading] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const qs = crewId ? `?crew_id=${encodeURIComponent(crewId)}` : '';
      const res = await fetch(getApiUrl(`/api/v1/needs-you${qs}`));
      if (res.ok) {
        const data = await res.json();
        const nextItems = Array.isArray(data.items) ? data.items : [];
        setItems(nextItems);
        onCountChange?.(typeof data.open_count === 'number' ? data.open_count : nextItems.length);
      }
    } catch {
      // keep existing items on transient failure
    } finally {
      setLoading(false);
    }
  }, [crewId, onCountChange]);

  useEffect(() => {
    if (open) void load();
  }, [open, load]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  const sendFeedback = async (id: string, feedback: 'useful' | 'not_useful') => {
    await fetch(getApiUrl(`/api/v1/needs-you/${encodeURIComponent(id)}/feedback`), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ feedback }),
    });
    await load();
  };

  const dismiss = async (id: string) => {
    await fetch(getApiUrl(`/api/v1/needs-you/${encodeURIComponent(id)}/dismiss`), {
      method: 'POST',
    });
    await load();
  };

  if (!open) return null;

  const nowItems = items.filter((i) => i.priority === 'now');
  const todayItems = items.filter((i) => i.priority !== 'now');

  const renderItem = (item: NeedsYouItem) => (
    <div
      key={item.id}
      style={{
        padding: '10px 12px',
        borderRadius: 10,
        border: `1px solid ${item.priority === 'now' ? 'rgba(217,119,6,0.4)' : 'var(--border-color, #e2e8f0)'}`,
        background: 'var(--panel-bg, #ffffff)',
        display: 'flex',
        flexDirection: 'column',
        gap: 6,
      }}
    >
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 8 }}>
        <div>
          <div style={{ fontSize: '0.84rem', fontWeight: 600, color: 'var(--text-primary, #0f172a)' }}>
            {item.title}
          </div>
          {item.summary && (
            <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary, #64748b)', marginTop: 2 }}>
              {item.summary}
            </div>
          )}
        </div>
        <span
          style={{
            fontSize: '0.68rem',
            fontWeight: 700,
            padding: '2px 7px',
            borderRadius: 999,
            background: item.priority === 'now' ? 'rgba(245,158,11,0.18)' : 'rgba(148,163,184,0.16)',
            color: item.priority === 'now' ? '#b45309' : 'var(--text-secondary, #64748b)',
            textTransform: 'uppercase',
            flexShrink: 0,
          }}
        >
          {item.priority === 'now' ? 'Now' : 'Today'}
        </span>
      </div>

      <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 6 }}>
        {onOpenItem && (
          <button
            type="button"
            onClick={() => {
              onOpenItem(item);
              onClose();
            }}
            style={{
              display: 'inline-flex', alignItems: 'center', gap: 4,
              padding: '4px 10px', borderRadius: 7, border: 'none',
              background: '#4f46e5', color: '#fff',
              fontSize: '0.74rem', fontWeight: 600, cursor: 'pointer',
            }}
          >
            {item.kind === 'approval' ? 'Review' : item.kind === 'question' ? 'Answer' : 'Work on it'}
            <ArrowRight size={11} />
          </button>
        )}
        <button
          type="button"
          onClick={() => void sendFeedback(item.id, 'useful')}
          style={{
            display: 'inline-flex', alignItems: 'center', gap: 3,
            padding: '4px 8px', borderRadius: 7,
            border: '1px solid var(--border-color, #cbd5e1)',
            background: item.feedback === 'useful' ? 'rgba(34,197,94,0.14)' : 'transparent',
            color: item.feedback === 'useful' ? '#15803d' : 'var(--text-secondary, #64748b)',
            fontSize: '0.72rem', fontWeight: 600, cursor: 'pointer',
          }}
        >
          <ThumbsUp size={11} /> Useful
        </button>
        <button
          type="button"
          onClick={() => void sendFeedback(item.id, 'not_useful')}
          style={{
            display: 'inline-flex', alignItems: 'center', gap: 3,
            padding: '4px 8px', borderRadius: 7,
            border: '1px solid var(--border-color, #cbd5e1)',
            background: 'transparent',
            color: 'var(--text-secondary, #64748b)',
            fontSize: '0.72rem', fontWeight: 600, cursor: 'pointer',
          }}
        >
          <ThumbsDown size={11} /> Not useful
        </button>
        <button
          type="button"
          onClick={() => void dismiss(item.id)}
          style={{
            display: 'inline-flex', alignItems: 'center', gap: 3,
            padding: '4px 8px', borderRadius: 7,
            border: 'none', background: 'transparent',
            color: 'var(--text-secondary, #64748b)',
            fontSize: '0.72rem', cursor: 'pointer', marginLeft: 'auto',
          }}
        >
          <Check size={12} /> Dismiss
        </button>
      </div>
    </div>
  );

  return (
    <div
      onClick={onClose}
      style={{
        position: 'fixed',
        inset: 0,
        background: 'rgba(15,23,42,0.35)',
        display: 'flex',
        justifyContent: 'flex-end',
        zIndex: 1200,
      }}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        style={{
          width: 'min(420px, 100vw)',
          height: '100%',
          background: 'var(--bg-color, #f8fafc)',
          borderLeft: '1px solid var(--border-color, #e2e8f0)',
          display: 'flex',
          flexDirection: 'column',
          boxShadow: '-8px 0 28px rgba(15,23,42,0.12)',
        }}
      >
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            padding: '14px 16px',
            borderBottom: '1px solid var(--border-color, #e2e8f0)',
            background: 'var(--panel-bg, #ffffff)',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <Bell size={16} style={{ color: '#4f46e5' }} />
            <span style={{ fontSize: '0.94rem', fontWeight: 700, color: 'var(--text-primary, #0f172a)' }}>
              Needs you ({items.length})
            </span>
          </div>
          <div style={{ display: 'flex', gap: 6 }}>
            <button
              type="button"
              onClick={() => void load()}
              title="Refresh"
              style={{ border: 'none', background: 'transparent', cursor: 'pointer', color: 'var(--text-secondary, #64748b)', padding: 4 }}
            >
              <RefreshCw size={14} />
            </button>
            <button
              type="button"
              onClick={onClose}
              title="Close (Esc)"
              style={{ border: 'none', background: 'transparent', cursor: 'pointer', color: 'var(--text-secondary, #64748b)', padding: 4 }}
            >
              <X size={16} />
            </button>
          </div>
        </div>

        <div style={{ flex: 1, overflowY: 'auto', padding: 14, display: 'flex', flexDirection: 'column', gap: 14 }}>
          {loading && items.length === 0 ? (
            <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary, #64748b)' }}>Đang tải…</div>
          ) : items.length === 0 ? (
            <div style={{ fontSize: '0.84rem', color: 'var(--text-secondary, #64748b)', textAlign: 'center', padding: '40px 12px' }}>
              Không có mục nào đang chờ bạn xử lý.
            </div>
          ) : (
            <>
              {nowItems.length > 0 && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                  <div style={{ fontSize: '0.72rem', fontWeight: 700, color: '#b45309', textTransform: 'uppercase' }}>
                    Now ({nowItems.length})
                  </div>
                  {nowItems.map(renderItem)}
                </div>
              )}
              {todayItems.length > 0 && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                  <div style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--text-secondary, #64748b)', textTransform: 'uppercase' }}>
                    Today ({todayItems.length})
                  </div>
                  {todayItems.map(renderItem)}
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
