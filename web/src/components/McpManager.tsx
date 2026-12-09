'use client';

import React, { useState, useEffect } from 'react';
import { useAppModal } from './AppModalProvider';
import { getApiUrl } from '../utils/api';

interface McpServer {
  id: number;
  name: string;
  command: string;
  args: string;
  env_vars: string;
  status: string;
  created_at: string;
}

export default function McpManager() {
  const [servers, setServers] = useState<McpServer[]>([]);
  const [loading, setLoading] = useState(true);
  
  // New server form
  const [name, setName] = useState('');
  const [command, setCommand] = useState('');
  const [args, setArgs] = useState('');
  const [envVars, setEnvVars] = useState('');

  const { showAlert, showConfirm } = useAppModal();

  useEffect(() => {
    fetchServers();
  }, []);

  const fetchServers = async () => {
    try {
      setLoading(true);
      const res = await fetch(getApiUrl('/mcp'));
      const data = await res.json();
      setServers(data.servers || []);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleAdd = async () => {
    if (!name || !command) return showAlert('Lỗi', 'Name and Command are required');
    try {
      await fetch(getApiUrl('/mcp'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, command, args, env_vars: envVars }),
      });
      setName('');
      setCommand('');
      setArgs('');
      setEnvVars('');
      fetchServers();
    } catch (e) {
      console.error(e);
    }
  };

  const handleDelete = (id: number) => {
    showConfirm('Xác nhận', 'Are you sure you want to delete this server?', async () => {
      try {
        await fetch(getApiUrl(`/mcp/${id}`), { method: 'DELETE' });
        fetchServers();
      } catch (e) {
        console.error(e);
      }
    });
  };

  const toggleStatus = async (id: number, currentStatus: string) => {
    const newStatus = currentStatus === 'active' ? 'inactive' : 'active';
    try {
      await fetch(getApiUrl(`/mcp/${id}/status`), {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: newStatus }),
      });
      fetchServers();
    } catch (e) {
      console.error(e);
    }
  };

  if (loading) return <div style={{ padding: '24px', color: '#fff' }}>Loading MCP Servers...</div>;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', gap: '20px', overflowY: 'auto', paddingRight: '8px' }}>
      <div>
        <h1 style={{ fontSize: '1.8rem', color: '#fff', fontWeight: 700 }}>Model Context Protocol (MCP)</h1>
        <p style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>Connect E-PAA to standardized external tool servers.</p>
      </div>

      <div style={{ background: 'var(--panel-bg)', borderRadius: '12px', border: '1px solid var(--border-color)', padding: '24px' }}>
        <h3 style={{ color: '#fff', marginBottom: '16px' }}>Add MCP Server</h3>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 2fr', gap: '16px', marginBottom: '16px' }}>
          <input 
            type="text" placeholder="Server Name (e.g. SQLite MCP)" value={name} onChange={e => setName(e.target.value)}
            style={{ padding: '10px', background: '#000', border: '1px solid var(--border-color)', color: '#fff', borderRadius: '6px' }}
          />
          <input 
            type="text" placeholder="Command (e.g. npx, uvx)" value={command} onChange={e => setCommand(e.target.value)}
            style={{ padding: '10px', background: '#000', border: '1px solid var(--border-color)', color: '#fff', borderRadius: '6px' }}
          />
          <input 
            type="text" placeholder="Args (e.g. -y @modelcontextprotocol/server-sqlite -- ./my.db)" value={args} onChange={e => setArgs(e.target.value)}
            style={{ padding: '10px', background: '#000', border: '1px solid var(--border-color)', color: '#fff', borderRadius: '6px' }}
          />
          <input 
            type="text" placeholder='Env Vars (JSON format, e.g. {"KEY":"val"})' value={envVars} onChange={e => setEnvVars(e.target.value)}
            style={{ padding: '10px', background: '#000', border: '1px solid var(--border-color)', color: '#fff', borderRadius: '6px' }}
          />
        </div>
        <button onClick={handleAdd} style={{ background: '#3b82f6', color: '#fff', border: 'none', padding: '10px 20px', borderRadius: '6px', fontWeight: 600, cursor: 'pointer' }}>
          Connect Server
        </button>
      </div>

      <div style={{ background: 'var(--panel-bg)', borderRadius: '12px', border: '1px solid var(--border-color)', overflow: 'hidden' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
          <thead>
            <tr style={{ background: 'rgba(255,255,255,0.05)', borderBottom: '1px solid var(--border-color)' }}>
              <th style={{ padding: '16px', color: 'var(--text-secondary)' }}>Name</th>
              <th style={{ padding: '16px', color: 'var(--text-secondary)' }}>Command Config</th>
              <th style={{ padding: '16px', color: 'var(--text-secondary)' }}>Status</th>
              <th style={{ padding: '16px', color: 'var(--text-secondary)', textAlign: 'right' }}>Actions</th>
            </tr>
          </thead>
          <tbody>
            {servers.length === 0 ? (
              <tr><td colSpan={4} style={{ padding: '24px', textAlign: 'center', color: 'var(--text-secondary)' }}>No MCP servers connected.</td></tr>
            ) : servers.map(s => (
              <tr key={s.id} style={{ borderBottom: '1px solid var(--border-color)' }}>
                <td style={{ padding: '16px', fontWeight: 600 }}>{s.name}</td>
                <td style={{ padding: '16px', color: 'var(--text-secondary)', fontSize: '0.85rem' }}>
                  <code style={{ background: '#000', padding: '4px 8px', borderRadius: '4px' }}>{s.command} {s.args}</code>
                </td>
                <td style={{ padding: '16px' }}>
                  <span style={{ 
                    padding: '4px 8px', borderRadius: '4px', fontSize: '0.8rem', fontWeight: 600,
                    background: s.status === 'active' ? 'rgba(34,197,94,0.2)' : 'rgba(107,114,128,0.2)',
                    color: s.status === 'active' ? '#22c55e' : '#9ca3af'
                  }}>
                    {s.status.toUpperCase()}
                  </span>
                </td>
                <td style={{ padding: '16px', textAlign: 'right' }}>
                  <button onClick={() => toggleStatus(s.id, s.status)} style={{ background: 'transparent', border: '1px solid var(--border-color)', color: '#fff', padding: '6px 12px', borderRadius: '6px', marginRight: '8px', cursor: 'pointer' }}>
                    {s.status === 'active' ? 'Disable' : 'Enable'}
                  </button>
                  <button onClick={() => handleDelete(s.id)} style={{ background: 'transparent', border: '1px solid #ef4444', color: '#ef4444', padding: '6px 12px', borderRadius: '6px', cursor: 'pointer' }}>
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
