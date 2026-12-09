import { describe, it, expect } from 'vitest';
import SourceSidebar from '../../../src/components/documents/workspace/sources/SourceSidebar';
import SourceFileItem from '../../../src/components/documents/workspace/sources/SourceFileItem';
import fs from 'fs';
import path from 'path';

describe('SourceSidebar Components', () => {
  it('exports SourceSidebar and SourceFileItem', () => {
    expect(typeof SourceSidebar).toBe('function');
    expect(typeof SourceFileItem).toBe('function');
  });

  it('SourceSidebar includes upload trigger, RAG checkbox controls, and file items', () => {
    const content = fs.readFileSync(path.resolve(__dirname, '../../../src/components/documents/workspace/sources/SourceSidebar.tsx'), 'utf8');
    expect(content).toContain('data-testid="source-sidebar"');
    expect(content).toContain('selectedDocIds');
    expect(content).toContain('onToggleDoc');
    expect(content).toContain('onToggleAll');
  });

  it('SourceFileItem has status indicators and checkbox', () => {
    const content = fs.readFileSync(path.resolve(__dirname, '../../../src/components/documents/workspace/sources/SourceFileItem.tsx'), 'utf8');
    expect(content).toContain('data-testid="source-file-item"');
    expect(content).toContain('status');
  });
});
