'use client';

import React, { useState, useEffect, useRef } from 'react';
import {
  Sparkles,
  Scissors,
  Table,
  Workflow,
  Globe,
  Check,
  X,
  Loader2,
  CornerDownLeft,
  MoreHorizontal,
} from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import 'katex/dist/katex.min.css';
import { getApiUrl } from '../../../utils/api';
import { markdownToHtml } from './markdownConverter';
import { useAppModal } from '@/components/AppModalProvider';

export interface FloatingAiToolbarProps {
  pageId: string;
  spaceId: string;
  spaceName: string;
  pageTitle: string;
  pageContent: string;
  textareaRef?: React.RefObject<HTMLTextAreaElement | null>;
  editorContainerRef?: React.RefObject<HTMLElement | null>;
  onApplySelectionReplacement: (replacement: string, startIdx: number, endIdx: number) => void;
  onApplyFullContent?: (newContent: string) => void;
  onAppendContent?: (contentToAppend: string) => void;
  onOpenCopilot?: (selectedText?: string) => void;
}

interface SelectionState {
  text: string;
  start: number;
  end: number;
  top: number;
  left: number;
  visible: boolean;
}

const TOOLBAR_HEIGHT = 126;
const TOOLBAR_WIDTH = 520;

export default function FloatingAiToolbar({
  pageId,
  spaceId,
  spaceName,
  pageTitle,
  pageContent,
  textareaRef,
  editorContainerRef,
  onApplySelectionReplacement,
  onApplyFullContent,
  onOpenCopilot,
}: FloatingAiToolbarProps) {
  const { showAlert } = useAppModal();
  const toolbarRef = useRef<HTMLDivElement>(null);
  const moreMenuRef = useRef<HTMLDivElement>(null);
  const savedRangeRef = useRef<Range | null>(null);

  // Popover State
  const [selection, setSelection] = useState<SelectionState>({
    text: '',
    start: 0,
    end: 0,
    top: 0,
    left: 0,
    visible: false,
  });

  const [isTransforming, setIsTransforming] = useState<boolean>(false);
  const [transformPreview, setTransformPreview] = useState<string | null>(null);
  const [activeAction, setActiveAction] = useState<string | null>(null);
  const [customPrompt, setCustomPrompt] = useState<string>('');
  const [isMoreOpen, setIsMoreOpen] = useState<boolean>(false);

  // ── 1. Text Selection Listener on Textarea & WYSIWYG Container ─────────────────
  useEffect(() => {
    const checkSelection = () => {
      // 1. Check textarea first if available
      const textarea = textareaRef?.current;
      if (textarea && document.activeElement === textarea) {
        const start = textarea.selectionStart;
        const end = textarea.selectionEnd;
        const selected = textarea.value.substring(start, end).trim();

        if (selected.length >= 3) {
          const rect = textarea.getBoundingClientRect();
          let top = rect.top - TOOLBAR_HEIGHT - 12;
          if (top < 65) top = rect.bottom + 12;
          const left = Math.min(Math.max(20, rect.left), window.innerWidth - TOOLBAR_WIDTH - 20);

          setSelection({
            text: selected,
            start,
            end,
            top,
            left,
            visible: true,
          });
          setIsMoreOpen(false);
          return;
        }
      }

      // 2. Check window.getSelection() for WYSIWYG / ContentEditable
      if (typeof window !== 'undefined') {
        const sel = window.getSelection();
        if (sel && sel.rangeCount > 0 && !sel.isCollapsed) {
          const selectedText = sel.toString().trim();
          if (selectedText.length >= 3) {
            const range = sel.getRangeAt(0);
            savedRangeRef.current = range.cloneRange();
            const rect = range.getBoundingClientRect();

            // Check if inside editorContainer if provided
            if (!editorContainerRef?.current || editorContainerRef.current.contains(range.commonAncestorContainer)) {
              let top = rect.top - TOOLBAR_HEIGHT - 12;
              if (top < 65) {
                // Not enough room above, place below selection
                top = rect.bottom + 12;
              }
              if (top + TOOLBAR_HEIGHT > window.innerHeight - 10) {
                top = Math.max(10, window.innerHeight - TOOLBAR_HEIGHT - 10);
              }

              let left = rect.left;
              if (left + TOOLBAR_WIDTH > window.innerWidth - 20) {
                left = window.innerWidth - TOOLBAR_WIDTH - 20;
              }
              if (left < 20) {
                left = 20;
              }

              const idx = pageContent.indexOf(selectedText);
              setSelection({
                text: selectedText,
                start: idx >= 0 ? idx : -1,
                end: idx >= 0 ? idx + selectedText.length : -1,
                top,
                left,
                visible: true,
              });
              setIsMoreOpen(false);
              return;
            }
          }
        }
      }

      // If clicked outside and no active transform preview, dismiss toolbar
      if (!transformPreview && !isTransforming) {
        setSelection((prev) => ({ ...prev, visible: false }));
        setIsMoreOpen(false);
      }
    };

    const handleMouseUp = (e: MouseEvent) => {
      // If clicking inside the toolbar itself (or interacting with input/buttons), DO NOT HIDE
      if (toolbarRef.current && toolbarRef.current.contains(e.target as Node)) {
        return;
      }
      checkSelection();
    };

    const handleKeyUp = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setSelection((prev) => ({ ...prev, visible: false }));
        setTransformPreview(null);
        setIsMoreOpen(false);
        return;
      }
      if (toolbarRef.current && toolbarRef.current.contains(e.target as Node)) {
        return;
      }
      checkSelection();
    };

    window.addEventListener('mouseup', handleMouseUp);
    window.addEventListener('keyup', handleKeyUp);
    return () => {
      window.removeEventListener('mouseup', handleMouseUp);
      window.removeEventListener('keyup', handleKeyUp);
    };
  }, [textareaRef, editorContainerRef, pageContent, transformPreview, isTransforming]);

  // ── 2. Inline Transform Action Execution ─────────────────────────────────────
  const handleInlineAction = async (action: string, customInstruction?: string) => {
    if (!selection.text || !pageId) return;
    setIsMoreOpen(false);
    setIsTransforming(true);
    setActiveAction(action);
    setTransformPreview(null);

    try {
      const res = await fetch(getApiUrl(`/api/spaces/pages/${pageId}/inline-transform`), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          selected_text: selection.text,
          action,
          custom_instruction: customInstruction || '',
        }),
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `HTTP ${res.status}`);
      }
      const data = await res.json();
      setTransformPreview(data.transformed || '');
    } catch (err: any) {
      console.error('Inline transform failed:', err);
      showAlert('Lỗi chuyển đổi AI', err.message || 'Đã có lỗi xảy ra trong quá trình chuyển đổi AI.', { variant: 'warning' });
      setTransformPreview(null);
    } finally {
      setIsTransforming(false);
    }
  };

  const handleCustomSubmit = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!customPrompt.trim() || isTransforming) return;
    handleInlineAction('custom', customPrompt.trim());
    setCustomPrompt('');
  };

  const handleApplyReplacement = () => {
    if (transformPreview !== null) {
      // 1. Priority: Replace in WYSIWYG ContentEditable via savedRange
      if (savedRangeRef.current && editorContainerRef?.current) {
        const range = savedRangeRef.current;
        const editorContentEl = editorContainerRef.current.querySelector('.ls-wysiwyg-content') as HTMLElement | null;
        if (editorContentEl && editorContentEl.contains(range.commonAncestorContainer)) {
          range.deleteContents();
          const tempDiv = document.createElement('div');
          tempDiv.innerHTML = markdownToHtml(transformPreview);
          const frag = document.createDocumentFragment();
          while (tempDiv.firstChild) {
            frag.appendChild(tempDiv.firstChild);
          }
          range.insertNode(frag);
          // Dispatch input event to re-serialize DOM to markdown
          editorContentEl.dispatchEvent(new Event('input', { bubbles: true }));
          setTransformPreview(null);
          setSelection((prev) => ({ ...prev, visible: false }));
          setIsMoreOpen(false);
          return;
        }
      }

      // 2. Textarea index-based replacement (Markdown source mode)
      if (selection.start >= 0 && selection.end >= selection.start) {
        onApplySelectionReplacement(transformPreview, selection.start, selection.end);
      } else if (onApplyFullContent) {
        const newContent = pageContent.replace(selection.text, transformPreview);
        onApplyFullContent(newContent);
      } else {
        onApplySelectionReplacement(transformPreview, 0, 0);
      }

      setTransformPreview(null);
      setSelection((prev) => ({ ...prev, visible: false }));
      setIsMoreOpen(false);
    }
  };

  const handleCancelReplacement = () => {
    setTransformPreview(null);
    setSelection((prev) => ({ ...prev, visible: false }));
    setIsMoreOpen(false);
  };

  if (!selection.visible) return null;

  return (
    <div
      ref={toolbarRef}
      className="ls-floating-toolbar"
      onMouseDown={(e) => e.stopPropagation()}
      style={{
        position: 'fixed',
        top: `${selection.top}px`,
        left: `${selection.left}px`,
        zIndex: 1000,
        background: 'var(--panel-bg, #ffffff)',
        color: 'var(--text-primary, #24292f)',
        border: '1px solid var(--border-color, #d0d7de)',
        borderRadius: '12px',
        boxShadow: '0 12px 36px rgba(0, 0, 0, 0.16)',
        padding: '10px 14px',
        display: 'flex',
        flexDirection: 'column',
        gap: '8px',
        fontSize: '0.8rem',
        backdropFilter: 'blur(16px)',
        boxSizing: 'border-box',
        width: `${TOOLBAR_WIDTH}px`,
        maxWidth: 'calc(100vw - 32px)',
        animation: 'fadeIn 0.15s ease-out',
      }}
    >
      {/* ── State 1: Transforming Loader ── */}
      {isTransforming ? (
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '12px 10px', color: 'var(--accent-color, #0969da)' }}>
          <Loader2 size={16} className="animate-spin" />
          <span style={{ fontWeight: 600 }}>AI đang xử lý đoạn văn bản ({activeAction || 'chuyển đổi'})...</span>
        </div>
      ) : transformPreview !== null ? (
        /* ── State 2: Preview Diff / Result ── */
        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', width: '100%' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid var(--border-color, #d0d7de)', paddingBottom: '6px' }}>
            <span style={{ color: '#1a7f37', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '4px' }}>
              <Check size={14} /> Kết quả gợi ý từ AI:
            </span>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <button
                type="button"
                onClick={handleApplyReplacement}
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '4px',
                  background: '#1a7f37',
                  color: '#ffffff',
                  padding: '4px 12px',
                  borderRadius: '6px',
                  fontWeight: 600,
                  fontSize: '0.78rem',
                  border: 'none',
                  cursor: 'pointer',
                  boxShadow: '0 1px 2px rgba(0,0,0,0.1)',
                }}
                title="Thay thế đoạn văn bản đã chọn trong tài liệu"
              >
                <Check size={12} /> Áp dụng
              </button>
              <button
                type="button"
                onClick={handleCancelReplacement}
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '4px',
                  background: 'var(--hover-bg, #f3f4f6)',
                  color: 'var(--text-primary, #24292f)',
                  padding: '4px 10px',
                  borderRadius: '6px',
                  fontWeight: 600,
                  fontSize: '0.78rem',
                  border: '1px solid var(--border-color, #d0d7de)',
                  cursor: 'pointer',
                }}
                title="Hủy bỏ"
              >
                <X size={12} /> Hủy
              </button>
            </div>
          </div>

          <div
            className="message hover-scroll-container"
            style={{
              maxHeight: '220px',
              overflowY: 'auto',
              padding: '8px 12px',
              background: 'var(--bg-color, #f6f8fa)',
              borderRadius: '8px',
              border: '1px solid var(--border-color, #d0d7de)',
              fontSize: '0.84rem',
              lineHeight: 1.6,
            }}
          >
            <ReactMarkdown
              remarkPlugins={[remarkGfm, remarkMath]}
              rehypePlugins={[rehypeKatex]}
            >
              {transformPreview}
            </ReactMarkdown>
          </div>
        </div>
      ) : (
        /* ── State 3: Quick Action Buttons & Multi-line Custom Prompt Bar ── */
        <>
          {/* Row 1: Action Pills + More Menu (...) + Ask Copilot + Pinned Close Button */}
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              gap: '6px',
              width: '100%',
            }}
          >
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '4px',
                flexWrap: 'nowrap',
                minWidth: 0,
              }}
            >
              {/* AI Badge */}
              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '4px',
                  paddingRight: '6px',
                  marginRight: '2px',
                  borderRight: '1px solid var(--border-color, #d0d7de)',
                  color: 'var(--accent-color, #0969da)',
                  fontWeight: 700,
                  fontSize: '0.78rem',
                  whiteSpace: 'nowrap',
                  flexShrink: 0,
                }}
              >
                <Sparkles size={13} />
                <span>AI Inline</span>
              </div>

              {/* Primary Action 1: Sắc nét */}
              <button
                type="button"
                onClick={() => handleInlineAction('improve')}
                className="ls-popup-pill"
                title="Viết lại trau chuốt, sắc nét hơn"
              >
                <Sparkles size={12} style={{ color: '#d29922' }} />
                <span>Sắc nét</span>
              </button>

              {/* Primary Action 2: Tóm tắt */}
              <button
                type="button"
                onClick={() => handleInlineAction('summarize')}
                className="ls-popup-pill"
                title="Rút gọn ý chính"
              >
                <Scissors size={12} style={{ color: '#0969da' }} />
                <span>Tóm tắt</span>
              </button>

              {/* Primary Action 3: Bảng */}
              <button
                type="button"
                onClick={() => handleInlineAction('table')}
                className="ls-popup-pill"
                title="Chuyển thành bảng dữ liệu Markdown"
              >
                <Table size={12} style={{ color: '#1a7f37' }} />
                <span>Bảng</span>
              </button>

              {/* More Actions Dropdown Trigger (...) */}
              <div ref={moreMenuRef} style={{ position: 'relative' }}>
                <button
                  type="button"
                  onClick={() => setIsMoreOpen((prev) => !prev)}
                  className={`ls-popup-pill ${isMoreOpen ? 'active' : ''}`}
                  style={{
                    padding: '4px 6px',
                    background: isMoreOpen ? 'rgba(0, 0, 0, 0.08)' : 'transparent',
                  }}
                  title="Thêm các lựa chọn xử lý khác (Mermaid, Dịch...)"
                >
                  <MoreHorizontal size={14} />
                </button>

                {/* More Options Popover Menu */}
                {isMoreOpen && (
                  <div
                    className="ls-popup-dropdown"
                    style={{
                      position: 'absolute',
                      top: 'calc(100% + 4px)',
                      left: 0,
                      zIndex: 1200,
                      background: 'var(--panel-bg, #ffffff)',
                      border: '1px solid var(--border-color, #d0d7de)',
                      borderRadius: '8px',
                      boxShadow: '0 8px 24px rgba(0, 0, 0, 0.16)',
                      padding: '4px',
                      minWidth: '190px',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '2px',
                    }}
                  >
                    <button
                      type="button"
                      onClick={() => handleInlineAction('mermaid')}
                      className="ls-dropdown-item"
                    >
                      <Workflow size={13} style={{ color: '#8250df', flexShrink: 0 }} />
                      <span>Vẽ sơ đồ Mermaid</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => handleInlineAction('translate')}
                      className="ls-dropdown-item"
                    >
                      <Globe size={13} style={{ color: '#0969da', flexShrink: 0 }} />
                      <span>Dịch sang Anh / Việt</span>
                    </button>
                  </div>
                )}
              </div>

              {/* Ask Copilot (Always fully visible, no truncation) */}
              {onOpenCopilot && (
                <button
                  type="button"
                  onClick={() => {
                    onOpenCopilot(selection.text);
                    setSelection((prev) => ({ ...prev, visible: false }));
                    setIsMoreOpen(false);
                  }}
                  className="ls-popup-pill"
                  style={{
                    background: 'rgba(130, 80, 223, 0.12)',
                    color: '#8250df',
                    fontWeight: 600,
                    whiteSpace: 'nowrap',
                    flexShrink: 0,
                  }}
                  title="Mở Copilot để trao đổi sâu về đoạn văn bản này"
                >
                  <Sparkles size={12} style={{ color: '#8250df' }} />
                  <span>Hỏi Copilot</span>
                </button>
              )}
            </div>

            {/* Pinned Close Button X */}
            <button
              type="button"
              onClick={() => {
                setSelection((prev) => ({ ...prev, visible: false }));
                setIsMoreOpen(false);
              }}
              style={{
                background: 'transparent',
                border: 'none',
                color: 'var(--text-secondary, #57606a)',
                cursor: 'pointer',
                padding: '4px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                borderRadius: '4px',
                flexShrink: 0,
              }}
              title="Đóng thanh công cụ (Esc)"
            >
              <X size={14} />
            </button>
          </div>

          {/* Row 2: Multi-line Custom Instruction Input Bar (Taller, comfortable typing) */}
          <form
            onSubmit={handleCustomSubmit}
            style={{
              display: 'flex',
              flexDirection: 'column',
              gap: '6px',
              background: 'var(--bg-color, #f6f8fa)',
              border: '1px solid var(--border-color, #d0d7de)',
              borderRadius: '8px',
              padding: '8px 10px',
              width: '100%',
              boxSizing: 'border-box',
            }}
          >
            <textarea
              value={customPrompt}
              onChange={(e) => setCustomPrompt(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  handleCustomSubmit();
                }
              }}
              placeholder="✨ Hướng dẫn AI sửa đoạn này (ví dụ: viết theo giọng châm biếm, thêm ví dụ, bổ sung số liệu)..."
              rows={2}
              style={{
                width: '100%',
                minHeight: '44px',
                maxHeight: '120px',
                background: 'transparent',
                border: 'none',
                outline: 'none',
                resize: 'none',
                fontSize: '0.8rem',
                lineHeight: 1.5,
                color: 'var(--text-primary, #24292f)',
                fontFamily: 'inherit',
                padding: 0,
                boxSizing: 'border-box',
              }}
            />

            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                paddingTop: '2px',
                borderTop: '1px solid rgba(0,0,0,0.04)',
              }}
            >
              <span style={{ fontSize: '0.68rem', color: 'var(--text-secondary, #8c959f)' }}>
                Nhấn <kbd style={{ padding: '1px 4px', borderRadius: '3px', background: 'rgba(0,0,0,0.06)', fontFamily: 'monospace' }}>Enter</kbd> gửi, <kbd style={{ padding: '1px 4px', borderRadius: '3px', background: 'rgba(0,0,0,0.06)', fontFamily: 'monospace' }}>Shift+Enter</kbd> xuống dòng
              </span>

              <button
                type="submit"
                disabled={!customPrompt.trim() || isTransforming}
                style={{
                  background: customPrompt.trim() ? 'var(--accent-color, #0969da)' : 'transparent',
                  color: customPrompt.trim() ? '#ffffff' : 'var(--text-secondary, #57606a)',
                  border: 'none',
                  borderRadius: '5px',
                  padding: '3px 8px',
                  cursor: customPrompt.trim() ? 'pointer' : 'default',
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '4px',
                  fontSize: '0.72rem',
                  fontWeight: 600,
                  flexShrink: 0,
                  transition: 'all 0.15s ease',
                }}
                title="Gửi chỉ thị cho AI (Enter)"
              >
                <span>Gửi</span>
                <CornerDownLeft size={11} />
              </button>
            </div>
          </form>
        </>
      )}
    </div>
  );
}
