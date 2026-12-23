import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';
import HtmlPreviewFrame, { isHtmlOrSvgPath } from '../src/components/workspace/HtmlPreviewFrame';

describe('HtmlPreviewFrame', () => {
  it('detects html, htm, and svg paths correctly', () => {
    expect(isHtmlOrSvgPath('tutor-root-canal.html')).toBe(true);
    expect(isHtmlOrSvgPath('temp/report.HTM?v=1')).toBe(true);
    expect(isHtmlOrSvgPath('diagrams/flow.svg#top')).toBe(true);
    expect(isHtmlOrSvgPath('notes/chapter1.md')).toBe(false);
    expect(isHtmlOrSvgPath('docs/paper.pdf')).toBe(false);
    expect(isHtmlOrSvgPath(undefined)).toBe(false);
  });

  it('exports component and uses sandboxed iframe without allow-same-origin', () => {
    expect(typeof HtmlPreviewFrame).toBe('function');
    const source = fs.readFileSync(
      path.resolve(__dirname, '../src/components/workspace/HtmlPreviewFrame.tsx'),
      'utf8'
    );
    expect(source).toContain('sandbox="allow-scripts allow-forms allow-modals allow-popups"');
    expect(source).not.toContain('allow-same-origin');
    expect(source).toContain('srcDoc={srcDoc}');
  });

  it('Chat.tsx routes html artifacts to html preview and supports fullscreen toggle', () => {
    const chatSource = fs.readFileSync(
      path.resolve(__dirname, '../src/components/Chat.tsx'),
      'utf8'
    );
    expect(chatSource).toContain("isHtmlOrSvgPath(resolvedPath) ? 'html' : 'markdown'");
    expect(chatSource).toContain('isPreviewFullscreen');
    expect(chatSource).toContain('<HtmlPreviewFrame');
  });
});
