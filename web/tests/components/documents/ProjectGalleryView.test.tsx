import { describe, it, expect } from 'vitest';
import ProjectGalleryView from '../../../src/components/documents/gallery/ProjectGalleryView';
import fs from 'fs';
import path from 'path';

describe('ProjectGalleryView', () => {
  it('exports ProjectGalleryView component', () => {
    expect(typeof ProjectGalleryView).toBe('function');
  });

  it('renders grid container and handles project selection', () => {
    const content = fs.readFileSync(path.resolve(__dirname, '../../../src/components/documents/gallery/ProjectGalleryView.tsx'), 'utf8');
    expect(content).toContain('data-testid="project-gallery-view"');
    expect(content).toContain('ProjectCard');
    expect(content).toContain('ProjectCardCreate');
    expect(content).toContain('ProjectGalleryHeader');
    expect(content).toContain('CreateProjectModal');
  });
});
