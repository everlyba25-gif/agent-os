'use client';

import React, { useCallback, useEffect, useState } from 'react';
import {
  X, MessageSquare, Clock, Brain, Sparkles, Plug, Monitor, ShieldCheck, Activity, Download,
} from 'lucide-react';
import { getApiUrl } from '../../utils/api';

type PrimitiveKey =
  | 'conversations'
  | 'routines'
  | 'memory'
  | 'skills'
  | 'apps'
  | 'computer'
  | 'approvals'
  | 'activity';

interface Props {
  open: boolean;
  onClose: () => void;
  crewId: string;
  crewName?: string;
  onOpenComputerTab?: () => void;
}

const PRIMITIVES: Array<{ key: PrimitiveKey; label: string; icon: React.ComponentType<{ size?: number; style?: React.CSSProperties }> }> = [
  { key: 'conversations', label: 'Conversations', icon: MessageSquare },
  { key: 'routines', label: 'Routines', icon: Clock },
  { key: 'memory', label: 'Memory', icon: Brain },
  { key: 'skills', label: 'Skills', icon: Sparkles },
  { key: 'apps', label: 'Apps', icon: Plug },
  { key: 'computer', label: 'Computer', icon: Monitor },
  { key: 'approvals', label: 'Approvals', icon: ShieldCheck },
  { key: 'activity', label: 'Activity', icon: Activity },
];

