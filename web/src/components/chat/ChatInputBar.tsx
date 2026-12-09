'use client';

import React, { useState, useEffect, useRef } from 'react';
import { Send, Square, Mic, Paperclip, Sparkles } from 'lucide-react';

export interface ChatInputBarProps {
  onSend: (message: string) => void;
  isLoading: boolean;
  onCancel?: () => void;
  onVoiceClick?: () => void;
  placeholder?: string;
  disabled?: boolean;
}

export default function ChatInputBar({
  onSend,
  isLoading,
  onCancel,
  onVoiceClick,
  placeholder = 'Nhập tin nhắn trao đổi hoặc chỉ đạo cho Agent...',
  disabled = false
}: ChatInputBarProps) {
  const [input, setInput] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Auto-fill quote when user selects text on Canvas
  useEffect(() => {
    const handleCanvasQuote = (e: any) => {
      const { markdownText } = e.detail || {};
      if (markdownText) {
        setInput((prev) => (prev ? `${prev}\n\n${markdownText}` : markdownText));
        if (textareaRef.current) {
          textareaRef.current.focus();
        }
      }
    };

    window.addEventListener('canvas-quote-selected', handleCanvasQuote);
    return () => {
      window.removeEventListener('canvas-quote-selected', handleCanvasQuote);
    };
  }, []);

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleSend = () => {
    if (!input.trim() || isLoading || disabled) return;
    onSend(input);
    setInput('');
  };

  return (
    <div
      style={{
        padding: '12px 16px',
        borderTop: '1px solid var(--border-color, #d0d7de)',
        background: 'var(--bg-primary, #ffffff)',
        display: 'flex',
        flexDirection: 'column',
        gap: '8px'
      }}
      className="chat-input-bar-container"
    >
      <div
        style={{
          display: 'flex',
          alignItems: 'flex-end',
          gap: '8px',
          background: 'var(--bg-secondary, #f6f8fa)',
          border: '1px solid var(--border-color, #d0d7de)',
          borderRadius: '12px',
          padding: '8px 12px',
          transition: 'border-color 0.15s ease'
        }}
      >
        <textarea
          ref={textareaRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
          disabled={disabled}
          rows={1}
          style={{
            flex: 1,
            border: 'none',
            background: 'transparent',
            outline: 'none',
            resize: 'none',
            fontSize: '0.9rem',
            lineHeight: '1.4',
            color: 'var(--text-primary, #24292f)',
            maxHeight: '140px',
            minHeight: '24px'
          }}
        />

        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          {onVoiceClick && (
            <button
              onClick={onVoiceClick}
              title="Gọi thoại với Agent"
              aria-label="Gọi thoại với Agent"
              style={{
                background: 'transparent',
                border: 'none',
                color: 'var(--text-secondary, #57606a)',
                padding: '6px',
                borderRadius: '6px',
                cursor: 'pointer'
              }}
            >
              <Mic size={18} />
            </button>
          )}

          {isLoading ? (
            <button
              onClick={onCancel}
              title="Dừng xử lý"
              aria-label="Dừng xử lý"
              style={{
                background: '#cf222e',
                color: '#ffffff',
                border: 'none',
                padding: '6px 12px',
                borderRadius: '8px',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '4px',
                fontSize: '0.82rem',
                fontWeight: 600
              }}
            >
              <Square size={14} fill="#ffffff" /> Dừng
            </button>
          ) : (
            <button
              onClick={handleSend}
              disabled={!input.trim() || disabled}
              title="Gửi tin nhắn"
              aria-label="Gửi tin nhắn"
              style={{
                background: input.trim() ? 'var(--primary-color, #0969da)' : 'var(--border-color, #d0d7de)',
                color: '#ffffff',
                border: 'none',
                padding: '6px 10px',
                borderRadius: '8px',
                cursor: input.trim() ? 'pointer' : 'default',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center'
              }}
            >
              <Send size={15} />
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
