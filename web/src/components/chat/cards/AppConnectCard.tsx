'use client';

import React from 'react';
import { Plug, ArrowUpRight } from 'lucide-react';
import type { AppConnectCardPayload } from './types';

interface Props {
  card: AppConnectCardPayload;
  onConnect?: (appId: string) => void;
  onRequestAccess?: (appId: string) => void;
}

const STATE_LABEL: Record<AppConnectCardPayload['state'], string> = {
  ready: 'Sẵn sàng',
  not_connected: 'Chưa kết nối',
  reconnect: 'Cần kết nối lại',
  shared_not_connected: 'Chưa kết nối tài khoản chung',
  shared_not_approved: 'Chờ admin duyệt',
  disabled: 'Đang tắt',
  not_granted: 'Chưa cấp cho Bot',
  owner_grantable: 'Chủ Bot có thể cấp',
};

export default function AppConnectCard({ card, onConnect, onRequestAccess }: Props) {
  const needsAdmin = card.state === 'disabled' || card.state === 'not_granted' || card.state === 'shared_not_connected';

  return (
    <div style={{ border: '1px solid var(--border-color, #e2e8f0)', background: 'var(--panel-bg, #fff)', borderRadius: 12, padding: '12px 14px', display: 'flex', flexDirection: 'column', gap: 8 }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 7 }}>
          <Plug size={15} style={{ color: '#4f46e5' }} />
          <span style={{ fontSize: '0.86rem', fontWeight: 600, color: 'var(--text-primary, #0f172a)' }}>{card.appName}</span>
        </div>
        <span style={{ fontSize: '0.7rem', fontWeight: 600, padding: '2px 8px', borderRadius: 999, background: card.state === 'ready' ? 'rgba(34,197,94,0.14)' : 'rgba(245,158,11,0.15)', color: card.state === 'ready' ? '#15803d' : '#b45309' }}>
          {STATE_LABEL[card.state]}
        </span>
      </div>
      {card.reason && <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary, #64748b)' }}>{card.reason}</div>}
      {card.state !== 'ready' && (
        <div style={{ display: 'flex', gap: 6 }}>
          {needsAdmin ? (
            <button type="button" onClick={() => onRequestAccess?.(card.appId)} style={{ padding: '6px 12px', borderRadius: 8, border: 'none', background: '#0f172a', color: '#fff', fontSize: '0.76rem', fontWeight: 600, cursor: 'pointer' }}>
              Request access
            </button>
          ) : (
            <button type="button" onClick={() => onConnect?.(card.appId)} style={{ display: 'inline-flex', alignItems: 'center', gap: 4, padding: '6px 12px', borderRadius: 8, border: 'none', background: '#4f46e5', color: '#fff', fontSize: '0.76rem', fontWeight: 600, cursor: 'pointer' }}>
              {card.state === 'reconnect' ? 'Reconnect' : 'Connect'}
              <ArrowUpRight size={12} />
            </button>
          )}
        </div>
      )}
    </div>
  );
}
