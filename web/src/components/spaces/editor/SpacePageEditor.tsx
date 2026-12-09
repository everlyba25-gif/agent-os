'use client';

import React, { useState, useRef, useEffect, useCallback } from 'react';
import {
  Save,
  Eye,
  Edit3,
  History,
  Download,
  CheckCircle2,
  AlertTriangle,
  RotateCcw,
  Sparkles,
  ExternalLink,
  Loader2,
  ChevronRight,
  PanelLeftOpen,
} from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import 'katex/dist/katex.min.css';

import { PageItem, SpaceItem } from '../hooks/useSpaceData';
import FloatingAiToolbar from './FloatingAiToolbar';
import WysiwygEditor from './WysiwygEditor';

export interface SpacePageEditorProps {
  page: PageItem;
  space: SpaceItem | null;
  editTitle: string;
  editContent: string;
  isSaving: boolean;
  saveSuccess: boolean;
  conflictError: string | null;
  isCopilotOpen?: boolean;
  isLeftCollapsed?: boolean;
  onToggleCopilot?: () => void;
  onToggleLeftCollapse?: () => void;
  onTitleChange: (newTitle: string) => void;
  onContentChange: (newContent: string) => void;
  onSave: () => void;
  onOpenHistory: () => void;
  onOpenExport: () => void;
  onReloadPage?: () => void;
}

