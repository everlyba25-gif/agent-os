import React from 'react';
import { Profile, getAvatarStyle } from '../../lib/agents-types';

interface ProfileCardProps {
  profile: Profile;
  skillsCount: number;
  defaultLlm: Record<string, any> | null;
  onEdit: (profile: Profile) => void;
  onDelete: (name: string) => void;
  onActivate: (name: string) => void;
}

const ChatIcon = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
  </svg>
);

const EditIcon = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path>
    <path d="M18.5 2.5a2.121 2.121 0 1 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path>
  </svg>
);

const TrashIcon = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <polyline points="3 6 5 6 21 6"></polyline>
    <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
  </svg>
);

export default function ProfileCard({
  profile,
  skillsCount,
  defaultLlm,
  onEdit,
  onDelete,
  onActivate,
}: ProfileCardProps) {
  const avatar = getAvatarStyle(profile.name, profile.color);
  const isActive = profile.is_active === 1;

  return (
    <div
      style={{
        background: 'var(--panel-bg)',
        borderRadius: '16px',
        border: isActive ? `2px solid ${avatar.bg}` : '1px solid var(--border-color)',
        padding: '24px',
        display: 'flex',
        flexDirection: 'column',
        gap: '20px',
        position: 'relative',
        boxShadow: isActive ? `0 8px 24px ${avatar.bg}22` : 'none',
        transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
      }}
    >
      {isActive && (
        <span style={{
          position: 'absolute',
          top: '12px',
          right: '12px',
          background: avatar.bg,
          color: '#fff',
          fontSize: '0.75rem',
          fontWeight: 700,
          padding: '2px 8px',
          borderRadius: '4px',
          letterSpacing: '0.5px',
        }}>
          Active
        </span>
      )}

      {/* Card Header */}
      <div style={{ display: 'flex', gap: '16px', alignItems: 'center' }}>
        <div style={{
          width: '48px',
          height: '48px',
          borderRadius: '50%',
          background: avatar.bg,
          color: avatar.text,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          fontWeight: 700,
          fontSize: '1.25rem',
          position: 'relative',
        }}>
          {profile.name.charAt(0).toUpperCase()}
          <span style={{
            position: 'absolute',
            bottom: '0',
            right: '0',
            width: '12px',
            height: '12px',
            borderRadius: '50%',
            background: '#3fb950',
            border: '2px solid var(--panel-bg)',
          }} />
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', flex: 1 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span style={{ fontWeight: 700, fontSize: '1.2rem', color: 'var(--text-primary)' }}>
              {profile.name}
            </span>
            <button
              onClick={() => onEdit(profile)}
              style={{ background: 'transparent', border: 'none', color: 'var(--text-secondary)', cursor: 'pointer', padding: '2px' }}
              title="Chỉnh sửa cấu hình"
            >
              <EditIcon />
            </button>
            {profile.name !== 'default' && (
              <button
                onClick={() => onDelete(profile.name)}
                style={{ background: 'transparent', border: 'none', color: '#ff6b6b', cursor: 'pointer', padding: '2px' }}
                title="Xóa Agent Profile"
              >
                <TrashIcon />
              </button>
            )}
          </div>
          <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>{profile.provider}</span>
        </div>
      </div>

      {/* Card Info details */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', borderTop: '1px solid var(--border-color)', paddingTop: '16px' }}>
        <div style={{ display: 'flex', flexDirection: 'column' }}>
          <span style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Model</span>
          <span style={{ fontSize: '0.95rem', fontWeight: 700, color: 'var(--text-primary)', marginTop: '2px' }}>
            {profile.provider === 'Default (Models Manager)' ? (defaultLlm?.model || 'System Default') : profile.model}
          </span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '16px', marginTop: '4px', fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
          <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{ width: '6px', height: '6px', borderRadius: '50%', background: 'var(--text-secondary)' }}></span>
            {skillsCount} skills
          </span>
          <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{
              width: '6px',
              height: '6px',
              borderRadius: '50%',
              background: profile.gateway_status === 'running' ? '#3fb950' : 'var(--text-secondary)',
            }}></span>
            {profile.gateway_status === 'running' ? 'Gateway running' : 'Gateway off'}
          </span>
        </div>
      </div>

      {/* Footer Activation Button */}
      <button
        onClick={() => onActivate(profile.name)}
        style={{
          width: '100%',
          padding: '10px',
          borderRadius: '8px',
          border: isActive ? 'none' : '1px solid var(--border-color)',
          background: isActive ? avatar.bg : 'transparent',
          color: isActive ? '#fff' : 'var(--text-primary)',
          fontWeight: 600,
          cursor: 'pointer',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          gap: '8px',
          transition: 'all 0.2s ease',
        }}
        onMouseEnter={(e) => {
          if (!isActive) e.currentTarget.style.background = 'rgba(255,255,255,0.05)';
        }}
        onMouseLeave={(e) => {
          if (!isActive) e.currentTarget.style.background = 'transparent';
        }}
      >
        <ChatIcon />
        {isActive ? 'Chat Now' : 'Chat'}
      </button>
    </div>
  );
}
