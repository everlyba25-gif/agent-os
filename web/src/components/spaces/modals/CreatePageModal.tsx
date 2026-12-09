'use client';

import React, { useState } from 'react';
import { X, FilePlus, Check, Loader2 } from 'lucide-react';
import { getApiUrl } from '../../../utils/api';
import { PageItem } from '../hooks/useSpaceData';

export interface CreatePageModalProps {
  isOpen: boolean;
  onClose: () => void;
  spaceId: string;
  spaceName: string;
  parentId?: string | null;
  onPageCreated: (newPage: PageItem) => void;
}

export default function CreatePageModal({
  isOpen,
  onClose,
  spaceId,
  spaceName,
  parentId,
  onPageCreated,
}: CreatePageModalProps) {
  const [title, setTitle] = useState<string>('');
  const [content, setContent] = useState<string>('');
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) {
      setError('Vui lòng nhập tiêu đề trang');
      return;
    }

    setIsSubmitting(true);
    setError(null);

    try {
      const res = await fetch(getApiUrl(`/api/spaces/${spaceId}/pages`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: title.trim(),
          content: content || `# ${title.trim()}\n\nBắt đầu nội dung tại đây...`,
          parent_id: parentId || null,
          author: 'user',
        }),
      });

      if (!res.ok) throw new Error(`HTTP ${res.status}: Tạo trang thất bại`);
      const data = await res.json();
      const createdPage: PageItem = data.page || data;

      onPageCreated(createdPage);
      onClose();
    } catch (err: any) {
      console.error('Error creating page:', err);
      setError(err.message || 'Không thể tạo trang mới');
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
                background: 'rgba(26, 127, 55, 0.12)',
                color: '#1a7f37',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <FilePlus size={18} />
            </div>
            <div>
              <h2 style={{ margin: 0, fontSize: '0.95rem', fontWeight: 700, color: 'var(--text-primary, #24292f)' }}>
                Thêm Trang Mới
              </h2>
              <p style={{ margin: 0, fontSize: '0.74rem', color: 'var(--text-secondary, #57606a)' }}>Trong Space: {spaceName}</p>
            </div>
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
              Tiêu đề Trang <span style={{ color: '#cf222e' }}>*</span>
            </label>
            <input
              type="text"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="VD: Chương 1: Khởi Đầu Mới, Dàn Ý Kiến Trúc..."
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
              Nội dung nháp ban đầu (Tùy chọn)
            </label>
            <textarea
              rows={4}
              value={content}
              onChange={(e) => setContent(e.target.value)}
              placeholder="Viết nội dung Markdown mở đầu..."
              className="ls-form-input"
              style={{
                width: '100%',
                padding: '8px 12px',
                borderRadius: '8px',
                border: '1px solid var(--border-color, #d0d7de)',
                background: 'var(--input-bg, #ffffff)',
                color: 'var(--text-primary, #24292f)',
                fontSize: '0.84rem',
                fontFamily: "'Geist Mono', 'JetBrains Mono', monospace",
                outline: 'none',
                resize: 'none',
                boxSizing: 'border-box',
              }}
            />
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
              className="ls-btn ls-btn-success"
              style={{
                padding: '8px 18px',
                borderRadius: '8px',
                border: 'none',
                background: '#1a7f37',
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
                  <span>Tạo Trang</span>
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
