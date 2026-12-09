import { describe, it, expect } from 'vitest';
import { parseThinkingContent } from '../src/lib/chat-utils';

describe('Chat content & thinking parser utilities', () => {
  it('should cleanly parse thinking blocks between <think> tags', () => {
    const raw = '<think>Analyzing system health and logs...</think>The system is healthy.';
    const result = parseThinkingContent(raw);
    expect(result.thinking).toBe('Analyzing system health and logs...');
    expect(result.response).toBe('The system is healthy.');
  });

  it('should handle unclosed <think> tag gracefully during streaming', () => {
    const raw = '<think>Streaming reasoning steps in progress...';
    const result = parseThinkingContent(raw);
    expect(result.thinking).toBe('Streaming reasoning steps in progress...');
    expect(result.response).toBe('');
  });

  it('should return empty thinking and full content when no tags are present', () => {
    const raw = 'Hello, how can I assist you today?';
    const result = parseThinkingContent(raw);
    expect(result.thinking).toBe('');
    expect(result.response).toBe('Hello, how can I assist you today?');
  });

  it('should handle empty or null inputs without throwing', () => {
    expect(parseThinkingContent('')).toEqual({ thinking: '', response: '' });
    // @ts-expect-error test null safety
    expect(parseThinkingContent(null)).toEqual({ thinking: '', response: '' });
  });
});
