import { describe, it, expect } from 'vitest';
import ProjectTopBar from '../../../src/components/documents/workspace/ProjectTopBar';
import DocumentViewerDrawer from '../../../src/components/documents/workspace/viewer/DocumentViewerDrawer';
import fs from 'fs';
import path from 'path';

describe('ProjectTopBar & DocumentViewerDrawer', () => {
  it('exports ProjectTopBar and DocumentViewerDrawer', () => {
    expect(typeof ProjectTopBar).toBe('function');
    expect(typeof DocumentViewerDrawer).toBe('function');
  });

  it('ProjectTopBar has back navigation, project dropdown, and SmartNotes mode toggle', () => {
    const content = fs.readFileSync(path.resolve(__dirname, '../../../src/components/documents/workspace/ProjectTopBar.tsx'), 'utf8');
    expect(content).toContain('data-testid="project-topbar"');
    expect(content).toContain('onBack');
    expect(content).toContain('workspaceTab');
    expect(content).toContain('onTabChange');
  });

  it('DocumentViewerDrawer provides preview slide-over with close button and content', () => {
    const content = fs.readFileSync(path.resolve(__dirname, '../../../src/components/documents/workspace/viewer/DocumentViewerDrawer.tsx'), 'utf8');
    expect(content).toContain('data-testid="document-viewer-drawer"');
    expect(content).toContain('isOpen');
    expect(content).toContain('onClose');
  });
});
