import { describe, it, expect } from 'vitest';
import packageJson from '../package.json';

describe('Frontend workspace integrity & smoke verification', () => {
  it('should have valid package metadata and scripts', () => {
    expect(packageJson.name).toBe('web');
    expect(packageJson.scripts).toBeDefined();
    expect(packageJson.scripts.build).toBe('next build');
    expect(packageJson.scripts.test).toBe('vitest run');
  });

  it('should contain expected primary dependencies', () => {
    expect(packageJson.dependencies).toBeDefined();
    expect(packageJson.dependencies.next).toBeDefined();
    expect(packageJson.dependencies.react).toBeDefined();
    expect(packageJson.dependencies['lucide-react']).toBeDefined();
  });
});
