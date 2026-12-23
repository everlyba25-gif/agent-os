'use client';

import React, { useState, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import 'katex/dist/katex.min.css';
import { Save, Loader2, CheckCircle2 } from 'lucide-react';
import { getApiUrl } from '../../utils/api';
import { CanvasPayload } from '../../context/CanvasContext';
import HtmlPreviewFrame, { isHtmlOrSvgPath } from './HtmlPreviewFrame';

export interface CanvasDocumentViewProps {
  documentData: CanvasPayload;
  isEditing?: boolean;
  onSaved?: (updatedContent: string) => void;
}

export default function CanvasDocumentView({
  documentData,
  isEditing = false,
  onSaved
}: CanvasDocumentViewProps) {
  const [content, setContent] = useState(documentData.content || '');

  useEffect(() => {
    setContent(documentData.content || '');
  }, [documentData.content, documentData.pageId]);
  const [saving, setSaving] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSave = async () => {
    if (!documentData.spaceId || !documentData.pageId || saving) return;
    setSaving(true);
    setError(null);
    try {
      const res = await fetch(
        getApiUrl(`/api/spaces/${documentData.spaceId}/pages/${documentData.pageId}`),
        {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            title: documentData.title,
            content: content
          })
        }
      );
      if (!res.ok) {
        throw new Error(`Lỗi HTTP ${res.status}`);
      }
      setSaveSuccess(true);
      setTimeout(() => setSaveSuccess(false), 3000);
      if (onSaved) onSaved(content);
    } catch (err: any) {
      setError(err.message || 'Không thể lưu tài liệu.');
    } finally {
      setSaving(false);
    }
  };

  const isHtmlArtifact =
    documentData.artifactType === 'html' ||
    isHtmlOrSvgPath(documentData.artifactPath || documentData.title);

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        background: 'var(--bg-primary, #ffffff)',
        overflow: 'hidden'
      }}
      className="canvas-document-view"
    >
      {isHtmlArtifact && !isEditing ? (
        <HtmlPreviewFrame
          content={content}
          filePath={documentData.artifactPath || documentData.title}
          title={documentData.title}
        />
      ) : isEditing ? (
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', padding: '16px' }}>
          <textarea
            value={content}
            onChange={(e) => setContent(e.target.value)}
            style={{
              flex: 1,
              width: '100%',
              padding: '16px',
              fontFamily: 'monospace',
              fontSize: '0.9rem',
              lineHeight: '1.5',
              border: '1px solid var(--border-color, #d0d7de)',
              borderRadius: '8px',
              resize: 'none',
              background: 'var(--bg-secondary, #f6f8fa)',
              color: 'var(--text-primary, #24292f)',
              outline: 'none'
            }}
            placeholder="Nhập nội dung markdown..."
          />
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              paddingTop: '12px'
            }}
          >
            {error ? (
              <span style={{ color: '#cf222e', fontSize: '0.8rem' }}>⚠️ {error}</span>
            ) : saveSuccess ? (
              <span style={{ color: '#2ea043', fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: '4px' }}>
                <CheckCircle2 size={14} /> Đã lưu thành công!
              </span>
            ) : (
              <span style={{ color: 'var(--text-secondary, #57606a)', fontSize: '0.8rem' }}>
                Nhấn Lưu để cập nhật phiên bản mới.
              </span>
            )}

            <button
              onClick={handleSave}
              disabled={saving}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '6px 16px',
                borderRadius: '6px',
                background: 'var(--primary-color, #0969da)',
                color: '#ffffff',
                border: 'none',
                fontSize: '0.82rem',
                fontWeight: 600,
                cursor: saving ? 'not-allowed' : 'pointer'
              }}
            >
              {saving ? <Loader2 size={14} className="animate-spin" /> : <Save size={14} />}
              Lưu thay đổi
            </button>
          </div>
        </div>
      ) : (
        <div
          style={{
            flex: 1,
            overflowY: 'auto',
            padding: '24px',
            color: 'var(--text-primary, #24292f)',
            lineHeight: '1.6'
          }}
          className="canvas-content-markdown"
        >
          <ReactMarkdown
            remarkPlugins={[remarkGfm, remarkMath]}
            rehypePlugins={[rehypeKatex]}
          >
            {content || '*Tài liệu trống.*'}
          </ReactMarkdown>
        </div>
      )}
    </div>
  );
}
