"use client";

import React, { useState, useRef, useEffect } from 'react';
import {
  Mic,
  Send,
  Copy,
  Bookmark,
  RotateCcw,
  Trash2,
  ChevronRight,
  ChevronDown,
  Sparkles,
  Zap,
  Check
} from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import 'katex/dist/katex.min.css';

import { ChatMessage, DocumentProfile, DocumentCitation } from '../../types';
import ProfileSelector from './ProfileSelector';
import { preprocessMarkdown } from '@/lib/chat-utils';
import { cleanChunkContent, getDeduplicatedSources, buildCitationLookup } from './citation-utils';

interface AssistantViewProps {
  messages: ChatMessage[];
  profiles: DocumentProfile[];
  selectedProfileId: string;
  onSelectProfile: (profileId: string) => void;
  onSendMessage: (text: string) => void;
  onCitationClick?: (citation: DocumentCitation) => void;
  onDeleteMessage?: (id: string) => void;
  onRetryMessage?: (id: string) => void;
  isThinking?: boolean;
  isLoading?: boolean;
}

export default function AssistantView({
  messages,
  profiles,
  selectedProfileId,
  onSelectProfile,
  onSendMessage,
  onCitationClick,
  onDeleteMessage,
  onRetryMessage,
  isThinking = false,
  isLoading = false
}: AssistantViewProps) {
  const [inputText, setInputText] = useState('');
  const [expandedThinking, setExpandedThinking] = useState<Record<string, boolean>>({});
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Auto scroll to bottom on new messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isThinking]);

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleSend = () => {
    if (!inputText.trim() || isLoading) return;
    onSendMessage(inputText.trim());
    setInputText('');
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const toggleThinking = (id: string) => {
    setExpandedThinking(prev => ({
      ...prev,
      [id]: !prev[id]
    }));
  };

  const handleCopy = (id: string, text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const activeProfile = profiles.find(p => p.id === selectedProfileId) || profiles[0];

  return (
    <div
      data-testid="assistant-view"
      style={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        width: '100%',
        background: '#ffffff',
        position: 'relative',
        overflow: 'hidden'
      }}
    >
      {/* Assistant View Header: Profile Selector */}
      <div
        style={{
          height: '48px',
          padding: '0 20px',
          borderBottom: '1px solid #e2e8f0',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          background: '#ffffff',
          flexShrink: 0
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <ProfileSelector
            profiles={profiles}
            selectedProfileId={selectedProfileId}
            onSelectProfile={onSelectProfile}
          />
        </div>
      </div>

      {/* Messages Thread */}
      <div
        style={{
          flex: 1,
          overflowY: 'auto',
          padding: '24px 32px',
          background: '#f8fafc',
          boxSizing: 'border-box'
        }}
      >
        {messages.length === 0 ? (
          <div
            style={{
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              height: '100%',
              minHeight: '280px',
              textAlign: 'center',
              color: '#64748b'
            }}
          >
            <div
              style={{
                width: '56px',
                height: '56px',
                borderRadius: '50%',
                background: '#eff6ff',
                color: '#2563eb',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: '1.75rem',
                marginBottom: '14px'
              }}
            >
              {activeProfile?.icon || '⚡'}
            </div>
            <h3 style={{ margin: '0 0 6px 0', fontSize: '1.15rem', fontWeight: 600, color: '#0f172a' }}>
              Trợ lý tri thức đã sẵn sàng
            </h3>
            <p style={{ margin: 0, fontSize: '0.88rem', maxWidth: '420px', lineHeight: 1.5 }}>
              Đặt câu hỏi hoặc yêu cầu tóm tắt, trích xuất dữ liệu dựa trên các tài liệu đã chọn ở panel bên trái.
            </p>
          </div>
        ) : (
          messages.map((msg, idx) => {
            const msgId = msg.id || `msg-${idx}`;
            const isUser = msg.role === 'user';
            const msgProfile = profiles.find(p => p.id === msg.profile_id) || activeProfile;

            if (isUser) {
              return (
                <div
                  key={msgId}
                  style={{
                    display: 'flex',
                    justifyContent: 'flex-end',
                    alignItems: 'flex-start',
                    marginBottom: '24px'
                  }}
                >
                  <div
                    style={{
                      maxWidth: '75%',
                      background: '#eff6ff',
                      color: '#0f172a',
                      border: '1px solid #bfdbfe',
                      borderRadius: '18px 18px 4px 18px',
                      padding: '12px 18px',
                      fontSize: '0.92rem',
                      lineHeight: 1.5,
                      boxShadow: '0 1px 2px rgba(0,0,0,0.03)',
                      whiteSpace: 'pre-wrap',
                      wordBreak: 'break-word'
                    }}
                  >
                    {msg.content}
                  </div>
                </div>
              );
            }

            // Assistant message
            const hasThinking = Boolean(msg.thinking);
            const isThinkingOpen = expandedThinking[msgId] ?? true;
            const processedContent = preprocessMarkdown(msg.content);
            const citationLookup = buildCitationLookup(msg.sources);
            const deduplicatedSources = getDeduplicatedSources(msg.sources);

            return (
              <div
                key={msgId}
                style={{
                  display: 'flex',
                  alignItems: 'flex-start',
                  gap: '12px',
                  marginBottom: '28px',
                  maxWidth: '90%'
                }}
              >
                {/* Assistant Avatar */}
                <div
                  style={{
                    width: '36px',
                    height: '36px',
                    borderRadius: '50%',
                    background: '#ffffff',
                    border: '1px solid #e2e8f0',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontSize: '1.25rem',
                    flexShrink: 0,
                    boxShadow: '0 2px 4px rgba(0,0,0,0.04)'
                  }}
                >
                  {msgProfile?.icon || '⚡'}
                </div>

                <div style={{ flex: 1, minWidth: 0 }}>
                  {/* Header: Name */}
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
                    <span style={{ fontSize: '0.88rem', fontWeight: 700, color: '#0f172a' }}>
                      {msgProfile?.name || 'Trợ lý Toàn diện'}
                    </span>
                  </div>

                  {/* Thinking Accordion (Figure 3 style - default open) */}
                  {hasThinking && (
                    <div
                      style={{
                        marginBottom: '10px',
                        borderRadius: '10px',
                        border: '1px solid #e2e8f0',
                        background: '#ffffff',
                        overflow: 'hidden'
                      }}
                    >
                      <button
                        type="button"
                        onClick={() => toggleThinking(msgId)}
                        style={{
                          width: '100%',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          padding: '8px 12px',
                          background: '#ffffff',
                          border: 'none',
                          cursor: 'pointer',
                          fontSize: '0.82rem',
                          fontWeight: 600,
                          color: '#2563eb'
                        }}
                      >
                        <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                          <span>🧠</span> Xem quá trình suy nghĩ của AI
                        </span>
                        {isThinkingOpen ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                      </button>

                      {isThinkingOpen && (
                        <div
                          style={{
                            padding: '10px 14px',
                            background: '#f8fafc',
                            borderTop: '1px solid #f1f5f9',
                            fontSize: '0.82rem',
                            color: '#475569',
                            lineHeight: 1.5,
                            whiteSpace: 'pre-wrap'
                          }}
                        >
                          {msg.thinking}
                        </div>
                      )}
                    </div>
                  )}

                  {/* Main Response Box */}
                  {(msg.content || !hasThinking) && (
                    <div
                      style={{
                        background: '#ffffff',
                        border: '1px solid #e2e8f0',
                        borderRadius: '16px',
                        padding: '16px 20px',
                        boxShadow: '0 1px 3px rgba(0,0,0,0.03)',
                        color: '#1e293b',
                        fontSize: '0.92rem',
                        lineHeight: 1.6
                      }}
                    >
                      <ReactMarkdown
                      remarkPlugins={[remarkGfm, remarkMath]}
                      rehypePlugins={[rehypeKatex]}
                      components={{
                        a: ({ node, href, children, ...props }: any) => {
                          if (href && href.startsWith('#cite-chunk-')) {
                            const rawChunkId = decodeURIComponent(href.replace('#cite-chunk-', ''));
                            const citation = citationLookup.get(rawChunkId) || {
                              chunkId: rawChunkId,
                              docName: rawChunkId.includes('_chunk_')
                                ? rawChunkId.split('_chunk_')[0].replace(/_/g, ' ')
                                : 'Tài liệu',
                              snippet: 'Đoạn trích dẫn từ nguồn tài liệu gốc...'
                            };
                            return (
                              <button
                                type="button"
                                onClick={(e) => {
                                  e.preventDefault();
                                  e.stopPropagation();
                                  onCitationClick && onCitationClick(citation);
                                }}
                                className="notebooklm-cite-badge"
                                title={`Xem trích dẫn [${children}]: ${citation.docName}${citation.page ? ` (Trang ${citation.page})` : ''}`}
                                style={{
                                  display: 'inline-flex',
                                  alignItems: 'center',
                                  justifyContent: 'center',
                                  minWidth: '20px',
                                  height: '18px',
                                  padding: '0 5px',
                                  margin: '0 3px',
                                  fontSize: '0.72rem',
                                  fontWeight: 700,
                                  color: '#1d4ed8',
                                  background: '#eff6ff',
                                  border: '1px solid #bfdbfe',
                                  borderRadius: '9999px',
                                  cursor: 'pointer',
                                  verticalAlign: 'baseline',
                                  lineHeight: 1,
                                  boxShadow: '0 1px 2px rgba(37,99,235,0.08)',
                                  transition: 'all 0.15s ease'
                                }}
                              >
                                {children}
                              </button>
                            );
                          }
                          return (
                            <a href={href} target="_blank" rel="noopener noreferrer" {...props}>
                              {children}
                            </a>
                          );
                        },
                        p: ({ node, ...props }) => <p style={{ margin: '0 0 10px 0' }} {...props} />,
                        ul: ({ node, ...props }) => <ul style={{ paddingLeft: '20px', margin: '0 0 10px 0' }} {...props} />,
                        ol: ({ node, ...props }) => <ol style={{ paddingLeft: '20px', margin: '0 0 10px 0' }} {...props} />,
                        code: ({ node, className, children, ...props }: any) => {
                          const isInline = !className;
                          return isInline ? (
                            <code
                              style={{
                                background: '#f1f5f9',
                                padding: '2px 6px',
                                borderRadius: '4px',
                                fontSize: '0.85em',
                                color: '#0f172a'
                              }}
                              {...props}
                            >
                              {children}
                            </code>
                          ) : (
                            <pre
                              style={{
                                background: '#0f172a',
                                color: '#f8fafc',
                                padding: '12px 16px',
                                borderRadius: '8px',
                                overflowX: 'auto',
                                fontSize: '0.85em',
                                margin: '8px 0'
                              }}
                            >
                              <code>{children}</code>
                            </pre>
                          );
                        }
                      }}
                    >
                      {processedContent}
                    </ReactMarkdown>

                    {/* Deduplicated Sources Footer (Figure 2 / 3 fix) */}
                    {deduplicatedSources.length > 0 && (
                      <div
                        style={{
                          marginTop: '14px',
                          paddingTop: '10px',
                          borderTop: '1px solid #f1f5f9',
                          display: 'flex',
                          flexWrap: 'wrap',
                          gap: '8px',
                          alignItems: 'center'
                        }}
                      >
                        <span style={{ fontSize: '0.75rem', fontWeight: 600, color: '#64748b' }}>
                          Nguồn trích dẫn:
                        </span>
                        {deduplicatedSources.map((group, sIdx) => (
                          <button
                            key={sIdx}
                            type="button"
                            onClick={() => {
                              const firstSrc = group.firstChunk;
                              const { cleanText, page } = cleanChunkContent(firstSrc?.content || firstSrc?.snippet);
                              onCitationClick && onCitationClick({
                                docName: group.documentName,
                                page: group.pages[0] || page || firstSrc?.page,
                                snippet: cleanText || firstSrc?.content || firstSrc?.snippet
                              });
                            }}
                            style={{
                              background: '#f8fafc',
                              border: '1px solid #cbd5e1',
                              borderRadius: '8px',
                              padding: '4px 10px',
                              fontSize: '0.78rem',
                              color: '#1e293b',
                              fontWeight: 500,
                              cursor: 'pointer',
                              display: 'flex',
                              alignItems: 'center',
                              gap: '6px',
                              boxShadow: '0 1px 2px rgba(0,0,0,0.02)',
                              transition: 'all 0.15s ease'
                            }}
                            title={`Xem trích đoạn từ ${group.documentName} (${group.count} đoạn trích dẫn)`}
                          >
                            <span>📄</span>
                            <span style={{ fontWeight: 600 }}>{group.documentName}</span>
                            <span
                              style={{
                                background: '#e2e8f0',
                                color: '#475569',
                                borderRadius: '9999px',
                                padding: '1px 6px',
                                fontSize: '0.7rem',
                                fontWeight: 700
                              }}
                            >
                              {group.count} trích đoạn
                            </span>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                  {/* Action Bar (Copy, Bookmark, Retry, Delete) */}
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '8px',
                      marginTop: '8px',
                      color: '#94a3b8'
                    }}
                  >
                    <button
                      type="button"
                      onClick={() => handleCopy(msgId, msg.content)}
                      title="Sao chép nội dung"
                      style={{
                        background: 'none',
                        border: 'none',
                        padding: '4px',
                        cursor: 'pointer',
                        color: copiedId === msgId ? '#16a34a' : '#94a3b8'
                      }}
                    >
                      {copiedId === msgId ? <Check size={14} /> : <Copy size={14} />}
                    </button>

                    <button
                      type="button"
                      title="Lưu đánh dấu"
                      style={{
                        background: 'none',
                        border: 'none',
                        padding: '4px',
                        cursor: 'pointer',
                        color: '#94a3b8'
                      }}
                    >
                      <Bookmark size={14} />
                    </button>

                    {onRetryMessage && (
                      <button
                        type="button"
                        onClick={() => onRetryMessage(msgId)}
                        title="Tạo lại câu trả lời"
                        style={{
                          background: 'none',
                          border: 'none',
                          padding: '4px',
                          cursor: 'pointer',
                          color: '#94a3b8'
                        }}
                      >
                        <RotateCcw size={14} />
                      </button>
                    )}

                    {onDeleteMessage && (
                      <button
                        type="button"
                        onClick={() => onDeleteMessage(msgId)}
                        title="Xóa câu hỏi và phản hồi này"
                        style={{
                          background: 'none',
                          border: 'none',
                          padding: '4px',
                          cursor: 'pointer',
                          color: '#94a3b8'
                        }}
                      >
                        <Trash2 size={14} />
                      </button>
                    )}
                  </div>
                </div>
              </div>
            );
          })
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input Box Footer (Figure 3 style) */}
      <div
        style={{
          padding: '16px 28px',
          background: '#ffffff',
          borderTop: '1px solid #e2e8f0',
          flexShrink: 0
        }}
      >
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            background: '#ffffff',
            border: '1px solid #cbd5e1',
            borderRadius: '28px',
            padding: '6px 16px',
            boxShadow: '0 2px 6px rgba(0,0,0,0.04)',
            transition: 'border-color 0.2s ease, box-shadow 0.2s ease'
          }}
        >
          {/* Audio Mic Button */}
          <button
            type="button"
            title="Nhập bằng giọng nói"
            style={{
              background: 'none',
              border: 'none',
              color: '#64748b',
              padding: '6px',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              flexShrink: 0
            }}
          >
            <Mic size={18} />
          </button>

          {/* Textarea */}
          <textarea
            ref={textareaRef}
            rows={1}
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Nhập câu hỏi hoặc yêu cầu tại đây... (Shift + Enter để xuống hàng, Enter để gửi)"
            style={{
              flex: 1,
              border: 'none',
              outline: 'none',
              background: 'transparent',
              fontSize: '0.9rem',
              color: '#0f172a',
              resize: 'none',
              padding: '8px 12px',
              maxHeight: '120px',
              fontFamily: 'inherit'
            }}
          />

          {/* Send Button */}
          <button
            type="button"
            onClick={handleSend}
            disabled={!inputText.trim() || isLoading}
            style={{
              width: '36px',
              height: '36px',
              borderRadius: '50%',
              border: 'none',
              background: inputText.trim() && !isLoading ? '#2563eb' : 'transparent',
              color: inputText.trim() && !isLoading ? '#ffffff' : '#94a3b8',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              cursor: inputText.trim() && !isLoading ? 'pointer' : 'default',
              transition: 'all 0.15s ease',
              flexShrink: 0
            }}
          >
            <Send size={16} />
          </button>
        </div>
      </div>
    </div>
  );
}
