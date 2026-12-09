'use client';

import React, { useEffect, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Check, Code2, Copy, Download, ExternalLink, Eye, X } from 'lucide-react';

export interface PreviewableWorkflowFile {
  url: string;
  name: string;
  ext: string;
  inlineContent?: string;
}

const IMAGE_EXTS = new Set(['png', 'jpg', 'jpeg', 'webp', 'gif', 'svg', 'bmp']);
const DOC_PREVIEW_EXTS = new Set(['docx', 'epub']);
const TEXT_EXTS = new Set([
  'md', 'txt', 'json', 'csv', 'tsv', 'html', 'htm', 'xml',
  'yaml', 'yml', 'log', 'py', 'js', 'ts', 'tsx', 'jsx', 'sql', 'sh',
]);

function parseCsvRows(text: string, delimiter: string): string[][] {
  const lines = text.split(/\r?\n/).filter((l) => l.trim().length > 0).slice(0, 200);
  return lines.map((line) => {
    const cells: string[] = [];
    let cur = '';
    let inQuotes = false;
    for (let i = 0; i < line.length; i++) {
      const ch = line[i];
      if (ch === '"') {
        if (inQuotes && line[i + 1] === '"') {
          cur += '"';
          i++;
        } else {
          inQuotes = !inQuotes;
        }
      } else if (ch === delimiter && !inQuotes) {
        cells.push(cur);
        cur = '';
      } else {
        cur += ch;
      }
    }
    cells.push(cur);
    return cells;
  });
}

