'use client';

import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  Sparkles,
  Bot,
  Maximize2,
  X,
  Send,
  Loader2,
  Check,
  Copy,
  FileText,
  Plus,
  RefreshCw,
  ChevronDown
} from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import 'katex/dist/katex.min.css';
import { getApiUrl } from '../../utils/api';
import { PageReviewCard } from '../chat/PageReviewCard';

export interface SpaceCopilotPaneProps {
  spaceId: string;
  spaceName: string;
  pageId?: string;
  pageTitle?: string;
  pageContent?: string;
  onApplyContent?: (newContent: string) => void;
  onAppendContent?: (contentToAppend: string) => void;
  onOpenFullscreenDualPane?: () => void;
  onClose?: () => void;
}

interface CopilotMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp?: string;
}

export default function SpaceCopilotPane({
  spaceId,
  spaceName,
  pageId,
  pageTitle,
  pageContent,
  onApplyContent,
  onAppendContent,
  onOpenFullscreenDualPane,
  onClose
}: SpaceCopilotPaneProps) {
  const [sessionId, setSessionId] = useState<string>('');
  const [messages, setMessages] = useState<CopilotMessage[]>([]);
  const [input, setInput] = useState<string>('');
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [activeProfile, setActiveProfile] = useState<string>('Book-Writer');
  const [profiles, setProfiles] = useState<any[]>([]);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [isInitializing, setIsInitializing] = useState<boolean>(true);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // ── 1. Resolve or Create Dedicated Session for this Space ───────────────────
  useEffect(() => {
    let isMounted = true;
    const initSpaceSession = async () => {
      if (!spaceId) return;
      setIsInitializing(true);
      setMessages([]);
      try {
        const titleParam = encodeURIComponent(`Sáng tác: ${spaceName || spaceId}`);
        const res = await fetch(getApiUrl(`/api/chat/spaces/${spaceId}/session?title=${titleParam}`));
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        if (isMounted && data.session_id) {
          setSessionId(data.session_id);
          if (data.profile_name) {
            setActiveProfile(data.profile_name);
          }
        }
      } catch (err) {
        console.error('Failed to init space session:', err);
        if (isMounted) {
          // Fallback to deterministic session ID
          setSessionId(`space_session_${spaceId}`);
        }
      } finally {
        if (isMounted) setIsInitializing(false);
      }
    };

    initSpaceSession();
    return () => {
      isMounted = false;
    };
  }, [spaceId, spaceName]);

  // ── 2. Load Profiles ────────────────────────────────────────────────────────
  useEffect(() => {
    const loadProfiles = async () => {
      try {
        const res = await fetch(getApiUrl('/api/profiles'));
        if (res.ok) {
          const data = await res.json();
          const rawList = Array.isArray(data) ? data : data.profiles || [];
          // Only display agents explicitly selected/enabled for chatbot (matches Chat.tsx)
          const validChatProfiles = rawList.filter((p: any) => {
            const name = (p.name || '').toLowerCase();
            const isTest = name.startsWith('test_') || name.startsWith('test-') || name.includes('test_agent');
            return !isTest && Boolean(p.is_chat_enabled);
          });
          setProfiles(validChatProfiles);

          const hasCurrent = validChatProfiles.some((p: any) => p.name === activeProfile);
          const hasBookWriter = validChatProfiles.some((p: any) => p.name === 'Book-Writer');
          if (hasBookWriter) {
            setActiveProfile('Book-Writer');
          } else if (!hasCurrent && validChatProfiles.length > 0) {
            setActiveProfile(validChatProfiles[0].name || 'default');
          }
        }
      } catch (err) {
        console.error('Failed to fetch profiles:', err);
      }
    };
    loadProfiles();

    const handleUpdate = () => loadProfiles();
    window.addEventListener('agent-profiles-updated', handleUpdate);
    window.addEventListener('focus', handleUpdate);
    return () => {
      window.removeEventListener('agent-profiles-updated', handleUpdate);
      window.removeEventListener('focus', handleUpdate);
    };
  }, []);

  // ── 3. Load Session Messages ────────────────────────────────────────────────
  const loadMessages = useCallback(async (sid: string) => {
    if (!sid) return;
    try {
      const res = await fetch(getApiUrl(`/chat/sessions/${sid}/messages`));
      if (res.ok) {
        const data = await res.json();
        const rawList = Array.isArray(data.messages) ? data.messages : [];
        setMessages(
          rawList.map((m: any, idx: number) => ({
            id: m.id ? String(m.id) : `msg_${idx}`,
            role: m.role || 'assistant',
            content: m.content || '',
            timestamp: m.timestamp
          }))
        );
      }
    } catch (err) {
      console.error('Failed to load session messages:', err);
    }
  }, []);

  useEffect(() => {
    if (sessionId) {
      loadMessages(sessionId);
    }
  }, [sessionId, loadMessages]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  // ── 4. Send Message to Agent ────────────────────────────────────────────────
  const handleSendMessage = async (textToSend?: string) => {
    const prompt = (textToSend !== undefined ? textToSend : input).trim();
    if (!prompt || isLoading || !sessionId) return;

    const userMsg: CopilotMessage = {
      id: `user_${Date.now()}`,
      role: 'user',
      content: prompt,
      timestamp: new Date().toISOString()
    };

    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setIsLoading(true);

    try {
      // Build context including current page info
      let fullPrompt = prompt;
      if (pageTitle || pageContent) {
        const text = (pageContent || '').trim();
        let snippet = text;
        if (text.length > 2500) {
          snippet = text.slice(0, 800) + '\n\n... [nội dung đoạn giữa được rút gọn] ...\n\n' + text.slice(-1500);
        }
        fullPrompt += `\n\n[Ngữ cảnh: Không gian "${spaceName || 'Living Space'}", Trang "${pageTitle || 'Chưa đặt tên'}"]\n\`\`\`markdown\n${snippet}\n\`\`\``;
      }

      const res = await fetch(getApiUrl('/chat'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: fullPrompt,
          session_id: sessionId,
          profile_name: activeProfile || 'Book-Writer',
          space_id: spaceId,
        })
      });

      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`);
      }

      const data = await res.json();
      const replyContent = data.response || data.message || data.reply || 'Đã ghi nhận yêu cầu.';

      const assistantMsg: CopilotMessage = {
        id: `asst_${Date.now()}`,
        role: 'assistant',
        content: replyContent,
        timestamp: new Date().toISOString()
      };

      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err: any) {
      console.error('Error calling chat agent:', err);
      const errorMsg: CopilotMessage = {
        id: `err_${Date.now()}`,
        role: 'assistant',
        content: `⚠️ Có lỗi khi kết nối với AI Agent: ${err.message || 'Vui lòng thử lại sau.'}`,
        timestamp: new Date().toISOString()
      };
      setMessages((prev) => [...prev, errorMsg]);
    } finally {
      setIsLoading(false);
      setTimeout(() => textareaRef.current?.focus(), 100);
    }
  };

  // ── Quick Prompt Chips ──────────────────────────────────────────────────────
  const quickPrompts = [
    { label: '✨ Viết tiếp đoạn này', prompt: 'Dựa trên nội dung trang hiện tại, hãy viết tiếp đoạn văn tiếp theo thật lôi cuốn, giữ đúng giọng điệu.' },
    { label: '🔍 Soát lỗi & Trau chuốt văn phong', prompt: 'Hãy rà soát chính tả, ngữ pháp và gợi ý cách diễn đạt mượt mà, sâu sắc hơn cho văn bản này.' },
    { label: '💡 Gợi ý tình tiết mới', prompt: 'Hãy gợi ý 3 hướng phát triển tình tiết kịch tính hoặc bất ngờ tiếp theo cho trang sách này.' },
    { label: '📝 Tóm tắt & Rút gọn', prompt: 'Hãy tóm tắt ngắn gọn các ý chính và thông điệp nổi bật của trang tài liệu này.' }
  ];

  const handleCopyText = async (id: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      setTimeout(() => setCopiedId(null), 2000);
    } catch (err) {
      console.error('Copy failed:', err);
    }
  };

  return (
    <div
      data-testid="space-copilot-pane"
      style={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        background: 'var(--panel-bg, #ffffff)',
        color: 'var(--text-primary, #24292f)',
        position: 'relative',
        overflow: 'hidden'
      }}
    >
      {/* ── Copilot Header ── */}
      <div
        style={{
          padding: '8px 12px',
          borderBottom: '1px solid var(--border-color, #d0d7de)',
          background: 'var(--sidebar-bg, #f6f8fa)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: '8px',
          flexShrink: 0
        }}
      >
        {/* Agent Profile Selector (Full clean width, no redundant text lines) */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flex: 1, minWidth: 0 }}>
          <div
            style={{
              width: '26px',
              height: '26px',
              borderRadius: '6px',
              background: 'linear-gradient(135deg, rgba(9, 105, 218, 0.15), rgba(130, 80, 223, 0.2))',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: '#8250df',
              flexShrink: 0
            }}
          >
            <Sparkles size={14} />
          </div>
          <div style={{ flex: 1, minWidth: 0 }}>
            <select
              value={activeProfile}
              onChange={(e) => setActiveProfile(e.target.value)}
              title="Chọn vai trò AI Agent cho Copilot"
              style={{
                width: '100%',
                fontSize: '0.8rem',
                fontWeight: 600,
                padding: '4px 8px',
                borderRadius: '6px',
                border: '1px solid var(--border-color, #d0d7de)',
                background: 'var(--panel-bg, #ffffff)',
                color: 'var(--text-primary, #24292f)',
                outline: 'none',
                cursor: 'pointer',
                textOverflow: 'ellipsis'
              }}
            >
              {profiles.length > 0 ? (
                profiles.map((p) => (
                  <option key={p.name} value={p.name}>
                    {p.display_name || p.name}
                  </option>
                ))
              ) : (
                <option value="Book-Writer">Book-Writer</option>
              )}
            </select>
          </div>
        </div>

        {/* Header Action Buttons: Popout / Close */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '4px', flexShrink: 0 }}>
          {/* Expand to full Dual-Pane */}
          {onOpenFullscreenDualPane && (
            <button
              onClick={onOpenFullscreenDualPane}
              title="Mở rộng toàn màn hình (Dual-Pane Workspace)"
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                width: '26px',
                height: '26px',
                borderRadius: '6px',
                background: 'transparent',
                border: '1px solid var(--border-color, #d0d7de)',
                color: 'var(--text-secondary, #57606a)',
                cursor: 'pointer'
              }}
            >
              <Maximize2 size={13} />
            </button>
          )}

          {/* Close Copilot */}
          {onClose && (
            <button
              onClick={onClose}
              title="Đóng trợ lý AI"
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                width: '26px',
                height: '26px',
                borderRadius: '6px',
                background: 'transparent',
                border: '1px solid var(--border-color, #d0d7de)',
                color: 'var(--text-secondary, #57606a)',
                cursor: 'pointer'
              }}
            >
              <X size={14} />
            </button>
          )}
        </div>
      </div>

      {/* ── Messages Stream ── */}
      <div
        className="ls-copilot-messages hover-scroll-container"
        style={{
          flex: 1,
          overflowY: 'auto',
          padding: '14px',
          display: 'flex',
          flexDirection: 'column',
          gap: '14px'
        }}
      >
        {isInitializing ? (
          <div
            style={{
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              flex: 1,
              color: 'var(--text-secondary, #57606a)',
              gap: '8px',
              fontSize: '0.82rem'
            }}
          >
            <Loader2 size={18} className="animate-spin" />
            <span>Đang nạp phiên hội thoại riêng của Space...</span>
          </div>
        ) : messages.length === 0 ? (
          <div
            style={{
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              flex: 1,
              textAlign: 'center',
              padding: '24px 16px',
              color: 'var(--text-secondary, #57606a)'
            }}
          >
            <div
              style={{
                width: '44px',
                height: '44px',
                borderRadius: '12px',
                background: 'rgba(130, 80, 223, 0.1)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: '#8250df',
                marginBottom: '12px'
              }}
            >
              <Bot size={22} />
            </div>
            <div style={{ fontWeight: 600, fontSize: '0.9rem', marginBottom: '6px', color: 'var(--text-primary)' }}>
              Trợ lý Sáng tác Space sẵn sàng
            </div>
            <p style={{ fontSize: '0.78rem', lineHeight: 1.5, margin: '0 0 16px', maxWidth: '300px' }}>
              Mọi trao đổi tại đây được lưu trữ riêng cho <strong>{spaceName}</strong>. Hãy chọn gợi ý dưới đây hoặc gửi câu hỏi để AI hỗ trợ bản thảo.
            </p>
          </div>
        ) : (
          messages.map((m) => {
            const isUser = m.role === 'user';
            
            // Detect JSON PageReviewCard
            let reviewData: any = null;
            if (!isUser && m.content.includes('"review_id"') && m.content.includes('"space_id"')) {
              try {
                const match = m.content.match(/\{[\s\S]*"review_id"[\s\S]*\}/);
                if (match) reviewData = JSON.parse(match[0]);
              } catch (_) {}
            }

            return (
              <div
                key={m.id}
                style={{
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: isUser ? 'flex-end' : 'flex-start',
                  gap: '4px'
                }}
              >
                {/* Bubble */}
                <div
                  style={{
                    maxWidth: '92%',
                    padding: isUser ? '8px 12px' : '12px 14px',
                    borderRadius: isUser ? '14px 4px 14px 14px' : '4px 14px 14px 14px',
                    background: isUser ? 'var(--accent-color, #0969da)' : 'var(--sidebar-bg, #f6f8fa)',
                    color: isUser ? '#ffffff' : 'var(--text-primary)',
                    border: `1px solid ${isUser ? 'transparent' : 'var(--border-color, #d0d7de)'}`,
                    fontSize: '0.84rem',
                    lineHeight: 1.6,
                    wordBreak: 'break-word'
                  }}
                >
                  {isUser ? (
                    <div style={{ whiteSpace: 'pre-wrap' }}>{m.content}</div>
                  ) : reviewData ? (
                    <PageReviewCard reviewData={reviewData} />
                  ) : (
                    <div className="markdown-body space-copilot-markdown">
                      <ReactMarkdown
                        remarkPlugins={[remarkMath, remarkGfm]}
                        rehypePlugins={[rehypeKatex]}
                        components={{
                          code({ node, className, children, ...props }: any) {
                            const match = /language-([\w:-]+)/.exec(className || '');
                            const lang = match ? match[1].toLowerCase() : '';
                            const codeString = String(children || '').replace(/\n$/, '');

                            if (lang === 'page-review' || lang === 'page_review') {
                              try {
                                const parsed = JSON.parse(codeString);
                                return <PageReviewCard reviewData={parsed} />;
                              } catch (e) {
                                return <pre><code>{codeString}</code></pre>;
                              }
                            }
                            return <code className={className} {...props}>{children}</code>;
                          }
                        }}
                      >
                        {m.content}
                      </ReactMarkdown>
                    </div>
                  )}
                </div>

                {/* Assistant Message Quick Actions */}
                {!isUser && !reviewData && (
                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px', paddingLeft: '4px' }}>
                    {onApplyContent && (
                      <button
                        onClick={() => onApplyContent(m.content)}
                        title="Thay thế toàn bộ nội dung trang bằng nội dung này"
                        style={{
                          display: 'flex',
                          alignItems: 'center',
                          gap: '3px',
                          background: 'transparent',
                          border: 'none',
                          color: 'var(--accent-color, #0969da)',
                          fontSize: '0.72rem',
                          fontWeight: 600,
                          cursor: 'pointer',
                          padding: '2px 4px',
                          borderRadius: '4px'
                        }}
                      >
                        <FileText size={11} />
                        <span>Thay thế toàn bộ</span>
                      </button>
                    )}

                    {onAppendContent && (
                      <button
                        onClick={() => onAppendContent(m.content)}
                        title="Chèn nội dung này vào cuối trang"
                        style={{
                          display: 'flex',
                          alignItems: 'center',
                          gap: '3px',
                          background: 'transparent',
                          border: 'none',
                          color: '#1a7f37',
                          fontSize: '0.72rem',
                          fontWeight: 600,
                          cursor: 'pointer',
                          padding: '2px 4px',
                          borderRadius: '4px'
                        }}
                      >
                        <Plus size={11} />
                        <span>Chèn vào cuối</span>
                      </button>
                    )}

                    <button
                      onClick={() => handleCopyText(m.id, m.content)}
                      title="Sao chép nội dung"
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '3px',
                        background: 'transparent',
                        border: 'none',
                        color: 'var(--text-secondary, #57606a)',
                        fontSize: '0.72rem',
                        cursor: 'pointer',
                        padding: '2px 4px',
                        borderRadius: '4px'
                      }}
                    >
                      {copiedId === m.id ? <Check size={11} color="#1a7f37" /> : <Copy size={11} />}
                      <span>{copiedId === m.id ? 'Đã chép' : 'Sao chép'}</span>
                    </button>
                  </div>
                )}
              </div>
            );
          })
        )}

        {isLoading && (
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              padding: '8px 12px',
              borderRadius: '8px',
              background: 'var(--sidebar-bg, #f6f8fa)',
              border: '1px solid var(--border-color, #d0d7de)',
              fontSize: '0.8rem',
              color: 'var(--text-secondary, #57606a)',
              width: 'fit-content'
            }}
          >
            <Loader2 size={13} className="animate-spin" style={{ color: '#8250df' }} />
            <span>AI đang suy nghĩ và viết câu trả lời...</span>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* ── Quick Prompt Chips ── */}
      <div
        style={{
          padding: '6px 12px',
          borderTop: '1px solid var(--border-color, #d0d7de)',
          background: 'var(--panel-bg, #ffffff)',
          display: 'flex',
          gap: '6px',
          overflowX: 'auto',
          whiteSpace: 'nowrap'
        }}
      >
        {quickPrompts.map((chip, idx) => (
          <button
            key={idx}
            onClick={() => handleSendMessage(chip.prompt)}
            disabled={isLoading || !sessionId}
            style={{
              padding: '3px 8px',
              borderRadius: '12px',
              border: '1px solid var(--border-color, #d0d7de)',
              background: 'var(--sidebar-bg, #f6f8fa)',
              color: 'var(--text-secondary, #57606a)',
              fontSize: '0.72rem',
              fontWeight: 500,
              cursor: isLoading ? 'not-allowed' : 'pointer',
              flexShrink: 0,
              transition: 'all 0.15s ease'
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.color = 'var(--accent-color, #0969da)';
              e.currentTarget.style.borderColor = 'var(--accent-color, #0969da)';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.color = 'var(--text-secondary, #57606a)';
              e.currentTarget.style.borderColor = 'var(--border-color, #d0d7de)';
            }}
          >
            {chip.label}
          </button>
        ))}
      </div>

      {/* ── Input Bar ── */}
      <div
        style={{
          padding: '10px 12px',
          borderTop: '1px solid var(--border-color, #d0d7de)',
          background: 'var(--sidebar-bg, #f6f8fa)',
          display: 'flex',
          gap: '8px',
          alignItems: 'flex-end',
          flexShrink: 0
        }}
      >
        <textarea
          ref={textareaRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault();
              handleSendMessage();
            }
          }}
          placeholder="Nhập yêu cầu sáng tác, chỉnh sửa... (Enter gửi)"
          disabled={isLoading || !sessionId}
          rows={2}
          style={{
            flex: 1,
            resize: 'none',
            padding: '8px 10px',
            borderRadius: '6px',
            border: '1px solid var(--border-color, #d0d7de)',
            background: 'var(--panel-bg, #ffffff)',
            color: 'var(--text-primary)',
            fontSize: '0.82rem',
            lineHeight: 1.5,
            outline: 'none'
          }}
        />

        <button
          onClick={() => handleSendMessage()}
          disabled={!input.trim() || isLoading || !sessionId}
          title="Gửi (Enter)"
          style={{
            padding: '8px 12px',
            borderRadius: '6px',
            background: input.trim() && !isLoading ? 'var(--accent-color, #0969da)' : 'rgba(9, 105, 218, 0.3)',
            color: '#ffffff',
            border: 'none',
            cursor: input.trim() && !isLoading ? 'pointer' : 'not-allowed',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            height: '38px',
            transition: 'background 0.15s ease'
          }}
        >
          {isLoading ? <Loader2 size={15} className="animate-spin" /> : <Send size={15} />}
        </button>
      </div>
    </div>
  );
}
