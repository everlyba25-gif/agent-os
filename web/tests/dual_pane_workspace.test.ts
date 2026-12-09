import { describe, it, expect } from 'vitest';
import DualPaneWorkspace from '../src/components/workspace/DualPaneWorkspace';
import fs from 'fs';
import path from 'path';

describe('DualPaneWorkspace Integration', () => {
  it('correctly exports DualPaneWorkspace component', () => {
    expect(typeof DualPaneWorkspace).toBe('function');
  });

  it('DualPaneWorkspace includes container, chat pane wrapper and canvas integration', () => {
    const content = fs.readFileSync(
      path.resolve(__dirname, '../src/components/workspace/DualPaneWorkspace.tsx'),
      'utf8'
    );
    expect(content).toContain('data-testid="dual-pane-workspace-container"');
    expect(content).toContain('data-testid="chat-pane-wrapper"');
    expect(content).toContain('data-testid="canvas-pane-wrapper"');
    expect(content).toContain('PaneSplitter');
    expect(content).toContain('CanvasPane');
    expect(content).toContain('useCanvas');
    expect(content).not.toContain('open-space-page');
  });

  it('page.tsx mounts DualPaneWorkspace inside CanvasProvider for console tab', () => {
    const pageContent = fs.readFileSync(
      path.resolve(__dirname, '../src/app/page.tsx'),
      'utf8'
    );
    expect(pageContent).toContain('CanvasProvider');
    expect(pageContent).toContain('DualPaneWorkspace');
    expect(pageContent).toContain("activeTab === 'console'");
  });
});
