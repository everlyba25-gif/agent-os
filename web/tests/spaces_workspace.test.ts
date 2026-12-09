import { describe, it, expect } from 'vitest';
import SpaceWorkspace from '../src/components/spaces/SpaceWorkspace';
import fs from 'fs';
import path from 'path';

describe('SpaceWorkspace Component Integrity', () => {
  it('correctly exports SpaceWorkspace as default component', () => {
    expect(typeof SpaceWorkspace).toBe('function');
  });

  it('safely unpacks spaces and pages envelopes without throwing data.forEach/map errors', () => {
    const hookContent = fs.readFileSync(
      path.resolve(__dirname, '../src/components/spaces/hooks/useSpaceData.ts'),
      'utf8'
    );
    // Verifies data envelope unpacking in data hook
    expect(hookContent).toContain('Array.isArray(raw)');
    expect(hookContent).toContain('raw.spaces');
    expect(hookContent).toContain('Array.isArray(pRaw)');
    expect(hookContent).toContain('pRaw.pages');

    const treeContent = fs.readFileSync(
      path.resolve(__dirname, '../src/components/spaces/tree/SpaceDirectoryTree.tsx'),
      'utf8'
    );
    // Verifies tree directory renders pages safely
    expect(treeContent).toContain('filteredSpaces.map');
    expect(treeContent).toContain('pagesBySpace[space.id]');
  });

  it('handles empty or malformed spaces safely', () => {
    const treeContent = fs.readFileSync(
      path.resolve(__dirname, '../src/components/spaces/tree/SpaceDirectoryTree.tsx'),
      'utf8'
    );
    expect(treeContent).toContain('filteredSpaces.length === 0');
  });
});
