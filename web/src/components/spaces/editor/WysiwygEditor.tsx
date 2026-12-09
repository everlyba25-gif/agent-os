'use client';

import React, { useState, useRef, useEffect, useCallback } from 'react';
import {
  Bold,
  Italic,
  Underline,
  Strikethrough,
  Code,
  List,
  ListOrdered,
  Quote,
  Table,
  Minus,
  Link2,
  Undo,
  Redo,
  RemoveFormatting,
  Heading1,
  Heading2,
  Heading3,
  FileCode,
  FileText,
  Eye,
} from 'lucide-react';
import { markdownToHtml, htmlToMarkdown } from './markdownConverter';

export interface WysiwygEditorProps {
  content: string;
  onChange: (markdown: string) => void;
  placeholder?: string;
  onSelectionChange?: (selectedText: string, rect: DOMRect | null) => void;
}

export default function WysiwygEditor({
  content,
  onChange,
  placeholder = 'Nhập nội dung tài liệu tại đây... Bôi đen văn bản để gọi AI hỗ trợ.',
  onSelectionChange,
}: WysiwygEditorProps) {
  const editorRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const isTypingRef = useRef<boolean>(false);
  const lastMarkdownRef = useRef<string>(content);
  const [isRawMarkdown, setIsRawMarkdown] = useState<boolean>(false);

  // ── 1. Initial Load & External Content Sync ─────────────────────────────────
  useEffect(() => {
    // Only update DOM if the markdown changed externally (e.g. from AI, revision restore, page load)
    if (editorRef.current && content !== lastMarkdownRef.current) {
      lastMarkdownRef.current = content;
      const html = markdownToHtml(content);
      editorRef.current.innerHTML = html;
    }
  }, [content]);

  // Initial populate on mount
  useEffect(() => {
    if (editorRef.current && !editorRef.current.innerHTML) {
      editorRef.current.innerHTML = markdownToHtml(content);
    }
  }, []);

  // ── 2. Handle User Input in ContentEditable ──────────────────────────────────
  const handleInput = useCallback(() => {
    if (!editorRef.current) return;
    isTypingRef.current = true;
    const currentHtml = editorRef.current.innerHTML;
    const newMarkdown = htmlToMarkdown(currentHtml);
    lastMarkdownRef.current = newMarkdown;
    onChange(newMarkdown);
    setTimeout(() => {
      isTypingRef.current = false;
    }, 100);
  }, [onChange]);

  // ── 3. Handle Selection for Floating AI Toolbar & Context ────────────────────
  const handleSelection = useCallback(() => {
    if (typeof window === 'undefined') return;
    const selection = window.getSelection();
    if (!selection || selection.rangeCount === 0 || selection.isCollapsed) {
      if (onSelectionChange) onSelectionChange('', null);
      return;
    }

    const text = selection.toString().trim();
    if (text.length >= 3 && onSelectionChange) {
      const range = selection.getRangeAt(0);
      const rect = range.getBoundingClientRect();
      onSelectionChange(text, rect);
    } else if (onSelectionChange) {
      onSelectionChange('', null);
    }
  }, [onSelectionChange]);

  // ── 4. Formatting Commands ──────────────────────────────────────────────────
  const execCmd = (command: string, value: string | undefined = undefined) => {
    if (isRawMarkdown) return;
    if (editorRef.current) {
      editorRef.current.focus();
    }
    document.execCommand(command, false, value);
    handleInput();
  };

  const handleFormatBlock = (tag: string) => {
    if (isRawMarkdown) return;
    if (editorRef.current) editorRef.current.focus();
    document.execCommand('formatBlock', false, tag);
    handleInput();
  };

  const handleInsertTable = () => {
    if (isRawMarkdown) return;
    const tableHtml = `
      <table class="ls-wysiwyg-table">
        <thead>
          <tr>
            <th>Tiêu đề 1</th>
            <th>Tiêu đề 2</th>
            <th>Tiêu đề 3</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Nội dung 1</td>
            <td>Nội dung 2</td>
            <td>Nội dung 3</td>
          </tr>
          <tr>
            <td>Nội dung 4</td>
            <td>Nội dung 5</td>
            <td>Nội dung 6</td>
          </tr>
        </tbody>
      </table>
      <p><br></p>
    `;
    if (editorRef.current) editorRef.current.focus();
    document.execCommand('insertHTML', false, tableHtml);
    handleInput();
  };

  const handleInsertCodeBlock = () => {
    if (isRawMarkdown) return;
    const codeHtml = `<pre class="ls-wysiwyg-code"><code>// Viết code hoặc ghi chú tại đây...</code></pre><p><br></p>`;
    if (editorRef.current) editorRef.current.focus();
    document.execCommand('insertHTML', false, codeHtml);
    handleInput();
  };

  const handleInsertLink = () => {
    if (isRawMarkdown) return;
    const url = prompt('Nhập địa chỉ liên kết (URL):', 'https://');
    if (url) {
      execCmd('createLink', url);
    }
  };

  const handleInsertInlineCode = () => {
    if (isRawMarkdown) return;
    const sel = window.getSelection();
    if (!sel || sel.rangeCount === 0 || sel.isCollapsed) return;
    const selectedText = sel.toString();
    const codeHtml = `<code class="ls-inline-code">${selectedText}</code>`;
    document.execCommand('insertHTML', false, codeHtml);
    handleInput();
  };

  // Switch between WYSIWYG and Raw Markdown
  const toggleRawMarkdown = () => {
    if (!isRawMarkdown) {
      // Switching to Raw: make sure content is updated
      if (editorRef.current) {
        const md = htmlToMarkdown(editorRef.current.innerHTML);
        onChange(md);
      }
      setIsRawMarkdown(true);
    } else {
      // Switching to WYSIWYG
      setIsRawMarkdown(false);
      setTimeout(() => {
        if (editorRef.current) {
          editorRef.current.innerHTML = markdownToHtml(content);
        }
      }, 50);
    }
  };

  return (
    <div
      className="ls-wysiwyg-container"
      style={{
        display: 'flex',
        flexDirection: 'column',
        width: '100%',
        height: '100%',
        minHeight: 0,
        position: 'relative',
        background: 'var(--panel-bg, #ffffff)',
      }}
    >
      {/* ── Compact Formatting Toolbar ── */}
      <div
        className="ls-wysiwyg-toolbar"
        style={{
          display: 'flex',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '3px',
          padding: '6px 14px',
          borderBottom: '1px solid var(--border-color, #d0d7de)',
          background: 'var(--bg-color, #f6f8fa)',
          flexShrink: 0,
          userSelect: 'none',
        }}
      >
        {/* Paragraph / Heading Select */}
        <select
          onChange={(e) => handleFormatBlock(e.target.value)}
          defaultValue="<p>"
          disabled={isRawMarkdown}
          title="Kiểu đoạn văn & Tiêu đề"
          style={{
            fontSize: '0.76rem',
            fontWeight: 600,
            padding: '4px 6px',
            borderRadius: '5px',
            border: '1px solid var(--border-color, #d0d7de)',
            background: 'var(--panel-bg, #ffffff)',
            color: 'var(--text-primary, #24292f)',
            cursor: isRawMarkdown ? 'not-allowed' : 'pointer',
            marginRight: '4px',
          }}
        >
          <option value="<p>">Văn bản thường</option>
          <option value="<h1>">Tiêu đề 1 (H1)</option>
          <option value="<h2>">Tiêu đề 2 (H2)</option>
          <option value="<h3>">Tiêu đề 3 (H3)</option>
          <option value="<blockquote>">Trích dẫn</option>
        </select>

        <div style={{ width: '1px', height: '16px', background: 'var(--border-color, #d0d7de)', margin: '0 3px' }} />

        {/* Inline Formatting Buttons */}
        <button
          type="button"
          onClick={() => execCmd('bold')}
          disabled={isRawMarkdown}
          className="ls-tool-btn"
          title="In đậm (Ctrl+B)"
        >
          <Bold size={13} />
        </button>

        <button
          type="button"
          onClick={() => execCmd('italic')}
          disabled={isRawMarkdown}
          className="ls-tool-btn"
          title="In nghiêng (Ctrl+I)"
        >
          <Italic size={13} />
        </button>

        <button
          type="button"
          onClick={() => execCmd('underline')}
          disabled={isRawMarkdown}
          className="ls-tool-btn"
          title="Gạch chân (Ctrl+U)"
        >
          <Underline size={13} />
        </button>

        <button
          type="button"
          onClick={() => execCmd('strikeThrough')}
          disabled={isRawMarkdown}
          className="ls-tool-btn"
          title="Gạch ngang chữ"
        >
          <Strikethrough size={13} />
        </button>

        <button
          type="button"
          onClick={handleInsertInlineCode}
          disabled={isRawMarkdown}
          className="ls-tool-btn"
          title="Mã nguồn nội dòng"
        >
          <Code size={13} />
        </button>

        <div style={{ width: '1px', height: '16px', background: 'var(--border-color, #d0d7de)', margin: '0 3px' }} />

        {/* Lists */}
        <button
          type="button"
          onClick={() => execCmd('insertUnorderedList')}
          disabled={isRawMarkdown}
          className="ls-tool-btn"
          title="Danh sách gạch đầu dòng"
        >
          <List size={13} />
        </button>

        <button
          type="button"
          onClick={() => execCmd('insertOrderedList')}
          disabled={isRawMarkdown}
          className="ls-tool-btn"
          title="Danh sách đánh số"
        >
          <ListOrdered size={13} />
        </button>

        <button
          type="button"
          onClick={() => handleFormatBlock('<blockquote>')}
          disabled={isRawMarkdown}
          className="ls-tool-btn"
          title="Trích dẫn đoạn văn"
        >
          <Quote size={13} />
        </button>

        <div style={{ width: '1px', height: '16px', background: 'var(--border-color, #d0d7de)', margin: '0 3px' }} />

        {/* Inserts */}
        <button
          type="button"
          onClick={handleInsertTable}
          disabled={isRawMarkdown}
          className="ls-tool-btn"
          title="Chèn bảng dữ liệu"
        >
          <Table size={13} />
        </button>

        <button
          type="button"
          onClick={() => execCmd('insertHorizontalRule')}
          disabled={isRawMarkdown}
          className="ls-tool-btn"
          title="Đường phân cách (HR)"
        >
          <Minus size={13} />
        </button>

        <button
          type="button"
          onClick={handleInsertCodeBlock}
          disabled={isRawMarkdown}
          className="ls-tool-btn"
          title="Khối mã nguồn (Code block)"
        >
          <FileCode size={13} />
        </button>

        <button
          type="button"
          onClick={handleInsertLink}
          disabled={isRawMarkdown}
          className="ls-tool-btn"
          title="Chèn liên kết"
        >
          <Link2 size={13} />
        </button>

        <div style={{ width: '1px', height: '16px', background: 'var(--border-color, #d0d7de)', margin: '0 3px' }} />

        {/* History & Clean */}
        <button
          type="button"
          onClick={() => execCmd('undo')}
          disabled={isRawMarkdown}
          className="ls-tool-btn"
          title="Hoàn tác (Ctrl+Z)"
        >
          <Undo size={13} />
        </button>

        <button
          type="button"
          onClick={() => execCmd('redo')}
          disabled={isRawMarkdown}
          className="ls-tool-btn"
          title="Làm lại (Ctrl+Y)"
        >
          <Redo size={13} />
        </button>

        <button
          type="button"
          onClick={() => execCmd('removeFormat')}
          disabled={isRawMarkdown}
          className="ls-tool-btn"
          title="Xóa định dạng"
        >
          <RemoveFormatting size={13} />
        </button>

        {/* Right side spacer & Toggle Raw Markdown */}
        <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: '4px' }}>
          <button
            type="button"
            onClick={toggleRawMarkdown}
            className={`ls-tool-btn ${isRawMarkdown ? 'active' : ''}`}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '4px',
              padding: '2px 7px',
              fontSize: '0.72rem',
              fontWeight: 600,
              background: isRawMarkdown ? 'rgba(9, 105, 218, 0.12)' : 'transparent',
              color: isRawMarkdown ? 'var(--accent-color, #0969da)' : 'var(--text-secondary, #57606a)',
            }}
            title={isRawMarkdown ? 'Trở về soạn thảo Trực quan (WYSIWYG)' : 'Xem / Sửa trực tiếp mã Markdown'}
          >
            {isRawMarkdown ? (
              <>
                <Eye size={12} /> WYSIWYG
              </>
            ) : (
              <>
                <FileText size={12} /> Markdown
              </>
            )}
          </button>
        </div>
      </div>

      {/* ── Editor Canvas Area ── */}
      <div
        className="ls-wysiwyg-body hover-scroll-container"
        style={{
          flex: 1,
          overflowY: 'auto',
          padding: '28px 40px',
          boxSizing: 'border-box',
          position: 'relative',
          cursor: 'text',
          background: 'var(--panel-bg, #ffffff)',
        }}
        onClick={() => {
          if (!isRawMarkdown && editorRef.current && document.activeElement !== editorRef.current) {
            editorRef.current.focus();
          }
        }}
      >
        {isRawMarkdown ? (
          <textarea
            ref={textareaRef}
            value={content}
            onChange={(e) => onChange(e.target.value)}
            placeholder="Nhập mã nguồn Markdown..."
            style={{
              width: '100%',
              height: '100%',
              minHeight: '400px',
              border: 'none',
              outline: 'none',
              resize: 'none',
              fontFamily: "'Geist Mono', 'JetBrains Mono', Menlo, Monaco, Consolas, monospace",
              fontSize: '0.88rem',
              lineHeight: 1.6,
              background: 'transparent',
              color: 'var(--text-primary, #24292f)',
            }}
          />
        ) : (
          <div
            ref={editorRef}
            contentEditable={true}
            onInput={handleInput}
            onMouseUp={handleSelection}
            onKeyUp={handleSelection}
            data-placeholder={placeholder}
            className="ls-wysiwyg-content"
            style={{
              minHeight: '100%',
              outline: 'none',
              fontSize: '0.94rem',
              lineHeight: 1.75,
              color: 'var(--text-primary, #24292f)',
              fontFamily: 'inherit',
            }}
            spellCheck={false}
          />
        )}
      </div>
    </div>
  );
}
