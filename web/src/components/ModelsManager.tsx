'use client';

import React, { useState, useEffect } from 'react';
import { useAppModal } from './AppModalProvider';
import { getApiUrl } from '../utils/api';

// Common Providers configuration template
const COMMON_PROVIDERS = [
  { id: 'OPENAI', name: 'OpenAI', defaultUrl: 'https://api.openai.com/v1', defaultModel: 'gpt-4o' },
  { id: 'ANTHROPIC', name: 'Anthropic', defaultUrl: 'https://api.anthropic.com/v1', defaultModel: 'claude-3-5-sonnet-20240620' },
  { id: 'OPENROUTER', name: 'OpenRouter', defaultUrl: 'https://openrouter.ai/api/v1', defaultModel: 'anthropic/claude-3.5-sonnet' },
  { id: 'GEMINI', name: 'Google Gemini', defaultUrl: 'https://generativelanguage.googleapis.com/v1beta/openai/', defaultModel: 'gemini-1.5-pro' },
  { id: 'OLLAMA', name: 'Ollama (Local)', defaultUrl: 'http://localhost:11434/v1', defaultModel: 'llama3.1' },
  { id: 'NVIDIA', name: 'NVIDIA NIM', defaultUrl: 'https://integrate.api.nvidia.com/v1', defaultModel: 'meta/llama-3.1-70b-instruct' }
];

