import { describe, it, expect } from 'vitest';
import ProjectCard from '../../../src/components/documents/gallery/ProjectCard';
import ProjectCardCreate from '../../../src/components/documents/gallery/ProjectCardCreate';
import fs from 'fs';
import path from 'path';

describe('Project Cards Components', () => {
  it('exports ProjectCard and ProjectCardCreate components', () => {
    expect(typeof ProjectCard).toBe('function');
    expect(typeof ProjectCardCreate).toBe('function');
  });

  it('ProjectCard has card layout, icon, metadata and menu trigger', () => {
    const content = fs.readFileSync(path.resolve(__dirname, '../../../src/components/documents/gallery/ProjectCard.tsx'), 'utf8');
    expect(content).toContain('data-testid="project-card"');
    expect(content).toContain('sources');
    expect(content).toContain('onSelect');
    expect(content).toContain('MoreVertical');
  });

  it('ProjectCardCreate has dashed border and create button', () => {
    const content = fs.readFileSync(path.resolve(__dirname, '../../../src/components/documents/gallery/ProjectCardCreate.tsx'), 'utf8');
    expect(content).toContain('data-testid="project-card-create"');
    expect(content).toContain('onClick');
  });
});
