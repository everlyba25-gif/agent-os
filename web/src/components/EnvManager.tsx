'use client';

import React, { useState, useEffect } from 'react';
import { useAppModal } from './AppModalProvider';
import { getApiUrl } from '../utils/api';

export default function EnvManager() {
  const [envVars, setEnvVars] = useState<Record<string, string>>({});
  const { showAlert } = useAppModal();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  
  // New entry state
  const [newKey, setNewKey] = useState('');
  const [newValue, setNewValue] = useState('');

  useEffect(() => {
    fetchEnvVars();
  }, []);

  const fetchEnvVars = async () => {
    try {
      setLoading(true);
      const res = await fetch(getApiUrl('/settings/env'));
      if (!res.ok) throw new Error('Failed to fetch environment variables');
      const data = await res.json();
      setEnvVars(data.env || {});
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async () => {
    try {
      setSaving(true);
      setError(null);
      const res = await fetch(getApiUrl('/settings/env'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ env_vars: envVars }),
      });
      if (!res.ok) throw new Error('Failed to save environment variables');
      showAlert('Success', 'Environment variables saved successfully!');
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleChange = (key: string, val: string) => {
    setEnvVars({ ...envVars, [key]: val });
  };

  const handleDelete = (key: string) => {
    const updated = { ...envVars };
    delete updated[key];
    setEnvVars(updated);
  };

  const handleAddNew = () => {
    if (newKey.trim()) {
      setEnvVars({ ...envVars, [newKey.trim()]: newValue });
      setNewKey('');
      setNewValue('');
    }
  };

  if (loading) return <div style={{ padding: '24px', color: '#fff' }}>Loading environment configuration...</div>;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', gap: '20px', maxWidth: '800px', overflowY: 'auto', paddingRight: '8px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h1 style={{ fontSize: '1.8rem', color: '#fff', fontWeight: 700 }}>Environment & Secrets</h1>
          <p style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>Manage .env variables for providers and integrations.</p>
        </div>
        <button 
          onClick={handleSave} 
          disabled={saving}
          style={{ background: '#2ea043', color: '#fff', border: 'none', padding: '10px 20px', borderRadius: '6px', fontWeight: 600, cursor: saving ? 'not-allowed' : 'pointer' }}
        >
          {saving ? 'Saving...' : 'Save Configuration'}
        </button>
      </div>

      {error && (
        <div style={{ background: 'rgba(239, 68, 68, 0.1)', border: '1px solid #ef4444', color: '#ef4444', padding: '12px', borderRadius: '8px' }}>
          {error}
        </div>
      )}

      <div style={{ background: 'var(--panel-bg)', borderRadius: '12px', border: '1px solid var(--border-color)', padding: '24px' }}>
        <h3 style={{ color: '#fff', marginBottom: '16px' }}>Current Variables</h3>
        
        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          {Object.entries(envVars).map(([key, value]) => (
            <div key={key} style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
              <input 
                type="text" 
                value={key} 
                disabled 
                style={{ flex: 1, padding: '10px', background: 'rgba(0,0,0,0.3)', border: '1px solid var(--border-color)', color: 'var(--text-secondary)', borderRadius: '6px' }} 
              />
              <input 
                type="text" 
                value={value} 
                onChange={(e) => handleChange(key, e.target.value)}
                style={{ flex: 2, padding: '10px', background: '#000', border: '1px solid var(--border-color)', color: '#fff', borderRadius: '6px' }} 
              />
              <button 
                onClick={() => handleDelete(key)}
                style={{ background: 'transparent', border: '1px solid #ef4444', color: '#ef4444', padding: '10px', borderRadius: '6px', cursor: 'pointer' }}
                title="Remove"
              >
                ✕
              </button>
            </div>
          ))}
          {Object.keys(envVars).length === 0 && (
            <p style={{ color: 'var(--text-secondary)', fontStyle: 'italic' }}>No environment variables found.</p>
          )}
        </div>

        <h3 style={{ color: '#fff', marginTop: '32px', marginBottom: '16px', borderTop: '1px solid var(--border-color)', paddingTop: '24px' }}>Add New Variable</h3>
        <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
          <input 
            type="text" 
            placeholder="KEY_NAME" 
            value={newKey}
            onChange={(e) => setNewKey(e.target.value)}
            style={{ flex: 1, padding: '10px', background: '#000', border: '1px solid var(--border-color)', color: '#fff', borderRadius: '6px' }} 
          />
          <input 
            type="text" 
            placeholder="Value" 
            value={newValue}
            onChange={(e) => setNewValue(e.target.value)}
            style={{ flex: 2, padding: '10px', background: '#000', border: '1px solid var(--border-color)', color: '#fff', borderRadius: '6px' }} 
          />
          <button 
            onClick={handleAddNew}
            disabled={!newKey.trim()}
            style={{ background: '#3b82f6', color: '#fff', border: 'none', padding: '10px 20px', borderRadius: '6px', fontWeight: 600, cursor: !newKey.trim() ? 'not-allowed' : 'pointer' }}
          >
            Add
          </button>
        </div>
      </div>
      
      <div style={{ padding: '16px', background: 'rgba(59, 130, 246, 0.1)', border: '1px solid rgba(59, 130, 246, 0.3)', borderRadius: '8px', color: '#93c5fd', fontSize: '0.9rem' }}>
        <strong>Note:</strong> Some environment changes may require restarting the agent-os backend to take effect fully, particularly LLM configurations if not loaded dynamically per-request.
      </div>
    </div>
  );
}
