'use client';

import React, { useState } from 'react';
import { X, FolderPlus, HardDrive, Check, Loader2 } from 'lucide-react';
import { getApiUrl } from '../../../utils/api';
import { SpaceItem } from '../hooks/useSpaceData';

export interface CreateSpaceModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSpaceCreated: (newSpace: SpaceItem) => void;
}

export default function CreateSpaceModal({
  isOpen,
  onClose,
  onSpaceCreated,
}: CreateSpaceModalProps) {
  const [name, setName] = useState<string>('');
  const [description, setDescription] = useState<string>('');
  const [icon, setIcon] = useState<string>('folder');
  const [color, setColor] = useState<string>('#0969da');
  const [mountPath, setMountPath] = useState<string>('');
  const [isMountEnabled, setIsMountEnabled] = useState<boolean>(false);
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) {
      setError('Vui lòng nhập tên Space');
      return;
    }

    setIsSubmitting(true);
    setError(null);

    try {
      const res = await fetch(getApiUrl('/api/spaces'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: name.trim(),
          description: description.trim(),
          icon,
          color,
        }),
      });

      if (!res.ok) throw new Error(`HTTP ${res.status}: Tạo Space thất bại`);
      const data = await res.json();
      const createdSpace: SpaceItem = data.space || data;

      // If mount path enabled, mount immediately
      if (isMountEnabled && mountPath.trim()) {
        try {
          await fetch(getApiUrl(`/api/spaces/${createdSpace.id}/mount`), {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              mount_path: mountPath.trim(),
              sync_mode: 'bidirectional',
            }),
          });
        } catch (mErr) {
          console.warn('Mount space path error:', mErr);
        }
      }

      onSpaceCreated(createdSpace);
      onClose();
    } catch (err: any) {
      console.error('Error creating space:', err);
      setError(err.message || 'Không thể tạo Living Space');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div
      className="ls-modal-backdrop"
      style={{
        position: 'fixed',
        inset: 0,
        zIndex: 2000,
        background: 'var(--modal-backdrop, rgba(15, 23, 42, 0.45))',
        backdropFilter: 'blur(8px)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '16px',
        boxSizing: 'border-box',
      }}
    >
      <div
        className="ls-modal-card"
        style={{
          background: 'var(--panel-bg, #ffffff)',
          border: '1px solid var(--border-color, #d0d7de)',
          borderRadius: '16px',
          width: '500px',
          maxWidth: '100%',
          maxHeight: '90vh',
          display: 'flex',
          flexDirection: 'column',
          boxShadow: '0 24px 48px rgba(0, 0, 0, 0.25)',
          overflow: 'hidden',
          boxSizing: 'border-box',
        }}
      >
        <div
          className="ls-modal-header"
          style={{
            padding: '16px 20px',
            borderBottom: '1px solid var(--border-color, #d0d7de)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            background: 'var(--card-bg, #ffffff)',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <div
              style={{
                width: '32px',
                height: '32px',
                borderRadius: '8px',
                background: 'rgba(9, 105, 218, 0.1)',
                color: 'var(--accent-color, #0969da)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <FolderPlus size={18} />
            </div>
            <h2 style={{ margin: 0, fontSize: '0.95rem', fontWeight: 700, color: 'var(--text-primary, #24292f)' }}>
              Tạo Living Space Mới
            </h2>
          </div>
          <button
            onClick={onClose}
            style={{
              background: 'transparent',
              border: 'none',
              cursor: 'pointer',
              padding: '4px',
              borderRadius: '6px',
              color: 'var(--text-secondary, #57606a)',
              display: 'flex',
              alignItems: 'center',
            }}
          >
            <X size={16} />
          </button>
        </div>

        <form onSubmit={handleSubmit} style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '16px', fontSize: '0.82rem' }}>
          {error && (
            <div
              style={{
                padding: '10px 12px',
                background: 'rgba(209, 36, 47, 0.08)',
                border: '1px solid rgba(209, 36, 47, 0.2)',
                borderRadius: '8px',
                color: '#cf222e',
                fontWeight: 600,
                fontSize: '0.8rem',
              }}
            >
              {error}
            </div>
          )}

          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <label style={{ fontWeight: 600, color: 'var(--text-primary, #24292f)' }}>
              Tên Không Gian <span style={{ color: '#cf222e' }}>*</span>
            </label>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="VD: Nghiên Cứu Thị Trường, Tiểu Thuyết Sci-Fi..."
              className="ls-form-input"
              style={{
                width: '100%',
                padding: '8px 12px',
                borderRadius: '8px',
                border: '1px solid var(--border-color, #d0d7de)',
                background: 'var(--input-bg, #ffffff)',
                color: 'var(--text-primary, #24292f)',
                fontSize: '0.84rem',
                outline: 'none',
                boxSizing: 'border-box',
              }}
            />
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <label style={{ fontWeight: 600, color: 'var(--text-primary, #24292f)' }}>
              Mô tả mục tiêu
            </label>
            <textarea
              rows={2}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Ghi chú mục đích sử dụng của Living Space này..."
              className="ls-form-input"
              style={{
                width: '100%',
                padding: '8px 12px',
                borderRadius: '8px',
                border: '1px solid var(--border-color, #d0d7de)',
                background: 'var(--input-bg, #ffffff)',
                color: 'var(--text-primary, #24292f)',
                fontSize: '0.84rem',
                outline: 'none',
                resize: 'none',
                boxSizing: 'border-box',
              }}
            />
          </div>

          {/* Disk Mirroring Section (Pillar 2) */}
          <div style={{ paddingTop: '10px', borderTop: '1px solid var(--border-color, #d0d7de)' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
              <label style={{ fontWeight: 600, color: 'var(--text-primary, #24292f)', display: 'flex', alignItems: 'center', gap: '6px', cursor: 'pointer' }}>
                <HardDrive size={15} style={{ color: '#10b981' }} />
                <span>Phản Chiếu Ổ Đĩa (Disk Mirroring)</span>
              </label>
              <input
                type="checkbox"
                checked={isMountEnabled}
                onChange={(e) => setIsMountEnabled(e.target.checked)}
                style={{ width: '16px', height: '16px', cursor: 'pointer' }}
              />
            </div>

            {isMountEnabled && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                <input
                  type="text"
                  value={mountPath}
                  onChange={(e) => setMountPath(e.target.value)}
                  placeholder="/Users/username/Projects/my-space hoặc ./docs"
                  className="ls-form-input"
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    borderRadius: '8px',
                    border: '1px solid var(--border-color, #d0d7de)',
                    background: 'var(--input-bg, #ffffff)',
                    color: 'var(--text-primary, #24292f)',
                    fontSize: '0.82rem',
                    fontFamily: 'monospace',
                    outline: 'none',
                    boxSizing: 'border-box',
                  }}
                />
                <p style={{ margin: 0, fontSize: '0.74rem', color: 'var(--text-secondary, #57606a)' }}>
                  Tự động đồng bộ 2 chiều các file Markdown giữa thư mục trên máy và Living Space.
                </p>
              </div>
            )}
          </div>

          <div style={{ paddingTop: '12px', display: 'flex', alignItems: 'center', justifyContent: 'flex-end', gap: '10px' }}>
            <button
              type="button"
              onClick={onClose}
              className="ls-btn ls-btn-secondary"
              style={{
                padding: '8px 16px',
                borderRadius: '8px',
                border: '1px solid var(--border-color, #d0d7de)',
                background: 'var(--panel-bg, #ffffff)',
                color: 'var(--text-secondary, #57606a)',
                fontWeight: 600,
                fontSize: '0.82rem',
                cursor: 'pointer',
              }}
            >
              Hủy
            </button>
            <button
              type="submit"
              disabled={isSubmitting}
              className="ls-btn ls-btn-primary"
              style={{
                padding: '8px 18px',
                borderRadius: '8px',
                border: 'none',
                background: 'var(--accent-color, #0969da)',
                color: '#ffffff',
                fontWeight: 600,
                fontSize: '0.82rem',
                cursor: isSubmitting ? 'not-allowed' : 'pointer',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '6px',
              }}
            >
              {isSubmitting ? (
                <>
                  <Loader2 size={13} className="animate-spin" />
                  <span>Đang tạo...</span>
                </>
              ) : (
                <>
                  <Check size={14} />
                  <span>Tạo Space</span>
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
