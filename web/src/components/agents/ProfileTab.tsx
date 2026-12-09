import React from 'react';
import { COLORS_PALETTE, PROVIDER_OPTIONS } from '../../lib/agents-types';

interface ProfileTabProps {
  name: string;
  editingProfile: boolean;
  provider: string;
  model: string;
  baseUrl: string;
  apiKey: string;
  selectedColor: string;
  llmTimeout: number;
  defaultLlm: Record<string, any> | null;
  isDefaultProvider: boolean;
  onNameChange: (v: string) => void;
  onProviderChange: (v: string) => void;
  onModelChange: (v: string) => void;
  onBaseUrlChange: (v: string) => void;
  onApiKeyChange: (v: string) => void;
  onColorChange: (v: string) => void;
  onLlmTimeoutChange: (v: number) => void;
}

const inputStyle: React.CSSProperties = {
  background: 'var(--input-bg)',
  border: '1px solid var(--border-color)',
  borderRadius: '8px',
  padding: '10px 14px',
  color: 'var(--text-primary)',
  fontSize: '0.95rem',
  outline: 'none',
};

const labelStyle: React.CSSProperties = {
  fontSize: '0.85rem',
  color: 'var(--text-secondary)',
  fontWeight: 600,
};

export default function ProfileTab({
  name,
  editingProfile,
  provider,
  model,
  baseUrl,
  apiKey,
  selectedColor,
  llmTimeout,
  defaultLlm,
  isDefaultProvider,
  onNameChange,
  onProviderChange,
  onModelChange,
  onBaseUrlChange,
  onApiKeyChange,
  onColorChange,
  onLlmTimeoutChange,
}: ProfileTabProps) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Avatar Display & Name Input */}
      <div style={{ display: 'flex', gap: '24px', alignItems: 'center' }}>
        <div style={{
          width: '90px',
          height: '90px',
          borderRadius: '50%',
          background: selectedColor,
          color: '#fff',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          fontWeight: 700,
          fontSize: '2.5rem',
          position: 'relative',
        }}>
          {(name || 'C').charAt(0).toUpperCase()}
          <span style={{
            position: 'absolute',
            bottom: '4px',
            right: '4px',
            width: '18px',
            height: '18px',
            borderRadius: '50%',
            background: '#3fb950',
            border: '3px solid var(--panel-bg)',
          }} />
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', flex: 1 }}>
          {editingProfile ? (
            <h3 style={{ fontSize: '1.8rem', fontWeight: 700, color: 'var(--text-primary)', margin: 0 }}>
              {name}
            </h3>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
              <label style={{ ...labelStyle }}>Tên Profile</label>
              <input
                type="text"
                value={name}
                onChange={(e) => onNameChange(e.target.value)}
                placeholder="Ví dụ: coder"
                style={{ ...inputStyle, maxWidth: '300px' }}
                required
              />
            </div>
          )}
          <button
            style={{
              background: 'rgba(255,255,255,0.06)',
              border: '1px solid var(--border-color)',
              color: 'var(--text-primary)',
              borderRadius: '6px',
              padding: '6px 12px',
              fontSize: '0.85rem',
              fontWeight: 600,
              cursor: 'pointer',
              alignSelf: 'flex-start',
            }}
          >
            Upload image
          </button>
        </div>
      </div>

      {/* Status Badges */}
      <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap', marginTop: '8px' }}>
        <div style={badgeStyle}>
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><rect x="2" y="2" width="20" height="8" rx="2" ry="2"></rect><rect x="2" y="14" width="20" height="8" rx="2" ry="2"></rect><line x1="6" y1="6" x2="6.01" y2="6"></line><line x1="6" y1="18" x2="6.01" y2="18"></line></svg>
          <span>Auto</span>
        </div>

        <div style={badgeStyle}>
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><path d="M9.59 4.59A2 2 0 1 1 11 8H2m10.59 11.41A2 2 0 1 0 14 16H2m15.59-5.41A2 2 0 1 1 19 14H2"></path></svg>
          <span>{provider === 'Default (Models Manager)' ? (defaultLlm?.model || 'Mặc định') : (model || 'No model set')}</span>
        </div>

        <div style={badgeStyle}>
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"></path></svg>
          <span>skills</span>
        </div>

        <div style={{ ...badgeStyle, background: 'rgba(63, 185, 80, 0.1)', border: '1px solid rgba(63, 185, 80, 0.2)', color: '#3fb950', fontWeight: 600 }}>
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><path d="M12 20V10M18 20V4M6 20v-4"></path></svg>
          <span>Gateway running</span>
        </div>
      </div>

      {/* LLM selection fields */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px', marginTop: '10px' }}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
          <label style={{ ...labelStyle }}>
            LLM Provider {provider === 'Default (Models Manager)' && defaultLlm && `(${defaultLlm.provider})`}
          </label>
          <select
            value={provider}
            onChange={(e) => onProviderChange(e.target.value)}
            style={{ ...inputStyle }}
          >
            {PROVIDER_OPTIONS.map((opt) => (
              <option key={opt} value={opt}>{opt}</option>
            ))}
          </select>
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
          <label style={{ ...labelStyle }}>LLM Model</label>
          <input
            type="text"
            value={provider === 'Default (Models Manager)' ? (defaultLlm?.model || '') : model}
            onChange={(e) => onModelChange(e.target.value)}
            placeholder={provider === 'Default (Models Manager)' ? "Mặc định hệ thống" : "Ví dụ: openrouter/owl-alpha"}
            style={inputStyle}
            disabled={isDefaultProvider}
            required={!isDefaultProvider}
          />
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
          <label style={{ ...labelStyle }}>Base URL</label>
          <input
            type="text"
            value={provider === 'Default (Models Manager)' ? (defaultLlm?.base_url || '') : baseUrl}
            onChange={(e) => onBaseUrlChange(e.target.value)}
            placeholder={provider === 'Default (Models Manager)' ? "Tự động lấy của hệ thống" : "Ví dụ: https://api.openai.com/v1"}
            style={inputStyle}
            disabled={isDefaultProvider}
          />
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
          <label style={{ ...labelStyle }}>API Key</label>
          <input
            type="password"
            value={provider === 'Default (Models Manager)' ? (defaultLlm?.has_api_key ? '••••••••••••••••••••••••••••••••' : '') : apiKey}
            onChange={(e) => onApiKeyChange(e.target.value)}
            placeholder={provider === 'Default (Models Manager)' ? "Tự động lấy của hệ thống" : "Nhập API Key"}
            style={inputStyle}
            disabled={isDefaultProvider}
          />
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
          <label style={{ ...labelStyle }}>Timeout kết nối LLM (Giây)</label>
          <input
            type="number"
            min={1}
            max={600}
            value={llmTimeout}
            onChange={(e) => onLlmTimeoutChange(Number(e.target.value))}
            placeholder="Mặc định: 15"
            style={inputStyle}
            required
          />
        </div>
      </div>

      {/* Color Palette Grid */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', marginTop: '8px' }}>
        <span style={{ fontSize: '0.9rem', color: 'var(--text-primary)', fontWeight: 600 }}>Color</span>
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(11, 1fr)',
          gap: '12px',
          maxWidth: '500px',
        }}>
          {COLORS_PALETTE.map((c) => {
            const isSelected = selectedColor === c;
            return (
              <button
                key={c}
                onClick={() => onColorChange(c)}
                style={{
                  width: '28px',
                  height: '28px',
                  borderRadius: '50%',
                  background: c,
                  border: isSelected ? '2px solid var(--text-primary)' : '2px solid transparent',
                  cursor: 'pointer',
                  padding: 0,
                  boxShadow: isSelected ? '0 0 8px rgba(255,255,255,0.3)' : 'none',
                  transition: 'transform 0.1s',
                }}
                onMouseEnter={(e) => e.currentTarget.style.transform = 'scale(1.15)'}
                onMouseLeave={(e) => e.currentTarget.style.transform = 'scale(1)'}
              />
            );
          })}
        </div>
      </div>
    </div>
  );
}

const badgeStyle: React.CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: '6px',
  background: 'rgba(255,255,255,0.06)',
  border: '1px solid var(--border-color)',
  padding: '6px 14px',
  borderRadius: '20px',
  fontSize: '0.85rem',
  color: 'var(--text-primary)',
};
