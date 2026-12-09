'use client';

import React, { useState, useEffect } from 'react';
import { Bookmark, X, Check, Loader2, FolderPlus, Folder, ArrowRight } from 'lucide-react';
import { getApiUrl } from '../../utils/api';

export interface SaveToSpaceModalProps {
  isOpen: boolean;
  onClose: () => void;
  content: string;
  defaultTitle?: string;
  onSaved?: (spaceId: string, pageId: string) => void;
}

export default function SaveToSpaceModal({
  isOpen,
  onClose,
  content,
  defaultTitle = '',
  onSaved,
}: SaveToSpaceModalProps) {
  const [spaces, setSpaces] = useState<Array<{ id: string; name: string; color?: string }>>([]);
  const [selectedSpaceId, setSelectedSpaceId] = useState<string>('');
  const [pageTitle, setPageTitle] = useState<string>('');
  const [isLoadingSpaces, setIsLoadingSpaces] = useState<boolean>(true);
  const [isSaving, setIsSaving] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [savedSuccess, setSavedSuccess] = useState<{ spaceId: string; pageId: string } | null>(null);

  // Auto-detect title from content if not provided
  useEffect(() => {
    if (isOpen) {
      setError(null);
      setSavedSuccess(null);

      let extractedTitle = defaultTitle.trim();
      if (!extractedTitle && content) {
        const headingMatch = content.match(/^#+\s*(.+)$/m);
        if (headingMatch && headingMatch[1]) {
          extractedTitle = headingMatch[1].trim();
        } else {
          // Take first non-empty line up to 60 characters
          const firstLine = content.split('\n').find((l) => l.trim().length > 0) || '';
          extractedTitle = firstLine.replace(/[*_#`]/g, '').trim().slice(0, 60);
        }
      }
      setPageTitle(extractedTitle || 'Tài liệu mới từ Chat');

      // Fetch spaces
      const fetchSpaces = async () => {
        try {
          setIsLoadingSpaces(true);
          const res = await fetch(getApiUrl('/api/spaces'));
          if (res.ok) {
            const raw = await res.json();
            const list = Array.isArray(raw) ? raw : (raw.spaces || raw.data?.spaces || []);
            setSpaces(list);
            if (list.length > 0) {
              setSelectedSpaceId(list[0].id);
            }
          }
        } catch (err) {
          console.error('Failed to load spaces in SaveToSpaceModal:', err);
        } finally {
          setIsLoadingSpaces(false);
        }
      };
      fetchSpaces();
    }
  }, [isOpen, content, defaultTitle]);

  if (!isOpen) return null;

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedSpaceId) {
      setError('Vui lòng chọn một Living Space để lưu.');
      return;
    }
    if (!pageTitle.trim()) {
      setError('Vui lòng nhập tiêu đề trang.');
      return;
    }

    setIsSaving(true);
    setError(null);

    try {
      const res = await fetch(getApiUrl(`/api/spaces/${selectedSpaceId}/pages`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: pageTitle.trim(),
          content: content.trim(),
          author: 'AI Assistant',
        }),
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `HTTP ${res.status}: Không thể tạo trang`);
      }

      const data = await res.json();
      const createdPage = data.page || data;
      const createdPageId = createdPage.id;

      setSavedSuccess({ spaceId: selectedSpaceId, pageId: createdPageId });
      if (onSaved) {
        onSaved(selectedSpaceId, createdPageId);
      }
    } catch (err: any) {
      console.error('Save to space error:', err);
      setError(err.message || 'Lỗi khi lưu trang vào Living Space');
    } finally {
      setIsSaving(false);
    }
  };

  const handleGoToSpace = () => {
    if (savedSuccess) {
      // Dispatch open-space-page to switch tab to spaces
      window.dispatchEvent(
        new CustomEvent('open-space-page', {
          detail: {
            spaceId: savedSuccess.spaceId,
            pageId: savedSuccess.pageId,
          },
        })
      );
      onClose();
    }
  };

  return (
    <div
      className="ls-modal-backdrop"
      style={{
        position: 'fixed',
        inset: 0,
        zIndex: 2500,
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
        {/* Header */}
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
              <Bookmark size={18} />
            </div>
            <div>
              <h2 style={{ margin: 0, fontSize: '0.95rem', fontWeight: 700, color: 'var(--text-primary, #24292f)' }}>
                Lưu vào Living Spaces
              </h2>
              <p style={{ margin: 0, fontSize: '0.74rem', color: 'var(--text-secondary, #57606a)' }}>
                Chuyển câu trả lời của AI thành tài liệu tri thức lưu trữ lâu dài
              </p>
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

        {/* Content Body */}
        {savedSuccess ? (
          <div style={{ padding: '32px 24px', textAlign: 'center', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '12px' }}>
            <div
              style={{
                width: '52px',
                height: '52px',
                borderRadius: '50%',
                background: 'rgba(26, 127, 55, 0.12)',
                color: '#1a7f37',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <Check size={28} />
            </div>
            <h3 style={{ margin: 0, fontSize: '1.05rem', fontWeight: 700, color: 'var(--text-primary, #24292f)' }}>
              Đã lưu thành công vào Living Space!
            </h3>
            <p style={{ margin: 0, fontSize: '0.82rem', color: 'var(--text-secondary, #57606a)', maxWidth: '360px', lineHeight: 1.5 }}>
              Trang <strong>"{pageTitle}"</strong> đã được tạo và đồng bộ an toàn trong không gian của bạn.
            </p>
            <div style={{ display: 'flex', gap: '10px', marginTop: '12px' }}>
              <button
                onClick={handleGoToSpace}
                className="ls-btn ls-btn-primary"
                style={{
                  padding: '8px 18px',
                  borderRadius: '8px',
                  background: 'var(--accent-color, #0969da)',
                  color: '#ffffff',
                  fontWeight: 600,
                  fontSize: '0.84rem',
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '6px',
                }}
              >
                <span>Mở trong Living Spaces</span>
                <ArrowRight size={14} />
              </button>
              <button
                onClick={onClose}
                className="ls-btn ls-btn-secondary"
                style={{
                  padding: '8px 16px',
                  borderRadius: '8px',
                  border: '1px solid var(--border-color, #d0d7de)',
                  background: 'var(--panel-bg, #ffffff)',
                  color: 'var(--text-secondary, #57606a)',
                  fontWeight: 600,
                  fontSize: '0.84rem',
                }}
              >
                Đóng
              </button>
            </div>
          </div>
        ) : (
          <form onSubmit={handleSave} style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '16px', fontSize: '0.82rem' }}>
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

            {/* Select Target Space */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
              <label style={{ fontWeight: 600, color: 'var(--text-primary, #24292f)' }}>
                Chọn Không Gian Mục Tiêu <span style={{ color: '#cf222e' }}>*</span>
              </label>
              {isLoadingSpaces ? (
                <div style={{ padding: '8px', color: 'var(--text-secondary, #57606a)', fontStyle: 'italic' }}>
                  Đang tải danh sách Space...
                </div>
              ) : spaces.length === 0 ? (
                <div
                  style={{
                    padding: '12px',
                    borderRadius: '8px',
                    background: 'var(--bg-color, #f6f8fa)',
                    border: '1px dashed var(--border-color, #d0d7de)',
                    textAlign: 'center',
                    color: 'var(--text-secondary, #57606a)',
                  }}
                >
                  <p style={{ margin: '0 0 6px' }}>Bạn chưa có Living Space nào.</p>
                  <button
                    type="button"
                    onClick={() => {
                      window.dispatchEvent(new CustomEvent('open-space-page', { detail: {} }));
                      onClose();
                    }}
                    style={{
                      background: 'transparent',
                      border: 'none',
                      color: 'var(--accent-color, #0969da)',
                      fontWeight: 600,
                      cursor: 'pointer',
                      fontSize: '0.8rem',
                    }}
                  >
                    + Tạo Space trong Living Spaces
                  </button>
                </div>
              ) : (
                <select
                  value={selectedSpaceId}
                  onChange={(e) => setSelectedSpaceId(e.target.value)}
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
                    cursor: 'pointer',
                  }}
                >
                  {spaces.map((sp) => (
                    <option key={sp.id} value={sp.id}>
                      📂 {sp.name}
                    </option>
                  ))}
                </select>
              )}
            </div>

            {/* Page Title */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
              <label style={{ fontWeight: 600, color: 'var(--text-primary, #24292f)' }}>
                Tiêu Đề Trang <span style={{ color: '#cf222e' }}>*</span>
              </label>
              <input
                type="text"
                required
                value={pageTitle}
                onChange={(e) => setPageTitle(e.target.value)}
                placeholder="VD: Tổng hợp Báo cáo Thị trường Q3..."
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

            {/* Preview Box */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
              <label style={{ fontWeight: 600, color: 'var(--text-secondary, #57606a)', fontSize: '0.76rem' }}>
                Đoạn trích nội dung ({content.length} ký tự):
              </label>
              <div
                style={{
                  padding: '10px 12px',
                  borderRadius: '8px',
                  background: 'var(--bg-color, #f6f8fa)',
                  border: '1px solid var(--border-color, #d0d7de)',
                  color: 'var(--text-secondary, #57606a)',
                  fontSize: '0.76rem',
                  maxHeight: '100px',
                  overflowY: 'auto',
                  fontFamily: 'monospace',
                  lineHeight: 1.5,
                  whiteSpace: 'pre-wrap',
                }}
              >
                {content.slice(0, 300)}
                {content.length > 300 && '...'}
              </div>
            </div>

            {/* Footer Buttons */}
            <div style={{ paddingTop: '8px', display: 'flex', alignItems: 'center', justifyContent: 'flex-end', gap: '10px' }}>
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
                disabled={isSaving || spaces.length === 0}
                className="ls-btn ls-btn-primary"
                style={{
                  padding: '8px 18px',
                  borderRadius: '8px',
                  border: 'none',
                  background: 'var(--accent-color, #0969da)',
                  color: '#ffffff',
                  fontWeight: 600,
                  fontSize: '0.82rem',
                  cursor: isSaving || spaces.length === 0 ? 'not-allowed' : 'pointer',
                  opacity: isSaving || spaces.length === 0 ? 0.6 : 1,
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '6px',
                }}
              >
                {isSaving ? (
                  <>
                    <Loader2 size={13} className="animate-spin" />
                    <span>Đang lưu...</span>
                  </>
                ) : (
                  <>
                    <Bookmark size={14} />
                    <span>Lưu vào Space</span>
                  </>
                )}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
