import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';

describe('Living Spaces & Canvas Decoupling Verification', () => {
  it('SpaceWorkspace operates as an independent Studio without forced Canvas dual-pane redirects', () => {
    const code = fs.readFileSync(
      path.resolve(__dirname, '../src/components/spaces/SpaceWorkspace.tsx'),
      'utf8'
    );
    expect(code).not.toContain('useCanvas');
    expect(code).not.toContain('openDocument(currentPage.space_id');
  });

  it('CanvasToolbar no longer contains cluttered Living Spaces page switcher', () => {
    const code = fs.readFileSync(
      path.resolve(__dirname, '../src/components/workspace/CanvasToolbar.tsx'),
      'utf8'
    );
    expect(code).not.toContain('Trang Spaces');
    expect(code).not.toContain('Chọn trang từ Living Spaces');
  });

  it('CanvasPane forces re-render on document change via dynamic key', () => {
    const code = fs.readFileSync(
      path.resolve(__dirname, '../src/components/workspace/CanvasPane.tsx'),
      'utf8'
    );
    expect(code).toContain('key={`${payload.spaceId || \'\'}_${payload.pageId || \'\'}_${payload.title || \'\'}`}');
  });

  it('CanvasDocumentView synchronizes content on prop updates via useEffect', () => {
    const code = fs.readFileSync(
      path.resolve(__dirname, '../src/components/workspace/CanvasDocumentView.tsx'),
      'utf8'
    );
    expect(code).toContain('setContent(documentData.content || \'\');');
    expect(code).toContain('[documentData.content, documentData.pageId]');
  });

  it('Chat header does not contain the Canvas toggle button', () => {
    const code = fs.readFileSync(
      path.resolve(__dirname, '../src/components/Chat.tsx'),
      'utf8'
    );
    expect(code).not.toContain('header-canvas-toggle-btn');
  });
});
