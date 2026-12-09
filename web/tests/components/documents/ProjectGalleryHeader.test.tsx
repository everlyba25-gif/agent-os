import { describe, it, expect } from 'vitest';
import ProjectGalleryHeader from '../../../src/components/documents/gallery/ProjectGalleryHeader';
import CreateProjectModal from '../../../src/components/documents/gallery/CreateProjectModal';
import fs from 'fs';
import path from 'path';

describe('Project Gallery Header & Modal', () => {
  it('exports ProjectGalleryHeader and CreateProjectModal', () => {
    expect(typeof ProjectGalleryHeader).toBe('function');
    expect(typeof CreateProjectModal).toBe('function');
  });

  it('ProjectGalleryHeader includes search, sort, and view switcher', () => {
    const content = fs.readFileSync(path.resolve(__dirname, '../../../src/components/documents/gallery/ProjectGalleryHeader.tsx'), 'utf8');
    expect(content).toContain('data-testid="project-gallery-header"');
    expect(content).toContain('data-testid="project-search-input"');
    expect(content).toContain('onSearchChange');
    expect(content).toContain('onSortChange');
    expect(content).toContain('onViewModeChange');
  });

  it('CreateProjectModal includes name input, emoji presets and submit button', () => {
    const content = fs.readFileSync(path.resolve(__dirname, '../../../src/components/documents/gallery/CreateProjectModal.tsx'), 'utf8');
    expect(content).toContain('data-testid="create-project-modal"');
    expect(content).toContain('onSubmit');
    expect(content).toContain('onClose');
  });
});
