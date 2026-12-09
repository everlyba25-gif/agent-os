import { describe, it, expect } from 'vitest';
import ProjectWorkspaceView from '../../../src/components/documents/workspace/ProjectWorkspaceView';
import fs from 'fs';
import path from 'path';

describe('ProjectWorkspaceView', () => {
  it('exports ProjectWorkspaceView component', () => {
    expect(typeof ProjectWorkspaceView).toBe('function');
  });

  it('integrates 2-panel layout with SourceSidebar and Assistant/SmartNotes panel', () => {
    const content = fs.readFileSync(path.resolve(__dirname, '../../../src/components/documents/workspace/ProjectWorkspaceView.tsx'), 'utf8');
    expect(content).toContain('data-testid="project-workspace-view"');
    expect(content).toContain('ProjectTopBar');
    expect(content).toContain('SourceSidebar');
    expect(content).toContain('AssistantView');
    expect(content).toContain('SmartNotesStudio');
    expect(content).toContain('DocumentViewerDrawer');
  });
});
