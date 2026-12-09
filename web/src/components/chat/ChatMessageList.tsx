'use client';

import React, { useRef, useEffect } from 'react';
import { ChatMessageItem, ChatMessageData } from './ChatMessageItem';

export interface ChatMessageListProps {
  messages: ChatMessageData[];
  isLoading: boolean;
  onCopy?: (text: string) => void;
  onRegenerate?: (index: number) => void;
  onDelete?: (id: string) => void;
  onOpenWarRoom?: (goalId: string) => void;
}

export default function ChatMessageList({
  messages,
  isLoading,
  onCopy,
  onRegenerate,
  onDelete,
  onOpenWarRoom
}: ChatMessageListProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  return (
    <div
      style={{
        flex: 1,
        overflowY: 'auto',
        padding: '16px',
        display: 'flex',
        flexDirection: 'column',
        gap: '16px'
      }}
      className="chat-message-list-container"
    >
      {messages.length === 0 ? (
        <div
          style={{
            flex: 1,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: 'var(--text-secondary, #57606a)',
            fontSize: '0.9rem',
            textAlign: 'center',
            padding: '32px'
          }}
        >
          Bắt đầu cuộc trò chuyện hoặc giao nhiệm vụ cho Agent của bạn.
        </div>
      ) : (
        messages.map((msg, idx) => (
          <ChatMessageItem
            key={msg.id || idx}
            message={msg}
            index={idx}
            isLoading={isLoading && idx === messages.length - 1}
            onCopy={onCopy}
            onRegenerate={onRegenerate}
            onDelete={onDelete}
            onOpenWarRoom={onOpenWarRoom}
          />
        ))
      )}
      <div ref={bottomRef} />
    </div>
  );
}