export default function WorkflowFileViewerModal({
  file,
  onClose,
}: {
  file: PreviewableWorkflowFile | null;
  onClose: () => void;
}) {
  const [content, setContent] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string>('');
  const [viewMode, setViewMode] = useState<'preview' | 'raw'>('preview');
  const [copied, setCopied] = useState<boolean>(false);

  const ext = (file?.ext || '').toLowerCase();
  const isImage = IMAGE_EXTS.has(ext);
  const isPdf = ext === 'pdf';
  const isDocPreview = DOC_PREVIEW_EXTS.has(ext);
  const isText = TEXT_EXTS.has(ext);

  useEffect(() => {
    if (!file) return;
    setViewMode('preview');
    setError('');
    setContent('');
    if (!isText && !isDocPreview) return;
    if (file.inlineContent !== undefined && isText) {
      setContent(file.inlineContent);
      setLoading(false);
      return;
    }

    const tempIdx = file.url.indexOf('/temp/');
    const basePrefix = tempIdx !== -1 ? file.url.slice(0, tempIdx) : '';
    const fetchUrl = isDocPreview
      ? `${basePrefix}/api/workflows/preview-document?path=${encodeURIComponent(file.url)}`
      : file.url;

    let cancelled = false;
    setLoading(true);
    fetch(fetchUrl)
      .then(async (res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.text();
      })
      .then((txt) => {
        if (!cancelled) setContent(txt);
      })
      .catch((err) => {
        if (!cancelled) setError(err?.message || 'Không thể tải nội dung file');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [file?.url, file?.inlineContent, isText, isDocPreview]);

  useEffect(() => {
    if (!file) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [file, onClose]);

  if (!file) return null;

  const formattedJson = (() => {
    if (ext !== 'json' || !content) return content;
    try {
      return JSON.stringify(JSON.parse(content), null, 2);
    } catch {
      return content;
    }
  })();

  const handleCopy = () => {
    navigator.clipboard.writeText(ext === 'json' ? formattedJson : content);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div
      onClick={onClose}
      style={{
        position: 'fixed',
        inset: 0,
        background: 'rgba(15, 23, 42, 0.65)',
        backdropFilter: 'blur(6px)',
        zIndex: 1300,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '20px',
      }}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        style={{
          width: 'min(960px, 94vw)',
          height: 'min(820px, 88vh)',
          background: 'var(--panel-bg, #ffffff)',
          border: '1px solid var(--border-color, #e2e8f0)',
          borderRadius: '14px',
          boxShadow: '0 24px 60px rgba(0,0,0,0.28)',
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
        }}
      >
        {/* Header */}
        <div
          style={{
            padding: '14px 18px',
            borderBottom: '1px solid var(--border-color, #e2e8f0)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '12px',
            flexWrap: 'wrap',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: 0 }}>
            <span style={{ fontWeight: 700, fontSize: '0.95rem', fontFamily: 'monospace', color: 'var(--text-primary)' }}>
              {file.name}
            </span>
            <span
              style={{
                fontSize: '0.7rem',
                fontWeight: 700,
                textTransform: 'uppercase',
                padding: '2px 7px',
                borderRadius: '999px',
                background: 'rgba(99, 102, 241, 0.12)',
                color: '#6366f1',
              }}
            >
              {ext || 'file'}
            </span>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
            {(ext === 'md' || ext === 'html' || ext === 'htm' || ext === 'csv' || ext === 'tsv') && !loading && !error && (
              <div style={{ display: 'flex', border: '1px solid var(--border-color)', borderRadius: '8px', overflow: 'hidden' }}>
                <button
                  type="button"
                  onClick={() => setViewMode('preview')}
                  title="Xem định dạng"
                  aria-label="Xem định dạng"
                  style={{
                    width: '32px',
                    height: '32px',
                    border: 'none',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    background: viewMode === 'preview' ? '#4f46e5' : 'var(--bg-color)',
                    color: viewMode === 'preview' ? '#ffffff' : 'var(--text-primary)',
                  }}
                >
                  <Eye size={15} />
                </button>
                <button
                  type="button"
                  onClick={() => setViewMode('raw')}
                  title="Mã nguồn"
                  aria-label="Mã nguồn"
                  style={{
                    width: '32px',
                    height: '32px',
                    border: 'none',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    background: viewMode === 'raw' ? '#4f46e5' : 'var(--bg-color)',
                    color: viewMode === 'raw' ? '#ffffff' : 'var(--text-primary)',
                  }}
                >
                  <Code2 size={15} />
                </button>
              </div>
            )}

            {isText && content && (
              <button
                type="button"
                onClick={handleCopy}
                title={copied ? 'Đã sao chép' : 'Sao chép nội dung'}
                aria-label="Sao chép nội dung"
                style={{
                  width: '32px',
                  height: '32px',
                  borderRadius: '8px',
                  border: '1px solid var(--border-color)',
                  background: copied ? 'rgba(34, 197, 94, 0.12)' : 'var(--bg-color)',
                  color: copied ? '#16a34a' : 'var(--text-primary)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  cursor: 'pointer',
                }}
              >
                {copied ? <Check size={15} /> : <Copy size={15} />}
              </button>
            )}

            {file.url && (
              <>
                <a
                  href={file.url}
                  download={file.name}
                  title="Tải về"
                  aria-label="Tải về"
                  style={{
                    width: '32px',
                    height: '32px',
                    borderRadius: '8px',
                    background: '#4f46e5',
                    color: '#ffffff',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    textDecoration: 'none',
                  }}
                >
                  <Download size={15} />
                </a>
                <a
                  href={file.url}
                  target="_blank"
                  rel="noreferrer"
                  title="Mở tab mới"
                  aria-label="Mở tab mới"
                  style={{
                    width: '32px',
                    height: '32px',
                    borderRadius: '8px',
                    border: '1px solid var(--border-color)',
                    background: 'var(--bg-color)',
                    color: 'var(--text-primary)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    textDecoration: 'none',
                  }}
                >
                  <ExternalLink size={15} />
                </a>
              </>
            )}
            <button
              type="button"
              onClick={onClose}
              title="Đóng (Esc)"
              aria-label="Đóng"
              style={{
                width: '32px',
                height: '32px',
                borderRadius: '8px',
                border: 'none',
                background: 'transparent',
                color: 'var(--text-secondary)',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <X size={18} />
            </button>
          </div>
        </div>

        {/* Body */}
        <div style={{ flex: 1, overflow: 'auto', padding: isPdf || isDocPreview || (isText && (ext === 'html' || ext === 'htm') && viewMode === 'preview') ? 0 : '18px 22px' }}>
          {isImage && (
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: '100%' }}>
              <img
                src={file.url}
                alt={file.name}
                style={{ maxWidth: '100%', maxHeight: '72vh', borderRadius: '8px', objectFit: 'contain', boxShadow: '0 4px 16px rgba(0,0,0,0.12)' }}
              />
            </div>
          )}

          {isPdf && (
            <iframe
              src={file.url}
              title={file.name}
              style={{ width: '100%', height: '100%', border: 'none' }}
            />
          )}

          {!isImage && !isPdf && !isText && !isDocPreview && (
            <div style={{ textAlign: 'center', padding: '48px 20px', color: 'var(--text-secondary)' }}>
              <div style={{ fontSize: '2rem', marginBottom: '10px' }}>📄</div>
              <div style={{ fontWeight: 600, color: 'var(--text-primary)', marginBottom: '6px' }}>
                Định dạng <code>.{ext}</code> không hỗ trợ xem trước trực tiếp trên trình duyệt.
              </div>
              <div style={{ fontSize: '0.85rem' }}>Vui lòng bấm <strong>Tải về</strong> hoặc <strong>Mở tab mới</strong> ở góc trên.</div>
            </div>
          )}

          {(isText || isDocPreview) && loading && (
            <div style={{ padding: '40px', textAlign: 'center', color: 'var(--text-secondary)' }}>
              Đang tải nội dung file...
            </div>
          )}

          {(isText || isDocPreview) && error && (
            <div style={{ padding: '20px', borderRadius: '8px', background: 'rgba(239,68,68,0.08)', color: '#dc2626', fontSize: '0.88rem' }}>
              Không thể đọc file: {error}. Bạn có thể thử bấm <strong>Mở tab mới</strong> hoặc <strong>Tải về</strong>.
            </div>
          )}

          {isDocPreview && !loading && !error && content && (
            <iframe
              sandbox=""
              srcDoc={content}
              title={file.name}
              style={{ width: '100%', height: '100%', border: 'none', background: '#ffffff' }}
            />
          )}

          {isText && !loading && !error && viewMode === 'preview' && ext === 'md' && (
            <div className="markdown-table-wrapper" style={{ fontSize: '0.92rem', lineHeight: '1.65', color: 'var(--text-primary)' }}>
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{content}</ReactMarkdown>
            </div>
          )}

          {isText && !loading && !error && viewMode === 'preview' && (ext === 'html' || ext === 'htm') && (
            <iframe
              sandbox=""
              srcDoc={content}
              title={file.name}
              style={{ width: '100%', height: '100%', border: 'none', background: '#ffffff' }}
            />
          )}

          {isText && !loading && !error && viewMode === 'preview' && (ext === 'csv' || ext === 'tsv') && (() => {
            const rows = parseCsvRows(content, ext === 'tsv' ? '\t' : ',');
            if (rows.length === 0) return <pre>{content}</pre>;
            const [header, ...body] = rows;
            return (
              <div style={{ overflowX: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.83rem' }}>
                  <thead>
                    <tr>
                      {header.map((cell, i) => (
                        <th key={i} style={{ textAlign: 'left', padding: '8px 10px', borderBottom: '2px solid var(--border-color)', background: 'rgba(99,102,241,0.06)' }}>
                          {cell}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {body.map((row, rIdx) => (
                      <tr key={rIdx}>
                        {row.map((cell, cIdx) => (
                          <td key={cIdx} style={{ padding: '7px 10px', borderBottom: '1px solid var(--border-color)' }}>
                            {cell}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            );
          })()}

          {isText && !loading && !error && (viewMode === 'raw' || !['md', 'html', 'htm', 'csv', 'tsv'].includes(ext)) && (
            <pre
              style={{
                margin: 0,
                padding: '14px',
                borderRadius: '8px',
                background: 'rgba(15, 23, 42, 0.04)',
                border: '1px solid var(--border-color)',
                fontFamily: 'monospace',
                fontSize: '0.84rem',
                lineHeight: '1.55',
                whiteSpace: 'pre-wrap',
                wordBreak: 'break-word',
                color: 'var(--text-primary)',
              }}
            >
              {ext === 'json' ? formattedJson : content}
            </pre>
          )}
        </div>
      </div>
    </div>
  );
}
