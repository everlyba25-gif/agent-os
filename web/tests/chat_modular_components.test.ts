import { describe, it, expect } from 'vitest';
import ChatInputBar from '../src/components/chat/ChatInputBar';
import ChatMessageList from '../src/components/chat/ChatMessageList';
import ChatPane from '../src/components/chat/ChatPane';
import fs from 'fs';
import path from 'path';

describe('Chat Modular Components', () => {
  it('correctly exports ChatInputBar, ChatMessageList, and ChatPane', () => {
    expect(typeof ChatInputBar).toBe('function');
    expect(typeof ChatMessageList).toBe('function');
    expect(typeof ChatPane).toBe('function');
  });

  it('ChatInputBar contains canvas-quote-selected listener logic', () => {
    const content = fs.readFileSync(
      path.resolve(__dirname, '../src/components/chat/ChatInputBar.tsx'),
      'utf8'
    );
    expect(content).toContain('canvas-quote-selected');
    expect(content).toContain('markdownText');
    expect(content).toContain('handleKeyDown');
  });

  it('ChatPane contains chat-pane-container test id and coordinates modular parts', () => {
    const content = fs.readFileSync(
      path.resolve(__dirname, '../src/components/chat/ChatPane.tsx'),
      'utf8'
    );
    expect(content).toContain('data-testid="chat-pane-container"');
    expect(content).toContain('ChatMessageList');
    expect(content).toContain('ChatInputBar');
  });
});
