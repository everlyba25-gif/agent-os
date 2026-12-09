import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';
import { clampSplitRatio } from '../src/context/CanvasContext';
import { formatQuoteMarkdown } from '../src/hooks/useTextQuoteBridge';

describe('Phase 3 E2E Workspace Verification', () => {
  it('DualPaneWorkspace contains responsive mobile tab switcher for viewports < 1024px', () => {
    const content = fs.readFileSync(
      path.resolve(__dirname, '../src/components/workspace/DualPaneWorkspace.tsx'),
      'utf8'
    );
    expect(content).toContain('window.innerWidth < 1024');
    expect(content).toContain('isMobile');
    expect(content).toContain('mobileActiveTab');
    expect(content).toContain('Trò chuyện');
    expect(content).toContain('Living Canvas');
  });

  it('DualPaneWorkspace leaves open-space-page event to page.tsx for clean tab redirect', () => {
    const content = fs.readFileSync(
      path.resolve(__dirname, '../src/components/workspace/DualPaneWorkspace.tsx'),
      'utf8'
    );
    expect(content).not.toContain("window.addEventListener('open-space-page'");
    expect(content).toContain('CanvasPane');
  });

  it('verifies split ratio bounds under edge-case extremes', () => {
    expect(clampSplitRatio(-100)).toBe(30);
    expect(clampSplitRatio(0)).toBe(30);
    expect(clampSplitRatio(29)).toBe(30);
    expect(clampSplitRatio(30)).toBe(30);
    expect(clampSplitRatio(50)).toBe(50);
    expect(clampSplitRatio(75)).toBe(75);
    expect(clampSplitRatio(76)).toBe(75);
    expect(clampSplitRatio(999)).toBe(75);
  });

  it('verifies quote markdown formatting edge cases', () => {
    expect(formatQuoteMarkdown('')).toBe('');
    expect(formatQuoteMarkdown('   ')).toBe('');
    const formatted = formatQuoteMarkdown('Test quote', 'Tài liệu test');
    expect(formatted).toBe('> [Trích từ "Tài liệu test"]:\n> Test quote\n\n');
  });

  it('page.tsx wraps app in CanvasProvider and mounts DualPaneWorkspace under console tab', () => {
    const pageContent = fs.readFileSync(
      path.resolve(__dirname, '../src/app/page.tsx'),
      'utf8'
    );
    expect(pageContent).toContain('<CanvasProvider>');
    expect(pageContent).toContain('</CanvasProvider>');
    expect(pageContent).toContain('<DualPaneWorkspace');
  });
});
