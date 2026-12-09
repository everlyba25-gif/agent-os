"use client";

import React from 'react';
import { Mail, Server, Network, Sun, Moon, Save, RefreshCw } from 'lucide-react';

interface SettingsGeneralProps {
  emailSettings: Record<string, string>;
  setEmailSettings: React.Dispatch<React.SetStateAction<Record<string, string>>>;
  emailLoading: boolean;
  onSaveEmailSettings: () => Promise<void>;
  systemdActive: boolean;
  onToggleSystemd: () => void;
  theme: 'light' | 'dark';
  onToggleTheme: () => void;
}

export default function SettingsGeneral({
  emailSettings,
  setEmailSettings,
  emailLoading,
  onSaveEmailSettings,
  systemdActive,
  onToggleSystemd,
  theme,
  onToggleTheme,
}: SettingsGeneralProps) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px', padding: '4px 8px' }}>
      <div>
        <h3 style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--text-primary)', margin: 0 }}>
          Cấu hình chung & Dịch vụ
        </h3>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginTop: '4px', marginBottom: 0 }}>
          Quản lý cấu hình Email, dịch vụ tự khởi động hệ thống và giao diện hiển thị.
        </p>
      </div>

      {/* Theme setting section */}
      <div style={{
        background: 'var(--panel-bg)',
        border: '1px solid var(--border-color)',
        borderRadius: '12px',
        padding: '18px 20px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div style={{
            width: '36px',
            height: '36px',
            borderRadius: '8px',
            background: 'var(--hover-bg)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: 'var(--accent-color)'
          }}>
            {theme === 'dark' ? <Moon size={18} /> : <Sun size={18} />}
          </div>
          <div>
            <strong style={{ color: 'var(--text-primary)', fontSize: '0.95rem', display: 'block' }}>
              Giao diện hệ thống
            </strong>
            <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
              Đang sử dụng giao diện {theme === 'dark' ? 'Tối (Dark Mode)' : 'Sáng (Light Mode)'}
            </span>
          </div>
        </div>
        <button
          onClick={onToggleTheme}
          style={{
            background: 'var(--hover-bg)',
            border: '1px solid var(--border-color)',
            borderRadius: '8px',
            padding: '8px 14px',
            fontSize: '0.85rem',
            fontWeight: 500,
            color: 'var(--text-primary)',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '8px'
          }}
        >
          {theme === 'dark' ? <Sun size={15} /> : <Moon size={15} />}
          <span>Chuyển sang {theme === 'dark' ? 'Light' : 'Dark'}</span>
        </button>
      </div>

      {/* Form Cấu hình Email SMTP/IMAP */}
      <div style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', borderRadius: '12px', padding: '20px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '8px' }}>
          <Mail size={18} style={{ color: 'var(--accent-color)' }} />
          <h4 style={{ color: 'var(--text-primary)', fontSize: '1rem', fontWeight: 600, margin: 0 }}>
            Cấu hình Email SMTP & IMAP (.env)
          </h4>
        </div>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginBottom: '16px', lineHeight: '1.5' }}>
          Cấu hình các tham số email trực tiếp vào file <code style={{ color: 'var(--accent-color)', background: 'var(--hover-bg)', padding: '2px 6px', borderRadius: '4px' }}>.env</code>.
        </p>

        {emailLoading ? (
          <div style={{ color: 'var(--text-secondary)', padding: '24px 0', textAlign: 'center', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px' }}>
            <RefreshCw size={16} className="animate-spin" />
            <span>Đang tải cấu hình email...</span>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {/* IMAP Section */}
            <div>
              <div style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--accent-color)', marginBottom: '10px', paddingBottom: '4px', borderBottom: '1px solid var(--border-color)' }}>
                Cấu hình nhận thư (IMAP)
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.78rem', color: 'var(--text-secondary)', marginBottom: '4px' }}>IMAP Host</label>
                  <input
                    type="text"
                    value={emailSettings.imap_host || ''}
                    onChange={(e) => setEmailSettings(p => ({ ...p, imap_host: e.target.value }))}
                    placeholder="imap.example.com"
                    style={{ width: '100%', padding: '8px 12px', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '6px', color: 'var(--text-primary)', outline: 'none', fontSize: '0.85rem' }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.78rem', color: 'var(--text-secondary)', marginBottom: '4px' }}>IMAP Port</label>
                  <input
                    type="text"
                    value={emailSettings.imap_port || ''}
                    onChange={(e) => setEmailSettings(p => ({ ...p, imap_port: e.target.value }))}
                    placeholder="993"
                    style={{ width: '100%', padding: '8px 12px', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '6px', color: 'var(--text-primary)', outline: 'none', fontSize: '0.85rem' }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.78rem', color: 'var(--text-secondary)', marginBottom: '4px' }}>IMAP User / Email</label>
                  <input
                    type="text"
                    value={emailSettings.imap_user || ''}
                    onChange={(e) => setEmailSettings(p => ({ ...p, imap_user: e.target.value }))}
                    placeholder="agent@example.com"
                    style={{ width: '100%', padding: '8px 12px', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '6px', color: 'var(--text-primary)', outline: 'none', fontSize: '0.85rem' }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.78rem', color: 'var(--text-secondary)', marginBottom: '4px' }}>IMAP Password / App Key</label>
                  <input
                    type="password"
                    value={emailSettings.imap_pass || ''}
                    onChange={(e) => setEmailSettings(p => ({ ...p, imap_pass: e.target.value }))}
                    placeholder="••••••••••••"
                    style={{ width: '100%', padding: '8px 12px', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '6px', color: 'var(--text-primary)', outline: 'none', fontSize: '0.85rem' }}
                  />
                </div>
              </div>
            </div>

            {/* SMTP Section */}
            <div>
              <div style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--accent-color)', marginBottom: '10px', paddingBottom: '4px', borderBottom: '1px solid var(--border-color)' }}>
                Cấu hình gửi thư (SMTP)
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.78rem', color: 'var(--text-secondary)', marginBottom: '4px' }}>SMTP Host</label>
                  <input
                    type="text"
                    value={emailSettings.smtp_host || ''}
                    onChange={(e) => setEmailSettings(p => ({ ...p, smtp_host: e.target.value }))}
                    placeholder="smtp.example.com"
                    style={{ width: '100%', padding: '8px 12px', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '6px', color: 'var(--text-primary)', outline: 'none', fontSize: '0.85rem' }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.78rem', color: 'var(--text-secondary)', marginBottom: '4px' }}>SMTP Port</label>
                  <input
                    type="text"
                    value={emailSettings.smtp_port || ''}
                    onChange={(e) => setEmailSettings(p => ({ ...p, smtp_port: e.target.value }))}
                    placeholder="587 hoặc 465"
                    style={{ width: '100%', padding: '8px 12px', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '6px', color: 'var(--text-primary)', outline: 'none', fontSize: '0.85rem' }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.78rem', color: 'var(--text-secondary)', marginBottom: '4px' }}>SMTP User</label>
                  <input
                    type="text"
                    value={emailSettings.smtp_user || ''}
                    onChange={(e) => setEmailSettings(p => ({ ...p, smtp_user: e.target.value }))}
                    placeholder="agent@example.com"
                    style={{ width: '100%', padding: '8px 12px', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '6px', color: 'var(--text-primary)', outline: 'none', fontSize: '0.85rem' }}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.78rem', color: 'var(--text-secondary)', marginBottom: '4px' }}>SMTP Password</label>
                  <input
                    type="password"
                    value={emailSettings.smtp_pass || ''}
                    onChange={(e) => setEmailSettings(p => ({ ...p, smtp_pass: e.target.value }))}
                    placeholder="••••••••••••"
                    style={{ width: '100%', padding: '8px 12px', background: 'var(--input-bg)', border: '1px solid var(--border-color)', borderRadius: '6px', color: 'var(--text-primary)', outline: 'none', fontSize: '0.85rem' }}
                  />
                </div>
              </div>
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '6px' }}>
              <button
                onClick={onSaveEmailSettings}
                style={{
                  background: 'var(--accent-color)',
                  color: '#ffffff',
                  border: 'none',
                  borderRadius: '8px',
                  padding: '8px 20px',
                  fontSize: '0.88rem',
                  fontWeight: 600,
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px'
                }}
              >
                <Save size={16} />
                <span>Lưu cấu hình Email</span>
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Systemd Daemon Auto-start */}
      <div style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', borderRadius: '12px', padding: '20px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '8px' }}>
          <Server size={18} style={{ color: 'var(--accent-color)' }} />
          <h4 style={{ color: 'var(--text-primary)', fontSize: '1rem', fontWeight: 600, margin: 0 }}>
            Systemd Auto-start Service
          </h4>
        </div>
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginBottom: '16px', lineHeight: '1.5' }}>
          Tự động khởi chạy các tiến trình ngầm Agent-OS khi máy chủ hoặc hệ điều hành khởi động.
        </p>
        <div style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          background: 'var(--hover-bg)',
          padding: '14px 16px',
          borderRadius: '8px',
          border: '1px solid var(--border-color)'
        }}>
          <div>
            <strong style={{ color: 'var(--text-primary)', display: 'block', fontSize: '0.9rem' }}>
              Trạng thái dịch vụ nền
            </strong>
            <span style={{ fontSize: '0.8rem', color: systemdActive ? '#2ea043' : 'var(--text-secondary)' }}>
              {systemdActive ? 'Hoạt động (Active / running)' : 'Đã tạm dừng (Disabled)'}
            </span>
          </div>
          <button
            onClick={onToggleSystemd}
            style={{
              background: systemdActive ? '#f85149' : '#2ea043',
              color: '#ffffff',
              border: 'none',
              borderRadius: '6px',
              padding: '7px 14px',
              fontSize: '0.82rem',
              fontWeight: 600,
              cursor: 'pointer'
            }}
          >
            {systemdActive ? 'Tắt dịch vụ' : 'Bật dịch vụ'}
          </button>
        </div>
      </div>

      {/* Network Bridge Status */}
      <div style={{ background: 'var(--panel-bg)', border: '1px solid var(--border-color)', borderRadius: '12px', padding: '20px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '12px' }}>
          <Network size={18} style={{ color: 'var(--accent-color)' }} />
          <h4 style={{ color: 'var(--text-primary)', fontSize: '1rem', fontWeight: 600, margin: 0 }}>
            Trạng thái Network Bridge
          </h4>
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '0.85rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', padding: '8px 12px', background: 'var(--hover-bg)', borderRadius: '6px' }}>
            <span style={{ color: 'var(--text-secondary)' }}>API Endpoint:</span>
            <code style={{ color: 'var(--accent-color)', fontWeight: 600 }}>http://127.0.0.1:8050</code>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between', padding: '8px 12px', background: 'var(--hover-bg)', borderRadius: '6px' }}>
            <span style={{ color: 'var(--text-secondary)' }}>Web UI Server:</span>
            <code style={{ color: 'var(--accent-color)', fontWeight: 600 }}>http://localhost:5020</code>
          </div>
        </div>
      </div>
    </div>
  );
}
