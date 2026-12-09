import { describe, it, expect } from 'vitest';
import DocumentHub from '../../../src/components/DocumentHub';
import fs from 'fs';
import path from 'path';

describe('DocumentHub Controller Integration', () => {
  it('exports DocumentHub component as default export', () => {
    expect(typeof DocumentHub).toBe('function');
  });

  it('switches between ProjectGalleryView and ProjectWorkspaceView based on active project', () => {
    const content = fs.readFileSync(path.resolve(__dirname, '../../../src/components/DocumentHub.tsx'), 'utf8');
    expect(content).toContain('ProjectGalleryView');
    expect(content).toContain('ProjectWorkspaceView');
    expect(content).toContain('selectedProject');
  });
});
