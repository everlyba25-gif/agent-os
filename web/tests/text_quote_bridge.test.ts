import { describe, it, expect, vi } from 'vitest';
import {
  formatQuoteMarkdown,
  dispatchCanvasQuote,
  useTextQuoteBridge
} from '../src/hooks/useTextQuoteBridge';

describe('Text Quote Bridge', () => {
  it('formats selected text into markdown quote block with title', () => {
    const formatted = formatQuoteMarkdown(
      'Trong năm 2026, AI chuyển sang multi-agent.',
      'Báo cáo Xu hướng'
    );
    expect(formatted).toContain('> [Trích từ "Báo cáo Xu hướng"]:');
    expect(formatted).toContain('> Trong năm 2026, AI chuyển sang multi-agent.');
  });

  it('handles multi-line text quotes properly', () => {
    const multiLine = 'Dòng 1\nDòng 2\nDòng 3';
    const formatted = formatQuoteMarkdown(multiLine, 'Tài liệu A');
    expect(formatted).toContain('> Dòng 1\n> Dòng 2\n> Dòng 3');
  });

  it('exports useTextQuoteBridge hook and dispatchCanvasQuote function', () => {
    expect(typeof useTextQuoteBridge).toBe('function');
    expect(typeof dispatchCanvasQuote).toBe('function');
  });
});
