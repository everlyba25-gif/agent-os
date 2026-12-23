'use client';

import React, { useCallback, useEffect, useState } from 'react';
import { Monitor, Terminal, Activity, Hand, Unlock, RefreshCw, FileText } from 'lucide-react';
import { getApiUrl } from '../../utils/api';

type SubTab = 'screen' | 'terminal' | 'activity';

interface SandboxState {
  agent_id?: string;
  status?: string;
  takeover_by?: string;
  current_url?: string;
}

interface SandboxFileItem {
  name: string;
  path?: string;
  size?: number;
  is_dir?: boolean;
}

interface SandboxLogItem {
  id?: string;
  action?: string;
  command?: string;
  status?: string;
  created_at?: string;
}

interface Props {
  agentId: string;
}

function formatBytes(bytes?: number): string {
  if (bytes === undefined || bytes === null) return '';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function ComputerCanvasTab({ agentId }: Props) {
  const [subTab, setSubTab] = useState<SubTab>('screen');
  const [sandbox, setSandbox] = useState<SandboxState | null>(null);
  const [files, setFiles] = useState<SandboxFileItem[]>([]);
  const [logs, setLogs] = useState<SandboxLogItem[]>([]);
  const [cmdInput, setCmdInput] = useState('');
  const [cmdHistory, setCmdHistory] = useState<Array<{ cmd: string; output: string; error?: boolean }>>([]);
  const [busy, setBusy] = useState(false);

  const isTakeover =
    ['takeover', 'paused_takeover', 'human_control'].includes(String(sandbox?.status || '').toLowerCase());

  const refresh = useCallback(async () => {
    if (!agentId) return;
    try {
      const [statusRes, filesRes, logsRes] = await Promise.all([
        fetch(getApiUrl(`/api/sandbox/${encodeURIComponent(agentId)}/status`)),
        fetch(getApiUrl(`/api/sandbox/${encodeURIComponent(agentId)}/files`)),
        fetch(getApiUrl(`/api/sandbox/${encodeURIComponent(agentId)}/logs?limit=30`)),
      ]);
      if (statusRes.ok) {
        const d = await statusRes.json();
        setSandbox(d.sandbox || null);
      }
      if (filesRes.ok) {
        const d = await filesRes.json();
        setFiles(Array.isArray(d.files) ? d.files : []);
      }
      if (logsRes.ok) {
        const d = await logsRes.json();
        setLogs(Array.isArray(d.logs) ? d.logs : []);
      }
    } catch {
      // keep existing UI state on transient fetch failures
    }
  }, [agentId]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const handleToggleTakeover = async () => {
    setBusy(true);
    try {
      const endpoint = isTakeover
        ? `/api/sandbox/${encodeURIComponent(agentId)}/release`
        : `/api/sandbox/${encodeURIComponent(agentId)}/takeover`;
      await fetch(getApiUrl(endpoint), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: isTakeover ? JSON.stringify({ handover_note: 'Released from Computer tab' }) : undefined,
      });
      await refresh();
    } finally {
      setBusy(false);
    }
  };

  const handleRunCommand = async () => {
    const command = cmdInput.trim();
    if (!command || busy) return;
    setBusy(true);
    setCmdInput('');
    try {
      const res = await fetch(getApiUrl(`/api/sandbox/${encodeURIComponent(agentId)}/exec`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ command, timeout: 30 }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        setCmdHistory((prev) => [...prev, { cmd: command, output: data.detail || `HTTP ${res.status}`, error: true }]);
      } else {
        setCmdHistory((prev) => [...prev, { cmd: command, output: String(data.output ?? '') }]);
      }
      await refresh();
    } finally {
      setBusy(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', gap: 10, padding: 12 }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
        <div style={{ display: 'flex', gap: 6 }}>
          {([
            ['screen', 'Screen', Monitor],
            ['terminal', 'Terminal', Terminal],
            ['activity', 'Activity', Activity],
          ] as const).map(([key, label, Icon]) => {
            const active = subTab === key;
            return (
              <button
                key={key}
                type="button"
                onClick={() => setSubTab(key)}
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: 5,
                  padding: '5px 10px',
                  borderRadius: 8,
                  fontSize: '0.78rem',
                  fontWeight: 600,
                  cursor: 'pointer',
                  border: active ? 'none' : '1px solid var(--border-color, #e2e8f0)',
                  background: active ? '#4f46e5' : 'var(--panel-bg, #fff)',
                  color: active ? '#fff' : 'var(--text-primary, #0f172a)',
                }}
              >
                <Icon size={13} />
                {label}
              </button>
            );
          })}
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <button
            type="button"
            disabled={busy}
            onClick={() => void handleToggleTakeover()}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: 5,
              padding: '5px 10px',
              borderRadius: 8,
              border: 'none',
              background: isTakeover ? '#16a34a' : '#0f172a',
              color: '#fff',
              fontSize: '0.76rem',
              fontWeight: 600,
              cursor: busy ? 'not-allowed' : 'pointer',
            }}
          >
            {isTakeover ? <Unlock size={12} /> : <Hand size={12} />}
            {isTakeover ? 'Release control' : 'Take control'}
          </button>
          <button
            type="button"
            onClick={() => void refresh()}
            title="Refresh computer state"
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              padding: 6,
              borderRadius: 8,
              border: '1px solid var(--border-color, #e2e8f0)',
              background: 'transparent',
              color: 'var(--text-secondary, #64748b)',
              cursor: 'pointer',
            }}
          >
            <RefreshCw size={13} />
          </button>
        </div>
      </div>

      {subTab === 'screen' && (
        <div
          style={{
            flex: 1,
            borderRadius: 10,
            border: '1px solid var(--border-color, #e2e8f0)',
            background: 'var(--bg-color, #f8fafc)',
            padding: 16,
            display: 'flex',
            flexDirection: 'column',
            gap: 8,
            fontSize: '0.82rem',
            color: 'var(--text-secondary, #64748b)',
          }}
        >
          <div style={{ fontWeight: 600, color: 'var(--text-primary, #0f172a)' }}>
            Agent Computer: <span style={{ fontFamily: 'monospace' }}>{agentId}</span>
          </div>
          <div>
            Trạng thái:{' '}
            <strong style={{ color: isTakeover ? '#d97706' : '#16a34a' }}>
              {isTakeover ? `Đang do người dùng điều khiển (${sandbox?.takeover_by || 'user'})` : (sandbox?.status || 'ready')}
            </strong>
          </div>
          {isTakeover && (
            <div style={{ padding: '8px 10px', borderRadius: 8, background: 'rgba(245,158,11,0.12)', color: '#b45309' }}>
              Mọi lệnh mới từ Bot sẽ bị từ chối (HTTP 409) cho đến khi bạn bấm <strong>Release control</strong>.
            </div>
          )}
          <div style={{ marginTop: 8, fontSize: '0.78rem' }}>
            Tệp trong workspace (chỉ hiện đường dẫn và dung lượng, không lộ nội dung):
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
            {files.length === 0 ? (
              <div style={{ fontStyle: 'italic' }}>Chưa có tệp nào.</div>
            ) : (
              files.map((f, idx) => (
                <div
                  key={`${f.path || f.name}-${idx}`}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    padding: '5px 8px',
                    borderRadius: 6,
                    background: 'var(--panel-bg, #fff)',
                    border: '1px solid var(--border-color, #e2e8f0)',
                    fontSize: '0.76rem',
                  }}
                >
                  <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontFamily: 'monospace', color: 'var(--text-primary, #0f172a)' }}>
                    <FileText size={12} />
                    {f.path || f.name}
                  </span>
                  <span>{formatBytes(f.size)}</span>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {subTab === 'terminal' && (
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 8 }}>
          <div
            style={{
              flex: 1,
              minHeight: 180,
              overflowY: 'auto',
              borderRadius: 10,
              border: '1px solid var(--border-color, #e2e8f0)',
              background: '#0f172a',
              color: '#e2e8f0',
              padding: 10,
              fontFamily: 'monospace',
              fontSize: '0.76rem',
              whiteSpace: 'pre-wrap',
            }}
          >
            {cmdHistory.length === 0 ? (
              <span style={{ opacity: 0.6 }}>$ Sẵn sàng thực thi lệnh trong sandbox ({agentId})…</span>
            ) : (
              cmdHistory.map((item, i) => (
                <div key={i} style={{ marginBottom: 8 }}>
                  <div style={{ color: '#93c5fd' }}>$ {item.cmd}</div>
                  <div style={{ color: item.error ? '#fca5a5' : '#e2e8f0' }}>{item.output}</div>
                </div>
              ))
            )}
          </div>
          <div style={{ display: 'flex', gap: 6 }}>
            <input
              type="text"
              value={cmdInput}
              onChange={(e) => setCmdInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  e.preventDefault();
                  void handleRunCommand();
                }
              }}
              placeholder="Nhập lệnh shell (vd: ls -la)…"
              style={{
                flex: 1,
                padding: '6px 10px',
                borderRadius: 8,
                border: '1px solid var(--border-color, #cbd5e1)',
                background: 'var(--panel-bg, #fff)',
                color: 'var(--text-primary, #0f172a)',
                fontFamily: 'monospace',
                fontSize: '0.78rem',
              }}
            />
            <button
              type="button"
              disabled={busy || !cmdInput.trim()}
              onClick={() => void handleRunCommand()}
              style={{
                padding: '6px 12px',
                borderRadius: 8,
                border: 'none',
                background: '#4f46e5',
                color: '#fff',
                fontSize: '0.78rem',
                fontWeight: 600,
                cursor: busy || !cmdInput.trim() ? 'not-allowed' : 'pointer',
              }}
            >
              Run
            </button>
          </div>
        </div>
      )}

      {subTab === 'activity' && (
        <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 6 }}>
          {logs.length === 0 ? (
            <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary, #64748b)', fontStyle: 'italic' }}>
              Chưa có hoạt động nào trong phiên.
            </div>
          ) : (
            logs.map((log, idx) => (
              <div
                key={log.id || idx}
                style={{
                  padding: '7px 10px',
                  borderRadius: 8,
                  border: '1px solid var(--border-color, #e2e8f0)',
                  background: 'var(--panel-bg, #fff)',
                  fontSize: '0.78rem',
                }}
              >
                <div style={{ fontWeight: 600, color: 'var(--text-primary, #0f172a)' }}>
                  {log.action || log.command || 'sandbox.event'}
                </div>
                <div style={{ fontSize: '0.72rem', color: 'var(--text-secondary, #64748b)' }}>
                  {log.status || 'ok'} {log.created_at ? `· ${log.created_at}` : ''}
                </div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
