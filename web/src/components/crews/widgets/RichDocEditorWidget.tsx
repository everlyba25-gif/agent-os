"use client";

import React, { useState, useMemo } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { BookOpen, Edit3, Eye, Copy, Check, Download, FileText, Clock } from "lucide-react";

interface RichDocEditorWidgetProps {
  content: string;
  filename?: string;
  onSave?: (updatedContent: string) => void;
  readOnly?: boolean;
}

export function RichDocEditorWidget({
  content,
  filename = "document.md",
  onSave,
  readOnly = false,
}: RichDocEditorWidgetProps) {
  const [docContent, setDocContent] = useState(content || "");
  const [isEditing, setIsEditing] = useState(false);
  const [copied, setCopied] = useState(false);

  // Synchronize when content prop changes
  React.useEffect(() => {
    setDocContent(content || "");
  }, [content]);

  // Document metrics
  const { wordsCount, readingTimeMinutes } = useMemo(() => {
    const text = docContent.trim();
    if (!text) {
      return { wordsCount: 0, readingTimeMinutes: 0 };
    }
    const words = text.split(/\s+/).filter(Boolean).length;
    const readingTime = Math.max(1, Math.round(words / 200));
    return {
      wordsCount: words,
      readingTimeMinutes: readingTime,
    };
  }, [docContent]);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(docContent);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (e) {
      // Fallback
    }
  };

  const handleDownload = () => {
    const blob = new Blob([docContent], { type: "text/markdown;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename.endsWith(".md") ? filename : `${filename}.md`;
    link.click();
    URL.revokeObjectURL(url);
  };

  const handleTextChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    const newVal = e.target.value;
    setDocContent(newVal);
    if (onSave) {
      onSave(newVal);
    }
  };

  return (
    <div className="tw-doc-container">
      {/* Header Bar */}
      <div className="tw-doc-toolbar">
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <BookOpen size={14} style={{ color: '#3b82f6' }} />
          <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{filename}</span>
        </div>

        {/* Toolbar Buttons */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          {!readOnly && (
            <div style={{ display: 'flex', background: 'var(--bg-color)', padding: '2px', borderRadius: '6px', border: '1px solid var(--border-color)' }}>
              <button
                type="button"
                onClick={() => setIsEditing(false)}
                title="Xem tài liệu"
                style={{
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  padding: '4px 6px', borderRadius: '4px', border: 'none',
                  background: !isEditing ? 'var(--panel-bg)' : 'transparent',
                  color: !isEditing ? 'var(--text-primary)' : 'var(--text-secondary)',
                  cursor: 'pointer',
                  boxShadow: !isEditing ? '0 1px 3px rgba(0,0,0,0.1)' : 'none'
                }}
              >
                <Eye size={13} />
              </button>
              <button
                type="button"
                onClick={() => setIsEditing(true)}
                title="Chỉnh sửa tài liệu"
                style={{
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  padding: '4px 6px', borderRadius: '4px', border: 'none',
                  background: isEditing ? 'var(--panel-bg)' : 'transparent',
                  color: isEditing ? 'var(--text-primary)' : 'var(--text-secondary)',
                  cursor: 'pointer',
                  boxShadow: isEditing ? '0 1px 3px rgba(0,0,0,0.1)' : 'none'
                }}
              >
                <Edit3 size={13} />
              </button>
            </div>
          )}

          <button
            type="button"
            onClick={handleCopy}
            style={{
              padding: '5px', borderRadius: '6px',
              border: '1px solid var(--border-color)', background: 'var(--panel-bg)',
              color: 'var(--text-secondary)', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center'
            }}
            title="Sao chép toàn bộ nội dung"
          >
            {copied ? <Check size={12} style={{ color: '#10b981' }} /> : <Copy size={12} />}
          </button>

          <button
            type="button"
            onClick={handleDownload}
            title="Tải về tập tin"
            style={{
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              padding: '5px', borderRadius: '6px',
              border: '1px solid var(--border-color)', background: 'var(--panel-bg)',
              color: 'var(--text-secondary)', cursor: 'pointer'
            }}
          >
            <Download size={13} />
          </button>
        </div>
      </div>

      {/* Editor / Markdown Canvas */}
      <div className="tw-doc-content">
        {isEditing ? (
          <textarea
            value={docContent}
            onChange={handleTextChange}
            placeholder="Nhập nội dung tài liệu bản thảo Markdown tại đây..."
            style={{
              width: '100%', height: '100%', minHeight: '350px',
              padding: '16px', borderRadius: '6px',
              background: 'var(--bg-color)', border: '1px solid var(--border-color)',
              color: 'var(--text-primary)', fontFamily: 'monospace', fontSize: '12px',
              lineHeight: 1.6, resize: 'none', outline: 'none'
            }}
          />
        ) : (
          <article style={{ lineHeight: 1.7, color: 'var(--text-primary)' }}>
            {docContent ? (
              <ReactMarkdown 
                remarkPlugins={[remarkGfm]}
                components={{
                  h1: ({ node, ...props }) => <h1 style={{ fontSize: '1.4rem', fontWeight: 800, margin: '16px 0 10px 0', borderBottom: '1px solid var(--border-color)', paddingBottom: '6px' }} {...props} />,
                  h2: ({ node, ...props }) => <h2 style={{ fontSize: '1.2rem', fontWeight: 700, margin: '14px 0 8px 0', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '4px' }} {...props} />,
                  h3: ({ node, ...props }) => <h3 style={{ fontSize: '1.05rem', fontWeight: 600, margin: '12px 0 6px 0' }} {...props} />,
                  p: ({ node, ...props }) => <p style={{ margin: '0 0 10px 0' }} {...props} />,
                  ul: ({ node, ...props }) => <ul style={{ paddingLeft: '20px', margin: '4px 0 10px 0' }} {...props} />,
                  ol: ({ node, ...props }) => <ol style={{ paddingLeft: '20px', margin: '4px 0 10px 0' }} {...props} />,
                  li: ({ node, ...props }) => <li style={{ marginBottom: '4px' }} {...props} />,
                  blockquote: ({ node, ...props }) => <blockquote style={{ borderLeft: '3px solid #6366f1', paddingLeft: '12px', margin: '8px 0', color: 'var(--text-secondary)' }} {...props} />,
                  code: ({ node, ...props }) => <code style={{ background: 'var(--hover-bg)', padding: '2px 5px', borderRadius: '4px', fontFamily: 'monospace', fontSize: '11px' }} {...props} />,
                }}
              >
                {docContent}
              </ReactMarkdown>
            ) : (
              <p style={{ color: 'var(--text-secondary)', fontStyle: 'italic', textAlign: 'center', padding: '48px 0' }}>
                Chưa có nội dung bản thảo. Hãy yêu cầu Studio Bot bắt đầu viết!
              </p>
            )}
          </article>
        )}
      </div>
    </div>
  );
}
