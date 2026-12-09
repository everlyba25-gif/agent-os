import { describe, it, expect } from 'vitest';
import * as Types from '../../../src/components/documents/types';

describe('Document Hub Types', () => {
  it('exports required type guards and constants', () => {
    expect(Types.DEFAULT_PROJECT_ICON).toBeDefined();
    expect(typeof Types.DEFAULT_PROJECT_ICON).toBe('string');
    expect(Array.isArray(Types.AVAILABLE_TOOLS_CATALOG)).toBe(true);
    expect(Types.AVAILABLE_TOOLS_CATALOG.length).toBeGreaterThan(0);
  });

  it('exports SOUL_PRESETS catalog with rich agent profiles', () => {
    expect(Array.isArray(Types.SOUL_PRESETS)).toBe(true);
    expect(Types.SOUL_PRESETS.length).toBeGreaterThan(0);
    const legalProfile = Types.SOUL_PRESETS.find(p => p.name.includes('Pháp chế'));
    expect(legalProfile).toBeDefined();
    expect(legalProfile?.icon).toBe('⚖️');
  });
});