export default function ModelsManager() {
  const [envVars, setEnvVars] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const { showAlert } = useAppModal();

  useEffect(() => {
    fetchEnvVars();
  }, []);

  const fetchEnvVars = async () => {
    try {
      setLoading(true);
      const res = await fetch(getApiUrl('/settings/env'));
      if (!res.ok) throw new Error('Failed to fetch environment configuration');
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
      if (!res.ok) throw new Error('Failed to save configuration');
      showAlert('Thành công', 'Models configuration saved successfully! Restart the backend if necessary.');
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const updateEnv = (key: string, value: string) => {
    setEnvVars(prev => ({ ...prev, [key]: value }));
  };

  const setPrimaryProvider = (providerId: string) => {
    const p = COMMON_PROVIDERS.find(x => x.id === providerId);
    if (!p) return;
    
    // Auto-fill defaults if empty
    const currentBaseUrl = envVars['LLM_BASE_URL'] || '';
    const currentModel = envVars['LLM_MODEL'] || '';
    
    setEnvVars(prev => ({
      ...prev,
      'LLM_PROVIDER_NAME': p.name,
      'LLM_BASE_URL': currentBaseUrl ? currentBaseUrl : p.defaultUrl,
      'LLM_MODEL': currentModel ? currentModel : p.defaultModel
    }));
  };

  if (loading) return <div style={{ padding: '24px', color: '#fff' }}>Loading models configuration...</div>;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', gap: '20px', maxWidth: '900px', overflowY: 'auto', paddingRight: '8px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h1 style={{ fontSize: '1.8rem', color: '#fff', fontWeight: 700 }}>Models Manager</h1>
          <p style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>Configure primary and fallback LLMs for the Agent.</p>
        </div>
        <button 
          onClick={handleSave} 
          disabled={saving}
          style={{ background: '#2ea043', color: '#fff', border: 'none', padding: '10px 20px', borderRadius: '6px', fontWeight: 600, cursor: saving ? 'not-allowed' : 'pointer' }}
        >
          {saving ? 'Saving...' : 'Save Models Configuration'}
        </button>
      </div>

      {error && (
        <div style={{ background: 'rgba(239, 68, 68, 0.1)', border: '1px solid #ef4444', color: '#ef4444', padding: '12px', borderRadius: '8px' }}>
          {error}
        </div>
      )}

      {/* Primary Model Configuration */}
      <div style={{ background: 'var(--panel-bg)', borderRadius: '12px', border: '1px solid var(--border-color)', padding: '24px' }}>
        <h3 style={{ color: '#fff', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span style={{ color: '#3b82f6' }}>⭐</span> Primary LLM Configuration
        </h3>
        
        <div style={{ marginBottom: '20px' }}>
          <label style={{ fontSize: '13px', color: 'var(--text-secondary)', display: 'block', marginBottom: '8px' }}>Quick Select Provider</label>
          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
            {COMMON_PROVIDERS.map(p => (
              <button
                key={p.id}
                onClick={() => setPrimaryProvider(p.id)}
                style={{ 
                  background: envVars['LLM_PROVIDER_NAME'] === p.name ? 'rgba(59, 130, 246, 0.2)' : 'rgba(255,255,255,0.05)', 
                  border: `1px solid ${envVars['LLM_PROVIDER_NAME'] === p.name ? '#3b82f6' : 'var(--border-color)'}`,
                  color: envVars['LLM_PROVIDER_NAME'] === p.name ? '#93c5fd' : 'var(--text-secondary)',
                  padding: '6px 12px', borderRadius: '6px', cursor: 'pointer', fontSize: '0.85rem'
                }}
              >
                {p.name}
              </button>
            ))}
          </div>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
          <div>
            <label style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>Provider Name</label>
            <input 
              type="text" 
              value={envVars['LLM_PROVIDER_NAME'] || ''}
              onChange={(e) => updateEnv('LLM_PROVIDER_NAME', e.target.value)}
              style={{ width: '100%', padding: '10px', background: '#000', border: '1px solid var(--border-color)', color: '#fff', borderRadius: '6px' }} 
            />
          </div>
          <div>
            <label style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>Model ID</label>
            <input 
              type="text" 
              value={envVars['LLM_MODEL'] || ''}
              onChange={(e) => updateEnv('LLM_MODEL', e.target.value)}
              placeholder="e.g. gpt-4o, claude-3-5-sonnet"
              style={{ width: '100%', padding: '10px', background: '#000', border: '1px solid var(--border-color)', color: '#fff', borderRadius: '6px' }} 
            />
          </div>
          <div style={{ gridColumn: '1 / -1' }}>
            <label style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>Base URL</label>
            <input 
              type="text" 
              value={envVars['LLM_BASE_URL'] || ''}
              onChange={(e) => updateEnv('LLM_BASE_URL', e.target.value)}
              placeholder="https://api.openai.com/v1"
              style={{ width: '100%', padding: '10px', background: '#000', border: '1px solid var(--border-color)', color: '#fff', borderRadius: '6px' }} 
            />
          </div>
          <div style={{ gridColumn: '1 / -1' }}>
            <label style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>API Key</label>
            <input 
              type="password" 
              value={envVars['LLM_API_KEY'] || ''}
              onChange={(e) => updateEnv('LLM_API_KEY', e.target.value)}
              placeholder="sk-..."
              style={{ width: '100%', padding: '10px', background: '#000', border: '1px solid var(--border-color)', color: '#fff', borderRadius: '6px' }} 
            />
          </div>
        </div>
      </div>

      {/* Fallback Configuration (Optional) */}
      <div style={{ background: 'var(--panel-bg)', borderRadius: '12px', border: '1px solid var(--border-color)', padding: '24px' }}>
         <h3 style={{ color: '#fff', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span style={{ color: '#f59e0b' }}>🛡️</span> Fallback LLM (Level 1)
        </h3>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginBottom: '16px' }}>
          If the primary provider fails or rate-limits, the agent will automatically try this fallback.
        </p>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
          <div>
            <label style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>Provider Name</label>
            <input 
              type="text" 
              value={envVars['FALLBACK_1_PROVIDER'] || ''}
              onChange={(e) => updateEnv('FALLBACK_1_PROVIDER', e.target.value)}
              style={{ width: '100%', padding: '10px', background: '#000', border: '1px solid var(--border-color)', color: '#fff', borderRadius: '6px' }} 
            />
          </div>
          <div>
            <label style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>Model ID</label>
            <input 
              type="text" 
              value={envVars['FALLBACK_1_MODEL'] || ''}
              onChange={(e) => updateEnv('FALLBACK_1_MODEL', e.target.value)}
              style={{ width: '100%', padding: '10px', background: '#000', border: '1px solid var(--border-color)', color: '#fff', borderRadius: '6px' }} 
            />
          </div>
          <div style={{ gridColumn: '1 / -1' }}>
            <label style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>Base URL</label>
            <input 
              type="text" 
              value={envVars['FALLBACK_1_BASE_URL'] || ''}
              onChange={(e) => updateEnv('FALLBACK_1_BASE_URL', e.target.value)}
              style={{ width: '100%', padding: '10px', background: '#000', border: '1px solid var(--border-color)', color: '#fff', borderRadius: '6px' }} 
            />
          </div>
          <div style={{ gridColumn: '1 / -1' }}>
            <label style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>API Key</label>
            <input 
              type="password" 
              value={envVars['FALLBACK_1_API_KEY'] || ''}
              onChange={(e) => updateEnv('FALLBACK_1_API_KEY', e.target.value)}
              style={{ width: '100%', padding: '10px', background: '#000', border: '1px solid var(--border-color)', color: '#fff', borderRadius: '6px' }} 
            />
          </div>
        </div>
      </div>

    </div>
  );
}
