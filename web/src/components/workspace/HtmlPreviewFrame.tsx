'use client';

import React, { useMemo, useState } from 'react';
import { Globe, Eye, Code, RotateCcw, ExternalLink } from 'lucide-react';

export interface HtmlPreviewFrameProps {
  content: string;
  filePath?: string;
  title?: string;
}

export function isHtmlOrSvgPath(pathOrName?: string): boolean {
  if (!pathOrName) return false;
  const clean = pathOrName.split('?')[0].split('#')[0].trim();
  return /\.(html?|svg)$/i.test(clean);
}

function buildPreviewSrcDoc(content: string, pathOrName?: string): string {
  const cleanPath = (pathOrName || '').split('?')[0].split('#')[0].trim().toLowerCase();
  const trimmed = (content || '').trim();
  if (cleanPath.endsWith('.svg') && !/^<!doctype html|^<html[\s>]/i.test(trimmed)) {
    return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <style>
    html, body {
      margin: 0;
      padding: 16px;
      width: 100%;
      min-height: 100vh;
      box-sizing: border-box;
      display: flex;
      align-items: center;
      justify-content: center;
      background: #ffffff;
    }
    svg {
      max-width: 100%;
      max-height: calc(100vh - 32px);
      height: auto;
    }
  </style>
</head>
<body>${content}</body>
</html>`;
  }
  return content;
}

export default function HtmlPreviewFrame({
  content,
  filePath,
  title,
}: HtmlPreviewFrameProps) {
  const [viewMode, setViewMode] = useState<'preview' | 'code'>('preview');
  const [frameKey, setFrameKey] = useState(0);

  const displayLabel = filePath || title || 'preview.html';
  const srcDoc = useMemo(() => buildPreviewSrcDoc(content, filePath || title), [content, filePath, title]);

  const handleOpenInNewTab = () => {
    try {
      const cleanPath = (filePath || title || '').split('?')[0].split('#')[0].toLowerCase();
      const mimeType = cleanPath.endsWith('.svg') ? 'image/svg+xml;charset=utf-8' : 'text/html;charset=utf-8';
      const blob = new Blob([content], { type: mimeType });
      const blobUrl = URL.createObjectURL(blob);
      window.open(blobUrl, '_blank', 'noopener,noreferrer');
      window.setTimeout(() => URL.revokeObjectURL(blobUrl), 60_000);
    } catch (err) {
      console.warn('Failed to open HTML preview in new tab:', err);
    }
  };

  return (
    <div
      data-testid="html-preview-frame"
      style={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        width: '100%',
        minHeight: 0,
        background: 'var(--bg-primary, #ffffff)',
        overflow: 'hidden',
      }}
    >
      {/* Browser-style address & control bar */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          padding: '8px 12px',
          borderBottom: '1px solid var(--border-color, #d0d7de)',
          background: 'var(--bg-secondary, #f6f8fa)',
          flexShrink: 0,
        }}
      >
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            flex: 1,
            minWidth: 0,
            padding: '4px 10px',
            borderRadius: '6px',
            border: '1px solid var(--border-color, #d0d7de)',
            background: 'var(--bg-primary, #ffffff)',
            color: 'var(--text-secondary, #57606a)',
            fontSize: '0.78rem',
            fontFamily: 'monospace',
          }}
          title={displayLabel}
        >
          <Globe size={13} style={{ color: '#0284c7', flexShrink: 0 }} />
          <span
            style={{
              overflow: 'hidden',
              textOverflow: 'ellipsis',
              whiteSpace: 'nowrap',
            }}
          >
            {displayLabel}
          </span>
        </div>

        <button
          type="button"
          onClick={() => setViewMode((m) => (m === 'preview' ? 'code' : 'preview'))}
          title={viewMode === 'preview' ? 'Xem mã nguồn' : 'Xem trình duyệt'}
          aria-label={viewMode === 'preview' ? 'Xem mã nguồn' : 'Xem trình duyệt'}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '4px',
            padding: '4px 10px',
            borderRadius: '6px',
            border: '1px solid var(--border-color, #d0d7de)',
            background: viewMode === 'code' ? 'var(--primary-color, #0969da)' : 'var(--bg-primary, #ffffff)',
            color: viewMode === 'code' ? '#ffffff' : 'var(--text-primary, #24292f)',
            fontSize: '0.76rem',
            cursor: 'pointer',
            flexShrink: 0,
          }}
        >
          {viewMode === 'preview' ? <Code size={13} /> : <Eye size={13} />}
          <span>{viewMode === 'preview' ? 'Mã nguồn' : 'Xem trước'}</span>
        </button>

        {viewMode === 'preview' && (
          <button
            type="button"
            onClick={() => setFrameKey((k) => k + 1)}
            title="Tải lại (chạy lại animation)"
            aria-label="Tải lại HTML preview"
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              width: '28px',
              height: '28px',
              borderRadius: '6px',
              border: '1px solid var(--border-color, #d0d7de)',
              background: 'var(--bg-primary, #ffffff)',
              color: 'var(--text-secondary, #57606a)',
              cursor: 'pointer',
              flexShrink: 0,
            }}
          >
            <RotateCcw size={13} />
          </button>
        )}

        <button
          type="button"
          onClick={handleOpenInNewTab}
          title="Mở trong tab trình duyệt mới"
          aria-label="Mở trong tab mới"
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            width: '28px',
            height: '28px',
            borderRadius: '6px',
            border: '1px solid var(--border-color, #d0d7de)',
            background: 'var(--bg-primary, #ffffff)',
            color: 'var(--text-secondary, #57606a)',
            cursor: 'pointer',
            flexShrink: 0,
          }}
        >
          <ExternalLink size={13} />
        </button>
      </div>

      {/* Viewport */}
      <div style={{ flex: 1, minHeight: 0, width: '100%', overflow: 'hidden', position: 'relative' }}>
        {viewMode === 'preview' ? (
          <iframe
            key={frameKey}
            title={displayLabel}
            srcDoc={srcDoc}
            sandbox="allow-scripts allow-forms allow-modals allow-popups"
            style={{
              width: '100%',
              height: '100%',
              border: 'none',
              display: 'block',
              background: '#ffffff',
            }}
          />
        ) : (
          <pre
            style={{
              margin: 0,
              padding: '16px',
              height: '100%',
              width: '100%',
              boxSizing: 'border-box',
              overflow: 'auto',
              fontSize: '0.82rem',
              lineHeight: 1.5,
              fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace',
              background: 'var(--bg-secondary, #f6f8fa)',
              color: 'var(--text-primary, #24292f)',
              whiteSpace: 'pre-wrap',
              wordBreak: 'break-word',
            }}
          >
            <code>{content}</code>
          </pre>
        )}
      </div>
    </div>
  );
}