export default function SpacePageEditor({
  page,
  space,
  editTitle,
  editContent,
  isSaving,
  saveSuccess,
  conflictError,
  isCopilotOpen = false,
  isLeftCollapsed = false,
  onToggleCopilot,
  onToggleLeftCollapse,
  onTitleChange,
  onContentChange,
  onSave,
  onOpenHistory,
  onOpenExport,
  onReloadPage,
}: SpacePageEditorProps) {
  const [editorMode, setEditorMode] = useState<'view' | 'edit'>('edit');
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const editorBodyRef = useRef<HTMLDivElement>(null);

  // Keyboard shortcut Ctrl/Cmd + S
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 's') {
        e.preventDefault();
        onSave();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [onSave]);

  // Handler when FloatingAiToolbar replaces selected text inline
  const handleApplySelectionReplacement = (replacement: string, startIdx: number, endIdx: number) => {
    const before = editContent.substring(0, startIdx);
    const after = editContent.substring(endIdx);
    const newFullContent = before + replacement + after;
    onContentChange(newFullContent);
  };

  const handleApplyFullContent = (newContent: string) => {
    onContentChange(newContent);
  };

  const handleAppendContent = (contentToAppend: string) => {
    const newFullContent = editContent.trim()
      ? `${editContent.trim()}\n\n${contentToAppend}`
      : contentToAppend;
    onContentChange(newFullContent);
  };

  return (
    <div
      className="ls-editor-container"
      style={{
        flex: 1,
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        minWidth: 0,
        overflow: 'hidden',
        position: 'relative',
        background: 'var(--panel-bg, #ffffff)',
      }}
    >
      {/* ── Top Editor Header ── */}
      <div
        className="ls-editor-header"
        style={{
          height: '42px',
          minHeight: '42px',
          padding: '0 16px',
          borderBottom: '1px solid var(--border-color, #d0d7de)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: '16px',
          background: 'var(--panel-bg, #ffffff)',
          flexShrink: 0,
        }}
      >
        <div style={{ flex: 1, display: 'flex', alignItems: 'center', gap: '10px', minWidth: 0 }}>
          {isLeftCollapsed && onToggleLeftCollapse && (
            <button
              onClick={onToggleLeftCollapse}
              className="ls-btn ls-btn-icon"
              style={{
                background: 'transparent',
                border: '1px solid var(--border-color, #d0d7de)',
                borderRadius: '6px',
                padding: '4px 6px',
                color: 'var(--text-secondary, #57606a)',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                flexShrink: 0,
              }}
              title="Mở rộng danh mục Living Spaces"
            >
              <ChevronRight size={15} />
            </button>
          )}
          <input
            type="text"
            value={editTitle}
            onChange={(e) => onTitleChange(e.target.value)}
            placeholder="Tiêu đề trang..."
            className="ls-title-input"
            style={{
              flex: 1,
              background: 'transparent',
              border: 'none',
              borderBottom: '1px solid transparent',
              fontSize: '1.05rem',
              fontWeight: 700,
              color: 'var(--text-primary, #24292f)',
              outline: 'none',
              padding: '4px 0',
              minWidth: 0,
            }}
          />
          <span
            className="ls-page-badge"
            style={{
              fontSize: '0.72rem',
              fontWeight: 600,
              color: 'var(--text-secondary, #57606a)',
              background: 'rgba(0,0,0,0.05)',
              padding: '2px 8px',
              borderRadius: '12px',
              flexShrink: 0,
            }}
          >
            v{page.revision}
          </span>
        </div>

        {/* Action Controls */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexShrink: 0 }}>
          {/* Mode Switcher */}
          <div
            className="ls-tab-switcher"
            style={{
              display: 'flex',
              background: 'var(--bg-color, #f6f8fa)',
              borderRadius: '8px',
              padding: '3px',
              border: '1px solid var(--border-color, #d0d7de)',
              gap: '2px',
            }}
          >
            <button
              onClick={() => setEditorMode('view')}
              className={`ls-tab-btn ${editorMode === 'view' ? 'active' : ''}`}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
                padding: '5px 8px',
                borderRadius: '6px',
                border: 'none',
                cursor: 'pointer',
                color: editorMode === 'view' ? 'var(--accent-color, #0969da)' : 'var(--text-secondary, #57606a)',
                background: editorMode === 'view' ? 'var(--panel-bg, #ffffff)' : 'transparent',
                boxShadow: editorMode === 'view' ? '0 1px 3px rgba(0,0,0,0.1)' : 'none',
              }}
              title="Chế độ xem trước"
              aria-label="Xem trước"
            >
              <Eye size={14} />
            </button>
            <button
              onClick={() => setEditorMode('edit')}
              className={`ls-tab-btn ${editorMode === 'edit' ? 'active' : ''}`}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
                padding: '5px 8px',
                borderRadius: '6px',
                border: 'none',
                cursor: 'pointer',
                color: editorMode === 'edit' ? 'var(--accent-color, #0969da)' : 'var(--text-secondary, #57606a)',
                background: editorMode === 'edit' ? 'var(--panel-bg, #ffffff)' : 'transparent',
                boxShadow: editorMode === 'edit' ? '0 1px 3px rgba(0,0,0,0.1)' : 'none',
              }}
              title="Chế độ soạn thảo (WYSIWYG)"
              aria-label="Soạn thảo"
            >
              <Edit3 size={14} />
            </button>
          </div>

          {/* History */}
          <button
            onClick={onOpenHistory}
            className="ls-btn ls-btn-secondary"
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center',
              padding: '6px 8px',
              borderRadius: '8px',
              border: '1px solid var(--border-color, #d0d7de)',
              background: 'var(--panel-bg, #ffffff)',
              color: 'var(--text-secondary, #57606a)',
              cursor: 'pointer',
            }}
            title="Lịch sử phiên bản"
          >
            <History size={14} />
          </button>

          {/* Export */}
          <button
            onClick={onOpenExport}
            className="ls-btn ls-btn-secondary"
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center',
              padding: '6px 8px',
              borderRadius: '8px',
              border: '1px solid var(--border-color, #d0d7de)',
              background: 'var(--panel-bg, #ffffff)',
              color: 'var(--text-secondary, #57606a)',
              cursor: 'pointer',
            }}
            title="Xuất bản ấn phẩm PDF/EPUB/DOCX"
          >
            <Download size={14} />
          </button>

          {/* AI Copilot Toggle Button */}
          {onToggleCopilot && (
            <button
              onClick={onToggleCopilot}
              className={`ls-btn ${isCopilotOpen ? 'active' : ''}`}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '5px',
                padding: '5px 10px',
                borderRadius: '8px',
                border: isCopilotOpen
                  ? '1px solid var(--accent-color, #0969da)'
                  : '1px solid var(--border-color, #d0d7de)',
                background: isCopilotOpen
                  ? 'rgba(9, 105, 218, 0.1)'
                  : 'var(--panel-bg, #ffffff)',
                color: isCopilotOpen
                  ? 'var(--accent-color, #0969da)'
                  : 'var(--text-secondary, #57606a)',
                fontSize: '0.78rem',
                fontWeight: 600,
                cursor: 'pointer',
                transition: 'all 0.15s ease',
              }}
              title={isCopilotOpen ? 'Ẩn trợ lý Copilot' : 'Mở trợ lý Copilot (AI cùng sửa nội dung)'}
            >
              <Sparkles size={13} style={{ color: isCopilotOpen ? 'var(--accent-color, #0969da)' : '#8250df' }} />
              <span>Copilot</span>
            </button>
          )}

          {/* Save Button */}
          <button
            onClick={onSave}
            disabled={isSaving}
            className={`ls-btn ${saveSuccess ? 'ls-btn-success' : 'ls-btn-primary'}`}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '6px',
              padding: '6px 14px',
              borderRadius: '8px',
              background: saveSuccess ? '#1a7f37' : 'var(--accent-color, #0969da)',
              color: '#ffffff',
              border: 'none',
              fontWeight: 600,
              fontSize: '0.82rem',
              cursor: isSaving ? 'not-allowed' : 'pointer',
              boxShadow: '0 1px 3px rgba(0,0,0,0.1)',
            }}
          >
            {isSaving ? (
              <>
                <Loader2 size={13} className="animate-spin" />
                <span>Đang lưu...</span>
              </>
            ) : saveSuccess ? (
              <>
                <CheckCircle2 size={13} />
                <span>Đã lưu</span>
              </>
            ) : (
              <>
                <Save size={13} />
                <span>Lưu</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* ── Conflict Banner (Optimistic Concurrency Control) ── */}
      {conflictError && (
        <div
          style={{
            background: 'rgba(210, 153, 34, 0.1)',
            borderBottom: '1px solid rgba(210, 153, 34, 0.3)',
            color: '#9a6700',
            padding: '8px 20px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            fontSize: '0.82rem',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <AlertTriangle size={15} style={{ color: '#d29922', flexShrink: 0 }} />
            <span>{conflictError}</span>
          </div>
          {onReloadPage && (
            <button
              onClick={onReloadPage}
              style={{
                background: '#d29922',
                color: '#ffffff',
                border: 'none',
                padding: '4px 10px',
                borderRadius: '6px',
                fontWeight: 600,
                fontSize: '0.78rem',
                cursor: 'pointer',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '4px',
              }}
            >
              <RotateCcw size={11} /> Tải lại bản mới nhất
            </button>
          )}
        </div>
      )}

      {/* ── Main Workspace Body ── */}
      <div
        ref={editorBodyRef}
        className="ls-editor-body"
        style={{
          flex: 1,
          display: 'flex',
          height: '100%',
          overflow: 'hidden',
          minHeight: 0,
          boxSizing: 'border-box',
          position: 'relative',
        }}
      >
        {/* Editor Pane (WYSIWYG Rich-Text Editor) */}
        {editorMode === 'edit' && (
          <div
            className="ls-wysiwyg-pane"
            style={{
              flex: 1,
              width: '100%',
              height: '100%',
              display: 'flex',
              flexDirection: 'column',
              minWidth: 0,
              overflow: 'hidden',
              boxSizing: 'border-box',
            }}
          >
            <WysiwygEditor
              content={editContent}
              onChange={onContentChange}
              placeholder="Nhập nội dung tài liệu tại đây (Bôi đen văn bản để gọi AI hỗ trợ)..."
            />
          </div>
        )}

        {/* Live Preview Pane (Shown in 'view') */}
        {editorMode === 'view' && (
          <div
            className="ls-preview-pane message hover-scroll-container"
            style={{
              flex: 1,
              width: '100%',
              height: '100%',
              overflowY: 'auto',
              padding: '24px 32px',
              background: 'var(--bg-color, #f6f8fa)',
              color: 'var(--text-primary, #24292f)',
              minWidth: 0,
              boxSizing: 'border-box',
            }}
          >
            <div style={{ maxWidth: '800px', margin: '0 auto', fontSize: '0.92rem', lineHeight: 1.7 }}>
              <ReactMarkdown
                remarkPlugins={[remarkGfm, remarkMath]}
                rehypePlugins={[rehypeKatex]}
              >
                {editContent || '*Trang tài liệu chưa có nội dung. Chuyển sang tab Soạn thảo để bắt đầu.*'}
              </ReactMarkdown>
            </div>
          </div>
        )}
      </div>

      {/* ── Floating AI Toolbar & Integrated Copilot Drawer (Pillar 3) ── */}
      <FloatingAiToolbar
        pageId={page.id}
        spaceId={page.space_id}
        spaceName={space?.name || 'Living Space'}
        pageTitle={editTitle || page.title}
        pageContent={editContent}
        textareaRef={textareaRef}
        editorContainerRef={editorBodyRef}
        onApplySelectionReplacement={handleApplySelectionReplacement}
        onApplyFullContent={handleApplyFullContent}
        onAppendContent={handleAppendContent}
        onOpenCopilot={onToggleCopilot}
      />
    </div>
  );
}
