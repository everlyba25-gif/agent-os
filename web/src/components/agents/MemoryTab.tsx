import React, { useState, useEffect } from 'react';
import { getApiUrl } from '../../utils/api';

interface MemoryTabProps {
  memories: Record<string, string>;
  loading: boolean;
  showAddForm: boolean;
  newKey: string;
  newValue: string;
  onToggleAddForm: () => void;
  onKeyChange: (v: string) => void;
  onValueChange: (v: string) => void;
  onSubmit: (e: React.FormEvent) => void;
  onCancel: () => void;
}

export default function MemoryTab({
  memories,
  loading,
  showAddForm,
  newKey,
  newValue,
  onToggleAddForm,
  onKeyChange,
  onValueChange,
  onSubmit,
  onCancel,
}: MemoryTabProps) {
  const [stats, setStats] = useState<any>(null);
  const [agentEntries, setAgentEntries] = useState<string[]>([]);
  const [userEntries, setUserEntries] = useState<string[]>([]);
  const [activeLayer, setActiveLayer] = useState<'agent' | 'user' | 'kv'>('agent');

  useEffect(() => {
    fetch(getApiUrl('/memory/stats'))
      .then(res => res.json())
      .then(data => setStats(data))
      .catch(console.error);

    fetch(getApiUrl('/memory/entries/memory'))
      .then(res => res.json())
      .then(data => setAgentEntries(data.entries || []))
      .catch(console.error);

    fetch(getApiUrl('/memory/entries/user'))
      .then(res => res.json())
      .then(data => setUserEntries(data.entries || []))
      .catch(console.error);
  }, []);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
      {/* Sub-tabs for Memory layers */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid var(--border-color)', paddingBottom: '8px' }}>
        <button
          type="button"
          onClick={() => setActiveLayer('agent')}
          style={{
            background: activeLayer === 'agent' ? 'var(--accent-color)' : 'transparent',
            color: activeLayer === 'agent' ? '#fff' : 'var(--text-secondary)',
            border: 'none',
            borderRadius: '6px',
            padding: '6px 12px',
            fontSize: '0.85rem',
            fontWeight: 600,
            cursor: 'pointer',
          }}
        >
          🗄️ Core Memory ({agentEntries.length})
        </button>
        <button
          type="button"
          onClick={() => setActiveLayer('user')}
          style={{
            background: activeLayer === 'user' ? 'var(--accent-color)' : 'transparent',
            color: activeLayer === 'user' ? '#fff' : 'var(--text-secondary)',
            border: 'none',
            borderRadius: '6px',
            padding: '6px 12px',
            fontSize: '0.85rem',
            fontWeight: 600,
            cursor: 'pointer',
          }}
        >
          👤 User Profile ({userEntries.length})
        </button>
        <button
          type="button"
          onClick={() => setActiveLayer('kv')}
          style={{
            background: activeLayer === 'kv' ? 'var(--accent-color)' : 'transparent',
            color: activeLayer === 'kv' ? '#fff' : 'var(--text-secondary)',
            border: 'none',
            borderRadius: '6px',
            padding: '6px 12px',
            fontSize: '0.85rem',
            fontWeight: 600,
            cursor: 'pointer',
          }}
        >
          🔑 Key-Value Storage ({Object.keys(memories).length})
        </button>
      </div>

      {activeLayer === 'agent' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
          <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
            Core persistent memory stored in MEMORY.md layer.
          </div>
          {agentEntries.length === 0 ? (
            <div style={{ padding: '24px', fontStyle: 'italic', textAlign: 'center', color: 'var(--text-secondary)' }}>
              No entries saved in MEMORY.md yet.
            </div>
          ) : (
            agentEntries.map((e, idx) => (
              <div key={idx} style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', borderRadius: '8px', padding: '12px', fontSize: '0.9rem' }}>
                {e}
              </div>
            ))
          )}
        </div>
      )}

      {activeLayer === 'user' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
          <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
            User preferences and facts stored in USER.md layer.
          </div>
          {userEntries.length === 0 ? (
            <div style={{ padding: '24px', fontStyle: 'italic', textAlign: 'center', color: 'var(--text-secondary)' }}>
              No user facts saved in USER.md yet.
            </div>

          ) : (
            userEntries.map((e, idx) => (
              <div key={idx} style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', borderRadius: '8px', padding: '12px', fontSize: '0.9rem' }}>
                {e}
              </div>
            ))
          )}
        </div>
      )}

      {activeLayer === 'kv' && (
        <>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ fontSize: '0.95rem', color: 'var(--text-secondary)' }}>
              {Object.keys(memories).length} entries
            </span>
            <button
              type="button"
              onClick={onToggleAddForm}
              style={{
                background: 'var(--accent-color)',
                border: 'none',
                color: '#fff',
                borderRadius: '6px',
                padding: '6px 12px',
                fontSize: '0.85rem',
                fontWeight: 600,
                cursor: 'pointer',
              }}
            >
              + Add Memory
            </button>
          </div>

          {showAddForm && (
            <form onSubmit={onSubmit} style={{
              background: 'var(--header-bg)',
              border: '1px solid var(--border-color)',
              padding: '16px',
              borderRadius: '8px',
              display: 'flex',
              flexDirection: 'column',
              gap: '12px',
            }}>
              <div style={{ display: 'flex', gap: '12px' }}>
                <input
                  type="text"
                  placeholder="Memory Key (e.g. name)"
                  value={newKey}
                  onChange={(e) => onKeyChange(e.target.value)}
                  style={inputStyle}
                  required
                />
                <input
                  type="text"
                  placeholder="Value"
                  value={newValue}
                  onChange={(e) => onValueChange(e.target.value)}
                  style={{ ...inputStyle, flex: 2 }}
                  required
                />
              </div>
              <div style={{ display: 'flex', gap: '10px', justifyContent: 'flex-end' }}>
                <button
                  type="button"
                  onClick={onCancel}
                  style={{
                    background: 'transparent',
                    border: '1px solid var(--border-color)',
                    padding: '4px 10px',
                    borderRadius: '4px',
                    color: 'var(--text-secondary)',
                    cursor: 'pointer',
                  }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  style={{
                    background: 'var(--accent-color)',
                    border: 'none',
                    padding: '4px 10px',
                    borderRadius: '4px',
                    color: '#fff',
                    cursor: 'pointer',
                  }}
                >
                  Save
                </button>
              </div>
            </form>
          )}

          {loading ? (
            <div style={{ color: 'var(--text-secondary)', textAlign: 'center', padding: '24px' }}>Loading memory entries...</div>
          ) : Object.keys(memories).length === 0 ? (
            <div style={{
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              padding: '48px 32px',
              textAlign: 'center',
              gap: '8px',
            }}>
              <p style={{ color: 'var(--text-secondary)', fontSize: '0.95rem', margin: 0 }}>
                No key-value entries stored.
              </p>
            </div>
          ) : (
            <div style={{
              border: '1px solid var(--border-color)',
              borderRadius: '8px',
              overflow: 'hidden',
              background: 'var(--header-bg)',
            }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.9rem' }}>
                <thead>
                  <tr style={{ background: 'var(--input-bg)', borderBottom: '1px solid var(--border-color)' }}>
                    <th style={{ padding: '10px 16px', textAlign: 'left', fontWeight: 600, color: 'var(--text-secondary)' }}>Key</th>
                    <th style={{ padding: '10px 16px', textAlign: 'left', fontWeight: 600, color: 'var(--text-secondary)' }}>Value</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(memories).map(([k, v]) => (
                    <tr key={k} style={{ borderBottom: '1px solid var(--border-color)' }}>
                      <td style={{ padding: '10px 16px', fontWeight: 600, color: 'var(--text-primary)' }}>{k}</td>
                      <td style={{ padding: '10px 16px', color: 'var(--text-secondary)' }}>{v}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </div>
  );
}

const inputStyle: React.CSSProperties = {
  flex: 1,
  background: 'var(--input-bg)',
  border: '1px solid var(--border-color)',
  padding: '8px 12px',
  borderRadius: '6px',
  color: 'var(--text-primary)',
  outline: 'none',
};

