import React, { useState, useEffect } from 'react';

interface SandboxInfo {
  agent_id: string;
  sandbox_path: string;
  status: 'IDLE' | 'RUNNING' | 'HUMAN_CONTROL' | 'SUSPENDED';
  takeover_by?: string | null;
  last_handover_note?: string | null;
}

interface SandboxFile {
  name: string;
  path: string;
  is_dir: boolean;
  size_bytes: number;
}

interface AuditLog {
  id: string;
  actor_type: string;
  action_type: string;
  detail: string;
  result?: string;
  created_at: string;
}

interface TakeoverModalProps {
  isOpen: boolean;
  agentId: string;
  onClose: () => void;
}

export const TakeoverModal: React.FC<TakeoverModalProps> = ({ isOpen, agentId, onClose }) => {
  const [sandbox, setSandbox] = useState<SandboxInfo | null>(null);
  const [files, setFiles] = useState<SandboxFile[]>([]);
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(false);
  const [handoverNote, setHandoverNote] = useState('');
  const [activeTab, setActiveTab] = useState<'control' | 'files' | 'logs'>('control');
  const [cmdInput, setCmdInput] = useState('');
  const [cmdOutput, setCmdOutput] = useState('');
  const [isExecuting, setIsExecuting] = useState(false);

  useEffect(() => {
    if (isOpen && agentId) {
      fetchSandboxData();
    }
  }, [isOpen, agentId]);

  const fetchSandboxData = async () => {
    setLoading(true);
    try {
      const [resStatus, resFiles, resLogs] = await Promise.all([
        fetch(`/api/sandbox/${agentId}/status`),
        fetch(`/api/sandbox/${agentId}/files`),
        fetch(`/api/sandbox/${agentId}/logs?limit=20`),
      ]);
      if (resStatus.ok) {
        const data = await resStatus.json();
        setSandbox(data.sandbox);
      }
      if (resFiles.ok) {
        const data = await resFiles.json();
        setFiles(data.files || []);
      }
      if (resLogs.ok) {
        const data = await resLogs.json();
        setLogs(data.logs || []);
      }
    } catch (e) {
      console.error('Error fetching sandbox details:', e);
    } finally {
      setLoading(false);
    }
  };

  const handleTakeover = async () => {
    setLoading(true);
    try {
      const res = await fetch(`/api/sandbox/${agentId}/takeover?operator_name=human_operator`, {
        method: 'POST',
      });
      if (res.ok) {
        await fetchSandboxData();
      }
    } catch (e) {
      console.error('Failed to takeover:', e);
    } finally {
      setLoading(false);
    }
  };

  const handleRelease = async () => {
    setLoading(true);
    try {
      const res = await fetch(`/api/sandbox/${agentId}/release`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ handover_note: handoverNote }),
      });
      if (res.ok) {
        setHandoverNote('');
        await fetchSandboxData();
      }
    } catch (e) {
      console.error('Failed to release takeover:', e);
    } finally {
      setLoading(false);
    }
  };

  const handleExecuteCommand = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!cmdInput.trim() || isExecuting) return;

    setIsExecuting(true);
    try {
      const res = await fetch(`/api/sandbox/${agentId}/exec`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ command: cmdInput }),
      });
      if (res.ok) {
        const data = await res.json();
        setCmdOutput((prev) => `${prev ? prev + '\n' : ''}$ ${cmdInput}\n${data.output}\n`);
        setCmdInput('');
        fetchSandboxData();
      }
    } catch (e) {
      console.error('Command execution error:', e);
    } finally {
      setIsExecuting(false);
    }
  };

  if (!isOpen) return null;

  const isHumanControl = sandbox?.status === 'HUMAN_CONTROL';

  return (
    <div
      style={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        backgroundColor: 'rgba(0, 0, 0, 0.75)',
        backdropFilter: 'blur(8px)',
        zIndex: 9999,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '20px',
      }}
    >
      <div
        style={{
          width: '100%',
          maxWidth: '720px',
          background: 'linear-gradient(145deg, #161b22, #0d1117)',
          border: '1px solid rgba(255, 255, 255, 0.12)',
          borderRadius: '16px',
          boxShadow: '0 20px 40px rgba(0, 0, 0, 0.6)',
          display: 'flex',
          flexDirection: 'column',
          maxHeight: '85vh',
          overflow: 'hidden',
          color: '#e6edf3',
        }}
      >
        {/* Header */}
        <div
          style={{
            padding: '16px 20px',
            borderBottom: '1px solid rgba(255, 255, 255, 0.08)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span style={{ fontSize: '1.2rem' }}>🎮</span>
            <div>
              <div style={{ fontWeight: 600, fontSize: '1rem' }}>
                Sandbox Agent Computer: <strong style={{ color: '#58a6ff' }}>{agentId}</strong>
              </div>
              <div style={{ fontSize: '0.78rem', color: '#8b949e' }}>
                {sandbox?.sandbox_path ? `Path: ${sandbox.sandbox_path}` : 'Khởi tạo môi trường cô lập'}
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span
              style={{
                padding: '4px 10px',
                borderRadius: '12px',
                fontSize: '0.75rem',
                fontWeight: 600,
                backgroundColor: isHumanControl ? 'rgba(210, 153, 34, 0.2)' : 'rgba(35, 134, 54, 0.2)',
                color: isHumanControl ? '#e3b341' : '#3fb950',
                border: `1px solid ${isHumanControl ? 'rgba(210, 153, 34, 0.4)' : 'rgba(35, 134, 54, 0.4)'}`,
              }}
            >
              {isHumanControl ? '⚠️ HUMAN TAKEOVER' : '🤖 AUTONOMOUS'}
            </span>
            <button
              type="button"
              onClick={onClose}
              style={{
                background: 'transparent',
                border: 'none',
                color: '#8b949e',
                fontSize: '1.2rem',
                cursor: 'pointer',
                padding: '4px',
              }}
            >
              ✕
            </button>
          </div>
        </div>

        {/* Takeover Control Banner */}
        <div
          style={{
            padding: '12px 20px',
            backgroundColor: isHumanControl ? 'rgba(210, 153, 34, 0.12)' : 'rgba(56, 139, 253, 0.08)',
            borderBottom: '1px solid rgba(255, 255, 255, 0.06)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '12px',
          }}
        >
          <div>
            {isHumanControl ? (
              <span style={{ fontSize: '0.86rem', color: '#e3b341' }}>
                ⚠️ Bạn đang nắm quyền điều khiển. Agent đã được tạm dừng an toàn.
              </span>
            ) : (
              <span style={{ fontSize: '0.86rem', color: '#8b949e' }}>
                Agent đang vận hành tự động. Bạn có thể can thiệp bất kỳ lúc nào.
              </span>
            )}
          </div>

          <div>
            {isHumanControl ? (
              <button
                type="button"
                onClick={handleRelease}
                disabled={loading}
                style={{
                  padding: '6px 14px',
                  borderRadius: '6px',
                  backgroundColor: '#238636',
                  color: '#ffffff',
                  fontSize: '0.82rem',
                  fontWeight: 600,
                  border: 'none',
                  cursor: 'pointer',
                }}
              >
                ✅ Release to Agent
              </button>
            ) : (
              <button
                type="button"
                onClick={handleTakeover}
                disabled={loading}
                style={{
                  padding: '6px 14px',
                  borderRadius: '6px',
                  backgroundColor: '#d29922',
                  color: '#0d1117',
                  fontSize: '0.82rem',
                  fontWeight: 600,
                  border: 'none',
                  cursor: 'pointer',
                }}
              >
                🎮 Take Control
              </button>
            )}
          </div>
        </div>

        {/* Handover note input if currently in takeover */}
        {isHumanControl && (
          <div
            style={{
              padding: '10px 20px',
              backgroundColor: 'rgba(0, 0, 0, 0.2)',
              borderBottom: '1px solid rgba(255, 255, 255, 0.06)',
              display: 'flex',
              alignItems: 'center',
              gap: '10px',
            }}
          >
            <input
              type="text"
              placeholder="Ghi chú bàn giao cho Agent trước khi trả quyền (ví dụ: đã sửa xong config.json)..."
              value={handoverNote}
              onChange={(e) => setHandoverNote(e.target.value)}
              style={{
                flex: 1,
                padding: '6px 12px',
                borderRadius: '6px',
                backgroundColor: 'rgba(255, 255, 255, 0.05)',
                border: '1px solid rgba(255, 255, 255, 0.12)',
                color: '#e6edf3',
                fontSize: '0.82rem',
              }}
            />
          </div>
        )}

        {/* Tabs Bar */}
        <div
          style={{
            display: 'flex',
            padding: '8px 20px 0 20px',
            borderBottom: '1px solid rgba(255, 255, 255, 0.08)',
            gap: '8px',
          }}
        >
          <button
            type="button"
            onClick={() => setActiveTab('control')}
            style={{
              padding: '6px 12px',
              border: 'none',
              background: 'transparent',
              borderBottom: activeTab === 'control' ? '2px solid #58a6ff' : '2px solid transparent',
              color: activeTab === 'control' ? '#58a6ff' : '#8b949e',
              fontSize: '0.85rem',
              fontWeight: 500,
              cursor: 'pointer',
            }}
          >
            💻 Terminal Console
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('files')}
            style={{
              padding: '6px 12px',
              border: 'none',
              background: 'transparent',
              borderBottom: activeTab === 'files' ? '2px solid #58a6ff' : '2px solid transparent',
              color: activeTab === 'files' ? '#58a6ff' : '#8b949e',
              fontSize: '0.85rem',
              fontWeight: 500,
              cursor: 'pointer',
            }}
          >
            📁 Files ({files.length})
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('logs')}
            style={{
              padding: '6px 12px',
              border: 'none',
              background: 'transparent',
              borderBottom: activeTab === 'logs' ? '2px solid #58a6ff' : '2px solid transparent',
              color: activeTab === 'logs' ? '#58a6ff' : '#8b949e',
              fontSize: '0.85rem',
              fontWeight: 500,
              cursor: 'pointer',
            }}
          >
            📜 Audit Trail ({logs.length})
          </button>
        </div>

        {/* Tab Content */}
        <div style={{ flex: 1, overflowY: 'auto', padding: '16px 20px' }}>
          {activeTab === 'control' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <div
                style={{
                  fontFamily: 'monospace',
                  fontSize: '0.82rem',
                  backgroundColor: '#03060a',
                  border: '1px solid rgba(255, 255, 255, 0.08)',
                  borderRadius: '8px',
                  padding: '12px',
                  minHeight: '160px',
                  maxHeight: '220px',
                  overflowY: 'auto',
                  whiteSpace: 'pre-wrap',
                  color: '#3fb950',
                }}
              >
                {cmdOutput || `Sandbox terminal ready for ${agentId}.\nType command below to execute inside sandbox.`}
              </div>

              <form onSubmit={handleExecuteCommand} style={{ display: 'flex', gap: '8px' }}>
                <input
                  type="text"
                  placeholder="Gõ lệnh shell trong sandbox (ls, cat, python, npm...)..."
                  value={cmdInput}
                  onChange={(e) => setCmdInput(e.target.value)}
                  disabled={isExecuting}
                  style={{
                    flex: 1,
                    padding: '8px 12px',
                    borderRadius: '6px',
                    backgroundColor: 'rgba(255, 255, 255, 0.05)',
                    border: '1px solid rgba(255, 255, 255, 0.12)',
                    color: '#e6edf3',
                    fontSize: '0.85rem',
                    fontFamily: 'monospace',
                  }}
                />
                <button
                  type="submit"
                  disabled={isExecuting || !cmdInput.trim()}
                  style={{
                    padding: '8px 16px',
                    borderRadius: '6px',
                    backgroundColor: '#1f6feb',
                    color: '#ffffff',
                    border: 'none',
                    fontWeight: 600,
                    cursor: 'pointer',
                    fontSize: '0.85rem',
                  }}
                >
                  {isExecuting ? 'Running...' : 'Run'}
                </button>
              </form>
            </div>
          )}

          {activeTab === 'files' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
              {files.length === 0 ? (
                <div style={{ color: '#8b949e', fontSize: '0.88rem', fontStyle: 'italic' }}>
                  Chưa có file nào trong sandbox của agent này.
                </div>
              ) : (
                files.map((f, i) => (
                  <div
                    key={i}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      padding: '8px 12px',
                      borderRadius: '6px',
                      backgroundColor: 'rgba(255, 255, 255, 0.03)',
                      border: '1px solid rgba(255, 255, 255, 0.06)',
                      fontSize: '0.85rem',
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span>{f.is_dir ? '📁' : '📄'}</span>
                      <span style={{ fontWeight: 500 }}>{f.name}</span>
                    </div>
                    <span style={{ color: '#8b949e', fontSize: '0.78rem' }}>
                      {f.is_dir ? 'Folder' : `${f.size_bytes} bytes`}
                    </span>
                  </div>
                ))
              )}
            </div>
          )}

          {activeTab === 'logs' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {logs.length === 0 ? (
                <div style={{ color: '#8b949e', fontSize: '0.88rem', fontStyle: 'italic' }}>
                  Chưa có nhật ký audit log.
                </div>
              ) : (
                logs.map((log) => (
                  <div
                    key={log.id}
                    style={{
                      padding: '8px 12px',
                      borderRadius: '6px',
                      backgroundColor: 'rgba(255, 255, 255, 0.03)',
                      border: '1px solid rgba(255, 255, 255, 0.06)',
                      fontSize: '0.8rem',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                      <span style={{ fontWeight: 600, color: log.actor_type === 'HUMAN' ? '#e3b341' : '#58a6ff' }}>
                        [{log.actor_type}] {log.action_type}
                      </span>
                      <span style={{ color: '#8b949e', fontSize: '0.75rem' }}>{log.created_at}</span>
                    </div>
                    <div style={{ fontFamily: 'monospace', color: '#c9d1d9' }}>{log.detail}</div>
                    {log.result && (
                      <div style={{ color: '#8b949e', fontSize: '0.75rem', marginTop: '2px' }}>
                        Result: {log.result}
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
