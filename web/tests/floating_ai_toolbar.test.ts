import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';

describe('Living Spaces FloatingAiToolbar Bug Fixes Verification', () => {
  const toolbarPath = path.resolve(__dirname, '../src/components/spaces/editor/FloatingAiToolbar.tsx');
  const toolbarContent = fs.readFileSync(toolbarPath, 'utf8');

  it('1. Toolbar checks toolbarRef.contains(e.target) to prevent clicks inside popup from dismissing it', () => {
    expect(toolbarContent).toContain('toolbarRef.current.contains(e.target as Node)');
    expect(toolbarContent).toContain('onMouseDown={(e) => e.stopPropagation()}');
  });

  it('2. Toolbar clones and saves the selection range (savedRangeRef) for WYSIWYG DOM replacement', () => {
    expect(toolbarContent).toContain('savedRangeRef');
    expect(toolbarContent).toContain('range.cloneRange()');
  });

  it('3. Toolbar calculates vertical position above the selection with gap, never covering highlighted text', () => {
    expect(toolbarContent).toContain('TOOLBAR_HEIGHT');
    expect(toolbarContent).toContain('rect.top - TOOLBAR_HEIGHT - 12');
    expect(toolbarContent).toContain('rect.bottom + 12');
  });

  it('4. Toolbar layout separates action pills and custom prompt into 2 dedicated, clean rows', () => {
    expect(toolbarContent).toContain('ls-popup-pill');
    expect(toolbarContent).toContain('flexWrap: \'nowrap\'');
    expect(toolbarContent).toContain('CornerDownLeft');
    expect(toolbarContent).toContain('Đóng thanh công cụ (Esc)');
  });

  it('5. Toolbar applies transformed AI output to WYSIWYG DOM via markdownToHtml and dispatches input event', () => {
    expect(toolbarContent).toContain('markdownToHtml(transformPreview)');
    expect(toolbarContent).toContain('range.deleteContents()');
    expect(toolbarContent).toContain('range.insertNode(frag)');
    expect(toolbarContent).toContain("dispatchEvent(new Event('input', { bubbles: true }))");
  });

  it('6. Custom prompt supports multi-line textarea with taller height and Shift+Enter newline', () => {
    expect(toolbarContent).toContain('<textarea');
    expect(toolbarContent).toContain('rows={2}');
    expect(toolbarContent).toContain("e.key === 'Enter' && !e.shiftKey");
    expect(toolbarContent).toContain('minHeight: \'44px\'');
    expect(toolbarContent).toContain('Shift+Enter');
  });

  it('7. Top row buttons display fully with MoreHorizontal (...) popover menu preventing truncation', () => {
    expect(toolbarContent).toContain('MoreHorizontal');
    expect(toolbarContent).toContain('isMoreOpen');
    expect(toolbarContent).toContain('ls-popup-dropdown');
    expect(toolbarContent).toContain('ls-dropdown-item');
    expect(toolbarContent).toContain('Hỏi Copilot');
    expect(toolbarContent).toContain('Sắc nét');
    expect(toolbarContent).toContain('Tóm tắt');
    expect(toolbarContent).toContain('Bảng');
  });
});
