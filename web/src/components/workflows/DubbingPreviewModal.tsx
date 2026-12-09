"use client";

import React, { useEffect, useState } from 'react';
import DubbingPreview from '../DubbingPreview';

export interface DubbingPreviewModalProps {
  isOpen: boolean;
  onClose: () => void;
  workflowId?: string;
  runId?: string;
  videoUrl: string;
  audioUrl: string;
  apiBase: string;
}

export default function DubbingPreviewModal({
  isOpen,
  onClose,
  workflowId,
  runId,
  videoUrl,
  audioUrl,
  apiBase,
}: DubbingPreviewModalProps) {
  const [resolvedVideoUrl, setResolvedVideoUrl] = useState(videoUrl || '');
  const [previewHtmlUrl, setPreviewHtmlUrl] = useState('');

  useEffect(() => {
    if (videoUrl && !videoUrl.includes('{{')) {
      setResolvedVideoUrl(videoUrl);
    }
  }, [videoUrl]);

  if (!isOpen) return null;

  const displaySource = resolvedVideoUrl && !resolvedVideoUrl.includes('{{') ? resolvedVideoUrl : '';

  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        background: 'rgba(0,0,0,0.85)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        zIndex: 300,
        backdropFilter: 'blur(8px)',
      }}
    >
      <div
        style={{
          background: 'var(--panel-bg)',
          borderRadius: '14px',
          width: '1060px',
          maxWidth: '96vw',
          maxHeight: '94vh',
          border: '1px solid var(--border-color)',
          boxShadow: '0 25px 50px -12px rgba(0,0,0,0.7)',
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
        }}
      >
        <div
          style={{
            padding: '10px 18px',
            borderBottom: '1px solid var(--border-color)',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            background: 'rgba(99,102,241,0.05)',
            gap: '12px',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', minWidth: 0, flex: 1 }}>
            <h2
              style={{
                margin: 0,
                fontSize: '1.05rem',
                color: 'var(--text-primary)',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                whiteSpace: 'nowrap',
              }}
            >
              📺 Preview Video Lồng Tiếng Việt
            </h2>
            {displaySource && (
              <a
                href={displaySource.startsWith('http') ? displaySource : undefined}
                target="_blank"
                rel="noopener noreferrer"
                style={{
                  fontSize: '0.78rem',
                  color: 'var(--accent-color, #6366f1)',
                  background: 'rgba(99,102,241,0.08)',
                  padding: '2px 8px',
                  borderRadius: '10px',
                  border: '1px solid rgba(99,102,241,0.2)',
                  maxWidth: '480px',
                  overflow: 'hidden',
                  textOverflow: 'ellipsis',
                  whiteSpace: 'nowrap',
                  textDecoration: 'none',
                  fontWeight: 500,
                }}
                title={displaySource}
              >
                {displaySource}
              </a>
            )}
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            {previewHtmlUrl && (
              <a
                href={
                  previewHtmlUrl.startsWith('http')
                    ? previewHtmlUrl
                    : `${apiBase}/${previewHtmlUrl.replace(/^\//, '')}`
                }
                target="_blank"
                rel="noopener noreferrer"
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '4px',
                  padding: '3px 9px',
                  borderRadius: '6px',
                  background: 'rgba(99,102,241,0.1)',
                  color: 'var(--accent-color, #6366f1)',
                  textDecoration: 'none',
                  fontSize: '0.78rem',
                  fontWeight: 600,
                  border: '1px solid rgba(99,102,241,0.2)',
                  whiteSpace: 'nowrap',
                }}
                title="Mở trình phát độc lập toàn màn hình"
              >
                Toàn màn hình ↗
              </a>
            )}
            <button
              onClick={onClose}
              style={{
                background: 'none',
                border: 'none',
                fontSize: '1.25rem',
                cursor: 'pointer',
                color: 'var(--text-secondary)',
                padding: '2px 6px',
                lineHeight: 1,
              }}
              title="Đóng (Esc)"
            >
              ✕
            </button>
          </div>
        </div>

        <div style={{ padding: '14px', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
          <DubbingPreview
            workflowId={workflowId}
            runId={runId}
            videoUrl={videoUrl}
            audioUrl={audioUrl}
            apiBase={apiBase}
            onVideoResolved={(url) => setResolvedVideoUrl(url)}
            onPreviewHtmlResolved={(url) => setPreviewHtmlUrl(url)}
          />
        </div>
      </div>
    </div>
  );
}
