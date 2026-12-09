import React from 'react';

interface PersonaTabProps {
  soulContent: string;
  originalSoulContent?: string;
  agentName?: string;
  onSoulChange: (v: string) => void;
  onReset: () => void;
  onRevert?: () => void;
}

export default function PersonaTab({
  soulContent,
  originalSoulContent,
  agentName,
  onSoulChange,
  onReset,
  onRevert,
}: PersonaTabProps) {
  const isDirty = originalSoulContent !== undefined && soulContent !== originalSoulContent;

  const getEffectiveSubfolderPath = (soul: string, agent?: string): string => {
    if (soul) {
      const match = soul.match(/temp\/([a-zA-Z0-9_\-\/]+)/);
      if (match && match[1]) {
        const cleaned = match[1].replace(/["' .]/g, '').replace(/\/$/, '');
        if (cleaned && cleaned !== 'chats') {
          return `temp/${cleaned}/`;
        }
      }
    }
    const slug = (agent || 'agent').toLowerCase().replace(/[^a-z0-9_-]/g, '-');
    if (slug === 'default') {
      return 'temp/chats/default/';
    }
    return `temp/chats/${slug}/`;
  };

  const activeTempPath = getEffectiveSubfolderPath(soulContent, agentName);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', height: '100%' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h3 style={{ fontSize: '1.4rem', fontWeight: 700, color: 'var(--text-primary)', margin: 0 }}>Persona</h3>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginTop: '4px' }}>
            Định nghĩa tính cách, văn phong và chỉ dẫn hoạt động cho Agent qua SOUL.md
          </p>
        </div>
        <div style={{ display: 'flex', gap: '8px' }}>
          {isDirty && onRevert && (
            <button
              onClick={onRevert}
              type="button"
              style={{
                background: 'rgba(255, 193, 7, 0.15)',
                border: '1px solid rgba(255, 193, 7, 0.4)',
                borderRadius: '6px',
                color: '#ffc107',
                padding: '6px 12px',
                fontSize: '0.85rem',
                fontWeight: 600,
                cursor: 'pointer',
              }}
            >
              Khôi phục chưa lưu
            </button>
          )}
          <button
            onClick={onReset}
            type="button"
            style={{
              background: 'rgba(255,255,255,0.06)',
              border: '1px solid var(--border-color)',
              borderRadius: '6px',
              color: 'var(--text-primary)',
              padding: '6px 12px',
              fontSize: '0.85rem',
              fontWeight: 600,
              cursor: 'pointer',
            }}
          >
            Reset Mặc định
          </button>
        </div>
      </div>

      <textarea
        value={soulContent}
        onChange={(e) => onSoulChange(e.target.value)}
        placeholder="Nhập tính cách và quy tắc của Agent..."
        style={{
          flex: 1,
          background: 'var(--input-bg)',
          border: '1px solid var(--border-color)',
          borderRadius: '8px',
          padding: '16px',
          color: 'var(--text-primary)',
          fontFamily: 'monospace',
          fontSize: '0.9rem',
          resize: 'none',
          height: '280px',
          outline: 'none',
        }}
      />

      <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
        <span>
          💡 File này được nạp mỗi khi mở phiên làm việc mới. Dùng nó để định nghĩa phong cách giao tiếp và các quy tắc đứng tên cho Agent.
        </span>
        <span style={{ opacity: 0.85 }}>
          📁 Thư mục tạm output: <code style={{ color: 'var(--accent-color)', background: 'rgba(255,255,255,0.05)', padding: '2px 6px', borderRadius: '4px' }}>{activeTempPath}</code> (Hệ thống tự động điều hướng đúng vị trí này kể cả khi không viết quy tắc folder trong Persona).
        </span>
      </div>
    </div>
  );
}
