'use client';

import React, { useState } from 'react';
import ChatMessageList from './ChatMessageList';
import ChatInputBar from './ChatInputBar';
import { ChatMessageData } from './ChatMessageItem';
import { Bot, Phone, Sparkles } from 'lucide-react';

export interface ChatPaneProps {
  sessionId: string;
  activeProfileName: string;
  messages?: ChatMessageData[];
  onSendMessage?: (msg: string) => void;
  isLoading?: boolean;
  onCancel?: () => void;
  onVoiceClick?: () => void;
}

export default function ChatPane({
  sessionId,
  activeProfileName,
  messages = [],
  onSendMessage,
  isLoading = false,
  onCancel,
  onVoiceClick
}: ChatPaneProps) {
  return (
    <div
      data-testid="chat-pane-container"
      style={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        background: 'var(--bg-primary, #ffffff)',
        overflow: 'hidden',
        position: 'relative'
      }}
      className="chat-pane-container"
    >
      {/* Chat Pane Header */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '10px 16px',
          borderBottom: '1px solid var(--border-color, #d0d7de)',
          background: 'var(--bg-secondary, #f6f8fa)',
          minHeight: '48px'
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              width: '26px',
              height: '26px',
              borderRadius: '6px',
              background: 'rgba(9, 105, 218, 0.1)',
              color: 'var(--primary-color, #0969da)'
            }}
          >
            <Bot size={15} />
          </div>
          <div>
            <div style={{ fontSize: '0.88rem', fontWeight: 600, color: 'var(--text-primary, #24292f)' }}>
              {activeProfileName || 'Agent'}
            </div>
            <div style={{ fontSize: '0.72rem', color: 'var(--text-secondary, #57606a)' }}>
              Phiên: {sessionId || 'Chưa chọn'}
            </div>
          </div>
        </div>

        {onVoiceClick && (
          <button
            onClick={onVoiceClick}
            title="Thoại thời gian thực"
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
              background: 'transparent',
              border: '1px solid var(--border-color, #d0d7de)',
              borderRadius: '6px',
              padding: '4px 8px',
              fontSize: '0.75rem',
              color: 'var(--text-secondary, #57606a)',
              cursor: 'pointer'
            }}
          >
            <Phone size={13} /> Voice
          </button>
        )}
      </div>

      {/* Messages Stream */}
      <ChatMessageList
        messages={messages}
        isLoading={isLoading}
      />

      {/* Input Bar */}
      <ChatInputBar
        onSend={(msg) => onSendMessage && onSendMessage(msg)}
        isLoading={isLoading}
        onCancel={onCancel}
        onVoiceClick={onVoiceClick}
      />
    </div>
  );
}
