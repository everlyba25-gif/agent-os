'use client';

import React, { useState, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import { getApiUrl } from '@/utils/api';

interface FileViewerModalProps {
  filePath: string;
  content: string;
  loading: boolean;
  taskId?: number;
  onClose: () => void;
  onSaved?: (updatedContent: string) => void;
}

export default function FileViewerModal({
  filePath,
  content: initialContent,
  loading,
  taskId,
  onClose,
  onSaved,
}: FileViewerModalProps) {
  const [activeMode, setActiveMode] = useState<'preview' | 'edit' | 'diff'>('preview');
  const [editableContent, setEditableContent] = useState(initialContent || '');
  const [isSaving, setIsSaving] = useState(false);
  const [saveStatus, setSaveStatus] = useState<string>('');

  useEffect(() => {
    setEditableContent(initialContent || '');
  }, [initialContent]);

  const isMarkdown = filePath.endsWith('.md');
  const isHtml = filePath.endsWith('.html') || filePath.endsWith('.svg');

  const handleSave = async () => {
    setIsSaving(true);
    setSaveStatus('Đang lưu file...');
    try {
      const res = await fetch(getApiUrl('/kanban/save-file'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          path: filePath,
          content: editableContent,
          task_id: taskId
        }),
      });

      if (res.ok) {
        setSaveStatus('✅ Đã lưu file thành công!');
        if (onSaved) onSaved(editableContent);
        setTimeout(() => setSaveStatus(''), 2500);
      } else {
        const err = await res.json();
        setSaveStatus(`❌ Lỗi: ${err.detail || 'Không thể lưu file'}`);
      }
    } catch (e) {
      setSaveStatus('❌ Lỗi kết nối khi lưu file');
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <div style={{
      position: 'fixed',
      top: 0, left: 0, right: 0, bottom: 0,
      background: 'rgba(0,0,0,0.65)',
      zIndex: 1200,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      backdropFilter: 'blur(8px)'
    }}>
      <div style={{
        background: 'var(--panel-bg, #ffffff)',
        width: '980px',
        maxWidth: '94vw',
        height: '88vh',
        maxHeight: '90vh',
        borderRadius: '16px',
        border: '1px solid var(--border-color, #d0d7de)',
        boxShadow: '0 20px 60px rgba(0,0,0,0.3)',
        display: 'flex',
        flexDirection: 'column',
        overflow: 'hidden'
      }}>
        {/* Header */}
        <div style={{
          padding: '14px 20px',
          borderBottom: '1px solid var(--border-color, #d0d7de)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          background: 'var(--header-bg, #f6f8fa)',
          flexShrink: 0
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', minWidth: 0 }}>
            <span style={{ fontSize: '1.2rem', flexShrink: 0 }}>
              {isMarkdown ? '📄' : isHtml ? '🌐' : '📝'}
            </span>
            <div style={{ minWidth: 0, overflow: 'hidden' }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary, #57606a)', fontWeight: 600 }}>
                FILE ARTIFACT DELIVERABLE
              </div>
              <span style={{
                fontWeight: 700,
                color: 'var(--text-primary, #24292f)',
                fontSize: '0.95rem',
                fontFamily: 'monospace',
                whiteSpace: 'nowrap',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
                display: 'block'
              }}>
                {filePath}
              </span>
            </div>
          </div>

          {/* Mode Switcher & Actions */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexShrink: 0 }}>
            {/* View / Edit / Diff Mode Switch */}
            <div style={{
              display: 'flex',
              background: 'rgba(0,0,0,0.06)',
              borderRadius: '8px',
              padding: '3px',
              border: '1px solid var(--border-color, #d0d7de)'
            }}>
              <button
                type="button"
                onClick={() => setActiveMode('preview')}
                style={{
                  padding: '5px 12px',
                  borderRadius: '6px',
                  border: 'none',
                  background: activeMode === 'preview' ? 'var(--panel-bg, #ffffff)' : 'transparent',
                  color: activeMode === 'preview' ? 'var(--accent-color, #0969da)' : 'var(--text-secondary, #57606a)',
                  fontWeight: 600,
                  fontSize: '0.8rem',
                  cursor: 'pointer',
                  boxShadow: activeMode === 'preview' ? '0 1px 3px rgba(0,0,0,0.1)' : 'none',
                  transition: 'all 0.15s ease'
                }}
              >
                👁️ Xem trước
              </button>
              <button
                type="button"
                onClick={() => setActiveMode('edit')}
                style={{
                  padding: '5px 12px',
                  borderRadius: '6px',
                  border: 'none',
                  background: activeMode === 'edit' ? 'var(--panel-bg, #ffffff)' : 'transparent',
                  color: activeMode === 'edit' ? 'var(--accent-color, #0969da)' : 'var(--text-secondary, #57606a)',
                  fontWeight: 600,
                  fontSize: '0.8rem',
                  cursor: 'pointer',
                  boxShadow: activeMode === 'edit' ? '0 1px 3px rgba(0,0,0,0.1)' : 'none',
                  transition: 'all 0.15s ease'
                }}
              >
                ✏️ Chỉnh sửa
              </button>
              <button
                type="button"
                onClick={() => setActiveMode('diff')}
                style={{
                  padding: '5px 12px',
                  borderRadius: '6px',
                  border: 'none',
                  background: activeMode === 'diff' ? 'var(--panel-bg, #ffffff)' : 'transparent',
                  color: activeMode === 'diff' ? 'var(--accent-color, #0969da)' : 'var(--text-secondary, #57606a)',
                  fontWeight: 600,
                  fontSize: '0.8rem',
                  cursor: 'pointer',
                  boxShadow: activeMode === 'diff' ? '0 1px 3px rgba(0,0,0,0.1)' : 'none',
                  transition: 'all 0.15s ease'
                }}
              >
                🔀 So sánh Diff
              </button>
            </div>

            {/* Save Button */}
            <button
              type="button"
              onClick={handleSave}
              disabled={isSaving}
              style={{
                padding: '6px 14px',
                borderRadius: '7px',
                border: 'none',
                background: '#2ea043',
                color: '#ffffff',
                fontWeight: 600,
                fontSize: '0.82rem',
                cursor: isSaving ? 'not-allowed' : 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                boxShadow: '0 1px 2px rgba(0,0,0,0.1)'
              }}
            >
              💾 {isSaving ? 'Đang lưu...' : 'Lưu File'}
            </button>

            {/* Close Button */}
            <button
              onClick={onClose}
              style={{
                background: 'transparent',
                border: 'none',
                color: 'var(--text-secondary, #57606a)',
                cursor: 'pointer',
                fontSize: '1.2rem',
                padding: '4px 8px',
                borderRadius: '6px'
              }}
            >
              ✕
            </button>
          </div>
        </div>

        {/* Save feedback banner */}
        {saveStatus && (
          <div style={{
            padding: '8px 16px',
            fontSize: '0.82rem',
            fontWeight: 600,
            background: saveStatus.startsWith('✅') ? 'rgba(46, 160, 67, 0.1)' : 'rgba(207, 34, 46, 0.1)',
            color: saveStatus.startsWith('✅') ? '#2ea043' : '#cf222e',
            borderBottom: '1px solid var(--border-color, #d0d7de)'
          }}>
            {saveStatus}
          </div>
        )}

        {/* Content Body */}
        <div style={{ padding: '20px', overflowY: 'auto', flex: 1, display: 'flex', flexDirection: 'column' }}>
          {loading ? (
            <div style={{ textAlign: 'center', color: 'var(--text-secondary, #57606a)', padding: '60px' }}>
              ⏳ Đang tải nội dung file...
            </div>
          ) : activeMode === 'edit' ? (
            /* Editable Textarea / Editor */
            <div style={{ display: 'flex', flexDirection: 'column', flex: 1, gap: '10px' }}>
              <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary, #57606a)', display: 'flex', justifyContent: 'space-between' }}>
                <span>💡 Bạn có thể trực tiếp chỉnh sửa nội dung dưới đây. Bấm <b>"Lưu File"</b> để cập nhật.</span>
                <span>{editableContent.length} ký tự</span>
              </div>
              <textarea
                value={editableContent}
                onChange={(e) => setEditableContent(e.target.value)}
                placeholder="Nội dung file..."
                style={{
                  width: '100%',
                  flex: 1,
                  minHeight: '400px',
                  padding: '16px',
                  fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace',
                  fontSize: '0.88rem',
                  lineHeight: '1.6',
                  background: 'var(--bg-color, #ffffff)',
                  color: 'var(--text-primary, #24292f)',
                  border: '1px solid var(--border-color, #d0d7de)',
                  borderRadius: '10px',
                  resize: 'none',
                  outline: 'none',
                  boxSizing: 'border-box'
                }}
              />
            </div>
          ) : activeMode === 'diff' ? (
            /* Visual Diff Mode */
            <div style={{
              fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace',
              fontSize: '0.86rem',
              lineHeight: '1.5',
              background: 'var(--bg-color, #ffffff)',
              borderRadius: '10px',
              border: '1px solid var(--border-color, #d0d7de)',
              overflowX: 'auto',
              flex: 1,
              padding: '12px 0'
            }}>
              {editableContent.split('\n').map((line, idx) => {
                const isAdded = line.startsWith('+');
                const isRemoved = line.startsWith('-');
                const isHunk = line.startsWith('@@');

                let lineBg = 'transparent';
                let textColor = 'var(--text-primary, #24292f)';

                if (isAdded) {
                  lineBg = 'rgba(46, 160, 67, 0.15)';
                  textColor = '#2da44e';
                } else if (isRemoved) {
                  lineBg = 'rgba(207, 34, 46, 0.15)';
                  textColor = '#cf222e';
                } else if (isHunk) {
                  lineBg = 'rgba(130, 80, 223, 0.15)';
                  textColor = '#8250df';
                }

                return (
                  <div
                    key={idx}
                    style={{
                      display: 'flex',
                      background: lineBg,
                      padding: '2px 12px',
                      color: textColor,
                      whiteSpace: 'pre-wrap',
                      wordBreak: 'break-all'
                    }}
                  >
                    <span style={{ width: '40px', color: 'var(--text-secondary, #57606a)', userSelect: 'none', textAlign: 'right', marginRight: '16px' }}>
                      {idx + 1}
                    </span>
                    <span style={{ flex: 1 }}>{line || ' '}</span>
                  </div>
                );
              })}
            </div>
          ) : isMarkdown ? (
            /* Markdown Preview */
            <div className="markdown-body" style={{ fontSize: '0.9rem', color: 'var(--text-primary, #24292f)', lineHeight: 1.6 }}>
              <ReactMarkdown
                remarkPlugins={[remarkGfm, remarkMath]}
                rehypePlugins={[rehypeKatex]}
                components={{
                  h1: ({ node, ...props }) => <h1 style={{ fontSize: '1.45rem', marginTop: '16px', marginBottom: '10px', borderBottom: '1px solid var(--border-color, #d0d7de)', paddingBottom: '6px' }} {...props} />,
                  h2: ({ node, ...props }) => <h2 style={{ fontSize: '1.25rem', marginTop: '16px', marginBottom: '8px', borderBottom: '1px solid rgba(0,0,0,0.06)', paddingBottom: '4px' }} {...props} />,
                  h3: ({ node, ...props }) => <h3 style={{ fontSize: '1.08rem', marginTop: '14px', marginBottom: '6px' }} {...props} />,
                  p: ({ node, ...props }) => <p style={{ fontSize: '0.9rem', lineHeight: '1.6', margin: '0 0 10px 0' }} {...props} />,
                  li: ({ node, ...props }) => <li style={{ fontSize: '0.9rem', lineHeight: '1.6' }} {...props} />,
                  pre: ({ node, ...props }) => <pre style={{ background: 'rgba(0,0,0,0.05)', borderRadius: '8px', padding: '14px', overflowX: 'auto', fontSize: '0.84rem' }} {...props} />,
                  table: ({ node, ...props }) => <table style={{ borderCollapse: 'collapse', width: '100%', fontSize: '0.84rem', margin: '14px 0' }} {...props} />,
                  th: ({ node, ...props }) => <th style={{ border: '1px solid var(--border-color, #d0d7de)', padding: '8px 12px', background: 'var(--header-bg, #f6f8fa)', fontWeight: 'bold' }} {...props} />,
                  td: ({ node, ...props }) => <td style={{ border: '1px solid var(--border-color, #d0d7de)', padding: '8px 12px' }} {...props} />,
                }}
              >
                {editableContent}
              </ReactMarkdown>
            </div>
          ) : (
            /* Plain Code / HTML / Text Preview */
            <pre style={{
              fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace',
              fontSize: '0.86rem',
              lineHeight: '1.5',
              whiteSpace: 'pre-wrap',
              wordBreak: 'break-all',
              background: 'rgba(0,0,0,0.03)',
              padding: '16px',
              borderRadius: '10px',
              margin: 0,
              color: 'var(--text-primary, #24292f)',
              border: '1px solid var(--border-color, #d0d7de)',
              overflowX: 'auto',
              flex: 1
            }}>
              {editableContent}
            </pre>
          )}
        </div>
      </div>
    </div>
  );
}