export default function BotInspectorDrawer({ open, onClose, crewId, crewName, onOpenComputerTab }: Props) {
  const [active, setActive] = useState<PrimitiveKey>('approvals');
  const [policyMode, setPolicyMode] = useState<'manual' | 'auto'>('manual');
  const [askBefore, setAskBefore] = useState<'risky' | 'every_change'>('risky');
  const [rules, setRules] = useState<Array<{ id: string; scope: string; effect: string; tool_pattern?: string; category?: string }>>([]);
  const [auditItems, setAuditItems] = useState<Array<{ id: string; tool_name: string; outcome: string; initiator_kind: string; policy_rule?: string; created_at?: string }>>([]);
  const [nobodyWatching, setNobodyWatching] = useState(false);

  const loadPolicy = useCallback(async () => {
    if (!crewId) return;
    const res = await fetch(getApiUrl(`/api/v1/approvals/policy?crew_id=${encodeURIComponent(crewId)}`));
    if (res.ok) {
      const data = await res.json();
      setPolicyMode(data.mode === 'auto' ? 'auto' : 'manual');
      setAskBefore(data.ask_before === 'every_change' ? 'every_change' : 'risky');
      setRules(Array.isArray(data.rules) ? data.rules : []);
    }
  }, [crewId]);

  const loadAudit = useCallback(async () => {
    if (!crewId) return;
    const qs = new URLSearchParams({ crew_id: crewId, limit: '40' });
    if (nobodyWatching) qs.set('nobody_watching', 'true');
    const res = await fetch(getApiUrl(`/api/v1/audit-logs?${qs.toString()}`));
    if (res.ok) {
      const data = await res.json();
      setAuditItems(Array.isArray(data.items) ? data.items : []);
    }
  }, [crewId, nobodyWatching]);

  useEffect(() => {
    if (!open) return;
    void loadPolicy();
    void loadAudit();
  }, [open, loadPolicy, loadAudit]);

  const savePolicy = async (mode: 'manual' | 'auto', nextAskBefore: 'risky' | 'every_change') => {
    const res = await fetch(getApiUrl('/api/v1/approvals/policy'), {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scope: 'crew', scope_id: crewId, mode, ask_before: nextAskBefore }),
    });
    if (res.ok) {
      setPolicyMode(mode);
      setAskBefore(nextAskBefore);
    }
  };

  if (!open) return null;

  const exportUrl = getApiUrl(
    `/api/v1/audit-logs/export?crew_id=${encodeURIComponent(crewId)}${nobodyWatching ? '&nobody_watching=true' : ''}`
  );

  return (
    <div onClick={onClose} style={{ position: 'fixed', inset: 0, background: 'rgba(15,23,42,0.3)', display: 'flex', justifyContent: 'flex-end', zIndex: 1200 }}>
      <div
        onClick={(e) => e.stopPropagation()}
        style={{ width: 'min(480px, 100vw)', height: '100%', background: 'var(--bg-color, #f8fafc)', borderLeft: '1px solid var(--border-color, #e2e8f0)', display: 'flex', flexDirection: 'column', boxShadow: '-8px 0 28px rgba(15,23,42,0.12)' }}
      >
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '14px 16px', background: 'var(--panel-bg, #fff)', borderBottom: '1px solid var(--border-color, #e2e8f0)' }}>
          <div>
            <div style={{ fontSize: '0.94rem', fontWeight: 700, color: 'var(--text-primary, #0f172a)' }}>{crewName || crewId}</div>
            <div style={{ fontSize: '0.72rem', color: 'var(--text-secondary, #64748b)' }}>8 Core Primitives Inspector</div>
          </div>
          <button type="button" onClick={onClose} style={{ border: 'none', background: 'transparent', cursor: 'pointer', color: 'var(--text-secondary, #64748b)', padding: 4 }}>
            <X size={16} />
          </button>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '140px 1fr', flex: 1, minHeight: 0 }}>
          <nav style={{ borderRight: '1px solid var(--border-color, #e2e8f0)', padding: 8, display: 'flex', flexDirection: 'column', gap: 2, background: 'var(--panel-bg, #fff)' }}>
            {PRIMITIVES.map(({ key, label, icon: Icon }) => {
              const selected = active === key;
              return (
                <button
                  key={key}
                  type="button"
                  onClick={() => {
                    if (key === 'computer' && onOpenComputerTab) {
                      onOpenComputerTab();
                      onClose();
                      return;
                    }
                    setActive(key);
                  }}
                  style={{
                    display: 'flex', alignItems: 'center', gap: 8,
                    padding: '7px 10px', borderRadius: 8, border: 'none',
                    background: selected ? 'rgba(79,70,229,0.12)' : 'transparent',
                    color: selected ? '#4338ca' : 'var(--text-primary, #0f172a)',
                    fontSize: '0.78rem', fontWeight: selected ? 600 : 500,
                    cursor: 'pointer', textAlign: 'left',
                  }}
                >
                  <Icon size={14} />
                  {label}
                </button>
              );
            })}
          </nav>

          <div style={{ padding: 14, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 10 }}>
            {active === 'approvals' && (
              <>
                <div style={{ fontSize: '0.82rem', fontWeight: 700, color: 'var(--text-primary, #0f172a)' }}>Approval mode</div>
                <div style={{ display: 'flex', gap: 6 }}>
                  {(['manual', 'auto'] as const).map((m) => (
                    <button
                      key={m}
                      type="button"
                      onClick={() => void savePolicy(m, askBefore)}
                      style={{
                        padding: '6px 12px', borderRadius: 8, fontSize: '0.78rem', fontWeight: 600, cursor: 'pointer',
                        border: policyMode === m ? 'none' : '1px solid var(--border-color, #cbd5e1)',
                        background: policyMode === m ? '#4f46e5' : 'var(--panel-bg, #fff)',
                        color: policyMode === m ? '#fff' : 'var(--text-primary, #0f172a)',
                      }}
                    >
                      {m === 'manual' ? 'Manual' : 'Auto'}
                    </button>
                  ))}
                </div>
                <div style={{ fontSize: '0.82rem', fontWeight: 700, color: 'var(--text-primary, #0f172a)', marginTop: 6 }}>Ask before</div>
                <div style={{ display: 'flex', gap: 6 }}>
                  {(['risky', 'every_change'] as const).map((ab) => (
                    <button
                      key={ab}
                      type="button"
                      onClick={() => void savePolicy(policyMode, ab)}
                      style={{
                        padding: '6px 12px', borderRadius: 8, fontSize: '0.76rem', fontWeight: 600, cursor: 'pointer',
                        border: askBefore === ab ? 'none' : '1px solid var(--border-color, #cbd5e1)',
                        background: askBefore === ab ? '#0f172a' : 'var(--panel-bg, #fff)',
                        color: askBefore === ab ? '#fff' : 'var(--text-primary, #0f172a)',
                      }}
                    >
                      {ab === 'risky' ? 'Risky changes' : 'Every change'}
                    </button>
                  ))}
                </div>
                <div style={{ fontSize: '0.8rem', fontWeight: 700, marginTop: 6, color: 'var(--text-primary, #0f172a)' }}>
                  Active rules ({rules.length})
                </div>
                {rules.map((r) => (
                  <div key={r.id} style={{ padding: '7px 10px', borderRadius: 8, background: 'var(--panel-bg, #fff)', border: '1px solid var(--border-color, #e2e8f0)', fontSize: '0.76rem' }}>
                    <strong>{r.effect.toUpperCase()}</strong> · {r.scope} · {r.tool_pattern || r.category || '*'}
                  </div>
                ))}
              </>
            )}

            {active === 'activity' && (
              <>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
                  <label style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: '0.78rem', color: 'var(--text-primary, #0f172a)', cursor: 'pointer' }}>
                    <input type="checkbox" checked={nobodyWatching} onChange={(e) => setNobodyWatching(e.target.checked)} />
                    Nobody watching
                  </label>
                  <a
                    href={exportUrl}
                    download="openbot-audit-logs.csv"
                    style={{ display: 'inline-flex', alignItems: 'center', gap: 4, padding: '5px 10px', borderRadius: 8, background: '#0f172a', color: '#fff', fontSize: '0.74rem', fontWeight: 600, textDecoration: 'none' }}
                  >
                    <Download size={12} /> Export CSV
                  </a>
                </div>
                {auditItems.length === 0 ? (
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary, #64748b)' }}>Chưa có sự kiện audit nào.</div>
                ) : (
                  auditItems.map((row) => (
                    <div key={row.id} style={{ padding: '7px 10px', borderRadius: 8, background: 'var(--panel-bg, #fff)', border: '1px solid var(--border-color, #e2e8f0)', fontSize: '0.75rem' }}>
                      <div style={{ fontWeight: 600, color: 'var(--text-primary, #0f172a)' }}>{row.tool_name}</div>
                      <div style={{ color: 'var(--text-secondary, #64748b)' }}>
                        {row.outcome} · {row.initiator_kind} {row.policy_rule ? `· ${row.policy_rule}` : ''}
                      </div>
                    </div>
                  ))
                )}
              </>
            )}

            {active === 'skills' && (
              <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary, #64748b)', lineHeight: 1.55 }}>
                <div style={{ fontWeight: 700, color: 'var(--text-primary, #0f172a)', marginBottom: 4 }}>determined/</div>
                <div>Hướng dẫn &amp; kỹ năng do quản trị viên/chủ Bot viết.</div>
                <div style={{ fontWeight: 700, color: 'var(--text-primary, #0f172a)', marginTop: 10, marginBottom: 4 }}>learned/</div>
                <div>Kỹ năng đề xuất từ hội thoại &amp; bản ghi (cần xác nhận qua <code>SkillDraftCard</code>).</div>
              </div>
            )}

            {(['conversations', 'routines', 'memory', 'apps'] as PrimitiveKey[]).includes(active) && (
              <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary, #64748b)', lineHeight: 1.5 }}>
                Mọi thao tác <strong>{active}</strong> đều có thể thực hiện ngay trong khung chat (vd: <code>/routine</code>, <code>/skill</code>, <code>/move</code>) và hiển thị dưới dạng thẻ tương tác.
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
