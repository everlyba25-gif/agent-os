'use client';

import React, { useState } from 'react';
import {
  X,
  Download,
  FileText,
  BookOpen,
  FileCode,
  Check,
  Loader2,
  Sparkles,
  Layers,
  Palette
} from 'lucide-react';
import { getApiUrl } from '../../../utils/api';
import { PageItem, SpaceItem } from '../hooks/useSpaceData';

export interface ExportPublicationModalProps {
  isOpen: boolean;
  onClose: () => void;
  space: SpaceItem | null;
  pages: PageItem[];
}

export default function ExportPublicationModal({
  isOpen,
  onClose,
  space,
  pages,
}: ExportPublicationModalProps) {
  const [selectedFormat, setSelectedFormat] = useState<'pdf' | 'epub' | 'docx'>('pdf');
  const [selectedTheme, setSelectedTheme] = useState<'academic' | 'modern' | 'novel'>('modern');
  const [title, setTitle] = useState<string>(space?.name || 'Ấn phẩm Living Space');
  const [subtitle, setSubtitle] = useState<string>(space?.description || '');
  const [author, setAuthor] = useState<string>('Agent-OS Co-Author');
  const [selectedPageIds, setSelectedPageIds] = useState<string[]>(pages.map((p) => p.id));
  const [isExporting, setIsExporting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  if (!isOpen || !space) return null;

  const togglePageSelection = (pageId: string) => {
    setSelectedPageIds((prev) =>
      prev.includes(pageId) ? prev.filter((id) => id !== pageId) : [...prev, pageId]
    );
  };

  const handleSelectAllPages = () => {
    if (selectedPageIds.length === pages.length) {
      setSelectedPageIds([]);
    } else {
      setSelectedPageIds(pages.map((p) => p.id));
    }
  };

  const handleExport = async () => {
    if (!space) return;
    if (selectedPageIds.length === 0) {
      setError('Vui lòng chọn ít nhất một trang để xuất bản.');
      return;
    }

    setIsExporting(true);
    setError(null);

    try {
      const res = await fetch(getApiUrl(`/api/spaces/${space.id}/export`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          format: selectedFormat,
          theme: selectedTheme,
          page_ids: selectedPageIds,
          cover_meta: {
            title: title.trim() || space.name,
            subtitle: subtitle.trim(),
            author: author.trim() || 'Agent-OS',
          },
        }),
      });

      if (!res.ok) {
        throw new Error(`HTTP ${res.status}: Lỗi máy chủ xuất bản`);
      }

      // Download binary blob
      const blob = await res.blob();
      const contentDisposition = res.headers.get('Content-Disposition');
      let filename = `${space.name}.${selectedFormat}`;
      if (contentDisposition) {
        const match = contentDisposition.match(/filename="?([^"]+)"?/);
        if (match && match[1]) filename = match[1];
      }

      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);

      onClose();
    } catch (err: any) {
      console.error('Export error:', err);
      setError(err.message || 'Không thể tạo file xuất bản');
    } finally {
      setIsExporting(false);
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
          width: '580px',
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
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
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
              <Download size={18} />
            </div>
            <div>
              <h2 style={{ margin: 0, fontSize: '0.95rem', fontWeight: 700, color: 'var(--text-primary, #24292f)' }}>
                Xuất Bản Ấn Phẩm Đa Định Dạng
              </h2>
              <p style={{ margin: 0, fontSize: '0.74rem', color: 'var(--text-secondary, #57606a)' }}>
                Không gian: <span style={{ fontWeight: 600, color: 'var(--text-primary, #24292f)' }}>{space.name}</span>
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
            <X size={18} />
          </button>
        </div>

        {/* Body */}
        <div
          style={{
            padding: '20px',
            overflowY: 'auto',
            display: 'flex',
            flexDirection: 'column',
            gap: '18px',
            fontSize: '0.82rem',
            flex: 1,
            boxSizing: 'border-box',
          }}
        >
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

          {/* 1. Format Selection */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <label style={{ fontWeight: 600, color: 'var(--text-primary, #24292f)' }}>
              1. Chọn Định Dạng Đầu Ra
            </label>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '10px' }}>
              <button
                type="button"
                onClick={() => setSelectedFormat('pdf')}
                style={{
                  padding: '12px 8px',
                  borderRadius: '10px',
                  border: selectedFormat === 'pdf' ? '2px solid var(--accent-color, #0969da)' : '1px solid var(--border-color, #d0d7de)',
                  background: selectedFormat === 'pdf' ? 'rgba(9, 105, 218, 0.08)' : 'var(--panel-bg, #ffffff)',
                  color: selectedFormat === 'pdf' ? 'var(--accent-color, #0969da)' : 'var(--text-primary, #24292f)',
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  cursor: 'pointer',
                  transition: 'all 0.15s ease',
                }}
              >
                <FileText size={22} style={{ marginBottom: '6px' }} />
                <span style={{ fontWeight: 700, fontSize: '0.82rem' }}>PDF Bản In</span>
                <span style={{ fontSize: '0.68rem', color: 'var(--text-secondary, #57606a)', marginTop: '2px' }}>A4, mục lục, số trang</span>
              </button>

              <button
                type="button"
                onClick={() => setSelectedFormat('epub')}
                style={{
                  padding: '12px 8px',
                  borderRadius: '10px',
                  border: selectedFormat === 'epub' ? '2px solid var(--accent-color, #0969da)' : '1px solid var(--border-color, #d0d7de)',
                  background: selectedFormat === 'epub' ? 'rgba(9, 105, 218, 0.08)' : 'var(--panel-bg, #ffffff)',
                  color: selectedFormat === 'epub' ? 'var(--accent-color, #0969da)' : 'var(--text-primary, #24292f)',
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  cursor: 'pointer',
                  transition: 'all 0.15s ease',
                }}
              >
                <BookOpen size={22} style={{ marginBottom: '6px' }} />
                <span style={{ fontWeight: 700, fontSize: '0.82rem' }}>EPUB 3.0</span>
                <span style={{ fontSize: '0.68rem', color: 'var(--text-secondary, #57606a)', marginTop: '2px' }}>Apple Books & Kindle</span>
              </button>

              <button
                type="button"
                onClick={() => setSelectedFormat('docx')}
                style={{
                  padding: '12px 8px',
                  borderRadius: '10px',
                  border: selectedFormat === 'docx' ? '2px solid var(--accent-color, #0969da)' : '1px solid var(--border-color, #d0d7de)',
                  background: selectedFormat === 'docx' ? 'rgba(9, 105, 218, 0.08)' : 'var(--panel-bg, #ffffff)',
                  color: selectedFormat === 'docx' ? 'var(--accent-color, #0969da)' : 'var(--text-primary, #24292f)',
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  cursor: 'pointer',
                  transition: 'all 0.15s ease',
                }}
              >
                <FileCode size={22} style={{ marginBottom: '6px' }} />
                <span style={{ fontWeight: 700, fontSize: '0.82rem' }}>Word (.docx)</span>
                <span style={{ fontSize: '0.68rem', color: 'var(--text-secondary, #57606a)', marginTop: '2px' }}>Biên tập văn bản</span>
              </button>
            </div>
          </div>

          {/* 2. Theme Selection (3 Themes required) */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <label style={{ fontWeight: 600, color: 'var(--text-primary, #24292f)', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Palette size={15} style={{ color: '#8250df' }} />
              <span>2. Chọn Phong Cách Ấn Phẩm (Theme)</span>
            </label>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '10px' }}>
              <button
                type="button"
                onClick={() => setSelectedTheme('academic')}
                style={{
                  padding: '10px',
                  borderRadius: '10px',
                  border: selectedTheme === 'academic' ? '2px solid #8250df' : '1px solid var(--border-color, #d0d7de)',
                  background: selectedTheme === 'academic' ? 'rgba(130, 80, 223, 0.08)' : 'var(--panel-bg, #ffffff)',
                  color: 'var(--text-primary, #24292f)',
                  textAlign: 'left',
                  cursor: 'pointer',
                  transition: 'all 0.15s ease',
                }}
              >
                <div style={{ fontWeight: 700, fontSize: '0.8rem', color: selectedTheme === 'academic' ? '#8250df' : 'inherit', marginBottom: '2px' }}>
                  Học thuật (Academic)
                </div>
                <p style={{ margin: 0, fontSize: '0.68rem', color: 'var(--text-secondary, #57606a)', lineHeight: 1.4 }}>
                  Serif, mục lục trang trọng, đánh số chương rõ ràng.
                </p>
              </button>

              <button
                type="button"
                onClick={() => setSelectedTheme('modern')}
                style={{
                  padding: '10px',
                  borderRadius: '10px',
                  border: selectedTheme === 'modern' ? '2px solid #8250df' : '1px solid var(--border-color, #d0d7de)',
                  background: selectedTheme === 'modern' ? 'rgba(130, 80, 223, 0.08)' : 'var(--panel-bg, #ffffff)',
                  color: 'var(--text-primary, #24292f)',
                  textAlign: 'left',
                  cursor: 'pointer',
                  transition: 'all 0.15s ease',
                }}
              >
                <div style={{ fontWeight: 700, fontSize: '0.8rem', color: selectedTheme === 'modern' ? '#8250df' : 'inherit', marginBottom: '2px' }}>
                  Hiện đại (Modern)
                </div>
                <p style={{ margin: 0, fontSize: '0.68rem', color: 'var(--text-secondary, #57606a)', lineHeight: 1.4 }}>
                  Sans-serif, tiêu đề xanh, khối trích dẫn thẻ hộp.
                </p>
              </button>

              <button
                type="button"
                onClick={() => setSelectedTheme('novel')}
                style={{
                  padding: '10px',
                  borderRadius: '10px',
                  border: selectedTheme === 'novel' ? '2px solid #8250df' : '1px solid var(--border-color, #d0d7de)',
                  background: selectedTheme === 'novel' ? 'rgba(130, 80, 223, 0.08)' : 'var(--panel-bg, #ffffff)',
                  color: 'var(--text-primary, #24292f)',
                  textAlign: 'left',
                  cursor: 'pointer',
                  transition: 'all 0.15s ease',
                }}
              >
                <div style={{ fontWeight: 700, fontSize: '0.8rem', color: selectedTheme === 'novel' ? '#8250df' : 'inherit', marginBottom: '2px' }}>
                  Tiểu thuyết (Novel)
                </div>
                <p style={{ margin: 0, fontSize: '0.68rem', color: 'var(--text-secondary, #57606a)', lineHeight: 1.4 }}>
                  Lề truyện chữ, tiêu đề căn giữa, ngắt đoạn hoa mỹ (* * *).
                </p>
              </button>
            </div>
          </div>

          {/* 3. Publication Metadata */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <label style={{ fontWeight: 600, color: 'var(--text-primary, #24292f)' }}>
              3. Thông Tin Bìa Ấn Phẩm
            </label>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Tiêu đề sách / tài liệu"
                className="ls-form-input"
                style={{
                  width: '100%',
                  padding: '8px 12px',
                  borderRadius: '8px',
                  border: '1px solid var(--border-color, #d0d7de)',
                  background: 'var(--input-bg, #ffffff)',
                  color: 'var(--text-primary, #24292f)',
                  fontSize: '0.82rem',
                  outline: 'none',
                  boxSizing: 'border-box',
                }}
              />
              <input
                type="text"
                value={subtitle}
                onChange={(e) => setSubtitle(e.target.value)}
                placeholder="Phụ đề / Mô tả ngắn"
                className="ls-form-input"
                style={{
                  width: '100%',
                  padding: '8px 12px',
                  borderRadius: '8px',
                  border: '1px solid var(--border-color, #d0d7de)',
                  background: 'var(--input-bg, #ffffff)',
                  color: 'var(--text-primary, #24292f)',
                  fontSize: '0.82rem',
                  outline: 'none',
                  boxSizing: 'border-box',
                }}
              />
              <input
                type="text"
                value={author}
                onChange={(e) => setAuthor(e.target.value)}
                placeholder="Tên tác giả"
                className="ls-form-input"
                style={{
                  width: '100%',
                  padding: '8px 12px',
                  borderRadius: '8px',
                  border: '1px solid var(--border-color, #d0d7de)',
                  background: 'var(--input-bg, #ffffff)',
                  color: 'var(--text-primary, #24292f)',
                  fontSize: '0.82rem',
                  outline: 'none',
                  boxSizing: 'border-box',
                }}
              />
            </div>
          </div>

          {/* 4. Page Selection Checklist */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <label style={{ fontWeight: 600, color: 'var(--text-primary, #24292f)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Layers size={14} style={{ color: 'var(--accent-color, #0969da)' }} />
                <span>4. Chọn Các Trang / Chương Cần Đóng Gói ({selectedPageIds.length}/{pages.length})</span>
              </label>
              <button
                type="button"
                onClick={handleSelectAllPages}
                style={{
                  background: 'transparent',
                  border: 'none',
                  color: 'var(--accent-color, #0969da)',
                  fontSize: '0.74rem',
                  fontWeight: 600,
                  cursor: 'pointer',
                  padding: 0,
                }}
              >
                {selectedPageIds.length === pages.length ? 'Bỏ chọn tất cả' : 'Chọn tất cả'}
              </button>
            </div>
            <div
              style={{
                maxHeight: '160px',
                overflowY: 'auto',
                border: '1px solid var(--border-color, #d0d7de)',
                borderRadius: '8px',
                padding: '6px',
                display: 'flex',
                flexDirection: 'column',
                gap: '4px',
                background: 'var(--bg-color, #f6f8fa)',
                boxSizing: 'border-box',
              }}
            >
              {pages.length === 0 ? (
                <p style={{ color: 'var(--text-secondary, #57606a)', textAlign: 'center', padding: '12px', margin: 0, fontSize: '0.76rem' }}>
                  Không có trang nào trong Space
                </p>
              ) : (
                pages.map((p, idx) => {
                  const isChecked = selectedPageIds.includes(p.id);
                  return (
                    <div
                      key={p.id}
                      onClick={() => togglePageSelection(p.id)}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '8px',
                        padding: '6px 8px',
                        borderRadius: '6px',
                        cursor: 'pointer',
                        background: isChecked ? 'rgba(9, 105, 218, 0.08)' : 'transparent',
                        color: isChecked ? 'var(--accent-color, #0969da)' : 'var(--text-primary, #24292f)',
                        fontSize: '0.8rem',
                      }}
                    >
                      <input
                        type="checkbox"
                        checked={isChecked}
                        onChange={() => {}}
                        style={{ cursor: 'pointer' }}
                      />
                      <span style={{ flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', fontWeight: 500 }}>
                        {p.title || `Trang #${idx + 1}`}
                      </span>
                      <span style={{ fontSize: '0.68rem', color: 'var(--text-secondary, #57606a)' }}>
                        Rev #{p.revision}
                      </span>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>

        {/* Footer */}
        <div
          className="ls-modal-footer"
          style={{
            padding: '14px 20px',
            borderTop: '1px solid var(--border-color, #d0d7de)',
            background: 'var(--bg-color, #f6f8fa)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            boxSizing: 'border-box',
          }}
        >
          <p style={{ margin: 0, fontSize: '0.74rem', color: 'var(--text-secondary, #57606a)' }}>
            Hỗ trợ bảng, KaTeX math & mã Markdown.
          </p>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <button
              type="button"
              onClick={onClose}
              disabled={isExporting}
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
              type="button"
              onClick={handleExport}
              disabled={isExporting}
              className="ls-btn ls-btn-primary"
              style={{
                padding: '8px 18px',
                borderRadius: '8px',
                border: 'none',
                background: 'var(--accent-color, #0969da)',
                color: '#ffffff',
                fontWeight: 600,
                fontSize: '0.82rem',
                cursor: isExporting ? 'not-allowed' : 'pointer',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '6px',
              }}
            >
              {isExporting ? (
                <>
                  <Loader2 size={14} className="animate-spin" />
                  <span>Đang kết xuất ấn phẩm...</span>
                </>
              ) : (
                <>
                  <Download size={14} />
                  <span>Tải Về ({selectedFormat.toUpperCase()})</span>
                </>
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
