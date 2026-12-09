'use client';

import React from 'react';

interface CreatePhaseModalProps {
  onClose: () => void;
  onCreate: (name: string) => Promise<void>;
}

export default function CreatePhaseModal({ onClose, onCreate }: CreatePhaseModalProps) {
  const [name, setName] = React.useState('');
  const [loading, setLoading] = React.useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    setLoading(true);
    try {
      await onCreate(name.trim());
      onClose();
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      style={{
        position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
        background: 'rgba(0,0,0,0.5)', zIndex: 1000,
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        backdropFilter: 'blur(4px)',
      }}
      onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}
    >
      <div style={{
        background: 'var(--bg-color)', width: '420px', maxWidth: '92vw',
        borderRadius: '12px', boxShadow: '0 8px 32px rgba(0,0,0,0.2)', overflow: 'hidden',
      }}>
        <div style={{
          padding: '14px 20px', borderBottom: '1px solid var(--border-color)',
          display: 'flex', justifyContent: 'space-between', alignItems: 'center',
          background: 'var(--header-bg)',
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span style={{ fontSize: '1.1rem' }}>📍</span>
            <h3 style={{ margin: 0, fontSize: '0.95rem', fontWeight: 700, color: 'var(--text-primary)' }}>
              Thêm Giai Đoạn
            </h3>
          </div>
          <button onClick={onClose} style={{
            background: 'transparent', border: 'none',
            color: 'var(--text-secondary)', cursor: 'pointer', fontSize: '1.2rem', lineHeight: 1,
          }}>×</button>
        </div>

        <form onSubmit={handleSubmit} style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <div>
            <label style={{ display: 'block', marginBottom: '6px', fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-primary)' }}>
              Tên giai đoạn *
            </label>
            <input
              autoFocus
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="VD: Giai đoạn 1 - Phân tích yêu cầu"
              style={{
                width: '100%', padding: '8px 12px', borderRadius: '6px',
                border: '1px solid var(--border-color)', background: 'var(--panel-bg)',
                color: 'var(--text-primary)', fontSize: '0.9rem', boxSizing: 'border-box',
              }}
            />
          </div>

          <div style={{ display: 'flex', gap: '10px', justifyContent: 'flex-end', marginTop: '4px' }}>
            <button type="button" onClick={onClose} style={{
              padding: '8px 16px', borderRadius: '6px', border: '1px solid var(--border-color)',
              background: 'transparent', color: 'var(--text-primary)', cursor: 'pointer', fontSize: '0.85rem',
            }}>Hủy</button>
            <button type="submit" disabled={loading || !name.trim()} style={{
              padding: '8px 18px', borderRadius: '6px', border: 'none',
              background: loading ? 'var(--text-secondary)' : 'var(--accent-color)',
              color: '#fff', fontWeight: 600, cursor: loading ? 'default' : 'pointer', fontSize: '0.85rem',
            }}>{loading ? 'Đang tạo...' : 'Tạo'}</button>
          </div>
        </form>
      </div>
    </div>
  );
}
